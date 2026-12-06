#include "HoeSeasonAshesProvider.h"
#include "HoeSeasonCampaignManager.h"

#include "Dom/JsonObject.h"
#include "Engine/World.h"

FHoeSeasonAshesProvider& FHoeSeasonAshesProvider::Get()
{
	static FHoeSeasonAshesProvider Instance;
	return Instance;
}

FName FHoeSeasonAshesProvider::GetSeasonId() const
{
	return TEXT("S1_Ashes");
}

FString FHoeSeasonAshesProvider::GetDisplayName() const
{
	return TEXT("Сезон 1 «Пепел»");
}

FString FHoeSeasonAshesProvider::GetSnapshotKey() const
{
	// Ключ Спринта 24 — старые region_ashwood.json читаются без миграции.
	return TEXT("season_s1_campaign");
}

void FHoeSeasonAshesProvider::OnWorldReady(UWorld* World)
{
	AHoeSeasonCampaignManager::GetOrSpawn(World);
}

void FHoeSeasonAshesProvider::OnWorldTeardown(UWorld* World)
{
	AHoeSeasonCampaignManager::TeardownWorld(World);
}

void FHoeSeasonAshesProvider::AddContribution(UWorld* World, APawn* ContributorPawn, EHoeCampaignRoleTrack Track, int32 Points, const TCHAR* SourceLabel, bool bSilentMinor)
{
	if (AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::GetOrSpawn(World))
	{
		Mgr->AddRoleContribution(ContributorPawn, Track, Points, SourceLabel, bSilentMinor);
	}
}

bool FHoeSeasonAshesProvider::SubmitDirectSupply(UWorld* World, APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor)
{
	AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::GetOrSpawn(World);
	if (!Mgr)
	{
		return false;
	}
	return Mgr->SubmitDirectSupply(ContributorPawn, OutDispatchMessage, OutColor);
}

FString FHoeSeasonAshesProvider::BuildHudSnippet(const UWorld* World, bool& bOutHighlight) const
{
	const AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::Find(World);
	if (!Mgr)
	{
		bOutHighlight = false;
		return FString::Printf(TEXT("Сезон S1 «Пепел» [Enter]: %s · 0/%d"),
			AHoeSeasonCampaignManager::GetStageShortTitle(EHoeCampaignStage::Reconnaissance),
			AHoeSeasonCampaignManager::FinaleThreshold);
	}
	bOutHighlight = (Mgr->GetStage() == EHoeCampaignStage::FirstBreathFinale);
	return Mgr->BuildHudSnippet();
}

void FHoeSeasonAshesProvider::FillMetrics(const UWorld* World, FJsonObject& OutJson) const
{
	const AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::Find(World);
	OutJson.SetNumberField(TEXT("season_s1_points"), Mgr ? Mgr->GetTotalPoints() : 0);
	OutJson.SetStringField(TEXT("season_s1_stage"), Mgr ? AHoeSeasonCampaignManager::GetStageShortTitle(Mgr->GetStage()) : TEXT("1/4 Reconnaissance"));
	OutJson.SetBoolField(TEXT("season_s1_world_scar_active"), Mgr ? Mgr->IsWorldScarActive() : false);
}

TSharedPtr<FJsonObject> FHoeSeasonAshesProvider::CaptureSnapshot(const UWorld* World) const
{
	const AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::Find(World);
	if (!Mgr)
	{
		return nullptr;
	}
	TSharedRef<FJsonObject> CampObj = MakeShared<FJsonObject>();
	CampObj->SetNumberField(TEXT("craft_pts"), Mgr->GetCraftRolePoints());
	CampObj->SetNumberField(TEXT("recon_pts"), Mgr->GetReconRolePoints());
	CampObj->SetNumberField(TEXT("combat_pts"), Mgr->GetCombatRolePoints());
	CampObj->SetBoolField(TEXT("scar_spawned"), Mgr->IsWorldScarActive());
	const FVector ScarPos = Mgr->GetScarWorldLocation();
	CampObj->SetNumberField(TEXT("scar_x"), ScarPos.X);
	CampObj->SetNumberField(TEXT("scar_y"), ScarPos.Y);
	CampObj->SetNumberField(TEXT("scar_z"), ScarPos.Z);
	return CampObj;
}

void FHoeSeasonAshesProvider::RestoreSnapshot(UWorld* World, const FJsonObject& Snapshot)
{
	double CrPts = 0.0;
	double RcPts = 0.0;
	double CbPts = 0.0;
	double SX = 1450.0;
	double SY = -650.0;
	double SZ = 0.0;
	bool bScar = false;
	Snapshot.TryGetNumberField(TEXT("craft_pts"), CrPts);
	Snapshot.TryGetNumberField(TEXT("recon_pts"), RcPts);
	Snapshot.TryGetNumberField(TEXT("combat_pts"), CbPts);
	Snapshot.TryGetBoolField(TEXT("scar_spawned"), bScar);
	Snapshot.TryGetNumberField(TEXT("scar_x"), SX);
	Snapshot.TryGetNumberField(TEXT("scar_y"), SY);
	Snapshot.TryGetNumberField(TEXT("scar_z"), SZ);

	if (AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::GetOrSpawn(World))
	{
		Mgr->RestoreCampaignSnapshot(
			static_cast<int32>(CrPts),
			static_cast<int32>(RcPts),
			static_cast<int32>(CbPts),
			bScar,
			FVector(static_cast<float>(SX), static_cast<float>(SY), static_cast<float>(SZ)));
	}
}

void FHoeSeasonAshesProvider::DebugAddPoints(UWorld* World, EHoeCampaignRoleTrack Track, int32 Points)
{
	if (AHoeSeasonCampaignManager* Mgr = AHoeSeasonCampaignManager::GetOrSpawn(World))
	{
		Mgr->AddRoleContribution(nullptr, Track, Points, TEXT("hoe.Season.AddPoints"), true);
	}
}
