#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeAuctionKiosk.generated.h"

class UStaticMeshComponent;

/**
 * Провинциальная биржевая конторка аукциона «Пепельный бор» (спринт 13, эпик E7, docs/04 §9):
 * - режим «Покупка / Выдача» (по умолчанию): E покупает выбранный лот (P) за колёсы (или снимает свой лот);
 * - режим «Выставить / Вложить / Отправить» (H): E выставляет предмет/сырьё игрока на торги региона.
 */
UCLASS()
class HOE_API AHoeAuctionKiosk : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeAuctionKiosk();

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> CounterMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BoardMesh;
};
