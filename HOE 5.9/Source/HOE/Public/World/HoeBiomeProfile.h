#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Visual/HoePaletteHelper.h"
#include "Weather/HoeWeatherDirector.h"
#include "Zone/HoeZoneVolume.h"
#include "HoeBiomeProfile.generated.h"

/** 9 канонических релизных провинций (биомов) мира «Звёздный Тлен» (docs/06 §2, спринты 22–23 — F3.4/F3.5). */
UENUM(BlueprintType)
enum class EHoeBiomeId : uint8
{
	Ashwood          UMETA(DisplayName = "1. Пепельный бор (Тир I–II)"),
	MistyMarshes     UMETA(DisplayName = "2. Туманные марши (Тир II)"),
	MistyHarbour     UMETA(DisplayName = "3. Мглистая Пристань (Тир II)"),
	SteppeOfChariots UMETA(DisplayName = "4. Степь Колесниц (Тир III)"),
	CapitalValt      UMETA(DisplayName = "5. Валт — Столица (Буфер)"),
	RustDunesRim     UMETA(DisplayName = "6. Кайма ржавых дюн (Тир IV)"),
	FungalLowlands   UMETA(DisplayName = "7. Грибные низины (Тир IV)"),
	EmberSanctuary   UMETA(DisplayName = "8. Капище Углей (Тир V)"),
	SeamBelt         UMETA(DisplayName = "9. Полоса Шва (Тир VI)")
};

/** Скин модульной станции для конкретного биома («один кит станции — девять кож», docs/13 §5). */
struct HOE_API FHoeStationSkinPalette
{
	EHoePaletteSwatch PlatformSwatch = EHoePaletteSwatch::Fieldstone;
	EHoePaletteSwatch CanopyRoofSwatch = EHoePaletteSwatch::TarredTimber;
	EHoePaletteSwatch PillarSwatch = EHoePaletteSwatch::WornBrass;
	EHoePaletteSwatch SleeperSwatch = EHoePaletteSwatch::TarredTimber;
	EHoePaletteSwatch FoliageAccentSwatch = EHoePaletteSwatch::AshwoodLarchFoliage;
	FLinearColor CanopyLanternColor = FLinearColor(1.0f, 0.62f, 0.22f);
};

/** Системно-атмосферный паспорт одной из 9 релизных провинций (docs/06 §2–5, docs/13 §4–14). */
USTRUCT(BlueprintType)
struct HOE_API FHoeBiomeProfile
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	EHoeBiomeId BiomeId = EHoeBiomeId::Ashwood;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	FText BiomeTitle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	FText StationTitle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	FString ContinentLabel;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	FString TierLabel;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	FString GameplaySummary;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome")
	FName DominantFactionId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Rules")
	EHoeZoneSecurityRule BaseSecurityRule = EHoeZoneSecurityRule::PatronagePvE;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Rules")
	EHoeResonanceState MinimumResonanceState = EHoeResonanceState::Calm;

	/** Буфер молелен (Валт): подавляет Резонанс обратно в «Покой». */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Rules")
	bool bSuppressResonanceToCalm = false;

	/** Округ постоянной фракционной осады (Капище Углей): автоматически поднимает флаг PvP. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Rules")
	bool bAutoForcePvpFlag = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	float BrassYieldMult = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	float VeinYieldMult = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	float TaintGainMult = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	float ToolHeatMult = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	float StaminaRegenMult = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	float ContractRewardMult = 1.0f;

	/** Фоновый импульс Тлена раз в 10 с (-1 в буфере молелен Валта; +1 в Полосе Шва). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Modifiers")
	int32 AmbientTaintDeltaPerPulse = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Atmosphere")
	float CalmFogDensity = 0.014f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Atmosphere")
	FLinearColor CalmFogColor = FLinearColor(0.26f, 0.11f, 0.045f, 1.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Atmosphere")
	FLinearColor AlarmFogColor = FLinearColor(0.15f, 0.13f, 0.10f, 1.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Biome|Atmosphere")
	FLinearColor CalmSceneTint = FLinearColor(1.03f, 0.98f, 0.93f, 1.0f);
};

/** DataAsset-каталог всех 9 провинций релиза (/Game/HOE/Data/DA_BiomeCatalog_World). */
UCLASS(BlueprintType)
class HOE_API UHoeBiomeCatalogAsset : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Biome")
	TArray<FHoeBiomeProfile> Biomes;

	UFUNCTION(CallInEditor, Category = "HOE|Biome")
	void PopulateCanonicalNineBiomes();
};

/** Справочник 9 канонических биомов и их станционных кож (docs/06 §2, docs/13 §5). */
class HOE_API FHoeBiomeLibrary
{
public:
	static constexpr int32 BiomeCount = 9;

	static void BuildCanonicalBiomes(TArray<FHoeBiomeProfile>& OutBiomes);
	static const FHoeBiomeProfile& GetProfile(EHoeBiomeId BiomeId);
	static FHoeStationSkinPalette GetStationSkin(EHoeBiomeId BiomeId);
};
