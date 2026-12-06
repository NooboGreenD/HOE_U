#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "HoeResonanceToolComponent.generated.h"

/**
 * Четыре физических Резонанс-инструмента без магических кулдаунов (спринт 19, фаза F3.1 — docs/04 §2.4, §3.5):
 * работают на шкале Нагрева контура (0..100%) и риске резонансного отказа при перегреве.
 */
UENUM(BlueprintType)
enum class EHoeResonanceToolType : uint8
{
	PullHook      UMETA(DisplayName = "Тяга (рывок-крюк)"),
	ShieldMemory  UMETA(DisplayName = "Память щита (зеркало удара)"),
	VeinSense     UMETA(DisplayName = "Чутьё (радар жил и следов)"),
	FrostPatch    UMETA(DisplayName = "Стынь (мороз-сочень)")
};

UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeResonanceToolComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeResonanceToolComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Переключить активный инструмент [=] (клиент -> сервер). */
	void CycleActiveTool();

	/** Активировать выбранный инструмент [СКМ / -] (клиент -> сервер). */
	void TryUseActiveTool();

	/** Поглотить входящий удар «Памятью щита» и зеркально вернуть волну (сервер; true = удар поглощён). */
	bool TryAbsorbWithShieldMemory(const FVector& FromDirection, float IncomingDamage);

	/** Принудительный сброс части нагрева (например, стоя на мороз-сочне «Стынь»). */
	void VentHeat(float AmountPct);

	EHoeResonanceToolType GetActiveTool() const { return ActiveTool; }
	float GetHeatPct() const { return HeatPct; }
	bool IsOverheated() const { return bOverheated; }
	bool IsShieldMemoryArmed() const { return bShieldMemoryArmed; }

	void RestoreSelectedTool(EHoeResonanceToolType InTool);

	static const TCHAR* GetToolDisplayName(EHoeResonanceToolType Tool);

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION(Server, Reliable)
	void ServerCycleActiveTool();

	UFUNCTION(Server, Reliable)
	void ServerUseActiveTool(FVector ViewOrigin, FVector ViewDir);

	void ExecutePullHook(const FVector& ViewOrigin, const FVector& ViewDir);
	void ExecuteShieldMemory();
	void ExecuteVeinSense();
	void ExecuteFrostPatch(const FVector& ViewOrigin, const FVector& ViewDir);

	void AddHeat(float DeltaPct);
	void CoolTick();
	void ExpireShieldMemory();

	UPROPERTY(Replicated)
	EHoeResonanceToolType ActiveTool = EHoeResonanceToolType::PullHook;

	UPROPERTY(Replicated)
	float HeatPct = 0.0f;

	UPROPERTY(Replicated)
	bool bOverheated = false;

	UPROPERTY(Replicated)
	bool bShieldMemoryArmed = false;

	FTimerHandle CoolingTimerHandle;
	FTimerHandle ShieldMemoryTimerHandle;
};
