#include "World/HoeBiomeProfile.h"
#include "Components/HoeFactionComponent.h"
#include "Settings/HoeCombatSettings.h"

void UHoeBiomeCatalogAsset::PopulateCanonicalNineBiomes()
{
	FHoeBiomeLibrary::BuildCanonicalBiomes(Biomes);
	MarkPackageDirty();
}

void FHoeBiomeLibrary::BuildCanonicalBiomes(TArray<FHoeBiomeProfile>& OutBiomes)
{
	OutBiomes.Reset();
	OutBiomes.Reserve(BiomeCount);

	// 1. Пепельный бор (Дикобережье, Тир I–II) — docs/06 §3.1, docs/13 §6
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::Ashwood;
		B.BiomeTitle = FText::FromString(TEXT("Пепельный бор"));
		B.StationTitle = FText::FromString(TEXT("Бор-Пассаж"));
		B.ContinentLabel = TEXT("Дикобережье");
		B.TierLabel = TEXT("Тир I–II");
		B.GameplaySummary = TEXT("Покой, смолокурни и неопадающая ржавая хвоя (эталон 1.0x)");
		B.DominantFactionId = UHoeFactionComponent::TinkersFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::PatronagePvE;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.CalmFogDensity = 0.014f;
		B.CalmFogColor = FLinearColor(0.26f, 0.11f, 0.045f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.15f, 0.13f, 0.10f, 1.0f);
		B.CalmSceneTint = FLinearColor(1.03f, 0.98f, 0.93f, 1.0f);
		OutBiomes.Add(B);
	}

	// 2. Туманные марши (Колыбель запад, Тир II) — docs/06 §3.2, docs/13 §7
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::MistyMarshes;
		B.BiomeTitle = FText::FromString(TEXT("Туманные марши"));
		B.StationTitle = FText::FromString(TEXT("Ряжевый Шлюз"));
		B.ContinentLabel = TEXT("Колыбель (запад)");
		B.TierLabel = TEXT("Тир II");
		B.GameplaySummary = TEXT("Свайные мостки и торф: жила ×1.25, нагрев контура −15% во влажном тумане");
		B.DominantFactionId = UHoeFactionComponent::EternalTrainFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::PatronagePvE;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.VeinYieldMult = 1.25f;
		B.ToolHeatMult = 0.85f;
		B.CalmFogDensity = 0.030f;
		B.CalmFogColor = FLinearColor(0.085f, 0.135f, 0.175f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.060f, 0.165f, 0.185f, 1.0f);
		B.CalmSceneTint = FLinearColor(0.94f, 0.99f, 1.04f, 1.0f);
		OutBiomes.Add(B);
	}

	// 3. Мглистая Пристань (Колыбель, Тир II — портовый город) — docs/06 §3.3, docs/13 §8
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::MistyHarbour;
		B.BiomeTitle = FText::FromString(TEXT("Мглистая Пристань"));
		B.StationTitle = FText::FromString(TEXT("Крановая Галерея"));
		B.ContinentLabel = TEXT("Колыбель (порт)");
		B.TierLabel = TEXT("Тир II");
		B.GameplaySummary = TEXT("Каналы, краны и тайники Резчиков: выплаты контрактов и караванов +15%");
		B.DominantFactionId = UHoeFactionComponent::CarversFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::PatronagePvE;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.ContractRewardMult = 1.15f;
		B.BrassYieldMult = 1.20f;
		B.CalmFogDensity = 0.022f;
		B.CalmFogColor = FLinearColor(0.095f, 0.145f, 0.155f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.130f, 0.115f, 0.165f, 1.0f);
		B.CalmSceneTint = FLinearColor(0.96f, 1.00f, 1.02f, 1.0f);
		OutBiomes.Add(B);
	}

	// 4. Степь Колесниц (Колыбель центр, Тир III) — docs/06 §3.4, docs/13 §9
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::SteppeOfChariots;
		B.BiomeTitle = FText::FromString(TEXT("Степь Колесниц"));
		B.StationTitle = FText::FromString(TEXT("Ветряной Редут"));
		B.ContinentLabel = TEXT("Колыбель (центр)");
		B.TierLabel = TEXT("Тир III");
		B.GameplaySummary = TEXT("Пограничье Вольных Баронств: латунь ×1.5, степной ветер +12% регена стамины");
		B.DominantFactionId = UHoeFactionComponent::FreeBaroniesFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::FlaggedBorder;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.BrassYieldMult = 1.50f;
		B.StaminaRegenMult = 1.12f;
		B.CalmFogDensity = 0.008f;
		B.CalmFogColor = FLinearColor(0.30f, 0.22f, 0.095f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.24f, 0.15f, 0.080f, 1.0f);
		B.CalmSceneTint = FLinearColor(1.05f, 1.01f, 0.92f, 1.0f);
		OutBiomes.Add(B);
	}

	// 5. Валт — Столица за стенами 40 м (Колыбель, Буфер) — docs/06 §3.5, docs/13 §10
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::CapitalValt;
		B.BiomeTitle = FText::FromString(TEXT("Валт (Столица)"));
		B.StationTitle = FText::FromString(TEXT("Железные Врата"));
		B.ContinentLabel = TEXT("Колыбель (метрополия)");
		B.TierLabel = TEXT("Буфер Синода");
		B.GameplaySummary = TEXT("Глушитель молелен: подавляет Резонанс в Покой, Тлен −1/10с, нагрев −30%");
		B.DominantFactionId = UHoeFactionComponent::WheelEmpireFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::PatronagePvE;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.bSuppressResonanceToCalm = true;
		B.ToolHeatMult = 0.70f;
		B.AmbientTaintDeltaPerPulse = -1;
		B.CalmFogDensity = 0.011f;
		B.CalmFogColor = FLinearColor(0.22f, 0.17f, 0.11f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.18f, 0.15f, 0.12f, 1.0f);
		B.CalmSceneTint = FLinearColor(1.04f, 1.00f, 0.95f, 1.0f);
		OutBiomes.Add(B);
	}

	// 6. Кайма ржавых дюн (Дикобережье север, Тир IV) — docs/06 §3.6, docs/13 §11
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::RustDunesRim;
		B.BiomeTitle = FText::FromString(TEXT("Кайма ржавых дюн"));
		B.StationTitle = FText::FromString(TEXT("Соляной Дюкер"));
		B.ContinentLabel = TEXT("Дикобережье (север)");
		B.TierLabel = TEXT("Тир IV");
		B.GameplaySummary = TEXT("Мёртвая руда и песчаные приливы: латунь ×2.0, нагрев контура +25%");
		B.DominantFactionId = UHoeFactionComponent::EternalTrainFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::FlaggedBorder;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.BrassYieldMult = 2.0f;
		B.ToolHeatMult = 1.25f;
		B.ContractRewardMult = 1.20f;
		B.CalmFogDensity = 0.024f;
		B.CalmFogColor = FLinearColor(0.36f, 0.13f, 0.038f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.32f, 0.09f, 0.030f, 1.0f);
		B.CalmSceneTint = FLinearColor(1.07f, 0.95f, 0.86f, 1.0f);
		OutBiomes.Add(B);
	}

	// 7. Грибные низины (Дикобережье юг, Тир IV) — docs/06 §3.7, docs/13 §12
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::FungalLowlands;
		B.BiomeTitle = FText::FromString(TEXT("Грибные низины"));
		B.StationTitle = FText::FromString(TEXT("Споровый Выпарок"));
		B.ContinentLabel = TEXT("Дикобережье (юг)");
		B.TierLabel = TEXT("Тир IV");
		B.GameplaySummary = TEXT("Вечная Тревога и споры: живая жила ×2.0, риск Тлена ×2 (гасит «Угольный фильтр»)");
		B.DominantFactionId = UHoeFactionComponent::EchoBrethrenFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::FlaggedBorder;
		B.MinimumResonanceState = EHoeResonanceState::Alarm;
		B.VeinYieldMult = 2.0f;
		B.TaintGainMult = 2.0f;
		B.ContractRewardMult = 1.25f;
		B.CalmFogDensity = 0.034f;
		B.CalmFogColor = FLinearColor(0.18f, 0.09f, 0.22f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.22f, 0.07f, 0.26f, 1.0f);
		B.CalmSceneTint = FLinearColor(0.98f, 0.93f, 1.05f, 1.0f);
		OutBiomes.Add(B);
	}

	// 8. Капище Углей (Дикобережье, Тир V — осада реликвария) — docs/06 §3.8, docs/13 §13
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::EmberSanctuary;
		B.BiomeTitle = FText::FromString(TEXT("Капище Углей"));
		B.StationTitle = FText::FromString(TEXT("Паломничий Придел"));
		B.ContinentLabel = TEXT("Дикобережье (реликварий)");
		B.TierLabel = TEXT("Тир V");
		B.GameplaySummary = TEXT("Осада Держава vs Баронства vs Синод: авто-флаг PvP, выплаты контрактов +30%");
		B.DominantFactionId = UHoeFactionComponent::SynodFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::FlaggedBorder;
		B.MinimumResonanceState = EHoeResonanceState::Calm;
		B.bAutoForcePvpFlag = true;
		B.BrassYieldMult = 1.50f;
		B.VeinYieldMult = 1.50f;
		B.ContractRewardMult = 1.30f;
		B.CalmFogDensity = 0.020f;
		B.CalmFogColor = FLinearColor(0.30f, 0.075f, 0.055f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.26f, 0.050f, 0.085f, 1.0f);
		B.CalmSceneTint = FLinearColor(1.06f, 0.94f, 0.92f, 1.0f);
		OutBiomes.Add(B);
	}

	// 9. Полоса Шва (Между континентами, Тир VI — эндгейм Full-Loot) — docs/06 §3.9, docs/13 §14
	{
		FHoeBiomeProfile B;
		B.BiomeId = EHoeBiomeId::SeamBelt;
		B.BiomeTitle = FText::FromString(TEXT("Полоса Шва"));
		B.StationTitle = FText::FromString(TEXT("Разъезд Завесы"));
		B.ContinentLabel = TEXT("Межконтинентальный разлом");
		B.TierLabel = TEXT("Тир VI (Full-Loot)");
		B.GameplaySummary = TEXT("Вечная Явь, гравитация 0.68, жила ×3.0, импульс Тлена +1/10с и Full-Loot PvP");
		B.DominantFactionId = UHoeFactionComponent::CarversFactionId;
		B.BaseSecurityRule = EHoeZoneSecurityRule::SeamFullLoot;
		B.MinimumResonanceState = EHoeResonanceState::Manifest;
		B.VeinYieldMult = 3.0f;
		B.BrassYieldMult = 1.50f;
		B.ContractRewardMult = 1.50f;
		B.AmbientTaintDeltaPerPulse = 1;
		B.CalmFogDensity = 0.044f;
		B.CalmFogColor = FLinearColor(0.045f, 0.165f, 0.235f, 1.0f);
		B.AlarmFogColor = FLinearColor(0.110f, 0.055f, 0.245f, 1.0f);
		B.CalmSceneTint = FLinearColor(0.90f, 1.01f, 1.08f, 1.0f);
		OutBiomes.Add(B);
	}
}

