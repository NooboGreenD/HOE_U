#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeCraftingBench.generated.h"

class UStaticMeshComponent;

/**
 * Верстак крафта и хирургической прошивки (спринты 8, 12 — эпик E5):
 * E — крафтит выбранный чертёж игрока из UHoeInventoryComponent (переключение Z/R по 60 предметам / 20 имплантам),
 * либо фиксированный RecipeId при включённом bUseFixedRecipeOverride.
 */
UCLASS()
class HOE_API AHoeCraftingBench : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeCraftingBench();

	virtual void Interact(APawn* Interactor) override;

	/** Верстак делает одну заданную вещь, выбирать на нём нечего. */
	bool HasFixedRecipe() const { return bUseFixedRecipeOverride; }

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> AnvilTopMesh;

	/** Если включено в деталях актора, верстак жёстко крафтит RecipeId вместо выбранного игроком чертежа (Z/R). */
	UPROPERTY(EditAnywhere, Category = "HOE|Craft")
	bool bUseFixedRecipeOverride = false;

	UPROPERTY(EditAnywhere, Category = "HOE|Craft", meta = (EditCondition = "bUseFixedRecipeOverride"))
	FName RecipeId = TEXT("BrassRivets");
};
