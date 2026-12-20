#pragma once

#include "Components/ActorComponent.h"
#include "HoeStaminaComponent.generated.h"

class UHoeInventoryComponent;
class UHoeTaintComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FHoeOnStaminaChanged, float, Current, float, Max);

/**
 * Единый ресурс боевых действий (docs/04 §2, docs/10 §2).
 * Регенерация 25/с с задержкой 0.8 с после траты; пауза в блоке.
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeStaminaComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeStaminaComponent();

	UPROPERTY(BlueprintAssignable, Category = "HOE|Stamina")
	FHoeOnStaminaChanged OnStaminaChanged;

	UFUNCTION(BlueprintPure, Category = "HOE|Stamina") float GetCurrent() const { return Current; }
	UFUNCTION(BlueprintPure, Category = "HOE|Stamina") float GetMax() const { return Max; }
	UFUNCTION(BlueprintPure, Category = "HOE|Stamina") bool HasAtLeast(float Amount) const { return Current >= Amount; }

	/** Списать стамину. false — если не хватает (действие отменяется). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Stamina")
	bool TrySpend(float Amount);

	/** Пауза регенерации (блок). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Stamina")
	void SetRegenPaused(bool bPaused);

	/** Полное восстановление стамины (привал/сбитень в вагоне-таверне; только сервер). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Stamina")
	void RestoreFull();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, ReplicatedUsing = OnRep_Current, Category = "HOE|Stamina")
	float Current = 100.0f;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Stamina")
	float Max = 100.0f;

	double LastSpendTime = -1000.0;
	bool bRegenPaused = false;

private:
	/** Клиент: стамина обновилась с сервера. */
	UFUNCTION()
	void OnRep_Current();

	void Broadcast();

	/** Спринт 8: множители билда (Тлен + импланты), кэш с BeginPlay. */
	TWeakObjectPtr<const UHoeTaintComponent> Taint;
	TWeakObjectPtr<const UHoeInventoryComponent> Inventory;
};
