#include "Components/HoeStaminaComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Net/UnrealNetwork.h"

UHoeStaminaComponent::UHoeStaminaComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	SetIsReplicatedByDefault(true);
}

void UHoeStaminaComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeStaminaComponent, Current);
}

void UHoeStaminaComponent::BeginPlay()
{
	Super::BeginPlay();

	const AActor* OwnerActor = GetOwner();
	if (OwnerActor)
	{
		Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>();
		Inventory = OwnerActor->FindComponentByClass<UHoeInventoryComponent>();
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	Max = S.StaminaMax;
	Current = Max;
	Broadcast();
}

void UHoeStaminaComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Сеть (спринт 4): регенерация только на сервере; клиент видит реплицированное значение.
	const AActor* OwnerActor = GetOwner();
	if (OwnerActor && !OwnerActor->HasAuthority())
	{
		return;
	}

	if (bRegenPaused || Current >= Max)
	{
		return;
	}

	const UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (World->GetTimeSeconds() - LastSpendTime < S.StaminaRegenDelay)
	{
		return;
	}

	// Спринт 8: множители билда — Тлен (излом: -50%) и импланты (+/- % регена).
	float Multiplier = 1.0f;
	if (const UHoeTaintComponent* TaintComp = Taint.Get())
	{
		Multiplier *= TaintComp->GetRegenMultiplier();
	}
	if (const UHoeInventoryComponent* InvComp = Inventory.Get())
	{
		Multiplier *= 1.0f + InvComp->GetTotalRegenBonusPct() / 100.0f;
	}

	Current = FMath::Min(Current + S.StaminaRegenPerSecond * Multiplier * DeltaTime, Max);
	Broadcast();
}

bool UHoeStaminaComponent::TrySpend(float Amount)
{
	if (Amount <= 0.0f)
	{
		return true;
	}

	if (Current < Amount)
	{
		return false;
	}

	Current -= Amount;
	LastSpendTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	Broadcast();
	return true;
}

void UHoeStaminaComponent::SetRegenPaused(bool bPaused)
{
	bRegenPaused = bPaused;
}

void UHoeStaminaComponent::RestoreFull()
{
	const AActor* OwnerActor = GetOwner();
	if (OwnerActor && !OwnerActor->HasAuthority())
	{
		return;
	}

	Current = Max;
	Broadcast();
}

void UHoeStaminaComponent::OnRep_Current()
{
	Broadcast();
}

void UHoeStaminaComponent::Broadcast()
{
	OnStaminaChanged.Broadcast(Current, Max);
}
