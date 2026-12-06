#pragma once

#include "CoreMinimal.h"
#include "LiveOps/HoeSeasonProvider.h"

/**
 * Реализация IHoeSeasonProvider для сезона S1 «Пепел» (Спринт 28 / F4.3, docs/16 §4.2).
 * Тонкий адаптер над AHoeSeasonCampaignManager: ядро HOE зовёт интерфейс, плагин — менеджер.
 */
class HOESEASONASHES_API FHoeSeasonAshesProvider final : public IHoeSeasonProvider
{
public:
	static FHoeSeasonAshesProvider& Get();

	/** Имя Game Feature-плагина (совпадает с GF_Season1_Ashes.uplugin и GameFeatureData). */
	static const TCHAR* PluginName() { return TEXT("GF_Season1_Ashes"); }

	virtual FName GetSeasonId() const override;
	virtual FString GetDisplayName() const override;
	virtual FString GetSnapshotKey() const override;
	virtual void OnWorldReady(UWorld* World) override;
	virtual void OnWorldTeardown(UWorld* World) override;
	virtual void AddContribution(UWorld* World, APawn* ContributorPawn, EHoeCampaignRoleTrack Track, int32 Points, const TCHAR* SourceLabel, bool bSilentMinor) override;
	virtual bool SubmitDirectSupply(UWorld* World, APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor) override;
	virtual FString BuildHudSnippet(const UWorld* World, bool& bOutHighlight) const override;
	virtual void FillMetrics(const UWorld* World, FJsonObject& OutJson) const override;
	virtual TSharedPtr<FJsonObject> CaptureSnapshot(const UWorld* World) const override;
	virtual void RestoreSnapshot(UWorld* World, const FJsonObject& Snapshot) override;
	virtual void DebugAddPoints(UWorld* World, EHoeCampaignRoleTrack Track, int32 Points) override;
};
