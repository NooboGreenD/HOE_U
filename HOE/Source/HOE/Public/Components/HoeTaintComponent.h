#pragma once

#include "Components/ActorComponent.h"
#include "HoeTaintComponent.generated.h"

/**
 * Тлен-шкала (docs/02 §66, docs/12): коррупция резонансом, влияет на билд.
 * Пороги прототипа: >=25 «Эхо» +10% урона; >=50 «Тлен» +15% урона;
 * >=75 «излом» +25% урона, но реген стамины -50% (отказ имплантов).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeTaintComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeTaintComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(BlueprintPure, Category = "HOE|Taint")
	int32 GetTaint() const { return Taint; }

	/** Прирост Тлена (сервер; кап 100). */
	void AddTaint(int32 Amount);

	/** Снятие Тлена (лазарет поезда: обряд Отца Меди / Жестянщицы Агры; только сервер). */
	void ReduceTaint(int32 Amount);

	float GetDamageMultiplier() const;
	float GetRegenMultiplier() const;

private:
	UFUNCTION()
	void OnRep_Taint();

	UPROPERTY(ReplicatedUsing = OnRep_Taint)
	int32 Taint = 0;
};
