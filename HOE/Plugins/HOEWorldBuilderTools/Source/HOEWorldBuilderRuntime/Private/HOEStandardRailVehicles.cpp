#include "HOEStandardRailVehicles.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/Character.h"
#include "Net/UnrealNetwork.h"

namespace
{
const FName StandardPartTag(TEXT("HOEStandardRailRig"));
bool ValidateParts(const TArray<FHOEStandardRailRenderPart>& Parts,int32 MinWheels)
{
    if(Parts.IsEmpty()||Parts.Num()>64)return false;
    int32 Wheels=0;
    for(const auto& P:Parts)
    {
        if(!P.Mesh||P.Pivot.ContainsNaN()||P.CrankBase.ContainsNaN()||P.Crosshead.ContainsNaN())return false;
        if(P.Role==EHOEStandardRailRenderRole::Wheelset||P.Role==EHOEStandardRailRenderRole::SideRod||P.Role==EHOEStandardRailRenderRole::ConnectingRod)
            if(!FMath::IsFinite(P.WheelRadiusCm)||P.WheelRadiusCm<20.f||P.WheelRadiusCm>110.f)return false;
        if(P.Role==EHOEStandardRailRenderRole::Wheelset)++Wheels;
    }
    return Wheels>=MinWheels;
}
void BuildParts(AActor* Owner,const TArray<FHOEStandardRailRenderPart>& Parts,TArray<TObjectPtr<UStaticMeshComponent>>& Components)
{
    if(!Owner||Owner->IsTemplate()||!Owner->GetWorld())return;
    TArray<UActorComponent*> Old;Owner->GetComponents(Old);
    for(auto* C:Old)if(IsValid(C)&&C->ComponentHasTag(StandardPartTag))C->DestroyComponent();
    Components.Reset();
    if(Parts.Num()>64)return;
    for(const auto& P:Parts)
    {
        auto* C=NewObject<UStaticMeshComponent>(Owner);
        C->CreationMethod=EComponentCreationMethod::UserConstructionScript;C->ComponentTags.Add(StandardPartTag);
        C->SetupAttachment(Owner->GetRootComponent());C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(P.Mesh);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        // Actual X-forward shell, roof, door and payload surfaces; hidden compatibility
        // components and articulated bogies/coupler decoration stay nonblocking.
        if(Owner->IsA<AHOEStandardRailWagon>()&&P.Mesh)
        {
            const FString N=P.Mesh->GetName();
            if(N.EndsWith(TEXT("_Body"))||N.EndsWith(TEXT("_Roof"))||N.Contains(TEXT("Door_"))||N.Contains(TEXT("_Payload_")))
            {
                C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
                C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            }
        }
        C->SetRelativeLocation(P.Pivot);C->RegisterComponent();Components.Add(C);
    }
}
bool TrackPoseAt(const AHOERailRouteNetwork* Network,FHOERailCursor Center,const FVector& RootForward,float X,FTransform& Result)
{
    if(!IsValid(Network)||!Network->bStandardGauge||!Network->Graph.FindSegment(Center.SegmentId))return false;
    if(FVector::DotProduct(Network->SampleCursor(Center).GetRotation().GetForwardVector(),RootForward)<0)
        Center.bForward=!Center.bForward;
    if(X<0)Center.bForward=!Center.bForward;
    float Consumed=0.f;
    if(FMath::Abs(X)>.001f&&(Network->AdvanceCursor(Center,FMath::Abs(X),Consumed)!=EHOERailAdvanceResult::Advanced||FMath::Abs(Consumed-FMath::Abs(X))>.05f))return false;
    Result=Network->SampleCursor(Center);
    if(X<0)Result.ConcatenateRotation(FQuat(FVector::UpVector,PI));
    return true;
}
void UpdateParts(AActor* Owner,const AHOERailRouteNetwork* Net,FHOERailCursor Cursor,double Travel,
    const TArray<FHOEStandardRailRenderPart>& Parts,const TArray<TObjectPtr<UStaticMeshComponent>>& Components)
{
    if(Parts.Num()!=Components.Num())return;
    const FTransform Root=Owner->GetActorTransform();
    for(int32 I=0;I<Parts.Num();++I)
    {
        auto* C=Components[I].Get();if(!IsValid(C))continue;
        const auto& P=Parts[I];
        // Standard assets are X-forward: +Y rotation moves the bottom contact toward -X.
        const double Angle=FMath::Fmod(Travel/FMath::Max(1.f,P.WheelRadiusCm),2.*double(PI));
        const FQuat Spin(FVector::RightVector,Angle);
        if(P.Role==EHOEStandardRailRenderRole::Wheelset||P.Role==EHOEStandardRailRenderRole::Bogie)
        {
            FTransform T;
            if(TrackPoseAt(Net,Cursor,Root.GetRotation().GetForwardVector(),P.Pivot.X,T))
            {
                const FVector Loc=T.TransformPosition(FVector(0,P.Pivot.Y,P.Pivot.Z));
                const FQuat Q=T.GetRotation()*(P.Role==EHOEStandardRailRenderRole::Wheelset?Spin:FQuat::Identity);
                C->SetWorldLocationAndRotation(Loc,Q,false,nullptr,ETeleportType::TeleportPhysics);
            }
            else
            {
                C->SetRelativeLocationAndRotation(P.Pivot,P.Role==EHOEStandardRailRenderRole::Wheelset?Spin:FQuat::Identity,false,nullptr,ETeleportType::TeleportPhysics);
            }
        }
        else if(P.Role==EHOEStandardRailRenderRole::SideRod||P.Role==EHOEStandardRailRenderRole::ConnectingRod)
        {
            const FVector Pin=P.Pivot+Spin.RotateVector(P.CrankBase)-P.CrankBase;
            FQuat Q=FQuat::Identity;
            if(P.Role==EHOEStandardRailRenderRole::ConnectingRod)
            {
                const FVector Base=P.Crosshead-P.Pivot;
                const double Length=Base.Size(),DZ=P.Crosshead.Z-Pin.Z,DY=P.Crosshead.Y-Pin.Y;
                const double DX=FMath::Sqrt(FMath::Max(0.,Length*Length-DZ*DZ-DY*DY))*FMath::Sign(Base.X);
                if(Length>1.)Q=FQuat::FindBetweenNormals(Base.GetSafeNormal(),FVector(DX,DY,DZ).GetSafeNormal());
            }
            C->SetRelativeLocationAndRotation(Pin,Q,false,nullptr,ETeleportType::TeleportPhysics);
        }
        else C->SetRelativeLocationAndRotation(P.Pivot,FQuat::Identity,false,nullptr,ETeleportType::TeleportPhysics);
    }
}
}

