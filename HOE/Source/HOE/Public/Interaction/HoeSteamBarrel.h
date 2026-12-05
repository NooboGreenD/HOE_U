#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeSteamBarrel.generated.h"

class UStaticMeshComponent;
class USphereComponent;

/**
 * Паровая бочка (docs/10 §5): взрыв от удара оружием или Interact.
 * Радиус 4 м, 80 урона, цепные взрывы соседних бочек.
 */
UCLASS()
class HOE_API AHoeSteamBarrel : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeSteamBarrel();

	/** Вызывается боевой свипой игрока (сбить котёл). */
	void OnWeaponHit(APawn* InstigatorPawn);

	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

protected:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<USphereComponent> BlastSphere;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

private:
	void Explode(APawn* TriggerPawn);
	void ExplodeChainDelayed();
	void Detonate();

	bool bExploded = false;
	FTimerHandle ChainTimerHandle;
};
