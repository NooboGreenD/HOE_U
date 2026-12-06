#pragma once

#include "Components/ActorComponent.h"
#include "HoeHealthComponent.generated.h"

class AController;
class APawn;
class UDamageType;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FHoeOnHealthChanged, float, Current, float, Max);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FHoeOnDied);

/**
 * Пул здоровья (docs/10 спринт 1): 100 HP, слушает OnTakeAnyDamage владельца.
 * Сеть (спринт 4): урон обрабатывается только на сервере (TakeDamage),
 * Current/bDead реплицируются клиентам; OnDied стреляет только на сервере.
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeHealthComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Health")
	FHoeOnHealthChanged OnHealthChanged;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Health")
	FHoeOnDied OnDied;

	UFUNCTION(BlueprintPure, Category = "HOE|Health") float GetCurrent() const { return Current; }
	UFUNCTION(BlueprintPure, Category = "HOE|Health") float GetMax() const { return Max; }
	UFUNCTION(BlueprintPure, Category = "HOE|Health") bool IsAlive() const { return !bDead && Current > 0.0f; }

	/** Полное восстановление (respawn игрока; только сервер). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Health")
	void ResetHealth();

	/** Задать индивидуальный максимум HP существа бестиария и заполнить пул (сервер). */
	void SetCustomMaxHealth(float NewMax);

	/** Выставить текущее HP без сброса состояния нокдауна (для Паломника-Эхо, сервер). */
	void RestoreCurrentHealth(float NewCurrent);

	/** Запомнить последнего игрока-атакующего (в т.ч. при толчке G к обрыва/огню для Kill-контрактов). */
	void RecordAttacker(APawn* AttackerPawn);

	APawn* GetLastAttackerPawn() const { return LastAttackerPawn.Get(); }

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void HandleAnyDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser);

	/** Клиент: HP обновилось с сервера. */
	UFUNCTION()
	void OnRep_Current();

	void Broadcast();

	UPROPERTY(ReplicatedUsing = OnRep_Current)
	float Current = 100.0f;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Health")
	float Max = 100.0f;

	UPROPERTY(Replicated)
	bool bDead = false;

	TWeakObjectPtr<APawn> LastAttackerPawn;
	double FirstHitRealTime = 0.0;
};
