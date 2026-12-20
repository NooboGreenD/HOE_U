#pragma once

#include "GameFramework/Actor.h"
#include "HoeBotSwarm.generated.h"

class AHoeZoneBot;

/** Рой ботов (спринт 7): спавн N ботов кругом вокруг себя (сервер). */
UCLASS()
class HOE_API AHoeBotSwarm : public AActor
{
	GENERATED_BODY()

public:
	AHoeBotSwarm();

	/** Переопределить размер роя (0 = взять ZoneBotCount) — стресс-тест ставит множитель. */
	void SetSpawnCountOverride(int32 Count) { SpawnCountOverride = Count; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** 0 = взять ZoneBotCount из тьюнов; >0 — явный размер (стресс-тест). */
	UPROPERTY(EditDefaultsOnly, Category = "HOE|Zones")
	int32 SpawnCountOverride = 0;

private:
	TArray<TWeakObjectPtr<AHoeZoneBot>> SpawnedBots;
};
