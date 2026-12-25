#include "Train/HoeTrainFittings.h"
#include "HoeET20.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Visual/HoeSmokeTrailComponent.h"

namespace
{
    UStaticMeshComponent* TrainFittingMesh(AActor* Owner,USceneComponent* Parent,const TCHAR* Part)
    {
        auto* C=NewObject<UStaticMeshComponent>(Owner,NAME_None,RF_Transient);
        C->SetupAttachment(Parent);
        C->SetMobility(EComponentMobility::Movable);
        C->SetStaticMesh(HoeET20::Mesh(Part));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetGenerateOverlapEvents(false);
        C->SetCanEverAffectNavigation(false);
        C->RegisterComponent();
        return C;
    }
    constexpr double HandleZ=880.;
    constexpr double LibraryLadderTravelCm=620.;
}

AHoeLibraryLadder::AHoeLibraryLadder()
{
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("RailShoe"));
    bReplicates=true;
    SetReplicateMovement(true);
    PrimaryActorTick.bCanEverTick=true;
    InteractableTag=TEXT("LibraryLadder");
}
void AHoeLibraryLadder::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHoeLibraryLadder,Climber);
}
void AHoeLibraryLadder::BeginPlay()
{
    Super::BeginPlay();
    if (GetNetMode()==NM_DedicatedServer) return;
    Frame=TrainFittingMesh(this,RootComponent,TEXT("Runner"));
    for (int32 I=0;I<4;++I)
    {
        auto* C=TrainFittingMesh(this,Frame,TEXT("Roller"));
        C->SetRelativeLocation(FVector(I%2 ? 61 : -61,I<2 ? 0 : 144,I<2 ? -68 : 749));
        Rollers.Add(C);
    }
}

double AHoeLibraryLadder::PushTarget(const APawn* User) const
{
    const FVector P=RootComponent->GetRelativeLocation();
    const double Lo=P.X>0 ? 255. : -2000.;
    const double Hi=P.X>0 ? 2000. : (P.Y>0 ? -1550. : -245.);
    const double X=GetActorTransform().InverseTransformPosition(User->GetActorLocation()).X;
    double Dir=(X<0 ? 1. : -1.)*(P.Y>0 ? 1. : -1.);
    if (FMath::Abs(FMath::Clamp(P.X+Dir*350.,Lo,Hi)-P.X)<30.) Dir=-Dir;
    return FMath::Clamp(P.X+Dir*350.,Lo,Hi);
}
bool AHoeLibraryLadder::CanInteract(const APawn* User) const
{
    if (!User || !Super::CanInteract(User) || !GetAttachParentActor()) return false;
    if (Climber) return Climber==User;
    const FVector P=GetActorTransform().InverseTransformPosition(User->GetActorLocation());
    return !User->GetAttachParentActor() && Duration<=0. && FMath::Abs(P.Z)<95. && P.Y<70. && P.SizeSquared2D()<FMath::Square(260.);
}
FString AHoeLibraryLadder::Prompt() const
{
    if (Climber) return TEXT("Спуститься с лестницы");
    const auto* PC=GetWorld()->GetFirstPlayerController();
    const APawn* User=PC ? PC->GetPawn() : nullptr;
    if (!User) return TEXT("Библиотечная лестница");
    const double X=GetActorTransform().InverseTransformPosition(User->GetActorLocation()).X;
    if (FMath::Abs(X)<60.) return TEXT("Подняться к книгам");
    return PushTarget(User)>RootComponent->GetRelativeLocation().X ? TEXT("Передвинуть лестницу к локомотиву") : TEXT("Передвинуть лестницу к хвосту");
}
bool AHoeLibraryLadder::Clear(const FVector& Point,const ACharacter* Ignore) const
{
    FCollisionQueryParams Query(SCENE_QUERY_STAT(HoeLibraryLanding),false,this);
    if (Ignore) Query.AddIgnoredActor(Ignore);
    const auto* C=Ignore ? Ignore->GetCapsuleComponent() : nullptr;
    const float R=C ? C->GetScaledCapsuleRadius() : 35.f;
    const float H=C ? C->GetScaledCapsuleHalfHeight() : 90.f;
    return !GetWorld()->OverlapBlockingTestByChannel(Point,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(R,H),Query);
}
void AHoeLibraryLadder::Interact(APawn* User)
{
    if (!HasAuthority() || !CanInteract(User)) return;
    Super::Interact(User);
    if (Climber)
    {
        bReturning=true;
        return;
    }
    const FVector P=GetActorTransform().InverseTransformPosition(User->GetActorLocation());
    if (FMath::Abs(P.X)>=60.)
    {
        StartX=RootComponent->GetRelativeLocation().X;
        GoalX=PushTarget(User);
        Duration=FMath::Abs(GoalX-StartX)/157.;
        Stroke=0.;
        ForceNetUpdate();
        return;
    }
    ACharacter* Char=Cast<ACharacter>(User);
    if (!Char || !Clear(GetActorTransform().TransformPosition(FVector(0,-56,5)),Char)) return;
    Climber=Char;
    bReturning=false;
    OnRep_Climber(nullptr);
    Char->AttachToActor(this,FAttachmentTransformRules::KeepWorldTransform);
    Char->SetActorRelativeLocation(FVector(0,-56,5));
    Char->SetActorRelativeRotation(FRotator(0,90,0));
    UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char,TEXT("LibraryLadder"));
    ForceNetUpdate();
}
void AHoeLibraryLadder::OnRep_Climber(ACharacter* Previous)
{
    if (IsValid(Previous))
    {
        auto* Move=Previous->GetCharacterMovement();
        Move->SetComponentTickEnabled(true);
        Move->SetMovementMode(MOVE_Walking);
        Previous->bUseControllerRotationYaw=GetDefault<ACharacter>(Previous->GetClass())->bUseControllerRotationYaw;
    }
    if (IsValid(Climber))
    {
        auto* Move=Climber->GetCharacterMovement();
        Move->StopMovementImmediately();
        Move->DisableMovement();
        Move->SetComponentTickEnabled(false);
        Climber->bUseControllerRotationYaw=false;
    }
}
void AHoeLibraryLadder::Release()
{
    ACharacter* Old=Climber;
    if (HasAuthority() && IsValid(Old) && Old->GetAttachParentActor()==this)
    {
        Old->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
        UHoeAntiCheatSubsystem::NotifyLegalTeleport(Old,TEXT("LibraryLadder"));
    }
    Climber=nullptr;
    OnRep_Climber(Old);
    bReturning=false;
    ForceNetUpdate();
}
void AHoeLibraryLadder::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Climber) Release();
    Super::EndPlay(Reason);
}
void AHoeLibraryLadder::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!GetAttachParentActor()) return;
    FVector P=RootComponent->GetRelativeLocation();
    if (HasAuthority())
    {
        if (Duration>0.)
        {
            Stroke=FMath::Min(1.,Stroke+Dt/Duration);
            const double NewX=FMath::Lerp(StartX,GoalX,Stroke*Stroke*(3.-2.*Stroke));
            FCollisionQueryParams Query(SCENE_QUERY_STAT(HoeRailLadder),false,this);
            Query.AddIgnoredActor(GetAttachParentActor());
            const FVector Shift=GetAttachParentActor()->GetActorForwardVector()*(NewX-P.X);
            const bool Block=GetWorld()->OverlapBlockingTestByChannel(GetActorLocation()+Shift,GetActorQuat(),ECC_Pawn,
                FCollisionShape::MakeBox(FVector(76,15,73)),Query);
            if (!Block) P.X=NewX;
            if (Block || Stroke>=1.) Duration=0.;
            SetActorRelativeLocation(P);
        }
        if (Climber || Height>0.)
        {
            if (!IsValid(Climber) || Climber->GetAttachParentActor()!=this)
            {
                Release();
                Height=0.;
            }
            else
            {
                const double Target=FMath::Clamp(Height+(bReturning ? -1. : 1.)*Dt*143.,0.,LibraryLadderTravelCm);
                const FVector At(0,-56.+Target*.152,5.);
                const FVector Goal=GetActorTransform().TransformPosition(At+FVector(0,0,Target-Height));
                if (Clear(Goal,Climber)) Height=Target;
                else if (!bReturning) bReturning=true;
                Climber->SetActorRelativeLocation(FVector(0,-56.+Height*.152,5.));
            }
            P.Z=HandleZ+Height;
            SetActorRelativeLocation(P);
            if (Height<=0. && bReturning) Release();
        }
    }
    if (Frame)
    {
        Frame->SetRelativeLocation(FVector(0,0,HandleZ-P.Z));
        const double Spin=FMath::RadiansToDegrees(P.X/22.)*(P.Y>0 ? -1. : 1.);
        for (const auto& C:Rollers) C->SetRelativeRotation(FRotator(Spin,0,0));
    }
}

