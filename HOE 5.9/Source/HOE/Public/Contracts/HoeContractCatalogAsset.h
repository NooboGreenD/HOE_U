#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Contracts/HoeContractLibrary.h"
#include "HoeContractCatalogAsset.generated.h"

/**
 * Data Asset каталога контрактов «Пепельного бора» (спринт 14, эпик E3, docs/09 §10).
 * Создаётся в редакторе: Content Browser -> Miscellaneous -> Data Asset -> HoeContractCatalogAsset,
 * кнопка «Populate From Default Catalog» заполняет все 30 эталонных контрактов (10 Collect + 10 Kill + 10 Explore).
 * Подключается в Project Settings -> Game -> HOE Combat -> Contracts -> Contract Catalog Asset.
 */
UCLASS(BlueprintType)
class HOE_API UHoeContractCatalogAsset : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Contracts", meta = (TitleProperty = "Title"))
	TArray<FHoeContractDef> Contracts;

	/** Заполнить (или сбросить) массив Contracts эталонными 30 контрактами слайса из C++. */
	UFUNCTION(CallInEditor, Category = "HOE|Contracts")
	void PopulateFromDefaultCatalog();
};
