#include "World/HoeQuarryHoist.h"
#include "Character/HoeCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "HoeQuarryWorkshop.inl"

namespace
{
    static constexpr double ReservedSeconds = 75.;
    constexpr double RefillSeconds = 75.0;
    void PitNotice(APawn* Pawn, const FString& Message)
    {
        AHoeCharacter::NotifyActorToast(Pawn, 604, 4.f, FColor::Silver, Message);
    }
}

AHoeQuarryHoist::AHoeQuarryHoist()
{
    bReplicates = true;
    SetNetCullDistanceSquared(FMath::Square(60000.f));
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Origin"));
    auto Part = [this](const TCHAR* Name, USceneComponent* Parent)
    {
        auto* Mesh = CreateDefaultSubobject<UStaticMeshComponent>(FName(Name));
        Mesh->SetupAttachment(Parent);
        Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetCollisionProfileName(TEXT("NoCollision"));
        Mesh->SetCanEverAffectNavigation(false);
        return Mesh;
    };
    Deck = Part(TEXT("Cage"),RootComponent);
    Deck->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Deck->CanCharacterStepUpOn = ECB_Yes;
    Truck = Part(TEXT("Wagon"),Deck);
    Ore = Part(TEXT("Payload"),Truck);
    FrontAxle = Part(TEXT("Forward"),Truck);
    RearAxle = Part(TEXT("Aft"),Truck);
    Drum = Part(TEXT("Winch"),RootComponent);
    FrontAxle->SetRelativeLocation(FVector(66,0,35));
    RearAxle->SetRelativeLocation(FVector(-66,0,35));
}

void AHoeQuarryHoist::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    if (!HasActorBegunPlay()) Animate(0);
}

void AHoeQuarryHoist::BeginPlay()
{
    Super::BeginPlay();
    if (HasAuthority() && Tier == 1)
    {
        FActorSpawnParameters Params;
        Params.Owner = this;
        Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        SortingBench = GetWorld()->SpawnActor<AHoeQuarrySorter>(AHoeQuarrySorter::StaticClass(),
            GetActorTransform().TransformPosition(UpperOffset + FVector(720,-150,100)), GetActorRotation(), Params);
    }
    OnRep_Trip();
}

void AHoeQuarryHoist::EndPlay(const EEndPlayReason::Type Reason)
{
    Release();
    if (SortingBench.IsValid()) SortingBench->Destroy();
    Super::EndPlay(Reason);
}

void AHoeQuarryHoist::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHoeQuarryHoist, Trip);
}

