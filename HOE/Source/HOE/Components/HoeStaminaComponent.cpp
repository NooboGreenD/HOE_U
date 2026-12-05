#include "Components/HoeStaminaComponent.h"
#include "Settings/HoeCombatSettings.h"

UHoeStaminaComponent::UHoeStaminaComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
}

void UHoeStaminaComponent::BeginPlay()
{
	Super::BeginPlay();

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	Max = S.StaminaMax;
	Current = Max;
	Broadcast();
}

void UHoeStaminaComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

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

	Current = FMath::Min(Current + S.StaminaRegenPerSecond * DeltaTime, Max);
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

void UHoeStaminaComponent::Broadcast()
{
	OnStaminaChanged.Broadcast(Current, Max);
}
