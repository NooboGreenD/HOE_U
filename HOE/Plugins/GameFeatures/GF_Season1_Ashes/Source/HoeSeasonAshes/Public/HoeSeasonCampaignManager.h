#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "LiveOps/HoeSeasonTypes.h"
#include "HoeSeasonCampaignManager.generated.h"

/*
 * Game Feature-плагин GF_Season1_Ashes (Спринт 28 / F4.3, docs/16 §4): весь код сезона S1 «Пепел»
 * живёт здесь, ядро HOE видит его только через IHoeSeasonProvider (LiveOps/HoeSeasonProvider.h).
 * Классы переехали из модуля HOE — CoreRedirects /Script/HOE.* -> /Script/HoeSeasonAshes.* в DefaultEngine.ini.
 */

class APawn;
class UPointLightComponent;
class UStaticMeshComponent;

/** 4 этапа провинциальной кампании Сезона 1 «Пепел» (docs/02 §11, docs/11 §3 S1, §4.3, спринт 24 / F3.6). */
UENUM(BlueprintType)
enum class EHoeCampaignStage : uint8
{
	Reconnaissance    UMETA(DisplayName = "I. Разведка — «Молчание звонарей» (B1.0–B1.1)"),
	Mobilization      UMETA(DisplayName = "II. Мобилизация — «Лицензионная трещина» (B1.2)"),
	DecisiveAction    UMETA(DisplayName = "III. Решающие действия — «Линия Бор—Пристань»"),
	FirstBreathFinale UMETA(DisplayName = "IV. Исход — «Первый Вдох Осколка» (B1.3 Финал S1)")
};

/** Паспорт одной главы сезонной кампании S1 «Пепел» для DataAsset-каталога. */
USTRUCT(BlueprintType)
struct HOESEASONASHES_API FHoeCampaignChapterDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Campaign")
	EHoeCampaignStage Stage = EHoeCampaignStage::Reconnaissance;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Campaign")
	int32 RequiredPoints = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Campaign")
	FString BeatCode;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Campaign")
	FText Title;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Campaign")
	FString ChroniclerSummary;
};

/** DataAsset-каталог кампании Сезона 1 «Пепел» (/GF_Season1_Ashes/Data/DA_SeasonCampaign_S1_Ashes). */
UCLASS(BlueprintType)
class HOESEASONASHES_API UHoeSeasonCampaignCatalogAsset : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Campaign")
	FName SeasonId = TEXT("S1_Ashes");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Campaign")
	FText SeasonTitle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Campaign")
	TArray<FHoeCampaignChapterDef> Chapters;

	UFUNCTION(CallInEditor, BlueprintCallable, Category = "HOE|Campaign")
	void PopulateCanonicalSeasonS1Ashes();
};

/**
 * Постоянный физический «Шрам Первого Вдоха» (docs/02 §11, docs/05 §5, docs/11 §1.5, §3 B1.3):
 * остаётся в мире после финала кампании S1 «Пепел» (просевшая дорога с базальтовыми рёбрами,
 * пробудившимся шпилем Осколка и двумя вскрытыми живыми жилами) и сохраняется в region_ashwood.json.
 */
UCLASS()
class HOESEASONASHES_API AHoeWorldSeasonScar : public AActor
{
	GENERATED_BODY()

public:
	AHoeWorldSeasonScar();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Две живые жилы по краям шрама: убираются вместе со шрамом при деактивации сезона. */
	TArray<TWeakObjectPtr<AActor>> SpawnedVeins;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> SunkenRoadSlabMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> BasaltRibLeftMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> BasaltRibRightMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> ShardSpireCoreMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> BrassSealCollarMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UPointLightComponent> ShardBreathLight;
};

/**
 * Серверный координатор провинциальной кампании Сезона 1 «Пепел» (спринт 24 / F3.6 — docs/11 §2–4.3):
 * аккумулирует системный вклад игроков по 3 ролям, переключает главы B1.0 -> B1.3 и в финале
 * запускает публичное пробуждение «Первого Вдоха Осколка» с постоянным шрамом мира.
 */
UCLASS()
class HOESEASONASHES_API AHoeSeasonCampaignManager : public AActor
{
	GENERATED_BODY()

public:
	static constexpr int32 Stage2Threshold = 100;
	static constexpr int32 Stage3Threshold = 250;
	static constexpr int32 FinaleThreshold = 400;

	AHoeSeasonCampaignManager();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static AHoeSeasonCampaignManager* GetOrSpawn(UWorld* World);
	static const AHoeSeasonCampaignManager* Find(const UWorld* World);

	/** Начислить очки системного вклада от игрового действия (крафт, контракт, караван, Явление, Босс IV). */
	void AddRoleContribution(APawn* ContributorPawn, EHoeCampaignRoleTrack Track, int32 Points, const TCHAR* SourceLabel, bool bSilentMinor = false);

	/** Сдать прямую поставку у Стенда Летописца или по клавише [Enter] (сервер). */
	bool SubmitDirectSupply(APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor);

	UFUNCTION(BlueprintPure, Category = "HOE|Campaign")
	EHoeCampaignStage GetStage() const { return CurrentStage; }

	UFUNCTION(BlueprintPure, Category = "HOE|Campaign")
	int32 GetTotalPoints() const { return TotalPoints; }

	UFUNCTION(BlueprintPure, Category = "HOE|Campaign")
	int32 GetCraftRolePoints() const { return CraftRolePoints; }

	UFUNCTION(BlueprintPure, Category = "HOE|Campaign")
	int32 GetReconRolePoints() const { return ReconRolePoints; }

	UFUNCTION(BlueprintPure, Category = "HOE|Campaign")
	int32 GetCombatRolePoints() const { return CombatRolePoints; }

	UFUNCTION(BlueprintPure, Category = "HOE|Campaign")
	bool IsWorldScarActive() const { return bWorldScarSpawned; }

	static const TCHAR* GetStageShortTitle(EHoeCampaignStage Stage);
	FString BuildChroniclerDispatch() const;
	FString BuildHudSnippet() const;

	/** Деактивация Game Feature: убрать менеджер и шрам из мира (прогресс уже в снимке). */
	static void TeardownWorld(UWorld* World);

	// --- Снапшоты Persistence провинции (region_ashwood.json) ---
	void RestoreCampaignSnapshot(int32 InCraftPts, int32 InReconPts, int32 InCombatPts, bool bInScarSpawned, const FVector& InScarLoc);
	FVector GetScarWorldLocation() const { return ScarWorldLocation; }

protected:
	virtual void BeginPlay() override;

private:
	void RecomputeStageAndCheckFinale(APawn* TriggerPawn, bool bBroadcastStageUp);
	void EnsureWorldScarActorSpawned(const FVector& PreferredOrigin);

	UPROPERTY(Replicated)
	EHoeCampaignStage CurrentStage = EHoeCampaignStage::Reconnaissance;

	UPROPERTY(Replicated)
	int32 TotalPoints = 0;

	UPROPERTY(Replicated)
	int32 CraftRolePoints = 0;

	UPROPERTY(Replicated)
	int32 ReconRolePoints = 0;

	UPROPERTY(Replicated)
	int32 CombatRolePoints = 0;

	UPROPERTY(Replicated)
	bool bWorldScarSpawned = false;

	UPROPERTY(Replicated)
	FVector ScarWorldLocation = FVector(1450.0f, -650.0f, 0.0f);
};
