#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeBench.generated.h"

class ACharacter;

/** Скамья: E сесть на ближнее свободное место, E встать. Модели нет, она часть судна или дома. Лицом на +X, начало на полу. */
UCLASS()
class HOE_API AHoeBench : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeBench();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Скамья, на которой сидит персонаж. */
	static AHoeBench* FindUnder(const AActor* Character);

	FString GetPromptText() const;

	static constexpr int32 Places = 3;
	static constexpr double PlaceCm = 62.0;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Посадить на место Index (сервер). false: место занято. */
	bool SeatAt(ACharacter& Char, int32 Index);

private:
	UFUNCTION()
	void OnRep_Sitters(const TArray<ACharacter*>& Old);

	FVector PlaceAt(int32 Index) const { return FVector(0.0, (Index - (Places - 1) * 0.5) * PlaceCm, 0.0); }
	void Seat(ACharacter* Char, int32 Index);
	void Unseat(ACharacter* Char, int32 Index);
	/** Сервер. */
	void Release(int32 Index);

	UPROPERTY(ReplicatedUsing = OnRep_Sitters)
	TArray<TObjectPtr<ACharacter>> Sitters;
};
