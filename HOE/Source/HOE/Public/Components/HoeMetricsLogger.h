#pragma once

#include "Components/ActorComponent.h"
#include "HoeMetricsLogger.generated.h"

/**
 * Автолог плейтеста (docs/10 §7): TTK, парирования, смерти от стамины.
 * Итог сессии — в Output Log по фильтру LogHoeMetrics (и на экран при выходе).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeMetricsLogger : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeMetricsLogger();

	void LogAttackPerformed(bool bHeavy, int32 Hits);
	void LogParryAttempt(bool bSuccess);
	void LogDeath(float StaminaAtDeath);

private:
	struct FKillRecord
	{
		double StartRealSeconds = 0.0;
		float DamageDealt = 0.0f;
		bool bHeavyKiller = false;
	};

	int32 ParryAttempts = 0;
	int32 ParrySuccesses = 0;
	int32 KillCount = 0;
	int32 DeathsCount = 0;
	int32 DeathsAtZeroStamina = 0;
	double SessionStartRealSeconds = 0.0;

	/** Активный кандидат на килл: урон без паузы > 3 с копится в один килл. */
	FKillRecord PendingKill;
};
