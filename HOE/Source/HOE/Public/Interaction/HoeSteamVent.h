#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeSteamVent.generated.h"

class UStaticMeshComponent;

/**
 * Пар-шлюз (docs/10 §5): Interact открывает столб пара на 1.5 с.
 * Урон 15/с в столбе + «слепота» AI (пауза атак врагов в зоне).
 */
UCLASS()
class HOE_API AHoeSteamVent : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeSteamVent();

	virtual void Interact(APawn* Interactor) override;

protected:
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> ValveMesh;

private:
	void OpenVent();
	void CloseVent();
	void SteamTick();

	bool bVentOpen = false;
	FTimerHandle OpenTimerHandle;
	FTimerHandle SteamTickTimerHandle;
};
