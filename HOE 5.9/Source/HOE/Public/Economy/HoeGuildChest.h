#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeGuildChest.generated.h"

class UStaticMeshComponent;

/**
 * Сундук-реестр ремесленного Цеха (спринт 13, эпик E7, docs/04 §10-11, docs/07 §3):
 * - если игрок ещё не в цехе: E учреждает «Цех Пепельного Бора» (-20 колёс) или принимает в открытый цех;
 * - режим «Покупка / Выдача»: E забирает выбранный предмет (P) с общего склада цеха;
 * - режим «Выставить / Вложить / Отправить» (H): E кладёт предмет/сырьё (или +10 колёс в казну) на общий склад.
 */
UCLASS()
class HOE_API AHoeGuildChest : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeGuildChest();

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> ChestBaseMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> ChestLidMesh;
};
