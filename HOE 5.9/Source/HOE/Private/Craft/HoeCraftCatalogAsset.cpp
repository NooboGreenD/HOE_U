#include "Craft/HoeCraftCatalogAsset.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeCraftAsset, Log, All);

void UHoeCraftCatalogAsset::PopulateFromDefaultCatalog()
{
#if WITH_EDITOR
	Modify();
#endif
	Recipes = FHoeCraftLibrary::GetDefaultCatalog();
	UE_LOG(LogHoeCraftAsset, Log, TEXT("[HOE] UHoeCraftCatalogAsset заполнен эталоном: %d рецептов"), Recipes.Num());
}
