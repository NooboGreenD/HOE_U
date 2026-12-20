#include "HoeGameFeatureAction_RegisterSeason.h"
#include "HoeSeasonAshesProvider.h"
#include "LiveOps/HoeSeasonSubsystem.h"

#include "GameFeaturesSubsystem.h"

void UHoeGameFeatureAction_RegisterSeason::OnGameFeatureActivating(FGameFeatureActivatingContext& Context)
{
	Super::OnGameFeatureActivating(Context);
	UHoeSeasonSubsystem::RegisterProvider(&FHoeSeasonAshesProvider::Get(), FHoeSeasonAshesProvider::PluginName());
}

void UHoeGameFeatureAction_RegisterSeason::OnGameFeatureDeactivating(FGameFeatureDeactivatingContext& Context)
{
	UHoeSeasonSubsystem::UnregisterProvider(&FHoeSeasonAshesProvider::Get());
	Super::OnGameFeatureDeactivating(Context);
}
