#include "HOERailVehiclePrototype.h"
#include "HOEStandardRailVehicles.h"
#include "HOERailTurntablePrototype.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
    constexpr float SeatRadius=22.f,SeatHalf=60.f;
    constexpr float StopSpeed=1.f;
    const FVector HullCenter(0,0,160);
    const FVector HullHalf(220,90,95);
    FCollisionQueryParams DriverQuery(const AHOERailVehiclePrototype* Vehicle,const ACharacter* Char)
    {
        FCollisionQueryParams Q(SCENE_QUERY_STAT(HOENarrowRailDriver),false,Vehicle);
        if(Char) Q.AddIgnoredActor(Char);
        return Q;
    }
}

bool AHOERailVehiclePrototype::IsValidDriverSteps(const TArray<float>& Steps)
{
    if(Steps.Num()<1||Steps.Num()>4)return false;
    float Prev=0.f;
    for(float Km:Steps){if(!FMath::IsFinite(Km)||Km<=Prev||Km>80.f)return false;Prev=Km;}
    return true;
}
int32 AHOERailVehiclePrototype::NextDriverNotch(int32 Current,int32 Delta,int32 Steps,float Speed,bool bReverse)
{
    if(Steps<1||Steps>4||Current<-Steps||Current>Steps||(Delta!=-1&&Delta!=1)||!FMath::IsFinite(Speed)) return Current;
    const int32 Next=FMath::Clamp(Current+Delta,-Steps,Steps);
    // Opposite direction may only be engaged after the previous direction stopped.
    if(Speed>StopSpeed&&Next!=0&&((Next<0)!=bReverse))return 0;
    return Next;
}
float AHOERailVehiclePrototype::DriverStepThrottle(int32 Notch,const TArray<float>& Steps)
{
    if(!IsValidDriverSteps(Steps)||Notch==0||Notch<-Steps.Num()||Notch>Steps.Num())return 0.f;
    return (Notch<0?-1.f:1.f)*Steps[FMath::Abs(Notch)-1]/Steps.Last();
}
FHOERailDriveSettings AHOERailVehiclePrototype::ActiveDriverSettings()const
{
    FHOERailDriveSettings Settings=DriveSettings;
    if(IsValidDriverSteps(DriverSpeedStepsKmh))Settings.MaxSpeedCmS=DriverSpeedStepsKmh.Last()*(100000.f/3600.f);
    if(FMath::IsFinite(DriverAccelerationCmS2))Settings.AccelerationCmS2=FMath::Max(1.f,DriverAccelerationCmS2);
    if(FMath::IsFinite(DriverBrakeCmS2))Settings.BrakeCmS2=FMath::Max(1.f,DriverBrakeCmS2);
    return Settings;
}
bool AHOERailVehiclePrototype::IsCurrentDriver(ACharacter* Candidate)const
{
    return IsValid(Candidate)&&Driver==Candidate&&Candidate->GetAttachParentActor()==this&&Candidate->GetController();
}
AHOERailVehiclePrototype* AHOERailVehiclePrototype::FindDriverVehicle(const AActor* Character)
{
    auto* Vehicle=Character?Cast<AHOERailVehiclePrototype>(Character->GetAttachParentActor()):nullptr;
    return Vehicle&&Vehicle->Driver==Character?Vehicle:nullptr;
}
AHOERailVehiclePrototype* AHOERailVehiclePrototype::FindBoardingVehicle(ACharacter* Character)
{
    if(!IsValid(Character)||!Character->GetWorld())return nullptr;
    AHOERailVehiclePrototype* Nearest=nullptr;double Best=TNumericLimits<double>::Max();
    for(TActorIterator<AHOERailVehiclePrototype> It(Character->GetWorld());It;++It)
    {
        if(It->CanBoardDriver(Character))
        {
            const double D=FVector::DistSquared(Character->GetActorLocation(),It->GetDriverEntryWorld());
            if(D<Best){Best=D;Nearest=*It;}
        }
    }
    // Cab entry and the first R479 coupling lie close together. Resolve against
    // the reachable exterior side of the pin joint, not the inaccessible centerline.
    if(Nearest)
    {
        AHOERailVehiclePrototype* CouplingLead=nullptr;AHOERailWagonPrototype* Wagon=nullptr;bool bDetach=false;
        if(FindCouplingTarget(Character,CouplingLead,Wagon,bDetach)&&IsValid(CouplingLead)&&IsValid(Wagon))
        {
            const FVector A=CouplingLead->TailCouplerWorld(bDetach?Wagon:nullptr);
            const FVector B=Wagon->Visual->GetComponentTransform().TransformPosition(Wagon->FrontLinkPivot);
            const FVector Joint=(A+B)*.5;const FVector Side=Wagon->GetActorRightVector();
            const FVector Offset=Character->GetActorLocation()-Joint;
            const FVector Exterior=Joint+Side*(FVector::DotProduct(Offset,Side)<0?-1.:1.)*(CouplingLead->bStandardGaugeVehicle?220.:145.);
            if(FVector::DistSquared2D(Character->GetActorLocation(),Exterior)+25.<FVector::DistSquared2D(Character->GetActorLocation(),Nearest->GetDriverEntryWorld()))return nullptr;
        }
    }
    return Nearest;
}
FVector AHOERailVehiclePrototype::GetDriverEntryWorld()const
{
    const FVector Normal=Visual?Visual->GetComponentTransform().TransformPosition(DriverEntry):GetActorLocation();
    if(!GetWorld()||!Motion.bReady||!RouteNetwork)return Normal;
    // The added circular deck permits the real cab-side entry. Old authored tables
    // without the wings retain their previously checked outer-rim fallback.
    for(TActorIterator<AHOERailTurntablePrototype> It(GetWorld());It;++It)
    {
        if(It->RouteNetwork!=RouteNetwork||!It->DeckSegments.Contains(Motion.Cursor.SegmentId))continue;
        if(It->HasWalkableDisk())return Normal;
        FVector Dir=(Normal-It->GetActorLocation()).GetSafeNormal2D();
        if(Dir.IsNearlyZero())Dir=Visual->GetRightVector();
        FVector Rim=It->GetActorLocation()+Dir*(It->PortRadiusCm+145.f);Rim.Z=Normal.Z;
        return Rim;
    }
    return Normal;
}
bool AHOERailVehiclePrototype::CanBoardDriver(ACharacter* Candidate)const
{
    if(!bPlayerDriveEnabled||!Motion.bReady||Driver||Motion.SpeedCmS>StopSpeed||Motion.bTurntableHeld||
       !IsValid(Candidate)||Candidate->GetWorld()!=GetWorld()||!Candidate->GetController()||Candidate->GetAttachParentActor()||
       !Candidate->GetCharacterMovement()||!Candidate->GetCharacterMovement()->IsMovingOnGround()||
       !Candidate->GetCapsuleComponent()||!Visual||!Visual->GetStaticMesh()||
       !IsValidDriverSteps(DriverSpeedStepsKmh)||DriverSeatCenter.ContainsNaN()||DriverEntry.ContainsNaN()||
       !FMath::IsFinite(DriverAccelerationCmS2)||!FMath::IsFinite(DriverBrakeCmS2))return false;
    if(bStandardGaugeVehicle)
    {
        const auto* Standard=Cast<AHOEStandardRailVehicle>(this);
        if(!Standard||!Standard->ValidateStandardRig())return false;
    }
    // R479 fit is measured for unit scale and no larger than the normal 70x180 capsule.
    const auto* Cap=Candidate->GetCapsuleComponent();
    if(!Candidate->GetActorScale3D().Equals(FVector::OneVector,.01f)||
       Cap->GetUnscaledCapsuleRadius()>35.1f||Cap->GetUnscaledCapsuleHalfHeight()>90.1f||
       Cap->GetUnscaledCapsuleHalfHeight()<SeatHalf||Cap->GetUnscaledCapsuleRadius()<SeatRadius)return false;
    const FVector Entry=GetDriverEntryWorld();
    const FVector Loc=Candidate->GetActorLocation();
    const FVector Seat=Visual->GetComponentTransform().TransformPosition(DriverSeatCenter);
    if(FVector::Dist2D(Entry,Loc)>105.||FMath::Abs(Entry.Z-Loc.Z)>125.)return false;
    // Restricted to open side. Reject wall-separated interaction and blocked seated destination.
    const auto Q=DriverQuery(this,Candidate);
    FHitResult Hit;
    if(GetWorld()->LineTraceSingleByChannel(Hit,Loc,Entry,ECC_Visibility,Q))return false;
    if(GetWorld()->OverlapBlockingTestByChannel(Seat,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(SeatRadius,SeatHalf),Q))return false;
    return true;
}
bool AHOERailVehiclePrototype::RequestDriverBoard(ACharacter* Candidate)
{
    if(!HasAuthority()||!CanBoardDriver(Candidate)||!SetDriveCommand(0.f,true))return false;
    Candidate->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
    Driver=Candidate;DriverNotch=0;NextDriverNotchTime=0.;NextDriverWhistleTime=0.;
    const bool bAttached=Candidate->AttachToComponent(Visual,FAttachmentTransformRules::KeepWorldTransform);
    if(!bAttached){Driver=nullptr;return false;}
    Candidate->SetActorRelativeLocation(DriverSeatCenter,false,nullptr,ETeleportType::TeleportPhysics);
    Candidate->SetActorRelativeRotation(FRotator(0,bStandardGaugeVehicle?0.f:180.f,0),false,nullptr,ETeleportType::TeleportPhysics);
    ApplyDriverSeat(Candidate);
    ForceNetUpdate();Candidate->ForceNetUpdate();
    UE_LOG(LogTemp,Log,TEXT("HOE %s gauge driver boarded %s"),bStandardGaugeVehicle?TEXT("standard"):TEXT("narrow"),*GetNameSafe(Candidate));
    return true;
}
bool AHOERailVehiclePrototype::FindDriverExit(ACharacter* Candidate,FVector& Position)const
{
    if(!IsValid(Candidate)||!Visual||!GetWorld())return false;
    const auto Q=DriverQuery(this,Candidate);
    const float Radius=LocalSeatedCharacter.Get()==Candidate?SavedCapsuleRadius:35.f;
    const float Half=LocalSeatedCharacter.Get()==Candidate?SavedCapsuleHalf:90.f;
    const FVector Base=GetDriverEntryWorld();
    FHitResult Floor;
    if(!GetWorld()->LineTraceSingleByChannel(Floor,Base+FVector(0,0,180),Base-FVector(0,0,220),ECC_Visibility,Q)||
       Floor.ImpactNormal.Z<.65f||FMath::Abs(Floor.ImpactPoint.Z-GetActorLocation().Z)>110.)return false;
    const FVector Target=Floor.ImpactPoint+FVector(0,0,Half+3.);
    const auto Shape=FCollisionShape::MakeCapsule(Radius,Half);
    if(GetWorld()->OverlapBlockingTestByChannel(Target,FQuat::Identity,ECC_Pawn,Shape,Q))return false;
    // Check open-side path with seated envelope, not impossible 180cm standing envelope within the cab.
    FHitResult Path;
    const FVector Seat=Visual->GetComponentTransform().TransformPosition(DriverSeatCenter);
    const FVector Approach(Target.X,Target.Y,Seat.Z);
    if(GetWorld()->SweepSingleByChannel(Path,Seat,Approach,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(SeatRadius,SeatHalf),Q))return false;
    Position=Target;return true;
}
bool AHOERailVehiclePrototype::RequestDriverExit(ACharacter* Candidate)
{
    if(!HasAuthority()||!IsCurrentDriver(Candidate))return false;
    RequestDriverBrake(Candidate);
    if(Motion.SpeedCmS>StopSpeed||Motion.bTurntableHeld)return false;
    FVector Exit;
    if(!FindDriverExit(Candidate,Exit))return false;
    ReleaseDriver(Candidate,&Exit);
    return true;
}
void AHOERailVehiclePrototype::ForceDriverRelease(ACharacter* Candidate)
{
    if(!HasAuthority()||Driver!=Candidate)return;
    FVector Exit;
    const bool bExit=IsValid(Candidate)&&FindDriverExit(Candidate,Exit);
    ReleaseDriver(Candidate,bExit?&Exit:nullptr);
}
void AHOERailVehiclePrototype::ReleaseDriver(ACharacter* Candidate,const FVector* Exit)
{
    DriverNotch=0;DriveThrottle=0.f;bDriveBrake=true;
    Driver=nullptr;
    if(IsValid(Candidate))
    {
        if(Candidate->GetAttachParentActor()==this)Candidate->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
        if(Exit)Candidate->SetActorLocationAndRotation(*Exit,FRotator(0,GetActorRotation().Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
        RestoreDriverSeat(Candidate);Candidate->ForceNetUpdate();
    }
    ForceNetUpdate();
    UE_LOG(LogTemp,Log,TEXT("HOE narrow gauge driver released %s"),*GetNameSafe(Candidate));
}
void AHOERailVehiclePrototype::TickDriverAuthority()
{
    if(!Driver)
    {
        if(DriverNotch!=0){DriverNotch=0;DriveThrottle=0.f;bDriveBrake=true;ForceNetUpdate();}
        return;
    }
    if(!IsCurrentDriver(Driver)){ForceDriverRelease(Driver);return;}
    if(!Motion.bReady||Motion.bTurntableHeld||!IsValidDriverSteps(DriverSpeedStepsKmh)){DriverNotch=0;DriveThrottle=0.f;bDriveBrake=true;}
}
bool AHOERailVehiclePrototype::RequestDriverNotch(ACharacter* Candidate,int32 Delta)
{
    if(!HasAuthority()||!IsCurrentDriver(Candidate)||Motion.bTurntableHeld||!Motion.bReady||
       (Delta!=-1&&Delta!=1)||!IsValidDriverSteps(DriverSpeedStepsKmh))return false;
    const double Now=GetWorld()->GetTimeSeconds();
    if(Now<NextDriverNotchTime)return false;
    NextDriverNotchTime=Now+.25;
    const int32 N=NextDriverNotch(DriverNotch,Delta,DriverSpeedStepsKmh.Num(),Motion.SpeedCmS,Motion.bReverse);
    if(!SetDriveCommand(DriverStepThrottle(N,DriverSpeedStepsKmh),N==0))return false;
    DriverNotch=N;ForceNetUpdate();return true;
}
bool AHOERailVehiclePrototype::RequestDriverBrake(ACharacter* Candidate)
{
    if(!HasAuthority()||!IsCurrentDriver(Candidate)||Motion.bTurntableHeld)return false;
    if(!SetDriveCommand(0.f,true))return false;
    DriverNotch=0;ForceNetUpdate();return true;
}
bool AHOERailVehiclePrototype::RequestDriverWhistle(ACharacter* Candidate)
{
    if(!HasAuthority()||!IsCurrentDriver(Candidate)||!DriverWhistleSound)return false;
    const double Now=GetWorld()->GetTimeSeconds();
    if(Now<NextDriverWhistleTime)return false;
    NextDriverWhistleTime=Now+(bStandardGaugeVehicle?2.45:1.8);
    MulticastDriverWhistle();return true;
}
void AHOERailVehiclePrototype::MulticastDriverWhistle_Implementation()
{
    if(DriverWhistleSound&&GetNetMode()!=NM_DedicatedServer)
        UGameplayStatics::PlaySoundAtLocation(this,DriverWhistleSound,GetActorLocation());
}
bool AHOERailVehiclePrototype::RequestDriverLantern(ACharacter* Candidate)
{
    if(!HasAuthority()||!IsCurrentDriver(Candidate)||!DriverLanternMesh||(!bStandardGaugeVehicle&&!DriverLanternMesh->GetStaticMesh())||(bStandardGaugeVehicle&&!DriverLanternLight))return false;
    bDriverLantern=!bDriverLantern;OnRep_DriverLight();ForceNetUpdate();return true;
}
void AHOERailVehiclePrototype::OnRep_DriverLight()
{
    if(DriverLanternLight)DriverLanternLight->SetVisibility(bDriverLantern);
}
namespace
{
    FBox WagonTransportBounds(const AHOERailWagonPrototype* W)
    {
        if(!W||!W->Visual||!W->Visual->GetStaticMesh())return FBox(ForceInit);
        FBox B=W->Visual->GetStaticMesh()->GetBoundingBox();
        if(!W->bStandardGaugeWagon)B=B.TransformBy(FTransform(FRotator(0,180,0)));
        // Body envelope only. Do not query decorative wheelsets or coupler eyes.
        B.Min.Z=FMath::Max(B.Min.Z,20.0);
        return B;
    }
    bool RailEnvelopeBlocked(const UWorld* World,const FTransform& A,const FTransform& B,const FBox& Bounds,const FCollisionQueryParams& Q)
    {
        if(!World||!Bounds.IsValid||A.ContainsNaN()||B.ContainsNaN())return true;
        if(A.Equals(B,.00001))return false;
        const FVector C=Bounds.GetCenter(),E=Bounds.GetExtent();
        // Small bounded pose steps: sweep both endpoint orientations, expanded conservatively
        // for movement of the farthest corner during rotation. No partial movement is applied.
        const double Angular=A.GetRotation().AngularDistance(B.GetRotation());
        const int32 Count=FMath::Clamp(FMath::CeilToInt(Angular/.008),1,16);
        for(int32 I=0;I<Count;++I)
        {
            const double T0=double(I)/Count,T1=double(I+1)/Count;
            const FQuat R0=FQuat::Slerp(A.GetRotation(),B.GetRotation(),T0).GetNormalized();
            const FQuat R1=FQuat::Slerp(A.GetRotation(),B.GetRotation(),T1).GetNormalized();
            const FVector P0=FMath::Lerp(A.GetLocation(),B.GetLocation(),T0)+R0.RotateVector(C);
            const FVector P1=FMath::Lerp(A.GetLocation(),B.GetLocation(),T1)+R1.RotateVector(C);
            const double Pad=2.0*E.Size()*FMath::Sin(R0.AngularDistance(R1)*.5);
            const auto Shape=FCollisionShape::MakeBox(E+FVector(Pad,Pad,Pad));
            FHitResult Hit;
            if(World->SweepSingleByChannel(Hit,P0,P1,R0,ECC_Pawn,Shape,Q)||
               World->SweepSingleByChannel(Hit,P0,P1,R1,ECC_Pawn,Shape,Q))return true;
        }
        return World->OverlapBlockingTestByChannel(B.TransformPosition(C),B.GetRotation(),ECC_Pawn,FCollisionShape::MakeBox(E),Q);
    }
}
bool AHOERailVehiclePrototype::DriverRouteBlocked(const FHOERailMotionState& Next,const TArray<FHOERailWagonPlacement>& Placements)const
{
    if(!IsValid(RouteNetwork)||!GetWorld()||FMath::IsNearlyEqual(Next.SignedTravelCm,Motion.SignedTravelCm,.0001))return false;
    if(Placements.Num()!=ConsistWagons.Num())return true;
    auto Q=DriverQuery(this,Driver);
    for(const AHOERailWagonPrototype* W:ConsistWagons)if(W){Q.AddIgnoredActor(W);for(const auto& P:W->PassengerSeats)if(P)Q.AddIgnoredActor(P);}
    const FVector Center=bStandardGaugeVehicle?FVector(0,0,234):HullCenter;
    const FVector Half=bStandardGaugeVehicle?FVector(815,160,209):HullHalf;
    if(RailEnvelopeBlocked(GetWorld(),Motion.VehicleTransform(RouteNetwork->Graph),Next.VehicleTransform(RouteNetwork->Graph),FBox(Center-Half,Center+Half),Q))return true;
    for(int32 I=0;I<Placements.Num();++I)
    {
        const auto* W=ConsistWagons[I].Get();if(!IsValid(W)||!W->State.bReady)return true;
        if(RailEnvelopeBlocked(GetWorld(),W->State.Placement.WorldPose,Placements[I].WorldPose,WagonTransportBounds(W),Q))return true;
    }
    return false;
}
bool AHOERailVehiclePrototype::WagonSnapBlocked(const AHOERailWagonPrototype* Wagon,const FHOERailWagonPlacement& Placement)const
{
    if(!IsValid(Wagon)||!Wagon->State.bReady)return true;
    auto Q=DriverQuery(this,Driver);Q.AddIgnoredActor(Wagon);for(const auto& P:Wagon->PassengerSeats)if(P)Q.AddIgnoredActor(P);
    for(const AHOERailWagonPrototype* W:ConsistWagons)if(W){Q.AddIgnoredActor(W);for(const auto& P:W->PassengerSeats)if(P)Q.AddIgnoredActor(P);}
    return RailEnvelopeBlocked(GetWorld(),Wagon->State.Placement.WorldPose,Placement.WorldPose,WagonTransportBounds(Wagon),Q);
}
void AHOERailVehiclePrototype::OnRep_Driver(ACharacter* Old)
{
    if(Old&&Old!=Driver)RestoreDriverSeat(Old);
    if(Driver)ApplyDriverSeat(Driver);
}
void AHOERailVehiclePrototype::ApplyDriverSeat(ACharacter* Candidate)
{
    if(!IsValid(Candidate)||LocalSeatedCharacter.Get()==Candidate)return;
    auto* Cap=Candidate->GetCapsuleComponent();auto* Move=Candidate->GetCharacterMovement();
    if(!Cap||!Move)return;
    LocalSeatedCharacter=Candidate;
    SavedCapsuleRadius=Cap->GetUnscaledCapsuleRadius();SavedCapsuleHalf=Cap->GetUnscaledCapsuleHalfHeight();
    SavedCapsuleCollision=uint8(Cap->GetCollisionEnabled());SavedSmoothing=uint8(Move->NetworkSmoothingMode);
    bSavedRotationYaw=Candidate->bUseControllerRotationYaw;bSavedMovementTick=Move->IsComponentTickEnabled();
    // MOVE_None disables locomotion; keep the existing CMC network tick alive while attached.
    // Disabling its tick pauses the autonomous client's movement timestamp but not the server's
    // remote time, producing a multi-second stale ServerMove burst on dismount.
    Move->StopMovementImmediately();Move->DisableMovement();Move->AddTickPrerequisiteActor(this);
    Move->NetworkSmoothingMode=ENetworkSmoothingMode::Disabled;
    Cap->SetCollisionEnabled(ECollisionEnabled::NoCollision);Cap->SetCapsuleSize(SeatRadius,SeatHalf,false);
    Candidate->bUseControllerRotationYaw=false;
    if(auto* Mesh=Candidate->GetMesh())
    {
        SavedMeshLocation=Mesh->GetRelativeLocation();
        Mesh->SetRelativeLocation(SavedMeshLocation+FVector(0,0,SavedCapsuleHalf-SeatHalf));
    }
    bDriverOutsideView=false;bDriverCameraSaved=false;LastShownDriverYaw=GetActorRotation().Yaw;
    ApplyDriverCamera(Candidate);
}
void AHOERailVehiclePrototype::RestoreDriverSeat(ACharacter* Candidate)
{
    if(!IsValid(Candidate)||LocalSeatedCharacter.Get()!=Candidate)return;
    if(auto* Cap=Candidate->GetCapsuleComponent())
    {
        Cap->SetCapsuleSize(SavedCapsuleRadius,SavedCapsuleHalf,false);
        Cap->SetCollisionEnabled(ECollisionEnabled::Type(SavedCapsuleCollision));
    }
    Candidate->bUseControllerRotationYaw=bSavedRotationYaw;
    if(auto* Mesh=Candidate->GetMesh())Mesh->SetRelativeLocation(SavedMeshLocation);
    if(auto* Move=Candidate->GetCharacterMovement())
    {
        Move->RemoveTickPrerequisiteActor(this);
        Move->NetworkSmoothingMode=ENetworkSmoothingMode(SavedSmoothing);
        Move->StopMovementImmediately();Move->SetComponentTickEnabled(bSavedMovementTick);
        Move->SetMovementMode(MOVE_Walking);
    }
    if(bDriverCameraSaved)
    {
        if(auto* Boom=Candidate->FindComponentByClass<USpringArmComponent>())
        {
            Boom->TargetArmLength=SavedCameraArm;Boom->SocketOffset=SavedCameraOffset;
            Boom->bDoCollisionTest=bSavedCameraCollision;Boom->bEnableCameraLag=bSavedCameraLag;
            Boom->RemoveTickPrerequisiteActor(this);
        }
        if(auto* Cam=Candidate->FindComponentByClass<UCameraComponent>())Cam->SetFieldOfView(SavedCameraFov);
        for(auto& Pair:SavedOwnerNoSee)if(auto* Comp=Pair.Key.Get())Comp->SetOwnerNoSee(Pair.Value);
    }
    SavedOwnerNoSee.Reset();bDriverCameraSaved=false;LocalSeatedCharacter.Reset();
}
void AHOERailVehiclePrototype::ApplyDriverCamera(ACharacter* Candidate)
{
    if(!Candidate||!Candidate->IsLocallyControlled())return;
    auto* Boom=Candidate->FindComponentByClass<USpringArmComponent>();
    auto* Cam=Candidate->FindComponentByClass<UCameraComponent>();
    if(!Boom||!Cam)return;
    if(!bDriverCameraSaved)
    {
        SavedCameraArm=Boom->TargetArmLength;SavedCameraOffset=Boom->SocketOffset;
        SavedCameraFov=Cam->FieldOfView;bSavedCameraCollision=Boom->bDoCollisionTest;bSavedCameraLag=Boom->bEnableCameraLag;
        TArray<UPrimitiveComponent*> Parts;Candidate->GetComponents<UPrimitiveComponent>(Parts);
        for(auto* Part:Parts)if(Part)SavedOwnerNoSee.Add(TWeakObjectPtr<UPrimitiveComponent>(Part),Part->bOwnerNoSee);
        Boom->AddTickPrerequisiteActor(this);bDriverCameraSaved=true;LastShownDriverYaw=GetActorRotation().Yaw;
        if(auto* PC=Cast<APlayerController>(Candidate->GetController()))PC->SetControlRotation(FRotator(-4,LastShownDriverYaw,0));
    }
    Boom->TargetArmLength=bDriverOutsideView?(bStandardGaugeVehicle?1800.f:550.f):12.f;Boom->SocketOffset=bStandardGaugeVehicle&&bDriverOutsideView?FVector(0,250,450):GetDriverCameraOffset();
    Boom->bDoCollisionTest=bDriverOutsideView;Boom->bEnableCameraLag=false;Cam->SetFieldOfView(78.f);
    for(auto& Pair:SavedOwnerNoSee)if(auto* Part=Pair.Key.Get())Part->SetOwnerNoSee(!bDriverOutsideView||Pair.Value);
}
void AHOERailVehiclePrototype::ToggleDriverView(ACharacter* Candidate)
{
    if(!IsCurrentDriver(Candidate)||!Candidate->IsLocallyControlled())return;
    bDriverOutsideView=!bDriverOutsideView;ApplyDriverCamera(Candidate);
    if(auto* PC=Cast<APlayerController>(Candidate->GetController()))
    {
        FRotator View=PC->GetControlRotation();View.Pitch=bDriverOutsideView?-28.f:-4.f;
        PC->SetControlRotation(View);
    }
}
void AHOERailVehiclePrototype::UpdateDriverView()
{
    if(!IsValid(Driver)||LocalSeatedCharacter.Get()!=Driver||!Driver->IsLocallyControlled())return;
    if(!bDriverCameraSaved)ApplyDriverCamera(Driver);
    const float Yaw=GetActorRotation().Yaw;
    if(auto* PC=Cast<APlayerController>(Driver->GetController()))
        PC->SetControlRotation(PC->GetControlRotation()+FRotator(0,FMath::FindDeltaAngleDegrees(LastShownDriverYaw,Yaw),0));
    LastShownDriverYaw=Yaw;
}
