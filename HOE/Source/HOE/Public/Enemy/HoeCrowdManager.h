#pragma once

#include "GameFramework/Actor.h"
#include "HoeCrowdManager.generated.h"

class AHoeWalkerEnemy;

/**
 * Crowd ×6 (docs/10 §6): токены — максимум 3 атакующих одновременно.
 * Остальные маневрируют на орбите (проверка читаемости толпы).
 */
UCLASS()
class HOE_API AHoeCrowdManager : public AActor
{
	GENERATED_BODY()

public:
	AHoeCrowdManager();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void TickCrowd();

	/** Радиус орбиты маневрирования (см). */
	float OrbitRadiusCm = 450.0f;

	TArray<TObjectPtr<AHoeWalkerEnemy>> Members;
	FTimerHandle TickTimerHandle;
};