AHOEStandardRailVehicle::AHOEStandardRailVehicle()
{
    bStandardGaugeVehicle=true;StandardGaugeCm=143.5f;StandardAxleLoadTonnes=16.f;VisualYawOffset=0.f;
    WheelRadiusCm=82.f;CrankRadiusCm=24.f;RearCouplerOffsetCm=840.f;CouplerPinGapCm=50.f;
    DriveSettings.MaxSpeedCmS=1805.56f;DriveSettings.AccelerationCmS2=45.f;DriveSettings.BrakeCmS2=90.f;
    DriveSettings.CoastCmS2=15.f;DriveSettings.EndpointClearanceCm=900.f;JunctionClearanceCm=1100.f;
    DriverSpeedStepsKmh={10.f,25.f,45.f,65.f};DriverAccelerationCmS2=45.f;DriverBrakeCmS2=90.f;
    DriverSeatCenter=FVector(-523,-82,262);DriverEntry=FVector(-708,-186,90);
}
void AHOEStandardRailVehicle::OnConstruction(const FTransform& T){Super::OnConstruction(T);RebuildStandardRig();}
void AHOEStandardRailVehicle::RebuildStandardRig(){bRigPoseValid=false;BuildParts(this,StandardParts,StandardComponents);}
bool AHOEStandardRailVehicle::ValidateStandardRig()const{return IsValid(Visual)&&Visual->GetStaticMesh()&&ValidateParts(StandardParts,7);}
void AHOEStandardRailVehicle::BeginPlay()
{
    if(!ValidateStandardRig())bPlayerDriveEnabled=false;
    RebuildStandardRig();InitStandardBufferRig(this,Visual,BufferRig,true);Super::BeginPlay();
    if(Visual)
    {
        // Own full-size shell must not collapse its driver's external orbit spring arm.
        // Pawn and Visibility remain blocking, preserving measured cab and obstacle collision.
        Visual->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
        int32 Slot=Visual->GetMaterialIndex(TEXT("Lamp"));
        if(Slot==INDEX_NONE)for(int32 I=0;I<Visual->GetNumMaterials();++I)
            if(const auto* M=Visual->GetMaterial(I);M&&M->GetName()==TEXT("M_StdRail_Lamp")){Slot=I;break;}
        if(Slot!=INDEX_NONE)StandardLampMaterial=Visual->CreateDynamicMaterialInstance(Slot);
    }
}
void AHOEStandardRailVehicle::Tick(float Dt)
{
    Super::Tick(Dt);UpdateStandardBufferRig(this,BufferRig);
    const FTransform Pose=GetActorTransform();
    if(Motion.bReady&&IsValid(RouteNetwork)&&(!bRigPoseValid||!FMath::IsNearlyEqual(LastRigTravel,Motion.SignedTravelCm,.001)||!LastRigPose.Equals(Pose,.0001)))
    {
        UpdateParts(this,RouteNetwork,Motion.Cursor,Motion.SignedTravelCm,StandardParts,StandardComponents);
        LastRigTravel=Motion.SignedTravelCm;LastRigPose=Pose;bRigPoseValid=true;
    }
    if(StandardLampMaterial&&(!bLampApplied||bLastLampOn!=bDriverLantern))
    {
        StandardLampMaterial->SetScalarParameterValue(TEXT("Glow"),bDriverLantern?2.5f:.02f);
        bLampApplied=true;bLastLampOn=bDriverLantern;
    }
}

