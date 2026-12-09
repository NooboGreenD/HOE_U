#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeHarvestPoint.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
struct FHoeRawMaterial;

/**
 * Точка добычи сырья провинции (docs/41 §6.10): подсочная лиственница, соляной чек, забой, сеть.
 * Стоит на месте всегда. Взятое возвращается со временем, пустая точка выглядит пустой.
 * Вид сырья и правила берутся из FHoeRawMaterials, модели: SM_Kit_Raw<Вид> и SM_Kit_Raw<Вид>Full (то, что можно взять).
 */
UCLASS()
class HOE_API AHoeHarvestPoint : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeHarvestPoint();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Подсказка у прицела: что здесь делают или почему пока нельзя. */
	FString GetPromptText() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Harvest")
	int32 GetChargesLeft() const { return ChargesLeft; }

	/** Код сырья из FHoeRawMaterials. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Replicated, Category = "HOE|Harvest")
	FName RawId = TEXT("LarchResin");

protected:
	virtual void BeginPlay() override;

private:
	/** Днём ли это берут и день ли сейчас. */
	bool IsRightHour(const FHoeRawMaterial& Raw) const;
	void Regrow();

	UFUNCTION()
	void OnRep_ChargesLeft();

	/** -1: ещё не задано, полный запас ставит сервер. */
	UPROPERTY(ReplicatedUsing = OnRep_ChargesLeft)
	int32 ChargesLeft = -1;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Harvest")
	TObjectPtr<UBoxComponent> Body;

	/** То, что можно взять: видно, пока запас есть. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Full;

	FTimerHandle RegrowTimer;
};
