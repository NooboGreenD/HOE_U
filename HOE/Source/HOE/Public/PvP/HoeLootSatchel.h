#pragma once

#include "CoreMinimal.h"
#include "Components/HoeInventoryComponent.h"
#include "Interaction/HoeInteractable.h"
#include "HoeLootSatchel.generated.h"

class UStaticMeshComponent;

/**
 * Походный тюк погибшего резонатора (docs/04 §4, §10, спринт 21 — F3.3).
 * В Риск-зоне «Шов» выпадает со всей добычей и предметами, кроме имплантов в теле и 1 защищённого «Узла»;
 * вне Шва без страховки роняет часть сырой руды/жилы (разрыв сумки). Подбирается клавишей [E].
 */
UCLASS()
class HOE_API AHoeLootSatchel : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeLootSatchel();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	void InitializeDroppedLoot(
		const FString& InOwnerCallsign,
		const TArray<FHoeItemStack>& InStacks,
		int32 InDroppedWheels,
		bool bInSeamFullLoot,
		const TArray<FHoeGear>& InGear = TArray<FHoeGear>());

	virtual void Interact(APawn* Interactor) override;

protected:
	virtual void ApplyGreyboxPalette() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|PvP")
	TObjectPtr<UStaticMeshComponent> SatchelBagMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|PvP")
	TObjectPtr<UStaticMeshComponent> BrassClaspMesh;

	UPROPERTY(Replicated)
	FString OwnerCallsign;

	UPROPERTY(Replicated)
	TArray<FHoeItemStack> DroppedStacks;

	/** Экипировка со своим износом. */
	UPROPERTY(Replicated)
	TArray<FHoeGear> DroppedGear;

	UPROPERTY(Replicated)
	int32 DroppedWheels = 0;

	UPROPERTY(Replicated)
	bool bSeamFullLoot = false;
};
