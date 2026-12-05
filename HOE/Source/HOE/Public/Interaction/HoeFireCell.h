#pragma once

#include "GameFramework/Actor.h"
#include "HoeFireCell.generated.h"

class USphereComponent;
class UStaticMeshComponent;

/** Одна клетка огня: урон 5/с в радиусе 120 см, живет 15 с. */
UCLASS()
class HOE_API AHoeFireCell : public AActor
{
	GENERATED_BODY()

public:
	AHoeFireCell();

protected:
	virtual void BeginPlay() override;

private:
	void BurnTick();

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<USphereComponent> ZoneSphere;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> FlameMesh;

private:
	FTimerHandle BurnTimerHandle;
};
