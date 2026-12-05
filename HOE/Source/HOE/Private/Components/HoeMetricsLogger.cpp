#include "Components/HoeMetricsLogger.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Misc/OutputDevice.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeMetrics, Log, All);

UHoeMetricsLogger::UHoeMetricsLogger()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UHoeMetricsLogger::BeginPlay()
{
	Super::BeginPlay();
	SessionStartRealSeconds = FPlatformTime::Seconds();
}

void UHoeMetricsLogger::LogAttackPerformed(bool bHeavy, int32 Hits)
{
	if (!UHoeCombatSettings::Get().bEnableMetricsLog || Hits <= 0)
	{
		return;
	}

	const double Now = FPlatformTime::Seconds();
	const float DamageDealt = Hits * (bHeavy ? UHoeCombatSettings::Get().DamageHeavy : UHoeCombatSettings::Get().DamageLight);

	if (Now - PendingKill.StartRealSeconds > 3.0)
	{
		// Новая атака-кандидат.
		PendingKill = FKillRecord();
		PendingKill.StartRealSeconds = Now;
		PendingKill.DamageDealt = DamageDealt;
		PendingKill.bHeavyKiller = bHeavy;
	}
	else
	{
		PendingKill.DamageDealt += DamageDealt;
	}

	if (PendingKill.DamageDealt >= UHoeCombatSettings::Get().HealthMax)
	{
		++KillCount;
		const float Ttk = static_cast<float>(Now - PendingKill.StartRealSeconds);
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Килл #%d: TTK %.1f с (%s)"), KillCount, Ttk, PendingKill.bHeavyKiller ? TEXT("тяжёлый") : TEXT("лёгкий"));
		PendingKill = FKillRecord();
	}
}

void UHoeMetricsLogger::LogParryAttempt(bool bSuccess)
{
	++ParryAttempts;
	if (bSuccess)
	{
		++ParrySuccesses;
	}
	UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Парирование: %d/%d (%.0f%%)"), ParrySuccesses, ParryAttempts,
		ParryAttempts > 0 ? 100.0f * ParrySuccesses / ParryAttempts : 0.0f);
}

void UHoeMetricsLogger::LogDeath(float StaminaAtDeath)
{
	++DeathsCount;
	if (StaminaAtDeath < 1.0f)
	{
		++DeathsAtZeroStamina;
	}
	UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Смерть #%d (стамина %.0f); всего смертей на нулевой стамине: %d/%d | скрафчено %d (имплантов %d)"),
		DeathsCount, StaminaAtDeath, DeathsAtZeroStamina, DeathsCount, CraftedItemsCount, CraftedImplantsCount);

	const float ParryRate = ParryAttempts > 0 ? 100.0f * ParrySuccesses / ParryAttempts : 0.0f;
	AHoeCharacter::NotifyActorToast(
		GetOwner(),
		120,
		8.0f,
		FColor::White,
		FString::Printf(TEXT("Сессия: киллов %d | парирования %.0f%% (%d/%d) | смертей %d (нулевая стамина %d) | крафт %d (имплантов %d)"),
			KillCount, ParryRate, ParrySuccesses, ParryAttempts, DeathsCount, DeathsAtZeroStamina, CraftedItemsCount, CraftedImplantsCount));
}

void UHoeMetricsLogger::LogItemCrafted(FName ItemId, const FString& DisplayName, bool bImplant, int32 EquippedImplants, int32 TotalVeinWeight)
{
	++CraftedItemsCount;
	if (bImplant)
	{
		++CraftedImplantsCount;
	}

	if (!UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		return;
	}

	const int32 MaxWeight = UHoeCombatSettings::Get().MaxVeinWeight;
	UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Крафт #%d (%s): %s [%s] | имплантов в теле: %d/8 (вес жилы %d/%d)"),
		CraftedItemsCount,
		bImplant ? TEXT("имплант") : TEXT("ремесло"),
		*DisplayName,
		*ItemId.ToString(),
		EquippedImplants,
		TotalVeinWeight,
		MaxWeight);

	if (EquippedImplants >= 3 && !bSliceImplantKpiReached)
	{
		bSliceImplantKpiReached = true;
		const double ElapsedMin = SessionStartRealSeconds > 0.0
			? FMath::Max(0.0, (FPlatformTime::Seconds() - SessionStartRealSeconds) / 60.0)
			: 0.0;

		UE_LOG(LogHoeMetrics, Log,
			TEXT("[METRIC] KPI СЛАЙСА ВЫПОЛНЕН (docs/07 §3): установлено %d импланта за %.1f мин сессии (вес жилы %d/%d)!"),
			EquippedImplants, ElapsedMin, TotalVeinWeight, MaxWeight);

		AHoeCharacter::NotifyActorToast(
			GetOwner(),
			168,
			6.0f,
			FColor::Yellow,
			FString::Printf(TEXT("[KPI СЛАЙСА] Вживлено %d импланта за %.1f мин (вес жилы %d/%d)!"),
				EquippedImplants, ElapsedMin, TotalVeinWeight, MaxWeight));
	}
}

void UHoeMetricsLogger::LogEconomyEvent(const TCHAR* EventKind, int32 WheelsDelta)
{
	++EconomyEventsCount;
	if (!UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		return;
	}

	UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Экономика #%d (%s): дельта колёс %+d"),
		EconomyEventsCount, EventKind ? EventKind : TEXT("OP"), WheelsDelta);
}
