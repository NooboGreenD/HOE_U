#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeTrainMap.generated.h"

class AHoeDistrictMap;
class AHoeTrainSegment;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;

/**
 * Карта путей на стене первого вагона (docs/41 §4.2). E открывает карту материка, щелчок по станции ведёт к ней состав.
 * На листе видны пути, станции, булавка поезда и светящаяся булавка назначения. Лицом к +Y.
 */
UCLASS()
class HOE_API AHoeTrainMap : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeTrainMap();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Карта, по которой выбирают станции; на карте без путей её нет. */
	virtual bool CanInteract(const APawn* Interactor) const override;

	void SetTrainSegment(AHoeTrainSegment* InTrain) { TrainSegment = InTrain; }
	AHoeTrainSegment* GetTrainSegment() const { return TrainSegment; }

	/** Сервер: игрок выбрал станцию. */
	void ChooseStation(APawn* Interactor, const FString& Title);

protected:
	virtual void BeginPlay() override;

private:
	void BuildSheet(const AHoeDistrictMap& Map);
	void UpdatePins();
	FVector ToSheet(const FVector2D& World) const;

	UPROPERTY(Replicated)
	TObjectPtr<AHoeTrainSegment> TrainSegment;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> BoardMesh;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> TrainPin;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> GoalPin;

	FBox2D World = FBox2D(ForceInit);
	FTimerHandle PinTimer;
};
