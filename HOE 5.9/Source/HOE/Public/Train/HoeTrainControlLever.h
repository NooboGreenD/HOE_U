#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeTrainControlLever.generated.h"

class AHoeTrainSegment;
class UStaticMeshComponent;

/**
 * Пост хода и барометр Резонанса Дара Межевого в головном вагоне (docs/04 §8, docs/11 §5).
 * E: считывает барометр Резонанса зоны (Покой/Тревога/Явь) и переключает ход состава
 * (отправление с игроком на борту / стоп-кран для высадки в подзоне / возврат к «Бор-Пассаж»).
 */
UCLASS()
class HOE_API AHoeTrainControlLever : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeTrainControlLever();

	void SetTrainSegment(AHoeTrainSegment* InTrain);

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> PedestalMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> ColumnMesh;

	TWeakObjectPtr<AHoeTrainSegment> TrainSegment;
};
