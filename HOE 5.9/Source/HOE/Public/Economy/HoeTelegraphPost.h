#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeTelegraphPost.generated.h"

class UStaticMeshComponent;

/**
 * Аппарат «Почта-телеграф» станции Бор-Пассаж (спринт 13, эпик E7, docs/04 §11, docs/05 §3):
 * - режим «Покупка / Выдача»: E забирает доставленные депеши, выручку аукциона и рельсовые посылки;
 * - режим «Выставить / Вложить / Отправить» (H): E отправляет посылку по рельсам с реальным временем пути.
 */
UCLASS()
class HOE_API AHoeTelegraphPost : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeTelegraphPost();

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> DeskMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> PoleMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> CrossbarMesh;
};
