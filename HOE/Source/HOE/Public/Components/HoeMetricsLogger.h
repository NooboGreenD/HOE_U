#pragma once

#include "Components/ActorComponent.h"
#include "HoeMetricsLogger.generated.h"

/**
 * Автолог плейтеста и KPI вертикал-слайса (docs/10 §7, docs/07 §3, docs/14 E8):
 * TTK, парирования, смерти от стамины, крафт предметов и KPI «≥3 импланта за сессию».
 * Итог сессии — в Output Log по фильтру LogHoeMetrics.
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

	/** Метрика крафта и KPI слайса (docs/07 §3: «40% игроков ≥ 3 импланта за 3 ч»). */
	void LogItemCrafted(FName ItemId, const FString& DisplayName, bool bImplant, int32 EquippedImplants, int32 TotalVeinWeight);

	/** Метрика экономических операций слайса (аукцион, цех, почта-телеграф, спринт 13). */
	void LogEconomyEvent(const TCHAR* EventKind, int32 WheelsDelta);

	int32 GetCraftedItemsCount() const { return CraftedItemsCount; }
	int32 GetCraftedImplantsCount() const { return CraftedImplantsCount; }
	int32 GetEconomyEventsCount() const { return EconomyEventsCount; }
	bool IsSliceImplantKpiReached() const { return bSliceImplantKpiReached; }

protected:
	virtual void BeginPlay() override;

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
	int32 CraftedItemsCount = 0;
	int32 CraftedImplantsCount = 0;
	int32 EconomyEventsCount = 0;
	bool bSliceImplantKpiReached = false;
	double SessionStartRealSeconds = 0.0;

	/** Активный кандидат на килл: урон без паузы > 3 с копится в один килл. */
	FKillRecord PendingKill;
};
