#pragma once

#include "GameFramework/Actor.h"
#include "HoeStressTest.generated.h"

class USceneComponent;

/**
 * Стресс-тест масштаба 60 игроков (спринт 9): пара зон + рой ботов
 * ZoneBotCount * StressBotMultiplier (кап StressMaxBots). Каналы/трафик
 * логирует подсистема зон; протокол сравнения с Iris — QUICKSTART_IRIS.
 */
UCLASS()
class HOE_API AHoeStressTest : public AActor
{
	GENERATED_BODY()

public:
	AHoeStressTest();

protected:
	virtual void BeginPlay() override;

	/** Рут обязателен для реплицируемого актора (IsNetRelevantFor). */
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<USceneComponent> Root;
};
