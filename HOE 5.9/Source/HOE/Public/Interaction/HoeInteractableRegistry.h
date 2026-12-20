#pragma once

#include "Subsystems/WorldSubsystem.h"
#include "HoeInteractableRegistry.generated.h"

class AHoeInteractable;

/**
 * Реестр интерактивов мира (docs/04 §3.7, docs/05 §4): сервер-авторитетная
 * заготовка. Бюджет зоны: активных физических интерактивов <= 24 — превышение
 * логируется предупреждением (docs/06 §6).
 */
UCLASS()
class HOE_API UHoeInteractableRegistry : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	void Register(AHoeInteractable* Interactable);
	void Unregister(AHoeInteractable* Interactable);

	/** Ближайший активный интерактив в радиусе (прототип: без конуса взгляда). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Interaction")
	AHoeInteractable* FindNearest(const FVector& From, float MaxDistanceCm) const;

	/** Все активные интерактивы (резонанс-погода: массовые эффекты по зоне). */
	TArray<AHoeInteractable*> GetAllActive() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Interaction")
	int32 GetActiveCount() const;

private:
	TArray<TWeakObjectPtr<AHoeInteractable>> Entries;
};
