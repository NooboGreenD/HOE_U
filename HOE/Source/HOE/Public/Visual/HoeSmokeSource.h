#pragma once

#include "GameFramework/Actor.h"
#include "HoeSmokeSource.generated.h"

class UHoeSmokeTrailComponent;

/** Неподвижный источник дыма на карте: печь, труба дома, костёр. */
UCLASS()
class HOE_API AHoeSmokeSource : public AActor
{
	GENERATED_BODY()

public:
	AHoeSmokeSource();

	/** 0: тонкая струйка, 1: густой столб. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Smoke", meta = (ClampMin = "0", ClampMax = "1"))
	float Power = 0.5f;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Smoke")
	TObjectPtr<UHoeSmokeTrailComponent> Smoke;
};
