#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HoeFrostPatch.generated.h"

class UStaticMeshComponent;

/**
 * Локальный мороз-сочень Резонанс-инструмента «Стынь» (спринт 19, фаза F3.1 — docs/04 §2.4, §3.3).
 * Сковывает цикл атак врагов и фауны в радиусе 320 см, мгновенно гасит клетки огня AHoeFireCell,
 * остужает споры Медведя-грибника и ускоряет сброс перегрева контура у стоящих внутри резонаторов.
 */
UCLASS()
class HOE_API AHoeFrostPatch : public AActor
{
	GENERATED_BODY()

public:
	AHoeFrostPatch();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void FrostPulseTick();

	UPROPERTY(VisibleAnywhere, Category = "HOE|ResonanceTool")
	TObjectPtr<UStaticMeshComponent> FrostDiscMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|ResonanceTool")
	TObjectPtr<UStaticMeshComponent> FrostSpireMesh;

	FTimerHandle FrostTimerHandle;
	static constexpr float RadiusCm = 320.0f;
};
