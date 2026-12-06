#pragma once

#include "CoreMinimal.h"
#include "LiveOps/HoeSeasonTypes.h"

class APawn;
class FJsonObject;
class UWorld;

/**
 * Контракт сезонного контента (Спринт 28 / F4.3, docs/16 §4.2).
 *
 * Ядро HOE не зависит от плагинов сезонов: Game Feature-плагин (например GF_Season1_Ashes) при активации
 * регистрирует свою реализацию через UHoeSeasonSubsystem::RegisterProvider, при деактивации снимает её.
 * Пока провайдера нет, все вызовы ядра — no-op, HUD показывает «межсезонье», прогресс в сейве сохраняется.
 *
 * Все методы вызываются на игровом потоке. World — игровой мир (Game/PIE), на клиенте методы
 * изменения состояния не вызываются (ядро фильтрует по авторитету).
 */
class IHoeSeasonProvider
{
public:
	virtual ~IHoeSeasonProvider() = default;

	/** Стабильный id сезона (S1_Ashes) — ключ телеметрии и логов. */
	virtual FName GetSeasonId() const = 0;

	/** Человекочитаемое имя («Сезон 1 — «Пепел»»). */
	virtual FString GetDisplayName() const = 0;

	/** Ключ объекта в region_ashwood.json, под которым сезон хранит прогресс (season_s1_campaign). */
	virtual FString GetSnapshotKey() const = 0;

	/** Мир готов или сезон только что включился: сервер поднимает директоров сезона (идемпотентно). */
	virtual void OnWorldReady(UWorld* World) = 0;

	/** Сезон выключается: убрать из мира все акторы сезона (прогресс уже снят CaptureSnapshot). */
	virtual void OnWorldTeardown(UWorld* World) = 0;

	/** Вклад игрока от системного действия ядра (крафт, контракт, Явление, Босс IV, платформа цеха). */
	virtual void AddContribution(UWorld* World, APawn* ContributorPawn, EHoeCampaignRoleTrack Track, int32 Points, const TCHAR* SourceLabel, bool bSilentMinor) = 0;

	/** Прямая поставка у Стенда Летописца / по [Enter]. true — вклад принят. */
	virtual bool SubmitDirectSupply(UWorld* World, APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor) = 0;

	/** Строка HUD (клиент и сервер). bOutHighlight — финал сезона достигнут (золотой цвет). */
	virtual FString BuildHudSnippet(const UWorld* World, bool& bOutHighlight) const = 0;

	/** Поля KPI-отчёта G3 (season_s1_points / season_s1_stage / season_s1_world_scar_active ...). */
	virtual void FillMetrics(const UWorld* World, FJsonObject& OutJson) const = 0;

	/** Снимок прогресса для сейва; nullptr — в этом мире нечего сохранять. */
	virtual TSharedPtr<FJsonObject> CaptureSnapshot(const UWorld* World) const = 0;

	/** Восстановить прогресс из сейва (сервер). */
	virtual void RestoreSnapshot(UWorld* World, const FJsonObject& Snapshot) = 0;

	/** Отладка: начислить очки без игрового действия (hoe.Season.AddPoints, не Shipping). */
	virtual void DebugAddPoints(UWorld* World, EHoeCampaignRoleTrack Track, int32 Points) = 0;
};