double AHoeQuarryHoist::Clock() const
{
    const auto* State = GetWorld()->GetGameState();
    return State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

double AHoeQuarryHoist::Duration() const
{
    using Phase = EHoePitCycle;
    switch (Trip.Phase)
    {
        case Phase::Lowering:
        case Phase::Raising: return 2. + UpperOffset.Size() / 750.;
        case Phase::Sending:
        case Phase::Returning: return 1. + TrackCm / 520.;
        case Phase::Filling: return 1.8;
        default: return 0.;
    }
}

void AHoeQuarryHoist::Animate(double Fraction)
{
    // One second ramp at both ends, constant haul speed in the middle.
    using Phase = EHoePitCycle;
    const double Ramp = FMath::Min(.49, 1. / FMath::Max(1., Duration()));
    const double T = FMath::Min(Fraction,1. - Fraction);
    const double S = (T < Ramp ? .5*T*T/Ramp : T-.5*Ramp)/(1. - Ramp);
    const double Progress = Fraction < .5 ? S : 1. - S;
    const double Height = Trip.Phase == Phase::Rim ? 1. : Trip.Phase == Phase::Raising ? Progress :
        Trip.Phase == Phase::Lowering ? 1. - Progress : 0.;
    const double Run = TrackCm * (Trip.Phase == Phase::Filling ? 1. : Trip.Phase == Phase::Sending ? Progress :
        Trip.Phase == Phase::Returning ? 1. - Progress : 0.);
    Deck->SetRelativeLocation(Height*UpperOffset);
    Truck->SetRelativeLocation(FVector(Run,0,0));
    const FRotator Rotation(-FMath::RadiansToDegrees(Run/23.),0,0);
    FrontAxle->SetRelativeRotation(Rotation);
    RearAxle->SetRelativeRotation(Rotation);
    Drum->SetRelativeLocationAndRotation(UpperOffset + FVector(0,0,645),
        FRotator(FMath::RadiansToDegrees(Height*UpperOffset.Size()/79.),0,0));
    Ore->SetVisibility(Trip.bFull);
}

void AHoeQuarryHoist::OnRep_Trip()
{
    const double Seconds = Duration();
    SetActorTickEnabled(Seconds > 0.);
    Animate(Seconds > 0. ? FMath::Clamp((Clock()-Trip.Began)/Seconds,0.,1.) : 0.);
}

void AHoeQuarryHoist::Start(EHoePitCycle Phase)
{
    ++Trip.Revision;
    Trip.Phase = Phase;
    if (Phase == EHoePitCycle::Rim && Trip.bFull) Trip.PublicAt = Clock() + ReservedSeconds;
    Trip.Began = Clock();
    OnRep_Trip();
    ForceNetUpdate();
}

void AHoeQuarryHoist::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const double Fraction = (Clock()-Trip.Began)/FMath::Max(.01, Duration());
    Animate(FMath::Clamp(Fraction,0.,1.));
    if (Fraction < 1. || !HasAuthority()) return;
    using Phase = EHoePitCycle;
    switch (Trip.Phase)
    {
        case Phase::Sending: Start(Phase::Filling); break;
        case Phase::Filling: Trip.bFull = true; Start(Phase::Returning); break;
        case Phase::Returning: Start(Phase::Landing); break;
        case Phase::Lowering: Start(Phase::Landing); Release(); break;
        case Phase::Raising: Start(Phase::Rim); Release(); break;
        default: SetActorTickEnabled(false); break;
    }
}

bool AHoeQuarryHoist::OnDeck(const ACharacter* Person) const
{
    if (!Person || Person->GetAttachParentActor() || !Person->GetCharacterMovement()->IsMovingOnGround()) return false;
    const FVector P = Deck->GetComponentTransform().InverseTransformPosition(Person->GetActorLocation());
    return FMath::Abs(P.X) < 225. && FMath::Abs(P.Y) < 203. &&
        FMath::Abs(P.Z - Person->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) < 28.;
}

void AHoeQuarryHoist::Board()
{
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        APlayerController* PC = It->Get();
        auto* Person = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
        if (!OnDeck(Person)) continue;
        auto* Move = Person->GetCharacterMovement();
        Move->StopMovementImmediately();
        Person->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
        Move->DisableMovement();
        if (Person->AttachToComponent(Deck,FAttachmentTransformRules::KeepWorldTransform))
            Riders.Add(Person);
        else
            Move->SetMovementMode(MOVE_Walking);
    }
}

void AHoeQuarryHoist::Release()
{
    for (const auto& Entry : Riders)
    {
        auto* Person = Entry.Get();
        if (!Person || Person->GetAttachParentActor() != this) continue;
        Person->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
        Person->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    }
    Riders.Reset();
}

FString AHoeQuarryHoist::CycleName() const
{
    return StaticEnum<EHoePitCycle>()->GetNameStringByValue(static_cast<int64>(Trip.Phase));
}

