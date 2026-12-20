#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeResourceNode.generated.h"

class UStaticMeshComponent;

/**
 * Ресурсная нода (спринт 8): удар оружием или E — выдать ресурс атакующему.
 * Заряды ограничены: после истощения нода исчезает («мир живёт без игрока»).
 */
UCLASS()
class HOE_API AHoeResourceNode : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeResourceNode();

	void OnWeaponHit(APawn* InstigatorPawn);

	virtual void Interact(APawn* Interactor) override;

	/** Имя ресурса для фидбека (Латунь/Жила). */
	FString GetResourceDisplayName() const;
	FName GetResourceId() const { return ResourceId; }

	/** Истощённая нода не исчезает, а прячется и снова полна через столько секунд (лом у депо подвозят). 0: исчезает. */
	void SetRefillSeconds(float InSeconds) { RefillSeconds = FMath::Max(0.0f, InSeconds); }

protected:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(EditDefaultsOnly, Category = "HOE|Craft")
	FName ResourceId = TEXT("BrassScrap");

	UPROPERTY(EditDefaultsOnly, Category = "HOE|Craft")
	int32 Charges = 5;

private:
	void Refill();

	float RefillSeconds = 0.0f;
	int32 FullCharges = 0;
	FTimerHandle RefillTimer;
};
