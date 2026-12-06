#include "Components/HoeTaintComponent.h"
#include "Character/HoeCharacter.h"
#include "Settings/HoeCombatSettings.h"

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

int32 UHoeTaintComponent::GetMaxTaint() const
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	return S.bEnforceSliceTaintCap ? FMath::Clamp(S.SliceTaintCap, 25, 100) : 100;
}

void UHoeTaintComponent::AddTaint(int32 Amount)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	const int32 MaxVal = GetMaxTaint();
	Taint = FMath::Clamp(Taint + Amount, 0, MaxVal);
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		OwnerChar->RefreshBodyVisuals();
	}
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен: %d/%d"), Taint, MaxVal);
}

void UHoeTaintComponent::ReduceTaint(int32 Amount)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	const int32 MaxVal = GetMaxTaint();
	Taint = FMath::Clamp(Taint - Amount, 0, MaxVal);
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		OwnerChar->RefreshBodyVisuals();
	}
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен очищен (-%d): %d/%d"), Amount, Taint, MaxVal);
}

void UHoeTaintComponent::SetTaintDirect(int32 NewTaint)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	Taint = FMath::Clamp(NewTaint, 0, GetMaxTaint());
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		OwnerChar->RefreshBodyVisuals();
	}
}

float UHoeTaintComponent::GetDamageMultiplier() const
{
	if (Taint >= 75)
	{
		return 1.25f; // Излом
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
	// Отказ имплантов на глубоком Тлене (docs/02 §73, docs/04 §7).
	return Taint >= 75 ? 0.5f : 1.0f;
}

const TCHAR* UHoeTaintComponent::GetThresholdLabel() const
{
	if (Taint >= 75)
	{
		return TEXT("Излом ×1.25 · реген ×0.5");
	}
	if (Taint >= 50)
	{
		return TEXT("Тлен ×1.15");
	}
	if (Taint >= 25)
	{
		return TEXT("Эхо ×1.10");
	}
	return TEXT("Чист");
}

void UHoeTaintComponent::OnRep_Taint()
{
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		OwnerChar->RefreshBodyVisuals();
	}
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен (реплика): %d/%d"), Taint, GetMaxTaint());
}
