#include "Components/HoeMetricsLogger.h"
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
	UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Смерть #%d (стамина %.0f); всего смертей на нулевой стамине: %d/%d"), DeathsCount, StaminaAtDeath, DeathsAtZeroStamina, DeathsCount);

	if (GEngine)
	{
		const float ParryRate = ParryAttempts > 0 ? 100.0f * ParrySuccesses / ParryAttempts : 0.0f;
		GEngine->AddOnScreenDebugMessage(120, 10.0f, FColor::White,
			FString::Printf(TEXT("Сессия: киллов %d | парирования %.0f%% (%d/%d) | смертей %d (из них на нулевой стамине %d)"),
				KillCount, ParryRate, ParrySuccesses, ParryAttempts, DeathsCount, DeathsAtZeroStamina));
	}
}
