#include "HoeHUD.h"
#include "Campaign/HoeSeasonCampaignManager.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeManager.h"

#include "Engine/Canvas.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	const TCHAR* StateToString(EHoeCombatState State)
	{
		switch (State)
		{
			case EHoeCombatState::Idle:     return TEXT("Свободен");
			case EHoeCombatState::WindUp:   return TEXT("Замах");
			case EHoeCombatState::Active:   return TEXT("Удар");
			case EHoeCombatState::Recovery: return TEXT("Возврат");
			case EHoeCombatState::Blocking: return TEXT("Блок");
			case EHoeCombatState::Parrying: return TEXT("ПАРИРОВАНИЕ");
			case EHoeCombatState::Dodging:  return TEXT("Рывок");
			default:                        return TEXT("—");
		}
	}
}

void AHoeHUD::DrawHUD()
{
	Super::DrawHUD();

	// NB: GetOwningPlayerPawn не существует — канонический путь у AHUD это GetOwningPawn() (docs UE 5.8 AHUD).
	APawn* Pawn = GetOwningPawn();
	if (!Pawn || !Canvas)
	{
		return;
	}

	const UHoeHealthComponent* Health = Pawn->FindComponentByClass<UHoeHealthComponent>();
	const UHoeStaminaComponent* Stamina = Pawn->FindComponentByClass<UHoeStaminaComponent>();
	const UHoeCombatComponent* Combat = Pawn->FindComponentByClass<UHoeCombatComponent>();

	constexpr float Margin = 20.0f;
	constexpr float BarWidth = 320.0f;
	constexpr float BarHeight = 18.0f;
	constexpr float BarGap = 6.0f;

	float Y = Margin;

	if (Health)
	{
		const float Ratio = Health->GetMax() > 0.0f ? Health->GetCurrent() / Health->GetMax() : 0.0f;
		DrawBar(Margin, Y, BarWidth, BarHeight, Ratio, FLinearColor(0.15f, 0.85f, 0.20f, 0.9f), FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
		DrawText(FString::Printf(TEXT("HP %.0f/%.0f"), Health->GetCurrent(), Health->GetMax()), FLinearColor::White, Margin + 8.0f, Y + 2.0f);
		Y += BarHeight + BarGap;
	}

	if (Stamina)
	{
		const float Ratio = Stamina->GetMax() > 0.0f ? Stamina->GetCurrent() / Stamina->GetMax() : 0.0f;
		DrawBar(Margin, Y, BarWidth, BarHeight, Ratio, FLinearColor(0.95f, 0.85f, 0.20f, 0.9f), FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
		DrawText(FString::Printf(TEXT("Стамина %.0f/%.0f"), Stamina->GetCurrent(), Stamina->GetMax()), FLinearColor::White, Margin + 8.0f, Y + 2.0f);
		Y += BarHeight + BarGap;
	}

	const UHoeResonanceToolComponent* ResTools = Pawn->FindComponentByClass<UHoeResonanceToolComponent>();
	if (Combat || ResTools)
	{
		const float HeatRatio = ResTools ? (ResTools->GetHeatPct() / 100.0f) : 0.0f;
		const bool bOver = ResTools && ResTools->IsOverheated();
		const FLinearColor HeatFill = bOver
			? FLinearColor(0.95f, 0.18f, 0.15f, 0.92f)
			: (HeatRatio > 0.65f ? FLinearColor(0.98f, 0.55f, 0.12f, 0.90f) : FLinearColor(0.16f, 0.78f, 0.92f, 0.88f));
		DrawBar(Margin, Y, BarWidth, BarHeight, HeatRatio, HeatFill, FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));

		FString WeaponPart = TEXT("Оружие");
		if (Combat)
		{
			WeaponPart = UHoeCombatComponent::GetWeaponDisplayName(Combat->GetWeaponClass());
			if (Combat->GetWeaponClass() == EHoeWeaponClass::SteamRifle)
			{
				WeaponPart += Combat->IsRifleReloading()
					? TEXT(" [затвор...]")
					: FString::Printf(TEXT(" [%d/%d]"), Combat->GetRifleAmmo(), Combat->GetMaxRifleAmmo());
			}
		}

		FString ToolPart = TEXT("—");
		if (ResTools)
		{
			ToolPart = FString::Printf(
				TEXT("%s%s · %.0f%%%s"),
				UHoeResonanceToolComponent::GetToolDisplayName(ResTools->GetActiveTool()),
				ResTools->IsShieldMemoryArmed() ? TEXT(" [ВЗВ]") : TEXT(""),
				ResTools->GetHeatPct(),
				bOver ? TEXT(" ОТКАЗ!") : TEXT(""));
		}

		DrawText(
			FString::Printf(TEXT("[Tab] %s | [=] %s"), *WeaponPart, *ToolPart),
			bOver ? FLinearColor(1.0f, 0.45f, 0.45f) : FLinearColor::White,
			Margin + 8.0f,
			Y + 2.0f);
		Y += BarHeight + BarGap;
	}

	if (Combat)
	{
		const EHoeCombatState State = Combat->GetState();
		FLinearColor StateColor = FLinearColor::White;
		if (State == EHoeCombatState::Blocking) { StateColor = FLinearColor(0.75f, 0.75f, 0.75f); }
		else if (State == EHoeCombatState::Parrying) { StateColor = FLinearColor(1.0f, 0.9f, 0.2f); }
		else if (State == EHoeCombatState::Dodging) { StateColor = FLinearColor(0.2f, 0.9f, 0.9f); }

		DrawText(FString::Printf(TEXT("Состояние: %s"), StateToString(State)), StateColor, Margin, Y + 2.0f);
	}

	// Провинция из 9 биомов релиза + Резонанс-погода и 6 публичных «Явлений» (спринты 6, 14, 22–23).
	{
		const UWorld* HudWorld = GetWorld();
		const EHoeBiomeId CurBiome = AHoeBiomeManager::FindActiveBiome(HudWorld);
		const FHoeBiomeProfile& BProf = FHoeBiomeLibrary::GetProfile(CurBiome);
		const FString BiomePrefix = FString::Printf(TEXT("[Ins] %d/9 %s (ст. «%s», %s)"),
			static_cast<int32>(CurBiome) + 1,
			*BProf.BiomeTitle.ToString(),
			*BProf.StationTitle.ToString(),
			*BProf.TierLabel);

		if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(HudWorld, AHoeWeatherDirector::StaticClass())))
		{
			const EHoeResonanceState Resonance = Weather->GetState();
			const EHoeManifestationType Manif = Weather->GetActiveManifestation();
			FLinearColor WeatherColor = FLinearColor::White;
			if (Resonance == EHoeResonanceState::Alarm) { WeatherColor = FLinearColor(1.0f, 0.55f, 0.1f); }
			else if (Resonance == EHoeResonanceState::Manifest) { WeatherColor = FLinearColor(0.6f, 0.4f, 0.95f); }

			const FString ManifSuffix = (Manif != EHoeManifestationType::None)
				? FString::Printf(TEXT(" · Явление [O]: %s"), AHoeManifestationSite::GetTypeName(Manif))
				: TEXT(" · [0/O/Del — Босс IV]");
			DrawText(
				FString::Printf(TEXT("%s | Резонанс: %s%s"), *BiomePrefix, AHoeWeatherDirector::GetStateName(Resonance), *ManifSuffix),
				WeatherColor, Margin, Y + 26.0f);
		}
		else
		{
			DrawText(BiomePrefix, FLinearColor(0.85f, 0.92f, 0.98f), Margin, Y + 26.0f);
		}
	}

	// Крафт и контур имплантов (спринты 8, 12 — эпик E5): ресурсы, выбранный чертёж (Z/R), слоты тела и вес жилы.
	if (const UHoeInventoryComponent* Inventory = Pawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		const FHoeItemDef* Selected = FHoeCraftLibrary::Find(Inventory->GetSelectedRecipeId());
		const FString RecipeStr = Selected
			? FString::Printf(TEXT("%s (%dл/%dж)"), *Selected->DisplayName, Selected->BrassCost, Selected->VeinCost)
			: TEXT("—");

		DrawText(
			FString::Printf(TEXT("Латунь %d · жила %d · предм. %d | Чертёж [Z/R]: %s"),
				Inventory->CountOf(FHoeCraftLibrary::BrassId()),
				Inventory->CountOf(FHoeCraftLibrary::VeinId()),
				Inventory->GetDistinctItemCount(),
				*RecipeStr),
			FLinearColor(0.85f, 0.75f, 0.45f), Margin, Y + 50.0f);

		const UHoeMasteryComponent* InvMastery = Pawn->FindComponentByClass<UHoeMasteryComponent>();
		const int32 EffMaxWeight = UHoeCombatSettings::Get().MaxVeinWeight
			+ ((InvMastery && InvMastery->HasActiveTechnique(EHoeMasteryTechnique::CarverPact)) ? 8 : 0);
		DrawText(
			FString::Printf(TEXT("Импланты %d/%d · вес жилы %d/%d · билд: урон %+.0f%%, реген %+.0f%%"),
				Inventory->GetEquippedImplantCount(),
				FHoeCraftLibrary::TotalBodySlots,
				Inventory->GetTotalVeinWeight(),
				EffMaxWeight,
				Inventory->GetTotalDamageBonusPct(),
				Inventory->GetTotalRegenBonusPct()),
			FLinearColor(0.45f, 0.88f, 0.90f), Margin, Y + 72.0f);
	}

	// Тлен-шкала 0..100 и Путь Эхо (спринты 8, 12, 20: молельня Синода [E] / обряд [↓] при >=100).
	if (const UHoeTaintComponent* Taint = Pawn->FindComponentByClass<UHoeTaintComponent>())
	{
		const int32 Value = Taint->GetTaint();
		const int32 MaxVal = Taint->GetMaxTaint();
		FLinearColor TaintColor = FLinearColor::White;
		if (Taint->IsEchoPathActive()) { TaintColor = FLinearColor(0.25f, 0.98f, 0.92f); }
		else if (Value >= 75) { TaintColor = FLinearColor(0.95f, 0.25f, 0.30f); }
		else if (Value >= 50) { TaintColor = FLinearColor(0.75f, 0.35f, 0.88f); }
		else if (Value >= 25) { TaintColor = FLinearColor(0.92f, 0.62f, 0.22f); }

		const FString EchoHint = (Value >= MaxVal || Taint->IsEchoPathActive()) ? TEXT(" · [↓] Путь Эхо") : TEXT("");
		DrawText(
			FString::Printf(TEXT("Тлен: %d/%d (%s)%s"), Value, MaxVal, Taint->GetThresholdLabel(), *EchoHint),
			TaintColor, Margin, Y + 94.0f);
	}

	// MMO-экономика слайса (спринт 13, эпик E7): колёсы, цех, почта-телеграф и режим стоек [H].
	if (const UHoeSocialEconomyComponent* Econ = Pawn->FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		const FString GuildStr = Econ->GetGuildId() > 0 ? Econ->GetGuildName() : TEXT("нет");
		const int32 ReadyMail = Econ->GetReadyMailCount();
		const int32 TransitMail = Econ->GetInTransitMailCount();
		const FString TransitStr = TransitMail > 0
			? FString::Printf(TEXT(" (+%d в пути, ~%.0fс)"), TransitMail, Econ->GetMinRemainingTransitSeconds())
			: TEXT("");

		DrawText(
			FString::Printf(TEXT("Колёсы: %d · Цех: %s · Почта: %d гот.%s | [H] %s"),
				Econ->GetWheels(),
				*GuildStr,
				ReadyMail,
				*TransitStr,
				UHoeSocialEconomyComponent::GetOpModeLabel(Econ->GetOpMode())),
			ReadyMail > 0 ? FLinearColor(0.35f, 1.0f, 0.55f) : FLinearColor(0.95f, 0.82f, 0.40f),
			Margin, Y + 116.0f);
	}

	// Репутация фракций (спринт 10, 14: 25 ступеней): рисуется строго на Canvas локального игрока.
	if (const UHoeFactionComponent* Factions = Pawn->FindComponentByClass<UHoeFactionComponent>())
	{
		DrawText(Factions->BuildHudSummaryLine(), FLinearColor(0.78f, 0.82f, 0.90f), Margin, Y + 138.0f);
	}

	// Контракты «Пепельного бора» (спринт 14, эпик E3: 30 контрактов Collect / Kill / Explore + слухи таверны).
	if (const UHoeSocialEconomyComponent* Econ = Pawn->FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		const UHoeInventoryComponent* InvForContract = Pawn->FindComponentByClass<UHoeInventoryComponent>();
		const bool bReady = Econ->IsActiveContractReady(InvForContract);
		DrawText(
			Econ->BuildContractHudLine(InvForContract),
			bReady ? FLinearColor(0.35f, 1.0f, 0.50f) : FLinearColor(0.92f, 0.88f, 0.65f),
			Margin,
			Y + 160.0f);
	}

	// Телеметрия закрытого теста и гейта G2 (спринт 15, эпик E8): KPI слайса и быстрые клавиши [,] [.] [/].
	if (const UHoeMetricsLogger* Metrics = Pawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		const FLinearColor KpiColor = Metrics->IsSliceImplantKpiReached()
			? FLinearColor(0.45f, 0.98f, 0.65f)
			: FLinearColor(0.68f, 0.74f, 0.80f);
		DrawText(Metrics->BuildG2HudLine(), KpiColor, Margin, Y + 182.0f);
	}

	// Горизонтальное Мастерство 12 промыслов × 100 тиров и 3 слота техник (спринт 20, F3.2).
	if (const UHoeMasteryComponent* Mastery = Pawn->FindComponentByClass<UHoeMasteryComponent>())
	{
		DrawText(Mastery->BuildHudSummaryLine(), FLinearColor(0.88f, 0.82f, 0.56f), Margin, Y + 204.0f);
	}

	// Территориальное PvP, Риск-зона «Шов» и Страхование экспедиций (спринт 21, F3.3).
	if (const UHoePvpTerritoryComponent* Pvp = Pawn->FindComponentByClass<UHoePvpTerritoryComponent>())
	{
		FLinearColor PvpColor(0.62f, 0.86f, 0.96f);
		if (Pvp->IsInSeamFullLoot())
		{
			PvpColor = FLinearColor(1.0f, 0.32f, 0.36f);
		}
		else if (Pvp->IsPvpFlagged() || Pvp->GetBloodBountyWheels() > 0)
		{
			PvpColor = FLinearColor(1.0f, 0.68f, 0.25f);
		}
		DrawText(Pvp->BuildHudSummaryLine(), PvpColor, Margin, Y + 226.0f);
	}

	// Личное купе VWS «Вечного Состава» + Провинциальная кампания S1 «Пепел» (спринт 24, F3.6).
	{
		const UHoeVwsCompartmentComponent* VwsHud = Pawn->FindComponentByClass<UHoeVwsCompartmentComponent>();
		const AHoeSeasonCampaignManager* CampHud = AHoeSeasonCampaignManager::Find(GetWorld());
		const FString VwsPart = VwsHud ? VwsHud->BuildHudSnippet() : TEXT("Купе VWS [Bksp]");
		const FString CampPart = CampHud
			? CampHud->BuildHudSnippet()
			: TEXT("Сезон S1 «Пепел» [Enter]: 1/4 Разведка · 0/400");
		const bool bS1Done = CampHud && (CampHud->GetStage() == EHoeCampaignStage::FirstBreathFinale);
		DrawText(
			FString::Printf(TEXT("%s | %s"), *VwsPart, *CampPart),
			bS1Done ? FLinearColor(1.0f, 0.88f, 0.32f) : FLinearColor(0.86f, 0.78f, 0.96f),
			Margin,
			Y + 248.0f);
	}

	// Персональная лента уведомлений игрока (крафт, Z/R чертёж, аукцион, цех, почта, контракты, бой):
	// изолирована внутри конкретного вьюпорта клиента — действия Игрока 1 не дублируются на экране Игрока 2.
	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Pawn))
	{
		TArray<FHoeHudToast> ActiveToasts;
		HoeChar->GatherActiveHudToasts(ActiveToasts);

		float ToastY = Y + 276.0f;
		constexpr float ToastHeight = 20.0f;
		constexpr float ToastGap = 4.0f;
		const float MaxToastWidth = FMath::Max(260.0f, Canvas->SizeX - Margin * 2.0f);

		for (const FHoeHudToast& Toast : ActiveToasts)
		{
			const float EstWidth = FMath::Clamp(static_cast<float>(Toast.Text.Len()) * 8.2f + 20.0f, 240.0f, MaxToastWidth);
			DrawRect(FLinearColor(0.0f, 0.0f, 0.0f, 0.62f), Margin - 4.0f, ToastY - 2.0f, EstWidth, ToastHeight);
			DrawText(Toast.Text, Toast.Color, Margin + 4.0f, ToastY);
			ToastY += ToastHeight + ToastGap;
		}
	}

	// Прицел в центре экрана (в овер-плечо зуме штуцера — латунное перекрестие Синода).
	const float CenterX = Canvas->SizeX * 0.5f;
	const float CenterY = Canvas->SizeY * 0.5f;
	const AHoeCharacter* AimChar = Cast<AHoeCharacter>(Pawn);
	if (AimChar && AimChar->IsRifleAiming())
	{
		const FLinearColor BrassSight(0.98f, 0.78f, 0.28f, 0.92f);
		DrawRect(BrassSight, CenterX - 18.0f, CenterY - 1.0f, 11.0f, 2.0f);
		DrawRect(BrassSight, CenterX + 7.0f,  CenterY - 1.0f, 11.0f, 2.0f);
		DrawRect(BrassSight, CenterX - 1.0f,  CenterY - 18.0f, 2.0f, 11.0f);
		DrawRect(BrassSight, CenterX - 1.0f,  CenterY + 7.0f,  2.0f, 11.0f);
		DrawRect(FLinearColor(1.0f, 0.95f, 0.65f, 0.95f), CenterX - 1.5f, CenterY - 1.5f, 3.0f, 3.0f);
	}
	else
	{
		DrawRect(FLinearColor(1.0f, 1.0f, 1.0f, 0.8f), CenterX - 2.0f, CenterY - 2.0f, 4.0f, 4.0f);
	}
}

void AHoeHUD::DrawBar(float X, float Y, float Width, float Height, float Ratio, const FLinearColor& Fill, const FLinearColor& Background)
{
	DrawRect(Background, X, Y, Width, Height);
	DrawRect(Fill, X, Y, Width * FMath::Clamp(Ratio, 0.0f, 1.0f), Height);
}