FString AHoeQuarryHoist::Prompt(bool bUpper, bool bLoader) const
{
    using Phase = EHoePitCycle;
    const auto P = Trip.Phase;
    const FString Name = FString::Printf(TEXT("Ярус %d · "),Tier);
    if (P == Phase::Sending) return Name + TEXT("Вагонетка идёт в забой");
    if (P == Phase::Filling) return Name + TEXT("Идёт погрузка");
    if (P == Phase::Returning) return Name + TEXT("Руда на подходе");
    if (P == Phase::Lowering || P == Phase::Raising) return Name + TEXT("Клеть в пути");
    if (bUpper != (P == Phase::Rim))
        return Name + (Trip.bFull && !bUpper ? TEXT("Наверху идёт разгрузка") : TEXT("Вызвать клеть"));
    if (bLoader)
    {
        if (Trip.bFull) return Name + TEXT("Груз готов · подъём у второго рычага");
        if (Clock() < Trip.NextLoad) return Name + FString::Printf(TEXT("До погрузки %d с"),FMath::CeilToInt(Trip.NextLoad-Clock()));
        return Name + TEXT("E · один | Alt+E · запись/выход | Shift+E · с артелью: ") +
            FString::Join(Trip.Volunteers, TEXT(", "));
    }
    if (bUpper && Trip.bFull)
    {
        if (Clock() >= Trip.PublicAt) return Name + TEXT("Забрать оставленный груз ×4");
        const auto* PC = GetWorld()->GetFirstPlayerController();
        if (PC && CanClaim(PC->GetPawn())) return Name + TEXT("Забрать 4 меры бедной руды");
        return Name + FString::Printf(TEXT("Груз другой артели · доступен через %d с"),
            FMath::CeilToInt(Trip.PublicAt - Clock()));
    }
    if (bUpper) return Name + TEXT("Спуститься на клети");
    return Name + (Trip.bFull ? TEXT("Поднять руду на поверхность") : TEXT("Подняться без груза"));
}

bool AHoeQuarryHoist::CanClaim(const APawn* Pawn) const
{
    const APlayerState* PS = Pawn ? Pawn->GetPlayerState() : nullptr;
    if (!PS || !Trip.bFull || Trip.Phase != EHoePitCycle::Rim) return false;
    if (Clock() >= Trip.PublicAt) return true;
    if (HasAuthority() && PS->GetUniqueId().IsValid())
        return ClaimIds.Contains(PS->GetUniqueId().ToString());
    return Trip.Claimants.Contains(PS->GetPlayerId());
}

