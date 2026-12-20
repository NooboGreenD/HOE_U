#pragma once

#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeInteractable.h"
#include "HoeEchoPilgrim.generated.h"

class AHoeEchoPilgrim;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Полевой интерактив обряда пощады над поверженным Паломником-Эхо (спринт 17, docs/12 §4.1, §5).
 * Спавнится в момент нокдауна паломника и позволяет игроку по [E] упокоить и освободить носителя
 * вместо добивания сталью («Тлен от убийства vs пощада»).
 */
UCLASS()
class HOE_API AHoeEchoMercyInteractable : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeEchoMercyInteractable();

	void SetOwnerPilgrim(AHoeEchoPilgrim* InPilgrim) { OwnerPilgrim = InPilgrim; }
	virtual void Interact(APawn* Interactor) override;

protected:
	virtual void ApplyGreyboxPalette() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> SealMesh;

	TWeakObjectPtr<AHoeEchoPilgrim> OwnerPilgrim;
};

/**
 * Паломник-Эхо (спринт 17, docs/12 §2, §4.1, §4.7, §5: Класс угрозы III — люди-в-резонансе).
 * Канон: «бывший человек; носит обет; повторяет жест | реликвия обета; Тлен от убийства vs пощада».
 * - Носит тёплый обетный фонарь и холодный резонансный ошейник;
 * - Первый летальный удар переводит Паломника на колени (`bKnockedDown = true`, 16 с) и открывает
 *   полевой обряд пощады `[E]`: Жестянщики +4 реп, Тлен -4, +15 колёс и мирный зачёт контракта!
 * - Повторный удар по коленопреклонённому Паломнику добивает его и накладывает Тлен +2 (`UHoeHealthComponent`).
 */
UCLASS()
class HOE_API AHoeEchoPilgrim : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoeEchoPilgrim();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual bool InterceptLethalBlow(APawn* AttackerPawn) override;
	virtual void GrantBestiaryDrops(APawn* KillerPawn) override;

	/** Сервер: провести обряд пощады над поверженным Паломником-Эхо по клавише [E]. */
	void PerformMercyRite(APawn* SaviorPawn);

	bool IsKnockedDown() const { return bKnockedDown; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void HandleDied() override;
	virtual bool WantsToChase() const override { return !bKnockedDown; }
	virtual void AttackCycle() override;

private:
	UFUNCTION()
	void OnRep_KnockedDown();

	void RefreshPilgrimPosture();
	void ExpireKnockdownWindow();
	void CleanupMercyInteractable();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> CollarMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> LanternMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UPointLightComponent> LanternLight;

	UPROPERTY(ReplicatedUsing = OnRep_KnockedDown)
	bool bKnockedDown = false;

	UPROPERTY(Transient)
	TObjectPtr<AHoeEchoMercyInteractable> MercyInteractable;

	FTimerHandle KnockdownTimerHandle;
};
