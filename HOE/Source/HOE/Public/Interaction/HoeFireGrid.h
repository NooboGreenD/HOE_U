#pragma once

#include "GameFramework/Actor.h"
#include "HoeFireGrid.generated.h"

class AHoeFireCell;

/**
 * Клеточный огонь (docs/10 §5): распространение по клеткам 2 м,
 * урон 5/с, кап клеток 8, жизнь клетки 15 с.
 */
UCLASS()
class HOE_API AHoeFireGrid : public AActor
{
	GENERATED_BODY()

public:
	AHoeFireGrid();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void SpawnCell(const FVector& Location);
	void SpreadStep();

	TArray<TWeakObjectPtr<AHoeFireCell>> Cells;
	FTimerHandle SpreadTimerHandle;
};
