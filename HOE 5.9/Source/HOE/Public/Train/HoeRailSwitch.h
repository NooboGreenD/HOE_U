#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeRailSwitch.generated.h"

class UStaticMeshComponent;

/** Стрелочный пост. E: перевести стрелку перегона; поезд поедет по новому пути со следующего отправления. */
UCLASS()
class HOE_API AHoeRailSwitch : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeRailSwitch();

	virtual void Interact(APawn* Interactor) override;

	/** Перегон AHoeRailNetwork, которым управляет пост. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail")
	int32 Section = 1;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Rail")
	TObjectPtr<UStaticMeshComponent> LeverMesh;
};
