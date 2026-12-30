#include "HOEForgeboxStandardRailAuthoring.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#include "Sound/SoundBase.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxStandardRail"

namespace
{
bool Fail(FString& Error,const TCHAR* Text){Error=Text;return false;}
bool InEditor(const AActor* A)
{
    return IsValid(A)&&GEditor&&!GEditor->PlayWorld&&A->GetWorld()&&
        A->GetWorld()==GEditor->GetEditorWorldContext().World()&&!A->GetWorld()->IsGameWorld();
}
const UHOEStandardRailDefinition* Definition(FName Kind,bool bLocomotive,FString& Error)
{
    const FName Loco(TEXT("Locomotive_232"));
    const TSet<FName> Wagons={TEXT("Tender"),TEXT("DayCoach"),TEXT("CompartmentCoach"),TEXT("MailCoach"),TEXT("Boxcar"),TEXT("Flatcar"),TEXT("Gondola")};
    if((bLocomotive&&Kind!=Loco)||(!bLocomotive&&!Wagons.Contains(Kind)))
    {Error=TEXT("Unknown standard rolling-stock type.");return nullptr;}
    const FString Name=TEXT("DA_StdRail_")+Kind.ToString();
    const FString Path=TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Definitions/")+Name+TEXT(".")+Name;
    auto* D=LoadObject<UHOEStandardRailDefinition>(nullptr,*Path);
    if(!D||D->bLocomotive!=bLocomotive||!D->Body||D->Parts.IsEmpty()||!FMath::IsFinite(D->GaugeCm)||
        !FMath::IsFinite(D->AxleLoadTonnes)||D->AxleLoadTonnes<=0.f||!FMath::IsFinite(D->FrontPinCm)||D->FrontPinCm<100.f||
        !FMath::IsFinite(D->RearPinCm)||D->RearPinCm<100.f||
        (!bLocomotive&&(!D->FrontWheel||!D->RearWheel||!D->FrontCoupler||!D->RearCoupler||
         !FMath::IsFinite(D->FrontKingpinCm)||!FMath::IsFinite(D->RearKingpinCm)||D->FrontKingpinCm<=0||D->RearKingpinCm<=0||
         D->FrontKingpinCm>=D->FrontPinCm||D->RearKingpinCm>=D->RearPinCm)))
    {Error=TEXT("Missing or invalid measured standard rolling-stock definition. Import the verified art set first.");return nullptr;}
    return D;
}
bool NetworkOK(AHOERailRouteNetwork* Net,const UHOEStandardRailDefinition* D,FString& Error)
{
    if(!InEditor(Net)||!Net->bStandardGauge)return Fail(Error,TEXT("Select a standard-gauge network (not R479 or Eternal Train)."));
    if(!D||!FMath::IsNearlyEqual(Net->StandardGaugeCm,D->GaugeCm,.01f)||D->AxleLoadTonnes>Net->StandardAxleLoadTonnes)
        return Fail(Error,TEXT("Rolling-stock gauge or axle load is incompatible with this network."));
    return Net->ValidateGraph(Error);
}
bool Fits(const AHOERailRouteNetwork* N,const FHOERailCursor& C,float Ahead,float Behind,
    TArray<FHOERailSwitchState>& Switches,TArray<FHOERailGateState>& Gates,FString& Error)
{
    auto* S=N->Graph.FindSegment(C.SegmentId);
    if(!S||!FMath::IsFinite(C.DistanceCm)||C.DistanceCm<0||C.DistanceCm>S->Length())
        return Fail(Error,TEXT("Invalid initial route cursor."));
    N->Graph.MakeInitialStates(Switches);N->Graph.MakeInitialGateStates(Gates);
    auto Fit=[&](float Dist,bool Reverse)
    {FHOERailCursor P=C;if(Reverse)P.bForward=!P.bForward;float Got=0;return N->Graph.Advance(Switches,P,Dist,Got,Gates)==EHOERailAdvanceResult::Advanced&&FMath::Abs(Got-Dist)<.05f;};
    if(!Fit(Ahead,false)||!Fit(Behind,true))return Fail(Error,TEXT("Not enough continuous standard track for this vehicle or whole consist."));
    return true;
}
bool Aligned(const AActor* A,const FTransform& T)
{return FVector::Dist(A->GetActorLocation(),T.GetLocation())<.2f&&A->GetActorQuat().AngularDistance(T.GetRotation())<.002f;}
template<typename T> T* Spawn(AHOERailRouteNetwork* N,const FTransform& Tm,const FString& Name)
{
    FActorSpawnParameters P;P.OverrideLevel=N->GetLevel();P.ObjectFlags|=RF_Transactional;
    P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* A=N->GetWorld()->SpawnActor<T>(T::StaticClass(),Tm,P);
    if(A){A->SetActorLabel(Name+TEXT("_")+FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8));A->SetFolderPath(N->GetFolderPath());}
    return A;
}
bool PlaceClear(AHOERailRouteNetwork* Net,const FTransform& Pose,float Radius,const AHOEStandardRailVehicle* ExcludeLead,FString& Error)
{
    for(TActorIterator<AHOERailVehiclePrototype> It(Net->GetWorld());It;++It)
        if(*It!=ExcludeLead&&It->RouteNetwork==Net&&FVector::Dist2D(It->GetActorLocation(),Pose.GetLocation())<Radius+It->DriveSettings.EndpointClearanceCm-5.f)
            return Fail(Error,TEXT("Standard rolling stock overlaps an existing locomotive."));
    for(TActorIterator<AHOEStandardRailWagon> It(Net->GetWorld());It;++It)
    {
        if(It->RenderNetwork!=Net)continue;
        if(ExcludeLead&&ExcludeLead->ConsistWagons.ContainsByPredicate([W=*It](const TObjectPtr<AHOERailWagonPrototype>& C){return C.Get()==W;}))continue;
        if(FVector::Dist2D(It->GetActorLocation(),Pose.GetLocation())<Radius+FMath::Max(-It->FrontLinkPivot.X,It->RearLinkPivot.X)-5.f)
            return Fail(Error,TEXT("Standard rolling stock overlaps another parked or authored wagon."));
    }
    return true;
}
void SetPart(UStaticMeshComponent* C,UStaticMesh* Mesh)
{C->Modify();C->SetStaticMesh(Mesh);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);}
bool ApplyWagon(AHOEStandardRailWagon* W,AHOERailRouteNetwork* N,const UHOEStandardRailDefinition* D)
{
    W->Modify();W->RenderNetwork=N;W->StandardGaugeCm=D->GaugeCm;W->StandardAxleLoadTonnes=D->AxleLoadTonnes;W->WheelRadiusCm=D->WheelRadiusCm;
    W->FrontAxlePivot=FVector(-D->FrontKingpinCm,0,D->WheelRadiusCm);W->RearAxlePivot=FVector(D->RearKingpinCm,0,D->WheelRadiusCm);
    W->FrontLinkPivot=FVector(-D->FrontPinCm,0,100);W->RearLinkPivot=FVector(D->RearPinCm,0,100);
    SetPart(W->Visual,D->Body);SetPart(W->WheelFront,D->FrontWheel);SetPart(W->WheelRear,D->RearWheel);
    SetPart(W->LinkFront,D->FrontCoupler);SetPart(W->LinkRear,D->RearCoupler);
    W->StandardParts=D->Parts;W->RefreshRig();W->RebuildStandardRig();return W->ValidateStandardRig();
}
}
AHOEStandardRailVehicle* UHOEForgeboxStandardRailAuthoring::CreateLocomotive(AHOERailRouteNetwork* N,FHOERailCursor C,FString& Error)
{
    Error.Reset();const auto* D=Definition(TEXT("Locomotive_232"),true,Error);if(!D||!NetworkOK(N,D,Error))return nullptr;
    for(TActorIterator<AHOERailVehiclePrototype> It(N->GetWorld());It;++It)
        if(It->RouteNetwork==N){Error=TEXT("One lead per standard network in this checkpoint.");return nullptr;}
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    if(!Fits(N,C,D->FrontPinCm+60.f,D->RearPinCm+60.f,Switches,Gates,Error))return nullptr;
    const auto Pose=N->Graph.Sample(C);
    if(!PlaceClear(N,Pose,FMath::Max(D->FrontPinCm,D->RearPinCm),nullptr,Error))return nullptr;
    FScopedTransaction Tx(LOCTEXT("CreateLoco","HOE: Create standard steam locomotive"));
    auto* V=Spawn<AHOEStandardRailVehicle>(N,Pose,TEXT("HOE_StandardSteam_232"));
    if(!V){Error=TEXT("Failed to spawn standard locomotive.");Tx.Cancel();return nullptr;}
    V->Modify();V->RouteNetwork=N;V->InitialCursor=C;V->InitialTestThrottle=0.f;V->bPlayerDriveEnabled=true;
    V->StandardGaugeCm=D->GaugeCm;V->StandardAxleLoadTonnes=D->AxleLoadTonnes;V->RearCouplerOffsetCm=D->RearPinCm;
    V->DriveSettings.EndpointClearanceCm=FMath::Max(D->FrontPinCm,D->RearPinCm)+60.f;
    V->DriverSeatCenter=D->Seat;V->DriverEntry=D->Entry;
    V->DriverWhistleSound=LoadObject<USoundBase>(nullptr,TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Audio/SFX_StandardSteamWhistle_Double.SFX_StandardSteamWhistle_Double"));
    if(!V->DriverWhistleSound)V->DriverWhistleSound=LoadObject<USoundBase>(nullptr,TEXT("/Game/HOE/Art/Transportation/Forgebox/Audio/SFX_R479_Whistle_Double.SFX_R479_Whistle_Double"));
    SetPart(V->Visual,D->Body);V->Visual->SetRelativeRotation(FRotator::ZeroRotator);
    V->Visual->SetCollisionProfileName(TEXT("BlockAll"));V->Visual->SetCollisionEnabled(ECollisionEnabled::QueryOnly);V->Visual->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
    V->StandardParts=D->Parts;V->RebuildStandardRig();
    V->DriverLanternMesh->SetRelativeLocation(FVector(750,0,275));V->DriverLanternLight->SetRelativeLocation(FVector(20,0,0));
    V->DriverLanternLight->SetIntensity(1800);V->DriverLanternLight->SetAttenuationRadius(1800);
    if(!V->ValidateStandardRig()){N->GetWorld()->DestroyActor(V);Tx.Cancel();Error=TEXT("Measured standard locomotive rig invalid.");return nullptr;}
    V->MarkPackageDirty();return V;
}
AHOEStandardRailWagon* UHOEForgeboxStandardRailAuthoring::AppendWagon(AHOEStandardRailVehicle* Lead,FName Kind,FString& Error)
{
    Error.Reset();const auto* D=Definition(Kind,false,Error);if(!D)return nullptr;
    if(!InEditor(Lead)||!Lead->ValidateStandardRig()||Lead->ConsistWagons.Num()>=16){Error=TEXT("Select a valid standard locomotive; max 16 wagons.");return nullptr;}
    auto* N=Lead->RouteNetwork.Get();if(!NetworkOK(N,D,Error))return nullptr;
    if(!Aligned(Lead,N->Graph.Sample(Lead->InitialCursor))){Error=TEXT("Standard lead moved off its initial route cursor.");return nullptr;}
    float Tail=Lead->RearCouplerOffsetCm;
    TArray<float> Offsets;
    for(const auto& Base:Lead->ConsistWagons)
    {
        const auto* W=Cast<AHOEStandardRailWagon>(Base.Get());
        if(!InEditor(W)||!W->ValidateStandardRig()||W->RenderNetwork!=N){Error=TEXT("Existing standard consist is not aligned or compatible.");return nullptr;}
        const float O=Tail+Lead->CouplerPinGapCm-W->FrontLinkPivot.X;Offsets.Add(O);Tail=O+W->RearLinkPivot.X;
    }
    const float Offset=Tail+Lead->CouplerPinGapCm+D->FrontPinCm;
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    if(!Fits(N,Lead->InitialCursor,Lead->DriveSettings.EndpointClearanceCm,Offset+D->RearPinCm+15.f,Switches,Gates,Error))return nullptr;
    FHOERailWagonPlacement P;
    for(int32 I=0;I<Offsets.Num();++I)
    {
        const auto* W=Lead->ConsistWagons[I].Get();
        if(!FHOERailConsistMath::Place(N->Graph,Switches,Gates,Lead->InitialCursor,false,Offsets[I],-W->FrontAxlePivot.X,W->RearAxlePivot.X,P)||!Aligned(W,P.WorldPose))
        {Error=TEXT("Refit existing consist to its initial route before appending.");return nullptr;}
    }
    if(!FHOERailConsistMath::Place(N->Graph,Switches,Gates,Lead->InitialCursor,false,Offset,D->FrontKingpinCm,D->RearKingpinCm,P))
    {Error=TEXT("New wagon kingpins cannot both fit on route.");return nullptr;}
    if(!PlaceClear(N,P.WorldPose,FMath::Max(D->FrontPinCm,D->RearPinCm),Lead,Error))return nullptr;
    FScopedTransaction Tx(LOCTEXT("AppendCar","HOE: Append standard wagon"));
    auto* W=Spawn<AHOEStandardRailWagon>(N,P.WorldPose,TEXT("HOE_Standard_")+Kind.ToString());
    if(!W||!ApplyWagon(W,N,D)){if(W)N->GetWorld()->DestroyActor(W);Tx.Cancel();Error=TEXT("Standard wagon rig invalid.");return nullptr;}
    Lead->Modify();Lead->ConsistWagons.Add(W);Lead->MarkPackageDirty();W->MarkPackageDirty();return W;
}
AHOEStandardRailWagon* UHOEForgeboxStandardRailAuthoring::CreateParkedWagon(AHOERailRouteNetwork* N,FHOERailCursor C,FName Kind,FString& Error)
{
    Error.Reset();const auto* D=Definition(Kind,false,Error);if(!D||!NetworkOK(N,D,Error))return nullptr;
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    if(!Fits(N,C,D->FrontPinCm+15.f,D->RearPinCm+15.f,Switches,Gates,Error))return nullptr;
    FHOERailWagonPlacement P;
    if(!FHOERailConsistMath::Park(N->Graph,Switches,Gates,C,D->FrontKingpinCm,D->RearKingpinCm,P))
    {Error=TEXT("Parked standard wagon kingpins cannot both fit on route.");return nullptr;}
    if(!PlaceClear(N,P.WorldPose,FMath::Max(D->FrontPinCm,D->RearPinCm),nullptr,Error))return nullptr;
    FScopedTransaction Tx(LOCTEXT("ParkCar","HOE: Create parked standard wagon"));
    auto* W=Spawn<AHOEStandardRailWagon>(N,P.WorldPose,TEXT("HOE_Standard_Parked_")+Kind.ToString());
    if(!W||!ApplyWagon(W,N,D)){if(W)N->GetWorld()->DestroyActor(W);Tx.Cancel();Error=TEXT("Standard wagon rig invalid.");return nullptr;}
    W->InitialParkedNetwork=N;W->InitialParkedCursor=C;W->MarkPackageDirty();return W;
}
#undef LOCTEXT_NAMESPACE
