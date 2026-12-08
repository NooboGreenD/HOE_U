#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeCandleStall.generated.h"

class UStaticMeshComponent;

/** Прилавок Свечного торга: продаёт свечи Синода для огней-молелен (AHoeEmberPillar). Одна свеча за нажатие E. */
UCLASS()
class HOE_API AHoeCandleStall : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeCandleStall();

	virtual void Interact(APawn* Interactor) override;

	static constexpr int32 CandlePriceWheels = 6;
	static constexpr int32 MaxCandles = 12;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Economy")
	TObjectPtr<UStaticMeshComponent> CounterBody;
};