AHoeBlowdownValve::AHoeBlowdownValve()
{
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Spindle"));
    bReplicates=true;
    SetReplicateMovement(true);
    PrimaryActorTick.bCanEverTick=true;
    InteractableTag=TEXT("BoilerDrain");
}
void AHoeBlowdownValve::BeginPlay()
{
    Super::BeginPlay();
    if (GetNetMode()==NM_DedicatedServer) return;
    Wheel=TrainFittingMesh(this,RootComponent,TEXT("SteamHand"));
    Steam=NewObject<UHoeSmokeTrailComponent>(this,NAME_None,RF_Transient);
    Steam->SetupAttachment(RootComponent);
    Steam->SetRelativeLocation(FVector(46,-74,76));
    Steam->SetPuffScale(.16f);
    Steam->SetPower(.92f);
    Steam->SetTint(FLinearColor(.73f,.81f,.82f));
    Steam->SetEmitting(false);
    Steam->RegisterComponent();
}
void AHoeBlowdownValve::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHoeBlowdownValve,bOpen);
}
FString AHoeBlowdownValve::Prompt() const
{
    return bOpen ? TEXT("Закрыть продувку") : TEXT("Продуть паровую магистраль");
}
bool AHoeBlowdownValve::CanInteract(const APawn* User) const
{
    return Super::CanInteract(User) && User && FVector::DistSquared(User->GetActorLocation(),GetActorLocation())<=FMath::Square(300.);
}
void AHoeBlowdownValve::Interact(APawn* User)
{
    if (!HasAuthority() || !CanInteract(User)) return;
    Super::Interact(User);
    bOpen=!bOpen;
    Hold=3.5f;
    if (bOpen) UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(),EHoeSoundCue::SteamBurst,GetActorLocation(),.6f);
    ForceNetUpdate();
}
void AHoeBlowdownValve::Tick(float Dt)
{
    Super::Tick(Dt);
    if (HasAuthority() && bOpen && (Hold-=Dt)<=0.f)
    {
        bOpen=false;
        ForceNetUpdate();
    }
    if (!Wheel || !Steam) return;
    Turn=FMath::FInterpConstantTo(Turn,bOpen ? 1.f : 0.f,Dt,1.3f);
    Wheel->SetRelativeRotation(FRotator(0,0,Turn*490.f));
    Steam->SetEmitting(Turn>.27f);
}
