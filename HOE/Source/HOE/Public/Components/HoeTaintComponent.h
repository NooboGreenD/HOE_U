#pragma once

#include "Components/ActorComponent.h"
#include "HoeTaintComponent.generated.h"

/**
 * Тлен-шкала (docs/02 §66, docs/04 §7, docs/07 §3): коррупция резонансом, влияет на билд.
 * В вертикал-слайсе «Пепельный бор» активен кап SliceTaintCap = 50 (два порога: >=25 «Эхо» +10% урона,
 * >=50 «Тлен» +15% урона + отторжение новых тлен-имплантов до очистки в лазарете Вагона 3).
 * Полный контур (при bEnforceSliceTaintCap = false): >=75 «Излом» +25% урона, реген стамины -50%.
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

	/** Верхний предел Тлена текущего режима (50 в слайсе F2 по умолчанию, либо 100 в полном режиме). */
	UFUNCTION(BlueprintPure, Category = "HOE|Taint")
	int32 GetMaxTaint() const;

	/** Прирост Тлена (сервер; кламп до GetMaxTaint()). */
	void AddTaint(int32 Amount);

	/** Снятие Тлена (лазарет поезда: обряд Отца Меди / Жестянщицы Агры; только сервер). */
	void ReduceTaint(int32 Amount);

	/** Прямая установка значения Тлена при загрузке снапшота Persistence (только сервер). */
	void SetTaintDirect(int32 NewTaint);

	float GetDamageMultiplier() const;
	float GetRegenMultiplier() const;
	const TCHAR* GetThresholdLabel() const;

private:
	UFUNCTION()
	void OnRep_Taint();

	UPROPERTY(ReplicatedUsing = OnRep_Taint)
	int32 Taint = 0;
};
