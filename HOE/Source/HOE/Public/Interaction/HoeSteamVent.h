#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeSteamVent.generated.h"

class UStaticMeshComponent;
class UHoeSmokeTrailComponent;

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

	/** Пауза между поворотом клапана и ударом пара: успеть отойти (задание «Пар не ждёт»). 0: пар сразу. */
	void SetWarmup(float InSeconds) { WarmupSeconds = FMath::Max(0.0f, InSeconds); }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> ValveMesh;

	/** Белый пар над клапаном, только на экране. */
	UPROPERTY(Transient)
	TObjectPtr<UHoeSmokeTrailComponent> Steam;

private:
	void OpenVent();
	void CloseVent();
	void SteamTick();

	UFUNCTION(NetMulticast, Unreliable)
	void MulticastSteam(bool bOn);

	bool bVentOpen = false;
	float WarmupSeconds = 0.0f;
	FTimerHandle OpenTimerHandle;
	FTimerHandle SteamTickTimerHandle;
};
