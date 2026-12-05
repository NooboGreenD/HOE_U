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

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	TArray<TWeakObjectPtr<AHoeZoneBot>> SpawnedBots;
};
