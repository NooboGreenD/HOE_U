#include "HOEForgeboxRailAuthoring.h"
#include "HOERailVehiclePrototype.h"
#include "HOERailWagonPrototype.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxRailAuthoring"

namespace
{
constexpr TCHAR AssetRoot[] = TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/");
struct FWagonSpec
{
    const TCHAR* Name;
    float Axle;
    float Pin;
    bool bPassenger=false;
};
bool GetSpec(EHOEForgeboxWagonKind Kind, FWagonSpec& Out)
{
    // From wagon_preview_export/manifest.json: centimetres in imported UE space.
    switch(Kind)
    {
        case EHOEForgeboxWagonKind::Ore: Out={TEXT("Ore"),69.8f,146.8f};return true;
        case EHOEForgeboxWagonKind::Water: Out={TEXT("Water"),85.3f,162.3f};return true;
        case EHOEForgeboxWagonKind::Timber: Out={TEXT("Timber"),132.8381f,242.1f};return true;
        case EHOEForgeboxWagonKind::Freight: Out={TEXT("Freight"),97.442f,181.8f};return true;
        case EHOEForgeboxWagonKind::Passenger: Out={TEXT("Passenger"),77.7f,154.7f,true};return true;
        default:return false;
    }
}
UStaticMesh* LoadPart(const FString& Folder,const FString& Name)
{
    const FString Path=FString(AssetRoot)+Folder+TEXT("/")+Name+TEXT(".")+Name;
    return LoadObject<UStaticMesh>(nullptr,*Path);
}
bool Fail(FString& Error,const TCHAR* Message){Error=Message;return false;}
bool InEditor(const AActor* A)
{
    return IsValid(A)&&GEditor&&!GEditor->PlayWorld&&A->GetWorld()&&
        A->GetWorld()==GEditor->GetEditorWorldContext().World()&&!A->GetWorld()->IsGameWorld();
}
bool RoutePlan(const AHOERailRouteNetwork* Network,const FHOERailCursor& Cursor,
    float Ahead,float Behind,TArray<FHOERailSwitchState>& Switches,TArray<FHOERailGateState>& Gates,FString& Error)
{
    if(!InEditor(Network))return Fail(Error,TEXT("Выберите граф пути в редакторе."));
    if(Network->bStandardGauge)return Fail(Error,TEXT("R479 authoring requires a narrow-gauge network."));
    if(!Network->ValidateGraph(Error))return false;
    const auto* Segment=Network->Graph.FindSegment(Cursor.SegmentId);
    if(!Segment||!FMath::IsFinite(Cursor.DistanceCm)||Cursor.DistanceCm<0||Cursor.DistanceCm>Segment->Length())
        return Fail(Error,TEXT("Недопустимый участок или начальная дистанция."));
    if(!FMath::IsFinite(Ahead)||!FMath::IsFinite(Behind)||Ahead<0||Behind<0)
        return Fail(Error,TEXT("Недопустимый запас длины."));
    Network->Graph.MakeInitialStates(Switches);Network->Graph.MakeInitialGateStates(Gates);
    auto Fits=[&](bool Reverse,float Length)
    {
        FHOERailCursor C=Cursor;if(Reverse)C.bForward=!C.bForward;
        float Consumed=0.f;
        return Network->Graph.Advance(Switches,C,Length,Consumed,Gates)==EHOERailAdvanceResult::Advanced&&FMath::Abs(Consumed-Length)<.05f;
    };
    if(!Fits(false,Ahead)||!Fits(true,Behind))
        return Fail(Error,TEXT("Недостаточно места на пути или закрыта блокировка. Измените начальный курсор."));
    return true;
}
bool OneLeadPerNetwork(const AHOERailRouteNetwork* Network,const AHOERailVehiclePrototype* Existing,FString& Error)
{
    for(TActorIterator<AHOERailVehiclePrototype> It(Network->GetWorld());It;++It)
        if(*It!=Existing&&It->RouteNetwork==Network)
            return Fail(Error,TEXT("В этом графе уже есть паровоз. Сигнализация нескольких поездов пока не реализована."));
    return true;
}
struct FWagonPlan
{
    TArray<FHOERailWagonPlacement> Poses;
    float Tail=0.f;
};
bool PlanConsist(const AHOERailVehiclePrototype* Lead,const FWagonSpec* Append,FWagonPlan& Plan,FString& Error)
{
    if(!InEditor(Lead)||!InEditor(Lead->RouteNetwork))return Fail(Error,TEXT("Select an editor locomotive with an assigned route network."));
    if(!OneLeadPerNetwork(Lead->RouteNetwork,Lead,Error))return false;
    if(!Lead->GetActorScale3D().Equals(FVector::OneVector,.001)||!FMath::IsFinite(Lead->RearCouplerOffsetCm)||
       Lead->RearCouplerOffsetCm<1.f||!FMath::IsFinite(Lead->CouplerPinGapCm)||Lead->CouplerPinGapCm<20.f||Lead->CouplerPinGapCm>100.f)
        return Fail(Error,TEXT("Invalid locomotive scale or coupler geometry."));
    if(Lead->ConsistWagons.Num()+(Append?1:0)>16)return Fail(Error,TEXT("Ограничение прототипа: 16 вагонов."));
    TArray<float> Offsets,Fronts,Rears;
    TSet<const AHOERailWagonPrototype*> Seen;
    float Rear=Lead->RearCouplerOffsetCm;
    auto Add=[&](float FrontPin,float RearPin,float FrontAxle,float RearAxle)
    {
        const float Offset=Rear+Lead->CouplerPinGapCm+FrontPin;
        Offsets.Add(Offset);Fronts.Add(FrontAxle);Rears.Add(RearAxle);Rear=Offset+RearPin;
    };
    for(const AHOERailWagonPrototype* Wagon:Lead->ConsistWagons)
    {
        if(!InEditor(Wagon)||Wagon->GetWorld()!=Lead->GetWorld()||Seen.Contains(Wagon)||!Wagon->ValidateRig())
            return Fail(Error,TEXT("Некорректный или повторный вагон; ничего не изменено."));
        for(TActorIterator<AHOERailVehiclePrototype> It(Lead->GetWorld());It;++It)
            if(*It!=Lead&&It->ConsistWagons.ContainsByPredicate([Wagon](const TObjectPtr<AHOERailWagonPrototype>& Candidate){return Candidate.Get()==Wagon;}))
                return Fail(Error,TEXT("A wagon already belongs to another authored consist."));
        Seen.Add(Wagon);
        Add(-Wagon->FrontLinkPivot.X,Wagon->RearLinkPivot.X,-Wagon->FrontAxlePivot.X,Wagon->RearAxlePivot.X);
    }
    if(Append)Add(Append->Pin,Append->Pin,Append->Axle,Append->Axle);
    const float Clearance=FMath::Max(Lead->DriveSettings.EndpointClearanceCm,230.f);
    Plan.Tail=Offsets.IsEmpty()?Clearance:FMath::Max(Clearance,Rear+15.f);
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    if(!RoutePlan(Lead->RouteNetwork,Lead->InitialCursor,Clearance,Plan.Tail,Switches,Gates,Error))return false;
    for(int32 I=0;I<Offsets.Num();++I)
    {
        FHOERailWagonPlacement P;
        if(!FHOERailConsistMath::Place(Lead->RouteNetwork->Graph,Switches,Gates,Lead->InitialCursor,false,Offsets[I],Fronts[I],Rears[I],P))
            return Fail(Error,TEXT("Колёсные пары не помещаются на начальном пути; ничего не изменено."));
        Plan.Poses.Add(P);
    }
    return true;
}
template<class T> T* SpawnKit(AActor* Parent,const FTransform& Pose,const FString& Label)
{
    FActorSpawnParameters P;P.OverrideLevel=Parent->GetLevel();P.ObjectFlags|=RF_Transactional;
    P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    T* Actor=Parent->GetWorld()->SpawnActor<T>(T::StaticClass(),Pose,P);
    if(Actor)
    {
        Actor->SetActorLabel(Label+TEXT("_")+FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8));
        Actor->SetFolderPath(Parent->GetFolderPath());
    }
    return Actor;
}
void SetPart(UStaticMeshComponent* Component,UStaticMesh* Mesh,const FVector& Pivot)
{
    Component->Modify();Component->SetStaticMesh(Mesh);Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Component->SetRelativeLocation(Pivot);Component->SetRelativeRotation(FRotator::ZeroRotator);
}
}
AHOERailVehiclePrototype* UHOEForgeboxRailAuthoring::CreateLocomotive(AHOERailRouteNetwork* Network,FHOERailCursor Cursor,FString& Error)
{
    Error.Reset();TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    if(!IsValid(Network)||Network->bStandardGauge){Error=TEXT("R479 requires a narrow-gauge network.");return nullptr;}
    if(!RoutePlan(Network,Cursor,230.f,230.f,Switches,Gates,Error)||!OneLeadPerNetwork(Network,nullptr,Error))return nullptr;
    TArray<UStaticMesh*> Parts;
    for(const TCHAR* Part:{TEXT("Body"),TEXT("WheelFront"),TEXT("WheelRear"),TEXT("RodLeft"),TEXT("RodRight"),TEXT("Vein")})
    {
        UStaticMesh* Mesh=LoadPart(TEXT("RigidPreview"),FString(TEXT("SM_Forgebox_Loco07_Preview_"))+Part);
        if(!Mesh){Error=FString::Printf(TEXT("Missing locomotive preview part: %s"),Part);return nullptr;}
        Parts.Add(Mesh);
    }
    FScopedTransaction Tx(LOCTEXT("CreateLocomotive","HOE: Create R479 preview locomotive"));
    auto* Lead=SpawnKit<AHOERailVehiclePrototype>(Network,Network->Graph.Sample(Cursor),TEXT("HOE_R479_Locomotive"));
    if(!Lead){Tx.Cancel();Error=TEXT("Cannot spawn locomotive.");return nullptr;}
    Lead->Modify();Lead->RouteNetwork=Network;Lead->InitialCursor=Cursor;Lead->InitialTestThrottle=0.f;Lead->bPlayerDriveEnabled=true;
    Lead->DriveSettings.MaxSpeedCmS=300.f;Lead->DriveSettings.EndpointClearanceCm=230.f;
    Lead->WheelRadiusCm=47.9f;Lead->CrankRadiusCm=17.4f;Lead->RearCouplerOffsetCm=215.9f;Lead->CouplerPinGapCm=30.f;
    Lead->VisualYawOffset=180.f;
    Lead->FrontAxlePivot=FVector(-107.1,0,47.9);Lead->RearAxlePivot=FVector(39,0,47.9);
    Lead->LeftRodPivot=FVector(-89.7,69.3,47.9);Lead->RightRodPivot=FVector(-89.7,-69.3,47.9);Lead->VeinPivot=FVector(15.4,66.6,130);
    SetPart(Lead->Visual,Parts[0],FVector::ZeroVector);Lead->Visual->SetRelativeRotation(FRotator(0,180,0));
    SetPart(Lead->WheelFront,Parts[1],Lead->FrontAxlePivot);SetPart(Lead->WheelRear,Parts[2],Lead->RearAxlePivot);
    SetPart(Lead->RodLeft,Parts[3],Lead->LeftRodPivot);SetPart(Lead->RodRight,Parts[4],Lead->RightRodPivot);SetPart(Lead->Vein,Parts[5],Lead->VeinPivot);
    Lead->MarkPackageDirty();return Lead;
}
bool UHOEForgeboxRailAuthoring::SetLocomotiveArt(AHOERailVehiclePrototype* Lead,bool bDetailed,FString& Error)
{
    Error.Reset();
    if(!InEditor(Lead))return Fail(Error,TEXT("Select an R479 locomotive in the editor, outside Play or Simulate."));
    // Only the five rigid non-Vein components of this exact accepted measurement rig are eligible.
    if(!FMath::IsNearlyEqual(Lead->WheelRadiusCm,47.9f,.01f)||!FMath::IsNearlyEqual(Lead->CrankRadiusCm,17.4f,.01f)||
       !Lead->Vein||!Lead->Vein->GetStaticMesh())return Fail(Error,TEXT("This is not the supported R479 rigid rig."));
    UStaticMeshComponent* Components[]={Lead->Visual,Lead->WheelFront,Lead->WheelRear,Lead->RodLeft,Lead->RodRight};
    const TCHAR* Keys[]={TEXT("Body"),TEXT("WheelFront"),TEXT("WheelRear"),TEXT("RodLeft"),TEXT("RodRight")};
    UStaticMesh* Before[5]={};UStaticMesh* Desired[5]={};
    bool bAnyChange=false;
    for(int32 I=0;I<5;++I)
    {
        auto* C=Components[I];
        if(!IsValid(C)||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||C->HasOverrideMaterials())
            return Fail(Error,TEXT("Unsupported component or custom material override; no meshes changed."));
        UStaticMesh* Preview=LoadPart(TEXT("RigidPreview"),FString(TEXT("SM_Forgebox_Loco07_Preview_"))+Keys[I]);
        const FString Name=FString(TEXT("SM_Loco07_PBR_"))+Keys[I];
        const FString Path=FString(TEXT("/Game/HOE/Art/Transportation/Forgebox/VeinLocomotiveR479/Meshes/"))+Name+TEXT(".")+Name;
        UStaticMesh* Art=LoadObject<UStaticMesh>(nullptr,*Path);
        if(!Preview||!Art)return Fail(Error,TEXT("Verified R479 art or measurement asset is missing; no meshes changed."));
        Before[I]=C->GetStaticMesh();Desired[I]=bDetailed?Art:Preview;
        if(Before[I]!=Preview&&Before[I]!=Art)return Fail(Error,TEXT("Nonstandard locomotive mesh; no meshes changed."));
        const FBox A=Preview->GetBoundingBox(),B=Art->GetBoundingBox();
        if(!A.Min.Equals(B.Min,.10f)||!A.Max.Equals(B.Max,.10f))return Fail(Error,TEXT("R479 art dimensions do not match the measurement rig."));
        bAnyChange|=Before[I]!=Desired[I];
    }
    if(!bAnyChange)return true;
    FScopedTransaction Tx(LOCTEXT("SwapLocomotiveArt","HOE: Swap R479 visual kit"));
    Lead->Modify();
    for(int32 I=0;I<5;++I)
    {
        if(Before[I]==Desired[I])continue;
        Components[I]->Modify();
        if(!Components[I]->SetStaticMesh(Desired[I])||Components[I]->GetStaticMesh()!=Desired[I])
        {
            for(int32 J=0;J<=I;++J)if(Components[J]->GetStaticMesh()!=Before[J])Components[J]->SetStaticMesh(Before[J]);
            Tx.Cancel();return Fail(Error,TEXT("Visual swap failed and was rolled back."));
        }
    }
    Lead->MarkPackageDirty();return true;
}
AHOERailWagonPrototype* UHOEForgeboxRailAuthoring::AppendWagon(AHOERailVehiclePrototype* Lead,EHOEForgeboxWagonKind Kind,FString& Error)
{
    Error.Reset();FWagonSpec Spec;
    if(!GetSpec(Kind,Spec)){Error=TEXT("Unknown wagon kind.");return nullptr;}
    FWagonPlan Plan;
    if(!PlanConsist(Lead,&Spec,Plan,Error))return nullptr;
    auto Aligned=[](const AActor* Actor,const FTransform& Pose)
    {
        return FVector::Dist(Actor->GetActorLocation(),Pose.GetLocation())<.2f&&
            Actor->GetActorQuat().AngularDistance(Pose.GetRotation())<.002f;
    };
    if(!Aligned(Lead,Lead->RouteNetwork->Graph.Sample(Lead->InitialCursor)))
    {Error=TEXT("Сначала поставьте состав на начальный курсор.");return nullptr;}
    for(int32 I=0;I<Lead->ConsistWagons.Num();++I)
        if(!Aligned(Lead->ConsistWagons[I],Plan.Poses[I].WorldPose))
        {Error=TEXT("Сначала поставьте состав на начальный курсор.");return nullptr;}
    TArray<UStaticMesh*> Parts;
    const TCHAR* Keys[]={TEXT("Body"),TEXT("WheelFront"),TEXT("WheelRear"),TEXT("LinkFront"),TEXT("LinkRear"),TEXT("EntryBar1"),TEXT("EntryBar2")};
    const FString Folder=FString(TEXT("WagonPreview/"))+Spec.Name;
    for(int32 I=0;I<(Spec.bPassenger?7:5);++I)
    {
        UStaticMesh* Mesh=LoadPart(Folder,FString(TEXT("SM_Forgebox_Wagon_"))+Spec.Name+TEXT("_")+Keys[I]);
        if(!Mesh){Error=FString::Printf(TEXT("Missing %s preview part: %s"),Spec.Name,Keys[I]);return nullptr;}
        Parts.Add(Mesh);
    }
    FScopedTransaction Tx(LOCTEXT("AppendWagon","HOE: Append R479 preview wagon"));
    auto* Wagon=SpawnKit<AHOERailWagonPrototype>(Lead,Plan.Poses.Last().WorldPose,FString(TEXT("HOE_R479_"))+Spec.Name);
    if(!Wagon){Tx.Cancel();Error=TEXT("Cannot spawn wagon.");return nullptr;}
    Wagon->Modify();Wagon->WheelRadiusCm=47.9f;
    Wagon->FrontAxlePivot=FVector(-Spec.Axle,0,47.9);Wagon->RearAxlePivot=FVector(Spec.Axle,0,47.9);
    Wagon->FrontLinkPivot=FVector(-Spec.Pin,0,84.5);Wagon->RearLinkPivot=FVector(Spec.Pin,0,84.5);
    SetPart(Wagon->Visual,Parts[0],FVector::ZeroVector);
    SetPart(Wagon->WheelFront,Parts[1],Wagon->FrontAxlePivot);SetPart(Wagon->WheelRear,Parts[2],Wagon->RearAxlePivot);
    SetPart(Wagon->LinkFront,Parts[3],Wagon->FrontLinkPivot);SetPart(Wagon->LinkRear,Parts[4],Wagon->RearLinkPivot);
    if(Spec.bPassenger)
    {
        Wagon->EntryBar1Pivot=FVector(-52.2,76.2,202);Wagon->EntryBar2Pivot=FVector(52.2,76.2,202);
        Wagon->EntryBar1OpenDegrees=-90.f;Wagon->EntryBar2OpenDegrees=90.f;
        SetPart(Wagon->EntryBar1,Parts[5],Wagon->EntryBar1Pivot);SetPart(Wagon->EntryBar2,Parts[6],Wagon->EntryBar2Pivot);
    }
    Wagon->bPreviewEntryOpen=false;Wagon->RefreshRig();
    if(!Wagon->ValidateRig())
    {
        Lead->GetWorld()->DestroyActor(Wagon);Tx.Cancel();Error=TEXT("Wagon rig failed validation.");return nullptr;
    }
    Lead->Modify();Lead->ConsistWagons.Add(Wagon);Lead->MarkPackageDirty();Wagon->MarkPackageDirty();
    return Wagon;
}
AHOERailWagonPrototype* UHOEForgeboxRailAuthoring::CreateParkedWagon(AHOERailRouteNetwork* Network,FHOERailCursor Cursor,EHOEForgeboxWagonKind Kind,FString& Error)
{
    Error.Reset();FWagonSpec Spec;
    if(!GetSpec(Kind,Spec)){Error=TEXT("Unknown wagon kind.");return nullptr;}
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    if(!RoutePlan(Network,Cursor,Spec.Pin+15.f,Spec.Pin+15.f,Switches,Gates,Error))return nullptr;
    FHOERailWagonPlacement Placement;
    if(!FHOERailConsistMath::Park(Network->Graph,Switches,Gates,Cursor,Spec.Axle,Spec.Axle,Placement))
    {Error=TEXT("Parked wagon axles must fit on a continuous open route.");return nullptr;}
    for(TActorIterator<AHOERailWagonPrototype> It(Network->GetWorld());It;++It)
    {
        if(FVector::Dist2D(It->GetActorLocation(),Placement.WorldPose.GetLocation())<Spec.Pin+FMath::Max(-It->FrontLinkPivot.X,It->RearLinkPivot.X)-5.)
        {Error=TEXT("Parked wagon overlaps an existing wagon.");return nullptr;}
    }
    for(TActorIterator<AHOERailVehiclePrototype> It(Network->GetWorld());It;++It)
    {
        if(It->RouteNetwork==Network&&FVector::Dist2D(It->GetActorLocation(),Placement.WorldPose.GetLocation())<Spec.Pin+230.-5.)
        {Error=TEXT("Parked wagon overlaps locomotive clearance.");return nullptr;}
    }
    TArray<UStaticMesh*> Parts;
    const TCHAR* Keys[]={TEXT("Body"),TEXT("WheelFront"),TEXT("WheelRear"),TEXT("LinkFront"),TEXT("LinkRear"),TEXT("EntryBar1"),TEXT("EntryBar2")};
    const FString Folder=FString(TEXT("WagonPreview/"))+Spec.Name;
    for(int32 I=0;I<(Spec.bPassenger?7:5);++I)
    {
        UStaticMesh* Mesh=LoadPart(Folder,FString(TEXT("SM_Forgebox_Wagon_"))+Spec.Name+TEXT("_")+Keys[I]);
        if(!Mesh){Error=FString::Printf(TEXT("Missing %s preview part: %s"),Spec.Name,Keys[I]);return nullptr;}
        Parts.Add(Mesh);
    }
    FScopedTransaction Tx(LOCTEXT("ParkWagon","HOE: Place independent R479 wagon"));
    auto* Wagon=SpawnKit<AHOERailWagonPrototype>(Network,Placement.WorldPose,FString(TEXT("HOE_R479_"))+Spec.Name);
    if(!Wagon){Tx.Cancel();Error=TEXT("Cannot spawn wagon.");return nullptr;}
    Wagon->Modify();Wagon->WheelRadiusCm=47.9f;
    Wagon->FrontAxlePivot=FVector(-Spec.Axle,0,47.9);Wagon->RearAxlePivot=FVector(Spec.Axle,0,47.9);
    Wagon->FrontLinkPivot=FVector(-Spec.Pin,0,84.5);Wagon->RearLinkPivot=FVector(Spec.Pin,0,84.5);
    SetPart(Wagon->Visual,Parts[0],FVector::ZeroVector);
    SetPart(Wagon->WheelFront,Parts[1],Wagon->FrontAxlePivot);SetPart(Wagon->WheelRear,Parts[2],Wagon->RearAxlePivot);
    SetPart(Wagon->LinkFront,Parts[3],Wagon->FrontLinkPivot);SetPart(Wagon->LinkRear,Parts[4],Wagon->RearLinkPivot);
    if(Spec.bPassenger)
    {
        Wagon->EntryBar1Pivot=FVector(-52.2,76.2,202);Wagon->EntryBar2Pivot=FVector(52.2,76.2,202);
        Wagon->EntryBar1OpenDegrees=-90.f;Wagon->EntryBar2OpenDegrees=90.f;
        SetPart(Wagon->EntryBar1,Parts[5],Wagon->EntryBar1Pivot);SetPart(Wagon->EntryBar2,Parts[6],Wagon->EntryBar2Pivot);
    }
    Wagon->bPreviewEntryOpen=false;Wagon->RefreshRig();
    if(!Wagon->ValidateRig())
    {
        Network->GetWorld()->DestroyActor(Wagon);Tx.Cancel();Error=TEXT("Wagon rig failed validation.");return nullptr;
    }
    Wagon->InitialParkedNetwork=Network;Wagon->InitialParkedCursor=Cursor;Wagon->MarkPackageDirty();return Wagon;
}
bool UHOEForgeboxRailAuthoring::RefitConsist(AHOERailVehiclePrototype* Lead,FString& Error)
{
    Error.Reset();FWagonPlan Plan;if(!PlanConsist(Lead,nullptr,Plan,Error))return false;
    FScopedTransaction Tx(LOCTEXT("RefitConsist","HOE: Refit preview consist to initial cursor"));
    Lead->Modify();Lead->SetActorTransform(Lead->RouteNetwork->Graph.Sample(Lead->InitialCursor));Lead->MarkPackageDirty();
    for(int32 I=0;I<Lead->ConsistWagons.Num();++I)
    {
        auto* W=Lead->ConsistWagons[I].Get();W->Modify();W->SetActorTransform(Plan.Poses[I].WorldPose);W->RefreshRig();W->MarkPackageDirty();
    }
    return true;
}
#undef LOCTEXT_NAMESPACE
