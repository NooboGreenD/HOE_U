#pragma once

#include "Interaction/HoeInteractable.h"
#include "Interaction/HoeContractBoard.h"
#include "HoeTavernCounter.generated.h"

class UStaticMeshComponent;

/** Запись слуха вагона-таверны (docs/11 §4.5: зерно факта, источник, хопы искажения -> контракт). */
USTRUCT()
struct HOE_API FHoeRumorEntry
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly) FString RumorText;
	UPROPERTY(EditDefaultsOnly) FString SourceName;
	UPROPERTY(EditDefaultsOnly) int32 BaseHops = 1;
	UPROPERTY(EditDefaultsOnly) FHoeContractDef GeneratedContract;
};

/**
 * Стойка вагона-таверны (спринт 11, docs/04 §11, docs/11 §4.5).
 * E: выдаёт каноничный слух Пепельного бора с хопами искажения, согревает стамину (100%)
 * и открывает процедурный контракт на кассе головного вагона.
 */
UCLASS()
class HOE_API AHoeTavernCounter : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeTavernCounter();

	void SetLinkedBoard(AHoeContractBoard* InBoard);

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> CounterMesh;

	UPROPERTY(EditDefaultsOnly, Category = "HOE|Rumors")
	TArray<FHoeRumorEntry> Rumors;

	TWeakObjectPtr<AHoeContractBoard> LinkedBoard;
	int32 NextRumorIndex = 0;
	int32 TotalTellCount = 0;
};
