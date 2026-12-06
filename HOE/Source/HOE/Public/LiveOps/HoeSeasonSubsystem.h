#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "LiveOps/HoeSeasonTypes.h"
#include "HoeSeasonSubsystem.generated.h"

class APawn;
class FJsonObject;
class IHoeSeasonProvider;

/**
 * Нейтральный фасад сезонного контента и контент-фаз (Спринт 28 / F4.3, docs/16 §4).
 *
 * Процесс-глобальная часть (статические методы):
 * - реестр провайдера сезона: Game Feature-плагин (GF_Season1_Ashes) регистрирует IHoeSeasonProvider
 *   при активации и снимает при деактивации — ядро никогда не линкуется с плагином;
 * - маршрутизация вклада / поставок / HUD / KPI / сейва: без провайдера — no-op и «межсезонье»;
 * - контроль волн: расписание [/Script/HOE.HoeLiveOpsSettings] ContentWaves, kill-switch bSeasonsEnabled,
 *   -HoeSeason=<Plugin|off>, консоль hoe.Season.Activate/Deactivate/Schedule/Status;
 * - серверные флаги фич: ini FeatureFlags, -HoeFlag=Name=0,Other=1, консоль hoe.Flag.Set/List.
 *
 * Пер-мировая часть (экземпляр подсистемы): кэш сезонных блоков region_ashwood.json — прогресс
 * выключенного сезона не теряется при сохранении и возвращается при повторной активации; таймер
 * пересчёта расписания.
 */
UCLASS()
class HOE_API UHoeSeasonSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	// --- Реестр провайдера (вызывается плагином сезона) ---

	/** Зарегистрировать сезон. Провайдер принадлежит плагину и обязан жить до UnregisterProvider. */
	static void RegisterProvider(IHoeSeasonProvider* InProvider, const FString& PluginName);

	/** Снять сезон: прогресс снимается в кэш мира, акторы сезона убираются, регион сохраняется. */
	static void UnregisterProvider(IHoeSeasonProvider* InProvider);

	/** Выгрузка модуля плагина: забыть указатель без работы с мирами (движок уже гасит миры). */
	static void ForgetProvider(IHoeSeasonProvider* InProvider);

	static IHoeSeasonProvider* GetProvider();
	static bool IsSeasonActive();

	// --- Маршрутизация из ядра (no-op без провайдера) ---

	static void AddContribution(UWorld* World, APawn* ContributorPawn, EHoeCampaignRoleTrack Track, int32 Points, const TCHAR* SourceLabel, bool bSilentMinor = false);
	static bool SubmitDirectSupply(UWorld* World, APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor);
	static FString BuildHudSnippet(const UWorld* World, bool& bOutHighlight);
	static void FillMetrics(const UWorld* World, FJsonObject& OutJson);
	static void EnsureSeasonDirectors(UWorld* World);

	/** Сейв региона: свежий снимок активного сезона + сохранённые блоки выключенных сезонов. */
	static void WriteRegionSnapshot(UWorld* World, FJsonObject& Root);
	/** Загрузка региона: все блоки season_* кэшируются; блок активного сезона применяется сразу. */
	static void ReadRegionSnapshot(UWorld* World, const FJsonObject& Root);

	/** Текст для стенда / [Enter], когда сезон не активен. */
	static FString GetOffSeasonMessage();

	// --- Контент-волны ---

	static EHoeSeasonControlMode GetControlMode();
	static void SetControlMode(EHoeSeasonControlMode NewMode, const FString& ForcedPluginName);

	/** Какой плагин должен быть активен сейчас (пусто — никакой) и почему. */
	static FString ResolveDesiredPlugin(FString& OutReason);

	/** Привести состояние Game Feature-плагинов к расписанию/режиму (идемпотентно). */
	static void ApplyDesiredState(const TCHAR* Trigger);

	/** Открыта ли волна в момент NowUtc (пустые границы = открыто). */
	static bool IsWaveOpen(const FHoeContentWave& Wave, const FDateTime& NowUtc);

	// --- Флаги фич ---

	static bool IsFeatureEnabled(FName Flag, bool bDefault = true);
	static void SetFeatureFlagOverride(FName Flag, bool bEnabled);
	static void ClearFeatureFlagOverride(FName Flag);

	/** Многострочный отчёт для hoe.Season.Status. */
	static FString BuildStatusReport();

private:
	void CacheSnapshot(const FString& Key, const TSharedPtr<FJsonObject>& Snapshot);
	void OnScheduleTimer();

	/** Блоки season_* из region_ashwood.json этого мира (ключ -> объект). */
	TMap<FString, TSharedPtr<FJsonObject>> CachedSnapshots;

	FTimerHandle ScheduleTimerHandle;
};
