#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Craft/HoeCraftLibrary.h"
#include "HoeCraftCatalogAsset.generated.h"

/**
 * Data Asset каталога крафта «Пепельного бора» (спринт 12, эпик E5, docs/09 §10).
 * Создаётся в редакторе: Content Browser -> Miscellaneous -> Data Asset -> HoeCraftCatalogAsset,
 * кнопка «Populate From Default Catalog» заполняет все 60 рецептов / 20 имплантов для балансировки без перекомпиляции.
 * Подключается в Project Settings -> Game -> HOE Combat -> Craft -> Craft Catalog Asset.
 */
UCLASS(BlueprintType)
class HOE_API UHoeCraftCatalogAsset : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (TitleProperty = "DisplayName"))
	TArray<FHoeItemDef> Recipes;

	/** Заполнить (или сбросить) массив Recipes эталонными 60 предметами слайса из C++. */
	UFUNCTION(CallInEditor, Category = "HOE|Craft")
	void PopulateFromDefaultCatalog();
};
