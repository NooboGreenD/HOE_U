#pragma once

#include "CoreMinimal.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeInteractable.h"
#include "HoeNodeGuardianBoss.generated.h"

class AHoeNodeGuardianBoss;
class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

/**
 * Резонансный пилон-контур «Узла-Хранителя» (спринт 23 — F3.5, docs/12 §2, §5):
 * может быть разомкнут вручную по [E], сорван издалека крюком «Тяга» (18.5 м) или разбит оружием.
 */
UCLASS()
class HOE_API AHoeGuardianConduitPylon : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeGuardianConduitPylon();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	void InitOwnerBoss(AHoeNodeGuardianBoss* InBoss, int32 InPylonIndex);

	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Разомкнуть или реактивировать пилон (сервер). */
	void SeverConduit(APawn* InstigatorPawn, const TCHAR* MethodLabel);
	void ReenergizeConduit();

	bool IsSevered() const { return bSevered; }

protected:
	virtual void BeginPlay() override;
	virtual void ApplyGreyboxPalette() override;

private:
	UFUNCTION()
	void OnRep_Severed();

	void RefreshPylonVisuals();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<USphereComponent> InteractSphere;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UStaticMeshComponent> BasePedestalMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UStaticMeshComponent> BrassCoilMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UStaticMeshComponent> VeinCrystalMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UPointLightComponent> ConduitLight;

	UPROPERTY(ReplicatedUsing = OnRep_Severed)
	bool bSevered = false;

	TWeakObjectPtr<AHoeNodeGuardianBoss> OwnerBoss;
	int32 PylonIndex = 0;
};

/**
 * Кооперативный рейд-флагман Наследия Класса IV — «Узел-Хранитель» (спринт 23 — F3.5, docs/12 §2, §4.6–4.8, §5):
 * - 420 HP, 3 связанных резонансных пилона-контура (`AHoeGuardianConduitPylon`) вокруг арены;
 * - Фаза I («Тройной контур»): пока цел хотя бы 1 пилон, панцирь поглощает 85% прямого урона (×0.15);
 *   пилоны отключаются по [E], крюком «Тяга» или ударами/выстрелами;
 * - Фаза II («Обнажённое Ядро»): все пилоны погашены -> уязвимость Ядра Осколка ×1.65; раз в 9 с Хранитель
 *   копит резонансный выброс (гасится крио-сочнем «Стынь» или паром `SetAttacksPaused`!);
 * - Фаза III («Перегрузка ≤35% HP»): аварийный поджиг 1 пилона и фиолетовый спектр Шва;
 * - Награда выдаётся кооперативно всем резонаторам в радиусе 38 м (живая жила, латунь, 90 колёс, репутация и XP).
 */
UCLASS()
class HOE_API AHoeNodeGuardianBoss : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoeNodeGuardianBoss();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual void SetAttacksPaused(float Seconds) override;
	virtual float ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser) override;
	virtual void GrantBestiaryDrops(APawn* KillerPawn) override;
	virtual void OnShovedByPlayer(APawn* ShoverPawn) override;

	void NotifyConduitStateChanged();
	int32 GetActiveConduitCount() const { return ActiveConduitCount; }
	bool IsShieldedByConduits() const { return ActiveConduitCount > 0; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void HandleDied() override;
	/** Узел-Хранитель привязан к своим пилонам. */
	virtual bool WantsToChase() const override { return false; }
	virtual void AttackCycle() override;
	virtual void ExecuteStrike() override;

private:
	UFUNCTION()
	void OnRep_BossPhaseVisuals();

	void SpawnConduitPylonsServer();
	void CleanupConduitPylons();
	void RecountConduitsServer();
	void RefreshGuardianVisuals();
	void PulseResonanceDischargeServer();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UStaticMeshComponent> BrassContainmentRingMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UStaticMeshComponent> ShoulderCrownMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UStaticMeshComponent> ShardHeartCoreMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Boss")
	TObjectPtr<UPointLightComponent> CorePulseLight;

	UPROPERTY(ReplicatedUsing = OnRep_BossPhaseVisuals)
	int32 ActiveConduitCount = 3;

	UPROPERTY(ReplicatedUsing = OnRep_BossPhaseVisuals)
	bool bOverloadPhase = false;

	bool bOverloadTriggeredServer = false;
	bool bChargingDischarge = false;
	bool bRewardsDistributed = false;

	UPROPERTY()
	TArray<TObjectPtr<AHoeGuardianConduitPylon>> SpawnedPylons;

	FTimerHandle DischargePulseTimerHandle;
};
