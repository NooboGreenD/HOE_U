#include "Components/HoeTaintComponent.h"

#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeTaint, Log, All);

UHoeTaintComponent::UHoeTaintComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeTaintComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeTaintComponent, Taint);
}

void UHoeTaintComponent::AddTaint(int32 Amount)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	Taint = FMath::Clamp(Taint + Amount, 0, 100);
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен: %d/100"), Taint);
}

void UHoeTaintComponent::ReduceTaint(int32 Amount)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	Taint = FMath::Clamp(Taint - Amount, 0, 100);
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен очищен (-%d): %d/100"), Amount, Taint);
}

float UHoeTaintComponent::GetDamageMultiplier() const
{
	if (Taint >= 75)
	{
		return 1.25f; // излом
	}
	if (Taint >= 50)
	{
		return 1.15f; // Тлен
	}
	if (Taint >= 25)
	{
		return 1.10f; // Эхо
	}
	return 1.0f;
}

float UHoeTaintComponent::GetRegenMultiplier() const
{
	// Отказ имплантов на глубоком Тлене (docs/02 §73).
	return Taint >= 75 ? 0.5f : 1.0f;
}

void UHoeTaintComponent::OnRep_Taint()
{
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен (реплика): %d/100"), Taint);
}
