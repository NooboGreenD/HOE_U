#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeCraftingBench.generated.h"

class UStaticMeshComponent;

/**
 * Верстак крафта (спринт 8, серый бокс): E — попытка крафта RecipeId
 * из инвентаря интерактора (списание ресурсов + Тлен за ритуал).
 */
UCLASS()
class HOE_API AHoeCraftingBench : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeCraftingBench();

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(EditDefaultsOnly, Category = "HOE|Craft")
	FName RecipeId = TEXT("BrassRivets");
};
