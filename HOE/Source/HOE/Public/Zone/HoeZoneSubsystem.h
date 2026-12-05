#pragma once

#include "Engine/World.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoeZoneSubsystem.generated.h"

class AHoeZoneBot;
class AHoeZoneVolume;

/**
 * Подсистема зон (спринт 7, docs/05 §3): трекинг игроков по зонам,
 * лог handoff, бюджет зоны (docs/06 §6: предупреждение > 120 акторов).
 * Серверная логика: таймеры заводятся при регистрации первой зоны.
 */
UCLASS()
class HOE_API UHoeZoneSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	void RegisterZone(AHoeZoneVolume* Zone);
	void UnregisterZone(AHoeZoneVolume* Zone);
	void RegisterBot(AHoeZoneBot* Bot);
	void UnregisterBot(AHoeZoneBot* Bot);

private:
	void EnsureTimers();
	void PollPlayerZones();
	void LogLoadSnapshot();

	/** Индекс контроллера -> имя текущей зоны (NAME_None = вне зон). */
	TMap<int32, FName> PlayerZones;

	TArray<TWeakObjectPtr<AHoeZoneVolume>> Zones;
	TArray<TWeakObjectPtr<AHoeZoneBot>> Bots;

	FTimerHandle PollTimerHandle;
	FTimerHandle LoadTimerHandle;
	bool bTimersRunning = false;

	/** Реальное время и кадр прошлого снапшота — для оценки FPS сервера (спринт 9). */
	double LastSnapshotRealTime = 0.0;
	uint64 LastSnapshotFrame = 0;

	/** Последний счётчик ботов по зоне — edge-trigger дедуп бюджет-предупреждений. */
	TMap<FName, int32> LastBudgetWarnCount;
};
