#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "LiveOps/HoeSeasonTypes.h"
#include "HoeLiveOpsSettings.generated.h"

/**
 * Контент-фазы альфы/беты (Спринт 28 / F4.3, docs/16 §4).
 * Project Settings -> Game -> HOE LiveOps; источник истины — [/Script/HOE.HoeLiveOpsSettings] в DefaultGame.ini.
 *
 * Включение/выключение сезона не требует мажорной сборки: достаточно правки ini на сервере
 * (окно волны, kill-switch, флаги) или консоли hoe.Season.* — код сезона живёт в Game Feature-плагине.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "HOE LiveOps"))
class HOE_API UHoeLiveOpsSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UHoeLiveOpsSettings& Get() { return *GetDefault<UHoeLiveOpsSettings>(); }

	/** Главный рубильник сезонного контента: false = ни одна волна не активируется (kill-switch без сборки). */
	UPROPERTY(EditAnywhere, Config, Category = "Seasons")
	bool bSeasonsEnabled = true;

	/** Расписание контент-волн; при пересечении окон активна первая открытая волна списка. */
	UPROPERTY(EditAnywhere, Config, Category = "Seasons")
	TArray<FHoeContentWave> ContentWaves;

	/** Период пересчёта расписания на сервере (сек): волна открывается/закрывается без перезапуска. */
	UPROPERTY(EditAnywhere, Config, Category = "Seasons", meta = (ClampMin = "5.0", ClampMax = "3600.0"))
	float ScheduleCheckIntervalSeconds = 60.0f;

	/** Серверные флаги фич (Season.Contributions, Season.DirectSupply, Season.FinaleRewards, ...). */
	UPROPERTY(EditAnywhere, Config, Category = "FeatureFlags")
	TArray<FHoeFeatureFlag> FeatureFlags;
};
