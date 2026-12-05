#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeStationSignal.generated.h"

class AHoeTrainSegment;
class UStaticMeshComponent;

/**
 * Семафор-колокол на перроне станции «Бор-Пассаж» (docs/13 §5).
 * E: отправляет состав в рейс по ветке Пепельного бора либо подаёт сигнал остановки/возврата.
 */
UCLASS()
class HOE_API AHoeStationSignal : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeStationSignal();

	void SetTrainSegment(AHoeTrainSegment* InTrain);

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> PostMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> ArmMesh;

	TWeakObjectPtr<AHoeTrainSegment> TrainSegment;
};