bool AHOEStandardRailVehicle::AutoHeadlampAtHour(double Hour,bool bWasOn,bool bKnown)
{
    if(!FMath::IsFinite(Hour)||Hour<0.||Hour>=24.)return bWasOn;
    if(!bKnown)return Hour>=18.75||Hour<6.75;
    if(bWasOn)return !(Hour>=7.0&&Hour<18.5);
    return Hour>=19.0||Hour<6.5;
}
void AHOEStandardRailVehicle::ApplyHeadlampMode()
{
    if(!HasAuthority())return;
    const bool bNew=HeadlampMode==EHOEStandardHeadlampMode::Auto?bAutoLamp:HeadlampMode==EHOEStandardHeadlampMode::ForceOn;
    if(bDriverLantern!=bNew){bDriverLantern=bNew;if(DriverLanternLight)DriverLanternLight->SetVisibility(bNew);ForceNetUpdate();}
}
void AHOEStandardRailVehicle::UpdateHeadlampFromWorldHour(double Hour)
{
    if(!HasAuthority()||!FMath::IsFinite(Hour)||Hour<0.||Hour>=24.)return;
    bAutoLamp=AutoHeadlampAtHour(Hour,bAutoLamp,bClockKnown);bClockKnown=true;LastClockHour=Hour;ApplyHeadlampMode();
}
bool AHOEStandardRailVehicle::RequestDriverLantern(ACharacter* Candidate)
{
    if(!HasAuthority()||!IsValid(Candidate)||Driver!=Candidate||Candidate->GetAttachParentActor()!=this||!Candidate->GetController())return false;
    if(HeadlampMode==EHOEStandardHeadlampMode::Auto)HeadlampMode=EHOEStandardHeadlampMode::ForceOn;
    else if(HeadlampMode==EHOEStandardHeadlampMode::ForceOn)HeadlampMode=EHOEStandardHeadlampMode::ForceOff;
    else HeadlampMode=EHOEStandardHeadlampMode::Auto;
    ApplyHeadlampMode();ForceNetUpdate();return true;
}
void AHOEStandardRailVehicle::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(AHOEStandardRailVehicle,HeadlampMode);
}
AHOEStandardRailWagon::AHOEStandardRailWagon()
{
    bStandardGaugeWagon=true;StandardGaugeCm=143.5f;StandardAxleLoadTonnes=16.f;
    WheelRadiusCm=50.f;FrontAxlePivot=FVector(-245,0,50);RearAxlePivot=FVector(245,0,50);
    FrontLinkPivot=FVector(-400,0,100);RearLinkPivot=FVector(400,0,100);
    PrimaryActorTick.bCanEverTick=true;
}
void AHOEStandardRailWagon::OnConstruction(const FTransform& T){Super::OnConstruction(T);RebuildStandardRig();}
void AHOEStandardRailWagon::RebuildStandardRig()
{
    // Hidden legacy compatibility components keep existing route/coupling semantics; X-forward parts draw the real model.
    Visual->SetVisibility(false,true);
    bRigPoseValid=false;BuildParts(this,StandardParts,StandardComponents);
}
bool AHOEStandardRailWagon::ValidateStandardRig()const{return ValidateRig()&&IsCompatibleNetwork(RenderNetwork)&&ValidateParts(StandardParts,4);}
void AHOEStandardRailWagon::BeginPlay(){RebuildStandardRig();for(int32 I=0;I<StandardParts.Num()&&I<StandardComponents.Num();++I)if(StandardParts[I].Mesh&&StandardParts[I].Mesh->GetName().EndsWith(TEXT("_Body")))InitStandardBufferRig(this,StandardComponents[I],BufferRig,false);Super::BeginPlay();if(HasAuthority())StandardDoorStates.SetNumZeroed(StandardParts.Num());ApplyStandardDoors();}
void AHOEStandardRailWagon::Tick(float Dt)
{
    Super::Tick(Dt);UpdateStandardBufferRig(this,BufferRig);
    const FTransform Pose=GetActorTransform();
    if(State.bReady&&IsValid(RenderNetwork)&&(!bRigPoseValid||!FMath::IsNearlyEqual(LastRigTravel,State.SignedTravelCm,.001)||!LastRigPose.Equals(Pose,.0001)))
    {
        UpdateParts(this,RenderNetwork,State.Placement.Center,State.SignedTravelCm,StandardParts,StandardComponents);ApplyStandardDoors();
        LastRigTravel=State.SignedTravelCm;LastRigPose=Pose;bRigPoseValid=true;
    }
}
