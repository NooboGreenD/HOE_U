// HOE — Combat tuning via DeveloperSettings (docs/09 §5): all numbers editable
// in Project Settings without recompilation. Source of truth: docs/10 §2-4.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Audio/HoeAudioCatalogAsset.h"
#include "Campaign/HoeCampaignChronicleBoard.h"
#include "Contracts/HoeContractCatalogAsset.h"
#include "Craft/HoeCraftCatalogAsset.h"
#include "World/HoeBiomeProfile.h"
#include "HoeCombatSettings.generated.h"

/**
 * Стартовые хайпиводы боевого прототипа (спринты 0-2).
 * Project Settings -> Game -> HOE Combat.
 */
UCLASS(Config = Game, meta = (DisplayName = "HOE Combat"))
class HOE_API UHoeCombatSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UHoeCombatSettings& Get() { return *GetDefault<UHoeCombatSettings>(); }

	// --- Stamina (docs/10 §2) ---
	UPROPERTY(EditAnywhere, Config, Category = "Stamina") float StaminaMax = 100.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Stamina") float StaminaRegenPerSecond = 25.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Stamina") float StaminaRegenDelay = 0.8f;
	UPROPERTY(EditAnywhere, Config, Category = "Stamina") bool bPauseRegenWhileBlocking = true;

	// --- Attacks (docs/10 §3-4): меч по умолчанию ---
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float CostLightAttack = 12.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float CostHeavyAttack = 28.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float WindUpLight = 0.25f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float ActiveLight = 0.10f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float RecoveryLight = 0.55f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float WindUpHeavy = 0.60f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float ActiveHeavy = 0.15f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float RecoveryHeavy = 0.90f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float HitStopSeconds = 0.07f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float DamageLight = 24.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float DamageHeavy = 46.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float AttackStartOffsetCm = 60.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float AttackRangeCm = 160.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Attack") float AttackRadiusCm = 20.0f;

	// --- Defense (docs/04 §2.3, docs/10 §2) ---
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float CostBlockHit = 15.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float CostParryAttempt = 5.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float ParryWindowSeconds = 0.15f;
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float BlockConeHalfAngleDeg = 60.0f; // 120-градусный конус
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float CostDodge = 22.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float DodgeInvulnerableSeconds = 0.20f;
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float DodgeRecoverySeconds = 0.80f;
	UPROPERTY(EditAnywhere, Config, Category = "Defense") float DodgeLaunchSpeed = 600.0f;

	// --- Health (спринт 1) ---
	UPROPERTY(EditAnywhere, Config, Category = "Health") float HealthMax = 100.0f;

	// --- Hit-stop (спринт 1): глобальное замедление времени при успешном хите ---
	UPROPERTY(EditAnywhere, Config, Category = "HitStop") float HitStopSecondsHeavy = 0.09f;
	UPROPERTY(EditAnywhere, Config, Category = "HitStop") float HitStopTimeScale = 0.05f;

	// --- Walker (спринт 1): эталонный замах с телеграфом ---
	UPROPERTY(EditAnywhere, Config, Category = "Enemy") float WalkerAttackInterval = 2.5f;
	UPROPERTY(EditAnywhere, Config, Category = "Enemy") float WalkerWindUpSeconds = 0.8f;
	UPROPERTY(EditAnywhere, Config, Category = "Enemy") float WalkerDamage = 25.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Enemy") float WalkerAttackRangeCm = 200.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Enemy") float WalkerHitRadiusCm = 40.0f;

	// --- Погоня врагов: заметил, идёт по навмешу, потерял, вернулся к точке ---
	UPROPERTY(EditAnywhere, Config, Category = "Enemy|Chase") bool bEnemyChase = true;
	/** На каком расстоянии враг замечает игрока, которого видит. */
	UPROPERTY(EditAnywhere, Config, Category = "Enemy|Chase") float EnemySightCm = 1400.0f;
	/** Ближе этого враг замечает игрока и без прямой видимости. */
	UPROPERTY(EditAnywhere, Config, Category = "Enemy|Chase") float EnemyHearingCm = 400.0f;
	/** Дальше этого враг теряет цель. */
	UPROPERTY(EditAnywhere, Config, Category = "Enemy|Chase") float EnemyLoseTargetCm = 2200.0f;
	/** Дальше этого от своей точки враг не уходит и возвращается. */
	UPROPERTY(EditAnywhere, Config, Category = "Enemy|Chase") float EnemyLeashCm = 3000.0f;
	/** После удара или вызова толпы враг держит цель столько секунд, даже если она далеко. */
	UPROPERTY(EditAnywhere, Config, Category = "Enemy|Chase") float EnemyAlertSeconds = 25.0f;

	// --- Crowd (спринт 2): токены толпы ---
	UPROPERTY(EditAnywhere, Config, Category = "Crowd") int32 CrowdSize = 6;
	UPROPERTY(EditAnywhere, Config, Category = "Crowd") int32 CrowdMaxAttackers = 3;

	// --- Толчок (docs/10 §2, спринт 3): фатален у обрыва ---
	UPROPERTY(EditAnywhere, Config, Category = "Shove") float CostShove = 18.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Shove") float ShoveStartOffsetCm = 50.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Shove") float ShoveRangeCm = 130.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Shove") float ShoveRadiusCm = 30.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Shove") float ShoveLaunchHorizontal = 600.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Shove") float ShoveLaunchVertical = 300.0f;

	// --- Пар-шлюз (docs/10 §5) ---
	UPROPERTY(EditAnywhere, Config, Category = "Interaction") float VentDurationSeconds = 1.5f;
	UPROPERTY(EditAnywhere, Config, Category = "Interaction") float VentDamagePerSecond = 15.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Interaction") float VentRadiusCm = 150.0f;

	// --- Паровая бочка (docs/10 §5) ---
	UPROPERTY(EditAnywhere, Config, Category = "Interaction") float BarrelExplodeRadiusCm = 400.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Interaction") float BarrelDamage = 80.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Interaction") float BarrelChainDelaySeconds = 0.15f;

	// --- Огонь (docs/10 §5) ---
	UPROPERTY(EditAnywhere, Config, Category = "Fire") float FireDamagePerSecond = 5.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Fire") float FireCellRadiusCm = 120.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Fire") float FireSpreadIntervalSeconds = 3.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Fire") int32 FireMaxCells = 8;
	UPROPERTY(EditAnywhere, Config, Category = "Fire") float FireCellLifetimeSeconds = 15.0f;

	// --- Зоны/handoff (docs/05 §3, спринт 7): серый бокс 2 зоны + 100 ботов ---
	UPROPERTY(EditAnywhere, Config, Category = "Zones") int32 ZoneBotCount = 100;
	UPROPERTY(EditAnywhere, Config, Category = "Zones") float ZoneRadiusCm = 800.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Zones") float ZoneGapCm = 2000.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Zones") float BotSpeedCm = 120.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Zones") int32 MaxActorsPerZoneWarn = 120;

	// --- Стресс-тест 60 игроков (спринт 9): нагрузка и Iris-сравнение ---
	UPROPERTY(EditAnywhere, Config, Category = "Stress") int32 StressBotMultiplier = 6;
	UPROPERTY(EditAnywhere, Config, Category = "Stress") int32 StressMaxBots = 1000;

	// --- Резонанс-погода и 6 публичных «Явлений» (docs/02 §73, docs/04 §8, спринты 6, 14) ---
	/** Сутки мира в минутах реального времени (docs/06 §5: 2 часа, день 70 минут, ночь 50). */
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMin = "1.0")) float DayLengthMinutes = 120.0f;
	/** Час суток при запуске мира для проверки; меньше нуля = время идёт по UTC, одно на всех серверах. */
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMax = "23.99")) float StartHour = -1.0f;
	/** Резонанс идёт по времени суток (AHoeWorldClock): днём Покой, 23:00-03:00 Тревога, в прилив Мельницы на ступень выше. */
	UPROPERTY(EditAnywhere, Config, Category = "Weather") bool bWeatherAutoCycle = true;
	/** Сколько держится состояние, вызванное не расписанием (docs/04 §8: Тревога 20-60 минут, Явь 10-20). */
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMin = "1.0")) float ForcedAlarmSeconds = 1200.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMin = "1.0")) float ForcedManifestSeconds = 600.0f;
	/** Пусто = авто-цикл; URL мока (http://127.0.0.1:8080/weather) = HTTP-опрос 1 Гц. */
	UPROPERTY(EditAnywhere, Config, Category = "Weather") FString MetaServerUrl;
	UPROPERTY(EditAnywhere, Config, Category = "Weather") bool bSpawnEnemyOnAlarm = true;
	UPROPERTY(EditAnywhere, Config, Category = "Weather") bool bOpenVentsOnManifest = true;
	UPROPERTY(EditAnywhere, Config, Category = "Weather") bool bSpawnManifestationOnManifest = true;
	/** Гравитация зоны в фазе «Явь» (docs/04 §8: аномальная физика Наследия). */
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMin = "0.2", ClampMax = "1.5")) float ManifestGravityScale = 0.68f;
	/** Гравитация внутри купола «Первого Вдоха Осколка» (docs/11 §3 B1.3). */
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMin = "0.2", ClampMax = "1.5")) float ShardBreathGravityScale = 0.45f;
	/** Время жизни мирового очага «Явления» до ухода в Шов, с. */
	UPROPERTY(EditAnywhere, Config, Category = "Weather", meta = (ClampMin = "15.0", ClampMax = "600.0")) float ManifestationDurationSeconds = 90.0f;
	/** Автоматическое управление атмосферным туманом и постпроцессом фаз Покой/Тревога/Явь (docs/03 §5, §10, спринт 16). */
	UPROPERTY(EditAnywhere, Config, Category = "Weather") bool bEnableAshwoodAtmosphere = true;

	// --- Сохранение персонажа и мира / Persistence (docs/05 §3, §5, спринт 16) ---
	/** Автозагрузка и автосохранение JSONB-снапшотов в Saved/Persistence/ между сессиями PIE и Standalone. */
	UPROPERTY(EditAnywhere, Config, Category = "Persistence") bool bEnableAutoPersistence = true;
	/** Новый персонаж начинает со стартовой истории в лазарете (docs/45). Выключить: сразу обычный набор вещей. */
	UPROPERTY(EditAnywhere, Config, Category = "Story") bool bStoryForNewcomers = true;
	/** Опциональный базовый URL Persistence/Metaserver (напр. http://127.0.0.1:8080); пусто = локальные снапшоты на диске. */
	UPROPERTY(EditAnywhere, Config, Category = "Persistence") FString PersistenceServerUrl;

	// --- Контракты «Пепельного бора» (docs/07 §3, docs/14 E3, спринт 14): 30 контрактов в DA ---
	/** Опциональный Data Asset каталога контрактов; если не задан или пуст, работает встроенный C++ эталон (30 контрактов). */
	UPROPERTY(EditAnywhere, Config, Category = "Contracts") TSoftObjectPtr<UHoeContractCatalogAsset> ContractCatalogAsset;

	// --- Крафт (docs/07 §2-3, docs/04 §5-7, спринты 8, 12): латунь+жила, DA-каталог, вес жилы, Тлен ---
	/** Опциональный Data Asset каталога крафта; если не задан или пуст, работает встроенный C++ эталон (60 предметов / 20 имплантов). */
	UPROPERTY(EditAnywhere, Config, Category = "Craft") TSoftObjectPtr<UHoeCraftCatalogAsset> CraftCatalogAsset;
	/** Софт-потолок «веса жилы» Латунного Синода (docs/04 §5: 20). */
	UPROPERTY(EditAnywhere, Config, Category = "Craft", meta = (ClampMin = "1", ClampMax = "100")) int32 MaxVeinWeight = 20;
	/** Верхний порог Тлена вертикал-слайса (docs/07 §3: «Тлен до порога 50»). */
	UPROPERTY(EditAnywhere, Config, Category = "Craft", meta = (ClampMin = "25", ClampMax = "100")) int32 SliceTaintCap = 50;
	/** Ограничивать Тлен порогом SliceTaintCap (в фазе F3 по умолчанию false = полный диапазон 0..100 с «Шёпотом» ≥75 и «Эхо-порогом» 100). */
	UPROPERTY(EditAnywhere, Config, Category = "Craft") bool bEnforceSliceTaintCap = false;
	UPROPERTY(EditAnywhere, Config, Category = "Craft") int32 CraftDebugBrassAmount = 5;
	UPROPERTY(EditAnywhere, Config, Category = "Craft") int32 CraftDebugVeinAmount = 2;
	UPROPERTY(EditAnywhere, Config, Category = "Craft") int32 DebugTaintStep = 5;

	// --- Поезд и станция «Бор-Пассаж» (docs/07 §3, docs/14 E4, спринт 11) ---
	UPROPERTY(EditAnywhere, Config, Category = "Train") float TrainCruiseSpeedCm = 1100.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Train") float TrainAccelCmPerSecSq = 150.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Train") bool bTrainAutoLoop = false;
	UPROPERTY(EditAnywhere, Config, Category = "Train") float TrainStationDwellSeconds = 8.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Train") int32 InfirmaryBrassCost = 1;
	UPROPERTY(EditAnywhere, Config, Category = "Train") int32 InfirmaryTaintCleanse = 10;
	UPROPERTY(EditAnywhere, Config, Category = "Train") float TrainCowcatcherDamage = 120.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Train") float TrainCowcatcherLaunchSpeed = 850.0f;

	// --- MMO-экономика: региональный аукцион, цеха, почта-телеграф (docs/04 §9-11, docs/07 §3, спринт 13) ---
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0")) int32 StartingWheels = 40;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0")) int32 DebugWheelsAmount = 50;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0", ClampMax = "50")) int32 AuctionTaxPct = 10;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0")) int32 GuildCreationCostWheels = 20;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "4", ClampMax = "100")) int32 GuildStorageMaxStacks = 24;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0")) int32 TelegraphPostageWheels = 2;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "1.0")) float TelegraphWireDelaySeconds = 4.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "1.0")) float RailParcelDelaySeconds = 12.0f;
	// --- Эконом-калибровка F4.2 (Спринт 27, docs/16 §3): ручки баланса и журнал транзакций ---
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0")) int32 GuildTreasuryContributionWheels = 10;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0")) int32 GuildPlatformUpgradeCostPerTier = 25;
	UPROPERTY(EditAnywhere, Config, Category = "Economy", meta = (ClampMin = "0.0", ClampMax = "5.0")) float EconOpMinIntervalSeconds = 0.25f;
	UPROPERTY(EditAnywhere, Config, Category = "Economy") bool bEnableEconomyLedger = true;

	// --- Метрики плейтеста и KPI вертикал-слайса G2 (docs/10 §7, docs/07 §3, docs/14 E8, спринт 15) ---
	UPROPERTY(EditAnywhere, Config, Category = "Metrics") bool bEnableMetricsLog = true;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics") bool bAutoExportMetricsOnEndPlay = true;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "1.0", ClampMax = "60.0")) float MetricsFpsSampleIntervalSeconds = 5.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "1.0")) float TargetMedianSessionMinutes = 50.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "1")) int32 TargetImplantsForKpi = 3;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "1.0")) float TargetImplantWindowMinutes = 180.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "15.0")) float TargetFps = 60.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "0.0", ClampMax = "100.0")) float TargetParrySuccessPct = 40.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "0.0", ClampMax = "100.0")) float TargetMaxZeroStaminaDeathPct = 15.0f;
	UPROPERTY(EditAnywhere, Config, Category = "Metrics", meta = (ClampMin = "1")) int32 TargetMaxWeeklyCritBugs = 5;

	// --- Аудио-тактильный контур и MetaSounds (docs/03 §8, §10, docs/04 §2, спринт 18) ---
	/** Опциональный Data Asset каталога звуков / MetaSounds (/Game/HOE/Audio/DA_AudioCatalog_Ashwood); пусто = процедурный PCM-синтез. */
	UPROPERTY(EditAnywhere, Config, Category = "AudioTactile") TSoftObjectPtr<UHoeAudioCatalogAsset> AudioCatalogAsset;
	/** Общий множитель громкости аудио-контура «Пепельного бора» (0 = выкл). */
	UPROPERTY(EditAnywhere, Config, Category = "AudioTactile", meta = (ClampMin = "0.0", ClampMax = "2.0")) float MasterProceduralSfxVolume = 0.65f;
	/** Интенсивность комфортной тактильной отдачи камеры (0 = выкл, 1 = эталон docs/03 §10 без укачивания). */
	UPROPERTY(EditAnywhere, Config, Category = "AudioTactile", meta = (ClampMin = "0.0", ClampMax = "2.0")) float TactileCameraScale = 1.0f;

	// --- 9 релизных биомов мира (docs/06 §2, docs/13 §5, спринты 22–23) ---
	/** Опциональный Data Asset каталога 9 биомов (/Game/HOE/Gameplay/Resonance/DA_BiomeCatalog_World); пусто = встроенный C++ эталон. */
	UPROPERTY(EditAnywhere, Config, Category = "Biomes") TSoftObjectPtr<UHoeBiomeCatalogAsset> BiomeCatalogAsset;

	// Кампания Сезона 1 «Пепел» с Спринта 28 (F4.3) живёт в Game Feature-плагине GF_Season1_Ashes;
	// включение/выключение и флаги — Project Settings -> HOE LiveOps (UHoeLiveOpsSettings).
};