void AHoeQuarryHoist::Operate(APawn* Pawn, bool bUpper, bool bLoader, uint8 Mode)
{
    if (!HasAuthority() || !Pawn || Duration() > 0. || bPaying) return;
    using Phase = EHoePitCycle;
    const bool bAtRim = Trip.Phase == Phase::Rim;
    if (bUpper != bAtRim)
    {
        if (bAtRim && Trip.bFull)
        {
            PitNotice(Pawn, TEXT("Сначала разгрузите вагонетку на поверхности"));
            return;
        }
        Board();
        Start(bUpper ? Phase::Raising : Phase::Lowering);
        return;
    }
    if (bLoader && !bUpper)
    {
        if (!Trip.bFull && Clock() >= Trip.NextLoad)
        {
            APlayerState* PS = Pawn->GetPlayerState();
            if (!PS) return;
            // A one-trip work party. Only explicit signups can be included by Shift+E.
            if (Mode == 1)
            {
                Crew.RemoveAll([](const auto& Member) { return !Member.IsValid(); });
                if (!Crew.Remove(PS) && Crew.Num() < 8) Crew.Add(PS);
                Trip.Volunteers.Reset();
                for (const auto& Member : Crew) Trip.Volunteers.Add(Member->GetPlayerName());
                ++Trip.Revision;
                ForceNetUpdate();
                PitNotice(Pawn, Crew.Contains(PS) ? TEXT("Запись в артель на один рейс") : TEXT("Вне артели"));
                return;
            }
            Trip.Claimants.Reset();
            ClaimIds.Reset();
            auto Admit = [this](const APlayerState* Member)
            {
                Trip.Claimants.AddUnique(Member->GetPlayerId());
                if (Member->GetUniqueId().IsValid()) ClaimIds.AddUnique(Member->GetUniqueId().ToString());
            };
            Admit(PS);
            if (Mode == 2)
                for (const auto& Member : Crew)
                    if (Member.IsValid() && Member->GetPawn() &&
                        FVector::DistSquared(Member->GetPawn()->GetActorLocation(), Pawn->GetActorLocation()) <= 800.*800.)
                        Admit(Member.Get());
            Crew.Reset();
            Trip.Volunteers.Reset();
            Trip.PublicAt = 0;
            Trip.NextLoad = Clock()+RefillSeconds;
            Start(Phase::Sending);
            PitNotice(Pawn,TEXT("Дождитесь вагонетки у бокового рычага клети"));
        }
        else PitNotice(Pawn,Prompt(false,true));
        return;
    }
    if (bUpper && Trip.bFull)
    {
        if (!CanClaim(Pawn))
        {
            PitNotice(Pawn, FString::Printf(TEXT("Резерв артели · ещё %d с"), FMath::CeilToInt(Trip.PublicAt - Clock())));
            return;
        }
        TGuardValue<bool> Guard(bPaying, true);
        auto* Inventory = Pawn->FindComponentByClass<UHoeInventoryComponent>();
        if (Inventory && Inventory->TryQuarryTransaction(false))
        {
            Trip.bFull = false;
            ++Trip.Revision;
            Trip.Claimants.Reset();
            ClaimIds.Reset();
            Animate(0.);
            ForceNetUpdate();
            UE_LOG(LogTemp, Log, TEXT("W04 post %d paid revision %u"), Tier, Trip.Revision - 1);
            PitNotice(Pawn,TEXT("Бедная руда Засевья +4 · переборка на верхнем настиле I"));
        }
        else
        {
            PitNotice(Pawn,TEXT("Груз остался в клети. Освободите место"));
        }
        return;
    }
    if (!OnDeck(Cast<ACharacter>(Pawn)))
    {
        PitNotice(Pawn,TEXT("Встаньте на деревянный настил клети рядом с вагонеткой"));
        return;
    }
    Board();
    if (Riders.Num()) Start(bUpper ? Phase::Lowering : Phase::Raising);
}

AHoeQuarryControl::AHoeQuarryControl()
{
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Lever"));
    bReplicates = true;
}

bool AHoeQuarryControl::CanInteract(const APawn* Interactor) const
{
    return (IsSorter() || IsValid(Hoist)) && IsValid(Interactor) && IsActive() &&
        FVector::DistSquared(Interactor->GetActorLocation(),GetActorLocation()) <= 300.*300.;
}

uint32 AHoeQuarryControl::Revision() const
{
    return IsValid(Hoist) ? Hoist->Revision() : 0;
}

void AHoeQuarryControl::Request(APawn* Pawn, uint32 Expected, uint8 Mode)
{
    if (!HasAuthority() || !CanInteract(Pawn) || Expected != Revision()) return;
    if (IsSorter())
    {
        auto* Inventory = Pawn->FindComponentByClass<UHoeInventoryComponent>();
        PitNotice(Pawn, Inventory && Inventory->TryQuarryTransaction(true)
            ? TEXT("Переборка · бедная руда −4 · руда из штолен +2")
            : TEXT("Для переборки нужны 4 меры бедной руды и место для двух готовых"));
        return;
    }
    if (IsValid(Hoist))
        Hoist->Operate(Pawn, bUpper, bLoader, Mode);
}

void AHoeQuarryControl::Interact(APawn* Interactor)
{
    if (GetNetMode() == NM_Standalone) Request(Interactor, Revision(), 0);
}

FString AHoeQuarryControl::GetPromptText() const
{
    if (IsSorter()) return TEXT("Переборка I · 4 бедной руды → 2 железной");
    return IsValid(Hoist) ? Hoist->Prompt(bUpper,bLoader) : FString();
}

AHoeQuarrySorter::AHoeQuarrySorter()
{
    SetReplicateMovement(true);
}
void AHoeQuarrySorter::BeginPlay()
{
    Super::BeginPlay();
    DressSortingBench(*this);
}
