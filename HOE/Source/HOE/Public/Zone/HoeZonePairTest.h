#pragma once

#include "GameFramework/Actor.h"
#include "HoeZonePairTest.generated.h"

/**
 * Тестовая пара зон (спринт 7): спавнит две зоны в линию по форварду —
 * пройти из одной в другую = handoff (сервер).
 */
UCLASS()
class HOE_API AHoeZonePairTest : public AActor
{
	GENERATED_BODY()

public:
	AHoeZonePairTest();

protected:
	virtual void BeginPlay() override;
};