const FHoeBiomeProfile& FHoeBiomeLibrary::GetProfile(EHoeBiomeId BiomeId)
{
	const UHoeCombatSettings& Settings = UHoeCombatSettings::Get();
	if (!Settings.BiomeCatalogAsset.IsNull())
	{
		if (const UHoeBiomeCatalogAsset* Asset = Settings.BiomeCatalogAsset.LoadSynchronous())
		{
			for (const FHoeBiomeProfile& Entry : Asset->Biomes)
			{
				if (Entry.BiomeId == BiomeId)
				{
					return Entry;
				}
			}
		}
	}

	static TArray<FHoeBiomeProfile> Cached;
	if (Cached.Num() == 0)
	{
		BuildCanonicalBiomes(Cached);
	}
	const int32 Idx = FMath::Clamp(static_cast<int32>(BiomeId), 0, Cached.Num() - 1);
	return Cached[Idx];
}

FHoeStationSkinPalette FHoeBiomeLibrary::GetStationSkin(EHoeBiomeId BiomeId)
{
	FHoeStationSkinPalette S;
	switch (BiomeId)
	{
		case EHoeBiomeId::MistyMarshes:
			S.PlatformSwatch = EHoePaletteSwatch::TarredTimber;
			S.CanopyRoofSwatch = EHoePaletteSwatch::WaxedCanvas;
			S.PillarSwatch = EHoePaletteSwatch::BrassPatina;
			S.SleeperSwatch = EHoePaletteSwatch::TarredTimber;
			S.FoliageAccentSwatch = EHoePaletteSwatch::BrassPatina;
			S.CanopyLanternColor = FLinearColor(1.0f, 0.66f, 0.25f);
			break;

		case EHoeBiomeId::MistyHarbour:
			S.PlatformSwatch = EHoePaletteSwatch::KilnBrick;
			S.CanopyRoofSwatch = EHoePaletteSwatch::BrassPatina;
			S.PillarSwatch = EHoePaletteSwatch::RailSteel;
			S.SleeperSwatch = EHoePaletteSwatch::Fieldstone;
			S.FoliageAccentSwatch = EHoePaletteSwatch::BrassPatina;
			S.CanopyLanternColor = FLinearColor(1.0f, 0.60f, 0.20f);
			break;

		case EHoeBiomeId::SteppeOfChariots:
			S.PlatformSwatch = EHoePaletteSwatch::Fieldstone;
			S.CanopyRoofSwatch = EHoePaletteSwatch::WaxedCanvas;
			S.PillarSwatch = EHoePaletteSwatch::RailSteel;
			S.SleeperSwatch = EHoePaletteSwatch::TarredTimber;
			S.FoliageAccentSwatch = EHoePaletteSwatch::WaxedCanvas;
			S.CanopyLanternColor = FLinearColor(1.0f, 0.72f, 0.30f);
			break;

		case EHoeBiomeId::CapitalValt:
			S.PlatformSwatch = EHoePaletteSwatch::KilnBrick;
			S.CanopyRoofSwatch = EHoePaletteSwatch::WornBrass;
			S.PillarSwatch = EHoePaletteSwatch::WornBrass;
			S.SleeperSwatch = EHoePaletteSwatch::Fieldstone;
			S.FoliageAccentSwatch = EHoePaletteSwatch::WornBrass;
			S.CanopyLanternColor = FLinearColor(1.0f, 0.78f, 0.36f);
			break;

		case EHoeBiomeId::RustDunesRim:
			S.PlatformSwatch = EHoePaletteSwatch::Fieldstone;
			S.CanopyRoofSwatch = EHoePaletteSwatch::BrassPatina;
			S.PillarSwatch = EHoePaletteSwatch::WornBrass;
			S.SleeperSwatch = EHoePaletteSwatch::RailSteel;
			S.FoliageAccentSwatch = EHoePaletteSwatch::AshwoodLarchFoliage;
			S.CanopyLanternColor = FLinearColor(1.0f, 0.50f, 0.16f);
			break;

		case EHoeBiomeId::FungalLowlands:
			S.PlatformSwatch = EHoePaletteSwatch::VeinFlesh;
			S.CanopyRoofSwatch = EHoePaletteSwatch::BrassPatina;
			S.PillarSwatch = EHoePaletteSwatch::BrassPatina;
			S.SleeperSwatch = EHoePaletteSwatch::VeinFlesh;
			S.FoliageAccentSwatch = EHoePaletteSwatch::CorruptedViolet;
			S.CanopyLanternColor = FLinearColor(0.95f, 0.56f, 0.24f);
			break;

		case EHoeBiomeId::EmberSanctuary:
			S.PlatformSwatch = EHoePaletteSwatch::Fieldstone;
			S.CanopyRoofSwatch = EHoePaletteSwatch::ShrineBlackMetal;
			S.PillarSwatch = EHoePaletteSwatch::WornBrass;
			S.SleeperSwatch = EHoePaletteSwatch::KilnBrick;
			S.FoliageAccentSwatch = EHoePaletteSwatch::WarmLanternGlow;
			S.CanopyLanternColor = FLinearColor(1.0f, 0.44f, 0.14f);
			break;

		case EHoeBiomeId::SeamBelt:
			S.PlatformSwatch = EHoePaletteSwatch::ShrineBlackMetal;
			S.CanopyRoofSwatch = EHoePaletteSwatch::CorruptedViolet;
			S.PillarSwatch = EHoePaletteSwatch::ColdVeinPulse;
			S.SleeperSwatch = EHoePaletteSwatch::ShrineBlackMetal;
			S.FoliageAccentSwatch = EHoePaletteSwatch::ColdVeinPulse;
			S.CanopyLanternColor = FLinearColor(0.22f, 0.92f, 0.98f);
			break;

		case EHoeBiomeId::Ashwood:
		default:
			break;
	}
	return S;
}
