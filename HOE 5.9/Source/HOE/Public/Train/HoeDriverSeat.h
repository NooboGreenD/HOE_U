#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeDriverSeat.generated.h"

class ACharacter;
class AHoeTrainCar;
class AHoeTrainSegment;

/**
 * Место машиниста в кабине паровоза (docs/21 §3.6, docs/41 §4.3). E: сесть и встать. Пока без условий: сесть может любой.
 * Сидя: W и S двигают регулятор, пробел даёт свисток, V меняет вид из кабины на вид снаружи.
 */
UCLASS()
class HOE_API AHoeDriverSeat : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeDriverSeat();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Место, на котором сидит персонаж; nullptr, если он не машинист. */
	static AHoeDriverSeat* FindUnder(const AActor* Character);

	/** Сервер: поставить кресло в кабину. */
	void AttachToEngine(AHoeTrainSegment& InTrain, AHoeTrainCar& Engine);
	const AHoeTrainSegment* GetTrainSegment() const { return TrainSegment; }
	ACharacter* GetDriver() const { return Driver; }

	/** Клавиши машиниста, вызывает его персонаж на своей машине. */
	void HandleRegulatorInput(float Axis);
	void HandleWhistleInput();
	void ToggleView();

	/** Вид машиниста: длина штанги камеры и сдвиг. */
	bool IsOutsideView() const { return bOutsideView; }
	float GetCameraArm() const { return bOutsideView ? 1150.0f : 30.0f; }
	FVector GetCameraOffset() const { return bOutsideView ? FVector(0.0, 330.0, 520.0) : FVector(0.0, 16.0, 88.0); }

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnRep_Driver(ACharacter* Old);

	UFUNCTION(Server, Reliable)
	void ServerMoveRegulator(int32 Notches);

	UFUNCTION(Server, Reliable)
	void ServerWhistle();

	void Seat(ACharacter* Char);
	void Unseat(ACharacter* Char);
	/** Сервер: освободить место. */
	void Release();

	UPROPERTY(ReplicatedUsing = OnRep_Driver)
	TObjectPtr<ACharacter> Driver;

	UPROPERTY(Replicated)
	TObjectPtr<AHoeTrainSegment> TrainSegment;

	bool bLeaving = false;
	bool bOutsideView = false;
	double NextNotchTime = 0.0;
	double NextWhistleTime = 0.0;
	double ShownYaw = 0.0;
};
