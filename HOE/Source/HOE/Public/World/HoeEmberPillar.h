#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeEmberPillar.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Огонь-молельня кольца Капища Углей (docs/17 §2.2, docs/41 §6.6).
 * Пока огонь горит, вокруг него держится Покой, что бы ни творилось в зоне. Огонь прогорает, в Тревогу и Явь быстрее.
 * E: поставить свечу Синода (AHoeCandleStall). Когда горят все огни, Покой накрывает и озеро внутри кольца.
 */
UCLASS()
class HOE_API AHoeEmberPillar : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeEmberPillar();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Interact(APawn* Interactor) override;

	UFUNCTION(BlueprintPure, Category = "HOE|Ember")
	bool IsLit() const { return FuelPct > 0; }

	UFUNCTION(BlueprintPure, Category = "HOE|Ember")
	int32 GetFuelPct() const { return FuelPct; }

	/** Сервер: задать запас огня, 0 гасит. Нужна событиям и проверкам. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Ember")
	void SetFuelPct(int32 NewPct);

	/** Держит ли какой-нибудь огонь Покой в этой точке. */
	UFUNCTION(BlueprintPure, Category = "HOE|Ember")
	static bool IsCalmAt(const UObject* WorldContext, const FVector& Location);

	/** Сколько огней горит и сколько их всего. */
	UFUNCTION(BlueprintPure, Category = "HOE|Ember")
	static void CountRing(const UObject* WorldContext, int32& OutLit, int32& OutTotal);

	/** Свеча Синода в инвентаре. */
	static FName CandleId() { return TEXT("SynodCandle"); }

	/** Запас огня при старте мира, %. Расстановка оставляет часть огней погасшими. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ember", meta = (ClampMin = "0", ClampMax = "100"))
	int32 StartFuelPct = 100;

	/** Докуда огонь держит Покой. Огни кольца стоят через 420 м, круги смыкаются. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ember", meta = (Units = "cm"))
	float CalmRadiusCm = 23000.0f;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void Burn();
	void RefreshFire();

	UFUNCTION()
	void OnRep_FuelPct();

	UPROPERTY(ReplicatedUsing = OnRep_FuelPct)
	int32 FuelPct = 100;

	/** Невидимое тело чаши: коллизия и грейбокс. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Ember")
	TObjectPtr<UStaticMeshComponent> PillarBody;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ember")
	TObjectPtr<UPointLightComponent> FireLight;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Flame;

	/** Дробная часть прогоревшего запаса. */
	float BurnDebt = 0.0f;
	FTimerHandle BurnTimer;
};
