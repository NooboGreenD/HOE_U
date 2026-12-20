#pragma once

#include "Components/ActorComponent.h"
#include "HoeTaintComponent.generated.h"

/**
 * Тлен-шкала 0..100 и Путь Эхо (docs/02 §6.6, docs/04 §7, спринты 8, 12, 20 — F3.2):
 * - 25: «Знак Эхо» (×1.10 урон, венозный налёт);
 * - 50: «Тлен» (×1.18 урон, стигма Синода);
 * - 75: «Шёпот жил» (×1.28 урон, реген стамины ×0.65, голос Наследия);
 * - 100: «Эхо-порог» — выбор игрока: Обряд Искупления на святилище Синода [Home/E]
 *        либо обратимая трансформация «Путь Эхо» [↓] (×1.38 урон, родство Резчиков/Эхо-братств, анафема Синода).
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

	UFUNCTION(BlueprintPure, Category = "HOE|Taint")
	int32 GetMaxTaint() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Taint")
	bool IsEchoPathActive() const { return bEchoPathActive; }

	/** Прирост Тлена (сервер; кламп до GetMaxTaint(), уведомления порогов 25/50/75/100). */
	void AddTaint(int32 Amount);

	/** Снятие Тлена (лазарет поезда или святилище Синода; сервер). */
	void ReduceTaint(int32 Amount);

	/** Прямая установка значения Тлена при загрузке снапшота Persistence (сервер). */
	void SetTaintDirect(int32 NewTaint);
	void SetEchoPathDirect(bool bInEcho);

	/** Переключить обратимую трансформацию «Путь Эхо» на пороге 100 [↓] (клиент -> сервер). */
	void RequestToggleEchoPath();

	/** Принудительно снять трансформацию «Путь Эхо» при обряде искупления Синода (сервер). */
	void CleanseEchoPath();

	float GetDamageMultiplier() const;
	float GetRegenMultiplier() const;
	const TCHAR* GetThresholdLabel() const;

private:
	UFUNCTION(Server, Reliable)
	void ServerToggleEchoPath();

	UFUNCTION()
	void OnRep_TaintState();

	UPROPERTY(ReplicatedUsing = OnRep_TaintState)
	int32 Taint = 0;

	UPROPERTY(ReplicatedUsing = OnRep_TaintState)
	bool bEchoPathActive = false;
};
