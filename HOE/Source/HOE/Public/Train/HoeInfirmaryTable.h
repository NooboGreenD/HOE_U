#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeInfirmaryTable.generated.h"

class UStaticMeshComponent;

/**
 * Операционный стол вагона-лазарета: Жестянщица Агра и Отец Медь (docs/04 §6, docs/11 §5).
 * E: за латунь полностью лечит HP (100/100), снимает Тлен (-10) и прибавляет +1 реп Жестянщикам.
 */
UCLASS()
class HOE_API AHoeInfirmaryTable : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeInfirmaryTable();

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> TableMesh;
};
