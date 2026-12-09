#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeVeinCut.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Срез живой жилы у Осколков Засевья (ref-52, docs/06 §3.11, docs/41 §6.7).
 * Жила бьётся: режут, пока она тёмная. Срез по свету даёт меньше, бьёт Тленом и злит жилу: пульс частит, на третий раз она лопается.
 * Каждый срез тратит отметку лицензии Синода (AHoeLicenceDesk). Без неё резать можно, но Синод это запомнит.
 */
UCLASS()
class HOE_API AHoeVeinCut : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeVeinCut();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Яркость жилы 0..1 в этот миг: у сервера и клиентов общая, по серверному времени. */
	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	float GetPulse() const { return PulseAt(0.0); }

	/** Жила тёмная: резать можно. */
	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	bool IsQuiet() const { return GetPulse() < QuietBelow; }

	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	int32 GetCutsLeft() const { return CutsLeft; }

	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	int32 GetAnger() const { return Anger; }

	/** Отметка настоящей лицензии и поддельной: одна на срез. */
	static FName LicenceId() { return TEXT("SynodLicence"); }
	static FName ForgedLicenceId() { return TEXT("ForgedLicence"); }

	static constexpr int32 MaxCuts = 6;
	static constexpr int32 MaxAnger = 3;
	static constexpr float QuietBelow = 0.35f;

protected:
	virtual void BeginPlay() override;

private:
	double PulseAt(double SecondsAgo) const;
	void Regrow();

	UPROPERTY(Replicated)
	int32 CutsLeft = MaxCuts;

	UPROPERTY(Replicated)
	int32 Anger = 0;

	/** Невидимое тело жилы: коллизия и грейбокс. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Vein")
	TObjectPtr<UStaticMeshComponent> VeinBody;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Vein")
	TObjectPtr<UPointLightComponent> PulseLight;

	/** Светящаяся сердцевина: видна, пока резать нельзя. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Core;

	FTimerHandle RegrowTimer;
};
