#pragma once

#include "Components/ActorComponent.h"
#include "HoeMetricsLogger.generated.h"

/**
 * Автолог плейтеста, закрытого теста (100 игроков) и сводки KPI гейта G2
 * (docs/10 §7, docs/07 §3/§8, docs/14 E8 — спринт 15):
 * - когорта тестеров и D1 retention (Saved/PlaytestMetrics/tester_cohort.json);
 * - медианная длительность сессии (цель ≥ 50 мин);
 * - KPI имплантов «≥ 3 импланта за ≤ 3 ч» (цель ≥ 40% когорты);
 * - медианный TTK (3.5–5.0 с), парирование (≥ 40%), доля смертей на нулевой стамине (≤ 15%);
 * - воронка слайса (контракты Collect/Kill/Explore, вехи Чутья, 6 Явлений, рейсы Состава, экономика);
 * - замер FPS без накладных расходов stat + трекер баг-меток закрытого теста (< 5 крит-багов/нед);
 * - экспорт JSON-отчёта сессии (по клавише [.] и автоматически при выходе из PIE).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeMetricsLogger : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeMetricsLogger();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// --- Боевые метрики (F1/G2, docs/10 §7) ---
	void LogAttackPerformed(bool bHeavy, int32 Hits);
	void LogEnemyKilled(float ActualTtkSeconds);
	void LogParryAttempt(bool bSuccess);
	void LogDeath(float StaminaAtDeath);

	// --- Прогрессия и контентные контуры слайса (F2/G2, эпики E1-E7) ---
	void LogItemCrafted(FName ItemId, const FString& DisplayName, bool bImplant, int32 EquippedImplants, int32 TotalVeinWeight);
	void LogEconomyEvent(const TCHAR* EventKind, int32 WheelsDelta);
	void LogContractCompleted(uint8 ContractTypeRaw, FName FactionId, int32 RepGain, int32 NewStepIndex);
	void LogBeaconSurveyed(FName LandmarkTag);
	void LogManifestationResolved(const TCHAR* ManifestationName, bool bPrimaryResolver);
	void LogTrainBoarded();

	// --- Инструменты закрытого теста и G2-сводки (спринт 15, эпик E8) ---
	/** Поставить диагностическую баг-метку в Saved/PlaytestMetrics/bug_reports.jsonl (клавиша [/]). */
	FString FilePlaytestBugMarker(const FString& OptionalNote = FString());

	/** Сформировать, сохранить на диск и показать игроку сводку KPI гейта G2 (клавиша [.] или EndPlay). */
	FString ExportSessionReportJson(const TCHAR* TriggerReason, bool bNotifyPlayerToast);

	/** Компактная строка статуса G2 для локального Canvas-HUD. */
	FString BuildG2HudLine() const;

	/** Синхронизировать пиковое число имплантов при загрузке/сбросе снапшота Persistence (сервер). */
	void SyncRestoredProgression(int32 EquippedImplants);

	// --- Геттеры ---
	int32 GetCraftedItemsCount() const { return CraftedItemsCount; }
	int32 GetCraftedImplantsCount() const { return CraftedImplantsCount; }
	int32 GetEconomyEventsCount() const { return EconomyEventsCount; }
	int32 GetContractsCompletedCount() const { return ContractsCompletedCount; }
	int32 GetManifestationsResolvedCount() const { return ManifestationsResolvedCount; }
	int32 GetBugMarkersCount() const { return BugMarkersCount; }
	bool IsSliceImplantKpiReached() const { return bSliceImplantKpiReached; }
	float GetSessionMinutes() const;
	float GetMedianTtkSeconds() const;
	float GetParrySuccessPct() const;
	float GetZeroStaminaDeathPct() const;
	float GetAverageFps() const;
	float GetMinFps() const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void SamplePerformanceTick();
	void LoadOrInitCohortProfile();
	void UpdateCohortProfileOnExport(double SessionMinutes);
	FString ResolveTesterSlug() const;

	// --- Реплицируемые счётчики для локального Canvas-HUD на клиентах ---
	UPROPERTY(Replicated)
	int32 CraftedItemsCount = 0;

	UPROPERTY(Replicated)
	int32 CraftedImplantsCount = 0;

	UPROPERTY(Replicated)
	int32 PeakEquippedImplants = 0;

	UPROPERTY(Replicated)
	int32 EconomyEventsCount = 0;

	UPROPERTY(Replicated)
	int32 ContractsCompletedCount = 0;

	UPROPERTY(Replicated)
	int32 ManifestationsResolvedCount = 0;

	UPROPERTY(Replicated)
	int32 TrainBoardingsCount = 0;

	UPROPERTY(Replicated)
	int32 BugMarkersCount = 0;

	UPROPERTY(Replicated)
	bool bSliceImplantKpiReached = false;

	UPROPERTY(Replicated)
	bool bCohortD1Retained = false;

	UPROPERTY(Replicated)
	int32 TotalCohortSessions = 1;

	UPROPERTY(Replicated)
	float LastSampledFps = 0.0f;

	// --- Детальная серверная аналитика сессии ---
	int32 TotalAttackSwings = 0;
	int32 TotalAttackHits = 0;
	int32 ParryAttempts = 0;
	int32 ParrySuccesses = 0;
	int32 KillCount = 0;
	int32 DeathsCount = 0;
	int32 DeathsAtZeroStamina = 0;
	int32 PeakVeinWeight = 0;
	int32 CollectContractsCount = 0;
	int32 KillContractsCount = 0;
	int32 ExploreContractsCount = 0;
	int32 PeakFactionStep = 12;
	int32 SurveyBeaconsCount = 0;
	int32 TotalWheelsVolume = 0;
	int32 TotalWheelsGenerated = 0;
	int32 TotalWheelsSunk = 0;
	int32 VisitedBiomesMask = 1;

	double SessionStartRealSeconds = 0.0;
	double ImplantKpiReachedMinutes = -1.0;

	FString TesterUuid;
	FString FirstSeenUtcDate;
	double CohortMedianSessionMinutes = 0.0;
	bool bCohortSessionRecorded = false;

	TArray<float> TtkSamples;
	TArray<float> FpsSamples;

	double LastPerfSampleRealTime = 0.0;
	uint64 LastPerfSampleFrame = 0;
	FTimerHandle PerfSampleTimerHandle;
};
