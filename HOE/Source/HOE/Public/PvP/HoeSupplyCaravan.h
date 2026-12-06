#pragma once

#include "CoreMinimal.h"
#include "Interaction/HoeInteractable.h"
#include "HoeSupplyCaravan.generated.h"

class AHoeCharacter;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Паровой фургон-караван снабжения Державы Колёс (docs/04 §9, §10, спринт 21 — F3.3).
 * - [E]: записаться в конвой сопровождения; по прибытии каравана конвой получает +35 колёс (+25% с «Подорожной грамотой»),
 *        +2 латуни, репутацию Державы Колёс (+4) и Вечного Состава (+3).
 * - Тяжёлый удар / выстрел под Пограничным флагом PvP [←]: срыв пломбы Синода и саботаж котла
 *   (+3 живой Жилы, +40 колёс, Резчики +5 / Баронства +3, но Кровяной тариф +35 и гнев Державы/Синода).
 */
UCLASS()
class HOE_API AHoeSupplyCaravan : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeSupplyCaravan();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual void Interact(APawn* Interactor) override;

	/** Удар оружием или пулей по бронефургону (сервер; саботаж пломбы при поднятом флаге PvP). */
	void OnWeaponHit(APawn* AttackerPawn, bool bHeavyOrRifle);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void ApplyGreyboxPalette() override;

private:
	void AdvanceCaravanStep();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Caravan")
	TObjectPtr<UStaticMeshComponent> WagonHullMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Caravan")
	TObjectPtr<UStaticMeshComponent> SteamBoilerMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Caravan")
	TObjectPtr<UStaticMeshComponent> SynodSealMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Caravan")
	TObjectPtr<UPointLightComponent> ConvoyLantern;

	UPROPERTY(Replicated)
	bool bSabotaged = false;

	UPROPERTY(Replicated)
	bool bDelivered = false;

	FVector StartPos = FVector::ZeroVector;
	FVector ForwardDir = FVector::ForwardVector;
	float TravelProgressCm = 0.0f;
	static constexpr float TotalRouteCm = 1800.0f;
	bool bAmbushSpawned = false;

	TArray<TWeakObjectPtr<AHoeCharacter>> EscortRoster;
	FTimerHandle CaravanMoveTimerHandle;
};
