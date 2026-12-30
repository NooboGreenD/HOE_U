#include "HOERailWagonPrototype.h"
#include "HOERailVehiclePrototype.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
constexpr uint8 EntryAction=0,FirstSeatAction=1,SecondSeatAction=2,StandAction=3;
constexpr float PassengerRadius=22.f,PassengerHalf=60.f;
FVector SeatLocation(int32 Index){return FVector(Index==0?-91.2:91.2,0,193.);}
bool Grounded(const ACharacter* P){return IsValid(P)&&P->GetController()&&P->GetCharacterMovement()&&P->GetCharacterMovement()->IsMovingOnGround()&&!P->GetAttachParentActor();}
}
bool AHOERailWagonPrototype::HasPassengerCabin()const
{
    return !bStandardGaugeWagon&&Visual&&Visual->GetStaticMesh()&&EntryBar1&&EntryBar1->GetStaticMesh()&&EntryBar2&&EntryBar2->GetStaticMesh();
}
AHOERailWagonPrototype* AHOERailWagonPrototype::FindPassengerVehicle(const AActor* Character)
{
    auto* W=Character?Cast<AHOERailWagonPrototype>(Character->GetAttachParentActor()):nullptr;
    return W&&W->PassengerSeats.ContainsByPredicate([Character](const auto& P){return P.Get()==Character;})?W:nullptr;
}
bool AHOERailWagonPrototype::IsStationaryForAccess()const
{
    if(!State.bReady)return false;
    if(bParked)return true;
    const AHOERailVehiclePrototype* Lead=LeadVehicle.Get();
    if(!Lead&&GetWorld())for(TActorIterator<AHOERailVehiclePrototype> It(GetWorld());It;++It)
        if(It->ConsistWagons.ContainsByPredicate([this](const auto& W){return W.Get()==this;})){Lead=*It;break;}
    return Lead&&Lead->Motion.bReady&&!Lead->Motion.bTurntableHeld&&Lead->Motion.SpeedCmS<.01f&&Lead->DriverNotch==0&&Lead->Motion.Power<.001f;
}
bool AHOERailWagonPrototype::DoorMeshSweepClear(UStaticMeshComponent* Component,const FTransform& Open,const FTransform& Closed,const FTransform& Parent)const
{
    if(!IsValid(Component)||!Component->GetStaticMesh()||!GetWorld())return false;
    const FBox Bounds=Component->GetStaticMesh()->GetBoundingBox();if(!Bounds.IsValid)return false;
    const FCollisionShape Shape=FCollisionShape::MakeBox(Bounds.GetExtent()+FVector(2));
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HOERailDoorSweep),false,this);
    const FCollisionObjectQueryParams Objects(ECC_Pawn);
    for(int32 I=0;I<=8;++I)
    {
        FTransform Rel;Rel.Blend(Open,Closed,float(I)/8.f);const FTransform Pose=Rel*Parent;
        if(GetWorld()->OverlapAnyTestByObjectType(Pose.TransformPosition(Bounds.GetCenter()),Pose.GetRotation(),Objects,Shape,Q))return false;
    }
    return true;
}
bool AHOERailWagonPrototype::EntryClosureClear()const
{
    if(!HasPassengerCabin())return true;
    const FTransform Parent=Visual->GetComponentTransform();
    return DoorMeshSweepClear(EntryBar1,FTransform(FQuat(FVector::RightVector,FMath::DegreesToRadians(EntryBar1OpenDegrees)),EntryBar1Pivot),FTransform(FQuat::Identity,EntryBar1Pivot),Parent)&&
           DoorMeshSweepClear(EntryBar2,FTransform(FQuat(FVector::RightVector,FMath::DegreesToRadians(EntryBar2OpenDegrees)),EntryBar2Pivot),FTransform(FQuat::Identity,EntryBar2Pivot),Parent);
}
bool AHOERailWagonPrototype::FindPassengerExit(ACharacter* Player,FVector& Exit)const
{
    if(!IsValid(Player)||!HasPassengerCabin()||!GetWorld())return false;
    float Radius=35.f,Half=90.f;if(const auto* Saved=LocalPassengerStates.Find(TWeakObjectPtr<ACharacter>(Player))){Radius=Saved->Radius;Half=Saved->Half;}
    if(!FMath::IsFinite(Radius)||!FMath::IsFinite(Half)||Radius<=0.f||Half<Radius)return false;
    const FTransform P=Visual->GetComponentTransform();FCollisionQueryParams Q(SCENE_QUERY_STAT(HOERailPassengerExit),false,Player);
    const FCollisionShape Standing=FCollisionShape::MakeCapsule(Radius,Half);
    const FBox Bounds=Visual->GetStaticMesh()->GetBoundingBox();if(!Bounds.IsValid)return false;
    // The wooden floor has a real 2mm center seam: a point ray down the aisle can
    // miss every plank although the actual 70cm capsule is fully supported.
    // Find genuinely clear centers in the central aisle, then sweep the ORIGINAL
    // standing capsule onto the same car body. Never use a guessed floor Z, a
    // different actor's surface, or force the expanded capsule through a wall.
    const double SeatZ=SeatLocation(0).Z;
    const double Highest=FMath::Min(SeatZ+double(Half-PassengerHalf)+8.,Bounds.Max.Z-double(Half)-2.);
    for(double X:{0.,-12.,12.})for(double Y:{0.,8.,-8.})for(double Drop:{0.,4.,8.,12.,16.,20.,24.})
    {
        const FVector Start=P.TransformPosition(FVector(X,Y,Highest-Drop));
        if(GetWorld()->OverlapBlockingTestByChannel(Start,FQuat::Identity,ECC_Pawn,Standing,Q))continue;
        FHitResult Support;
        if(!GetWorld()->SweepSingleByChannel(Support,Start,Start-FVector(0,0,50),FQuat::Identity,ECC_Pawn,Standing,Q)||
           Support.bStartPenetrating||Support.GetActor()!=this||Support.GetComponent()!=Visual.Get()||Support.ImpactNormal.Z<.65f)continue;
        const FVector Goal=Support.Location+FVector(0,0,2.15);
        const double LocalZ=P.InverseTransformPosition(Goal).Z;
        if(LocalZ<SeatZ-25.||LocalZ>Highest+3.||GetWorld()->OverlapBlockingTestByChannel(Goal,FQuat::Identity,ECC_Pawn,Standing,Q))continue;
        Exit=Goal;return true;
    }
    return false;
}
bool AHOERailWagonPrototype::FindAccessAction(ACharacter* Player,uint8& Action,FVector& Location)const
{
    if(!HasPassengerCabin()||!IsValid(Player)||Player->GetWorld()!=GetWorld()||!IsStationaryForAccess())return false;
    if(FindPassengerVehicle(Player)==this){Action=StandAction;Location=Player->GetActorLocation();return true;}
    if(!Grounded(Player))return false;
    const FVector P=Visual->GetComponentTransform().InverseTransformPosition(Player->GetActorLocation());
    // Seat interactions only from the actual grounded center aisle, not through a wall.
    if(FMath::Abs(P.Y)<42.&&FMath::Abs(P.X)>25.&&FMath::Abs(P.X)<130.&&P.Z>175.&&P.Z<225.)
    {
        int32 Index=INDEX_NONE;double Best=TNumericLimits<double>::Max();
        for(int32 I=0;I<PassengerSeats.Num()&&I<2;++I)if(!PassengerSeats[I])
        {
            const double D=FMath::Abs(P.X-SeatLocation(I).X);if(D<Best&&D<85.){Best=D;Index=I;}
        }
        if(Index!=INDEX_NONE){Action=uint8(FirstSeatAction+Index);Location=Visual->GetComponentTransform().TransformPosition(SeatLocation(Index));return true;}
    }
    // Open side only, reachable from the stair or interior vestibule.
    if(FMath::Abs(P.X)<80.&&P.Y>-24.&&P.Y<240.&&P.Z>65.&&P.Z<260.)
    {
        Action=EntryAction;Location=Visual->GetComponentTransform().TransformPosition(FVector(0,110,140));return true;
    }
    return false;
}
FString AHOERailWagonPrototype::AccessActionLabel(uint8 Action)const
{
    if(Action==StandAction)return TEXT("\u0412\u0441\u0442\u0430\u0442\u044c");
    if(Action==EntryAction)return bEntryOpen?TEXT("\u0417\u0430\u043a\u0440\u044b\u0442\u044c \u0432\u0445\u043e\u0434"):TEXT("\u041e\u0442\u043a\u0440\u044b\u0442\u044c \u0432\u0445\u043e\u0434");
    return FString::Printf(TEXT("\u0421\u0435\u0441\u0442\u044c: \u043c\u0435\u0441\u0442\u043e %d"),int32(Action));
}
bool AHOERailWagonPrototype::FindAccessTarget(ACharacter* Player,AHOERailWagonPrototype*& Wagon,uint8& Action)
{
    Wagon=nullptr;Action=0;if(!IsValid(Player)||!Player->GetWorld())return false;double Best=TNumericLimits<double>::Max();
    for(TActorIterator<AHOERailWagonPrototype> It(Player->GetWorld());It;++It)
    {
        uint8 A=0;FVector P;if(!It->FindAccessAction(Player,A,P))continue;
        double D=FVector::DistSquared(P,Player->GetActorLocation());if(D<Best){Best=D;Wagon=*It;Action=A;}
    }
    return Wagon!=nullptr;
}
bool AHOERailWagonPrototype::RequestAccessAction(ACharacter* Player,uint8 Action)
{
    if(!HasAuthority()||!HasPassengerCabin()||!IsStationaryForAccess()||!IsValid(Player))return false;
    if(Action==StandAction)
    {
        const int32 Index=PassengerSeats.IndexOfByPredicate([Player](const auto& P){return P.Get()==Player;});FVector Exit;
        if(Index==INDEX_NONE||FindPassengerVehicle(Player)!=this||!FindPassengerExit(Player,Exit))return false;
        ReleasePassenger(Index,false);return true;
    }
    uint8 Allowed=0;FVector Target;if(!FindAccessAction(Player,Allowed,Target)||Allowed!=Action)return false;
    if(Action==EntryAction)
    {
        if(!EntryClosureClear())return false;bEntryOpen=!bEntryOpen;OnRep_Entry();ForceNetUpdate();return true;
    }
    if(Action!=FirstSeatAction&&Action!=SecondSeatAction)return false;
    const int32 Index=Action-FirstSeatAction;if(!PassengerSeats.IsValidIndex(Index)||PassengerSeats[Index]||!Player->GetCapsuleComponent())return false;
    auto* Cap=Player->GetCapsuleComponent();if(Cap->GetUnscaledCapsuleRadius()>35.1f||Cap->GetUnscaledCapsuleHalfHeight()>90.1f||Cap->GetUnscaledCapsuleRadius()<PassengerRadius||Cap->GetUnscaledCapsuleHalfHeight()<PassengerHalf)return false;
    const FVector Local=SeatLocation(Index);FCollisionQueryParams Q(SCENE_QUERY_STAT(HOERailPassengerSeat),false,this);Q.AddIgnoredActor(Player);
    if(GetWorld()->OverlapBlockingTestByChannel(Visual->GetComponentTransform().TransformPosition(Local),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(PassengerRadius,PassengerHalf),Q))return false;
    Player->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
    if(!Player->AttachToComponent(Visual,FAttachmentTransformRules::KeepWorldTransform))return false;
    PassengerSeats[Index]=Player;Player->SetActorRelativeLocation(Local,false,nullptr,ETeleportType::TeleportPhysics);
    Player->SetActorRelativeRotation(FRotator(0,Index==0?0.f:180.f,0),false,nullptr,ETeleportType::TeleportPhysics);
    OnRep_PassengerSeats();ForceNetUpdate();Player->ForceNetUpdate();return true;
}
void AHOERailWagonPrototype::OnRep_Entry(){ApplyVisuals(bEntryOpen);}
void AHOERailWagonPrototype::ApplyPassengerSeat(ACharacter* Player)
{
    if(!IsValid(Player)||LocalPassengerStates.Contains(TWeakObjectPtr<ACharacter>(Player)))return;
    auto* Cap=Player->GetCapsuleComponent();auto* Move=Player->GetCharacterMovement();if(!Cap||!Move)return;
    FPassengerLocalState S;S.Radius=Cap->GetUnscaledCapsuleRadius();S.Half=Cap->GetUnscaledCapsuleHalfHeight();S.Collision=uint8(Cap->GetCollisionEnabled());
    S.Smoothing=uint8(Move->NetworkSmoothingMode);S.bYaw=Player->bUseControllerRotationYaw;S.bMovementTick=Move->IsComponentTickEnabled();
    if(auto* Mesh=Player->GetMesh()){S.MeshLocation=Mesh->GetRelativeLocation();Mesh->SetRelativeLocation(S.MeshLocation+FVector(0,0,S.Half-PassengerHalf));}
    LocalPassengerStates.Add(TWeakObjectPtr<ACharacter>(Player),S);Move->StopMovementImmediately();Move->DisableMovement();Move->AddTickPrerequisiteActor(this);
    Move->NetworkSmoothingMode=ENetworkSmoothingMode::Disabled;Cap->SetCollisionEnabled(ECollisionEnabled::NoCollision);Cap->SetCapsuleSize(PassengerRadius,PassengerHalf,false);Player->bUseControllerRotationYaw=false;
}
void AHOERailWagonPrototype::RestorePassengerSeat(ACharacter* Player)
{
    const TWeakObjectPtr<ACharacter> Key(Player);FPassengerLocalState S;if(!LocalPassengerStates.RemoveAndCopyValue(Key,S)||!IsValid(Player))return;
    if(auto* Cap=Player->GetCapsuleComponent()){Cap->SetCapsuleSize(S.Radius,S.Half,false);Cap->SetCollisionEnabled(ECollisionEnabled::Type(S.Collision));}
    if(auto* Mesh=Player->GetMesh())Mesh->SetRelativeLocation(S.MeshLocation);Player->bUseControllerRotationYaw=S.bYaw;
    if(auto* Move=Player->GetCharacterMovement()){Move->RemoveTickPrerequisiteActor(this);Move->NetworkSmoothingMode=ENetworkSmoothingMode(S.Smoothing);Move->StopMovementImmediately();Move->SetComponentTickEnabled(S.bMovementTick);Move->SetMovementMode(MOVE_Walking);}
}
void AHOERailWagonPrototype::OnRep_PassengerSeats()
{
    TArray<TWeakObjectPtr<ACharacter>> Removed;for(const auto& P:LocalPassengerStates)if(!P.Key.IsValid()||!PassengerSeats.Contains(P.Key.Get()))Removed.Add(P.Key);
    for(const auto& P:Removed){if(P.IsValid())RestorePassengerSeat(P.Get());else LocalPassengerStates.Remove(P);}
    for(const auto& P:PassengerSeats)if(IsValid(P))ApplyPassengerSeat(P);
}
void AHOERailWagonPrototype::ReleasePassenger(int32 Index,bool bForce)
{
    if(!HasAuthority()||!PassengerSeats.IsValidIndex(Index))return;auto* P=PassengerSeats[Index].Get();FVector Goal;
    const bool bSafe=IsValid(P)&&FindPassengerExit(P,Goal);if(!bSafe&&!bForce)return;
    PassengerSeats[Index]=nullptr;if(IsValid(P)&&P->GetAttachParentActor()==this){P->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);if(bSafe)P->SetActorLocation(Goal,false,nullptr,ETeleportType::TeleportPhysics);}
    OnRep_PassengerSeats();ForceNetUpdate();if(IsValid(P))P->ForceNetUpdate();
}
void AHOERailWagonPrototype::ForcePassengerRelease(ACharacter* Player)
{
    const int32 Index=PassengerSeats.IndexOfByPredicate([Player](const auto& P){return P.Get()==Player;});if(Index!=INDEX_NONE)ReleasePassenger(Index,true);
}
bool AHOERailWagonPrototype::CanSecureForTravel()const
{
    if(!HasPassengerCabin())return true;if(bEntryOpen&&!EntryClosureClear())return false;
    for(TActorIterator<ACharacter> It(GetWorld());It;++It)
    {
        if(FindPassengerVehicle(*It)==this)continue;
        const FVector P=Visual->GetComponentTransform().InverseTransformPosition(It->GetActorLocation());
        if(FMath::Abs(P.X)<170.&&P.Y>-84.&&P.Y<185.&&P.Z>95.&&P.Z<300.)return false;
    }
    return true;
}
void AHOERailWagonPrototype::SecureForTravel(){if(HasAuthority()&&bEntryOpen){bEntryOpen=false;OnRep_Entry();ForceNetUpdate();}}
void AHOERailWagonPrototype::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);if(!HasAuthority()||!HasPassengerCabin())return;
    for(int32 I=0;I<PassengerSeats.Num();++I)if(PassengerSeats[I]&&(!IsValid(PassengerSeats[I])||!PassengerSeats[I]->GetController()||PassengerSeats[I]->GetAttachParentActor()!=this))ReleasePassenger(I,true);
}