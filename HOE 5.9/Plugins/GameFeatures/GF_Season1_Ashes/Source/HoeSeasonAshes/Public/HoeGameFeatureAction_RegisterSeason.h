#pragma once

#include "CoreMinimal.h"
#include "GameFeatureAction.h"
#include "HoeGameFeatureAction_RegisterSeason.generated.h"

/**
 * Действие GameFeatureData плагина GF_Season1_Ashes (Спринт 28 / F4.3, docs/16 §4.2):
 * при активации Game Feature регистрирует провайдера сезона S1 «Пепел» в UHoeSeasonSubsystem ядра,
 * при деактивации — снимает (прогресс сохраняется, акторы сезона убираются из мира).
 *
 * Добавляется в /GF_Season1_Ashes/GF_Season1_Ashes (GameFeatureData) -> Actions скриптом
 * tools/ue-editor/create_season_game_feature_data.py или вручную в редакторе.
 */
UCLASS(meta = (DisplayName = "HOE: Register Season (S1 Ashes)"))
class HOESEASONASHES_API UHoeGameFeatureAction_RegisterSeason : public UGameFeatureAction
{
	GENERATED_BODY()

public:
	virtual void OnGameFeatureActivating(FGameFeatureActivatingContext& Context) override;
	virtual void OnGameFeatureDeactivating(FGameFeatureDeactivatingContext& Context) override;
};
