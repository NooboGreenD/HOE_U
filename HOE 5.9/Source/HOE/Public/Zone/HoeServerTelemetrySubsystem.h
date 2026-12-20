#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoeServerTelemetrySubsystem.generated.h"

/** Один 5-секундный сэмпл телеметрии процесса зоны (Спринт 26, docs/16 §2.2). */
struct FHoeTelemetrySample
{
	double TimeSec = 0.0;
	int32 Frames = 0;
	float AchievedHz = 0.0f;
	float FrameP50Ms = 0.0f;
	float FrameP95Ms = 0.0f;
	float FrameP99Ms = 0.0f;
	float FrameMaxMs = 0.0f;
	int32 Hitches = 0;
	int32 Connections = 0;
	int32 Channels = 0;
	double InKBps = 0.0;
	double OutKBps = 0.0;
	double UsedMemoryMB = 0.0;
};

/**
 * Телеметрия процесса зоны для шард-тестов фазы F4 (Спринт 26 / F4.1, docs/16 §2).
 *
 * - Каждый кадр — реальная длительность кадра; окно 5 с -> сэмпл (кадр p50/p95/p99/max, хитчи > 2x бюджета,
 *   подключения, каналы, трафик драйвера, память, достигнутый тикрейт).
 * - Отчёт: Saved/ShardTelemetry/<session>.json (каждые 30 с, при закрытии мира, по консоли hoe.Shard.Report).
 * - Крэш-фри сессии (вход гейта G4): маркер Saved/ShardTelemetry/sessions/<session>.json,
 *   clean_exit=false на старте мира -> true при штатном закрытии.
 * - Командная строка: -HoeTickHz=30 (бюджет кадра), -HoeTelemetryTag=zoneA (метка), -HoeBots=300 (серверный рой).
 *   -HoeExitAfterMin=N — штатный выход процесса через N минут (только Game-миры, не PIE) для шард-тестов фиксированной длины.
 *   Консоль: hoe.Shard.Report, hoe.Shard.SpawnBots N, CVar hoe.Telemetry.TargetTickHz.
 */
UCLASS()
class HOE_API UHoeServerTelemetrySubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** Записать отчёт телеметрии немедленно. */
	void WriteReport(const TCHAR* Reason);

	/** Серверный рой ботов (AHoeBotSwarm) без хоткея; возвращает запрошенный размер или 0. */
	int32 SpawnServerBots(int32 Count);

	/** Бюджет кадра (мс) из -HoeTickHz / hoe.Telemetry.TargetTickHz. */
	float GetFrameBudgetMs() const;

private:
	void CloseWindow(double NowReal);
	void WriteSessionMarker(bool bCleanExit) const;
	float HistogramPercentileMs(float Percentile) const;
	FString GetTelemetryDir() const;

	bool bStarted = false;
	FString SessionId;
	FString Tag;
	FString Role;
	FString MapName;
	FString StartedUtc;
	int32 Port = 0;
	int32 TargetTickHz = 30;

	double SessionStartReal = 0.0;
	double LastFrameReal = 0.0;
	double WindowStartReal = 0.0;
	double LastReportReal = 0.0;

	TArray<float> WindowFrameMs;
	TArray<FHoeTelemetrySample> Samples;

	/** Гистограмма кадров сессии с шагом 1 мс (последняя корзина = всё, что длиннее). */
	TArray<int32> FrameHistogram;

	int64 TotalFrames = 0;
	int64 TotalHitches = 0;
	float WorstFrameMs = 0.0f;
	int32 PeakConnections = 0;
	double PeakOutKBps = 0.0;
	double PeakMemoryMB = 0.0;
	int32 BotsRequested = 0;
	double ExitAfterSec = 0.0;
	bool bExitRequested = false;
};
