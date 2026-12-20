#include "LiveOps/HoeSeasonSubsystem.h"
#include "LiveOps/HoeLiveOpsSettings.h"
#include "LiveOps/HoeSeasonProvider.h"
#include "Character/HoeCharacter.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Zone/HoeShardSubsystem.h"

#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFeaturesSubsystem.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeSeason, Log, All);

// ============================================================================
// Процесс-глобальное состояние сезона (Game Feature-активация действует на весь процесс)
// ============================================================================

namespace HoeSeasonState
{
	static IHoeSeasonProvider* Provider = nullptr;
	static FString ProviderPlugin;
	static EHoeSeasonControlMode Mode = EHoeSeasonControlMode::Schedule;
	static FString ForcedPlugin;
	static TMap<FName, bool> FlagOverrides;
	static TSet<FString> PluginsInFlight;
	static FString LastDecisionReason = TEXT("not_evaluated");
	static FString LastDesiredPlugin;
	static bool bCommandLineParsed = false;

	static constexpr int32 SeasonToastKey = 258;

	static const FName FlagContributions(TEXT("Season.Contributions"));
	static const FName FlagDirectSupply(TEXT("Season.DirectSupply"));

	static const TCHAR* ModeName(EHoeSeasonControlMode InMode)
	{
		switch (InMode)
		{
			case EHoeSeasonControlMode::ForcedOn:  return TEXT("forced_on");
			case EHoeSeasonControlMode::ForcedOff: return TEXT("forced_off");
			case EHoeSeasonControlMode::Schedule:
			default:                               return TEXT("schedule");
		}
	}

	template <typename FuncType>
	static void ForEachSeasonWorld(FuncType&& Func)
	{
		if (!GEngine)
		{
			return;
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType != EWorldType::PIE && Ctx.WorldType != EWorldType::Game)
			{
				continue;
			}
			UWorld* World = Ctx.World();  // метод, не поле
			if (!World)
			{
				continue;
			}
			if (UHoeSeasonSubsystem* Season = World->GetSubsystem<UHoeSeasonSubsystem>())
			{
				Func(*World, *Season);
			}
		}
	}

	static bool IsAuthorityWorld(const UWorld* World)
	{
		return World && World->GetNetMode() != NM_Client;
	}

	static void BroadcastToast(UWorld& World, FColor Color, const FString& Message)
	{
		if (!IsAuthorityWorld(&World))
		{
			return;
		}
		for (TActorIterator<AHoeCharacter> It(&World); It; ++It)
		{
			if (AHoeCharacter* PlayerChar = *It)
			{
				AHoeCharacter::NotifyActorToast(PlayerChar, SeasonToastKey, 7.0f, Color, Message);
			}
		}
	}

	static void ScreenNote(FColor Color, const FString& Message)
	{
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 8.0f, Color, Message);
		}
	}

	/** Разбор -HoeSeason=<Plugin|off> и -HoeFlag=A:0,B:1 (однократно на процесс). */
	static void ParseCommandLineOnce()
	{
		if (bCommandLineParsed)
		{
			return;
		}
		bCommandLineParsed = true;

		FString SeasonArg;
		if (FParse::Value(FCommandLine::Get(), TEXT("HoeSeason="), SeasonArg) && !SeasonArg.IsEmpty())
		{
			if (SeasonArg.Equals(TEXT("off"), ESearchCase::IgnoreCase) || SeasonArg.Equals(TEXT("none"), ESearchCase::IgnoreCase))
			{
				Mode = EHoeSeasonControlMode::ForcedOff;
				ForcedPlugin.Reset();
			}
			else if (!SeasonArg.Equals(TEXT("schedule"), ESearchCase::IgnoreCase))
			{
				Mode = EHoeSeasonControlMode::ForcedOn;
				ForcedPlugin = SeasonArg;
			}
			UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] -HoeSeason=%s -> режим %s"), *SeasonArg, ModeName(Mode));
		}

		FString FlagArg;
		if (FParse::Value(FCommandLine::Get(), TEXT("HoeFlag="), FlagArg, false) && !FlagArg.IsEmpty())
		{
			TArray<FString> Pairs;
			FlagArg.ParseIntoArray(Pairs, TEXT(","), true);
			for (const FString& Pair : Pairs)
			{
				FString Name;
				FString Value;
				if (!Pair.Split(TEXT(":"), &Name, &Value))
				{
					Name = Pair;
					Value = TEXT("1");
				}
				Name.TrimStartAndEndInline();
				Value.TrimStartAndEndInline();
				if (Name.IsEmpty())
				{
					continue;
				}
				const bool bOn = !(Value == TEXT("0") || Value.Equals(TEXT("false"), ESearchCase::IgnoreCase) || Value.Equals(TEXT("off"), ESearchCase::IgnoreCase));
				FlagOverrides.Add(FName(*Name), bOn);
				UE_LOG(LogHoeSeason, Display, TEXT("[HOE FLAG] -HoeFlag: %s = %s"), *Name, bOn ? TEXT("1") : TEXT("0"));
			}
		}
	}

	static bool GetPluginUrl(const FString& PluginName, FString& OutUrl)
	{
		if (PluginName.IsEmpty() || !GEngine)
		{
			return false;
		}
		return UGameFeaturesSubsystem::Get().GetPluginURLByName(PluginName, OutUrl);
	}

	static bool IsPluginActive(const FString& PluginName, bool bCountActivating)
	{
		FString Url;
		if (!GetPluginUrl(PluginName, Url))
		{
			return false;
		}
		return UGameFeaturesSubsystem::Get().IsGameFeaturePluginActive(Url, bCountActivating);
	}

	static void ActivatePlugin(const FString& PluginName, const TCHAR* Trigger)
	{
		FString Url;
		if (!GetPluginUrl(PluginName, Url))
		{
			UE_LOG(LogHoeSeason, Error,
				TEXT("[HOE SEASON] Game Feature-плагин %s не найден (нужны HOE/Plugins/GameFeatures/%s/%s.uplugin и запись в HOE.uproject)"),
				*PluginName, *PluginName, *PluginName);
			ScreenNote(FColor::Red, FString::Printf(TEXT("[SEASON] Плагин %s не найден — см. docs/QUICKSTART_GAME_FEATURE_S1.md"), *PluginName));
			return;
		}
		if (PluginsInFlight.Contains(PluginName))
		{
			return;
		}
		PluginsInFlight.Add(PluginName);
		UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] Активация %s (%s) ..."), *PluginName, Trigger);

		const FString PluginNameCopy = PluginName;
		UGameFeaturesSubsystem::Get().LoadAndActivateGameFeaturePlugin(
			Url,
			FGameFeaturePluginLoadComplete::CreateLambda([PluginNameCopy](const UE::GameFeatures::FResult& Result)
			{
				PluginsInFlight.Remove(PluginNameCopy);
				if (Result.HasError())
				{
					UE_LOG(LogHoeSeason, Error, TEXT("[HOE SEASON] Активация %s не удалась: %s"), *PluginNameCopy, *Result.GetError());
					ScreenNote(FColor::Red, FString::Printf(TEXT("[SEASON] %s не активирован: %s"), *PluginNameCopy, *Result.GetError()));
					return;
				}
				if (Provider == nullptr || ProviderPlugin != PluginNameCopy)
				{
					UE_LOG(LogHoeSeason, Warning,
						TEXT("[HOE SEASON] %s активен, но провайдер сезона не зарегистрирован: в GameFeatureData нет действия «HOE: Register Season» (tools/ue-editor/create_season_game_feature_data.py)"),
						*PluginNameCopy);
					ScreenNote(FColor::Orange, FString::Printf(TEXT("[SEASON] %s активен без действия регистрации — запустите create_season_game_feature_data.py"), *PluginNameCopy));
					return;
				}
				UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] %s активен"), *PluginNameCopy);
			}));
	}

	static void DeactivatePlugin(const FString& PluginName, const TCHAR* Trigger)
	{
		FString Url;
		if (!GetPluginUrl(PluginName, Url))
		{
			return;
		}
		UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] Деактивация %s (%s)"), *PluginName, Trigger);
		UGameFeaturesSubsystem::Get().DeactivateGameFeaturePlugin(Url);
	}

	static UWorld* FindAuthorityGameWorld()
	{
		UWorld* Found = nullptr;
		ForEachSeasonWorld([&Found](UWorld& World, UHoeSeasonSubsystem&)
		{
			if (!Found && IsAuthorityWorld(&World))
			{
				Found = &World;
			}
		});
		return Found;
	}

	// ------------------------------------------------------------------ консоль

	static void ConsoleStatus()
	{
		const FString Report = UHoeSeasonSubsystem::BuildStatusReport();
		TArray<FString> Lines;
		Report.ParseIntoArrayLines(Lines);
		for (const FString& Line : Lines)
		{
			UE_LOG(LogHoeSeason, Display, TEXT("%s"), *Line);
		}
		ScreenNote(FColor::Cyan, Lines.Num() > 0 ? Lines[0] : Report);
	}

	static void ConsoleActivate(const TArray<FString>& Args)
	{
		FString PluginName = Args.Num() > 0 ? Args[0] : FString();
		if (PluginName.IsEmpty())
		{
			for (const FHoeContentWave& Wave : UHoeLiveOpsSettings::Get().ContentWaves)
			{
				if (!Wave.GameFeaturePlugin.IsEmpty())
				{
					PluginName = Wave.GameFeaturePlugin;
					break;
				}
			}
		}
		if (PluginName.IsEmpty())
		{
			UE_LOG(LogHoeSeason, Warning, TEXT("[HOE SEASON] hoe.Season.Activate <Plugin>: имя плагина не задано и в ContentWaves пусто"));
			return;
		}
		UHoeSeasonSubsystem::SetControlMode(EHoeSeasonControlMode::ForcedOn, PluginName);
		ScreenNote(FColor::Green, FString::Printf(TEXT("[SEASON] Принудительно включён %s"), *PluginName));
	}

	static void ConsoleDeactivate()
	{
		UHoeSeasonSubsystem::SetControlMode(EHoeSeasonControlMode::ForcedOff, FString());
		ScreenNote(FColor::Orange, TEXT("[SEASON] Сезонный контент принудительно выключен (hoe.Season.Schedule — вернуть расписание)"));
	}

	static void ConsoleSchedule()
	{
		UHoeSeasonSubsystem::SetControlMode(EHoeSeasonControlMode::Schedule, FString());
		FString Reason;
		const FString Desired = UHoeSeasonSubsystem::ResolveDesiredPlugin(Reason);
		ScreenNote(FColor::Cyan, FString::Printf(TEXT("[SEASON] Режим расписания: %s (%s)"),
			Desired.IsEmpty() ? TEXT("межсезонье") : *Desired, *Reason));
	}

	static void ConsoleAddPoints(const TArray<FString>& Args)
	{
#if !UE_BUILD_SHIPPING
		UWorld* World = FindAuthorityGameWorld();
		if (!World || !Provider)
		{
			UE_LOG(LogHoeSeason, Warning, TEXT("[HOE SEASON] hoe.Season.AddPoints: нет серверного мира или сезон не активен"));
			return;
		}
		const FString TrackArg = Args.Num() > 0 ? Args[0].ToLower() : FString(TEXT("craft"));
		const int32 Points = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 100;
		EHoeCampaignRoleTrack Track = EHoeCampaignRoleTrack::CraftAndLine;
		if (TrackArg.StartsWith(TEXT("rec")))
		{
			Track = EHoeCampaignRoleTrack::ReconAndCaravan;
		}
		else if (TrackArg.StartsWith(TEXT("com")))
		{
			Track = EHoeCampaignRoleTrack::CombatAndSeam;
		}
		Provider->DebugAddPoints(World, Track, Points);
		UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] hoe.Season.AddPoints %s %d"), *TrackArg, Points);
#else
		UE_LOG(LogHoeSeason, Warning, TEXT("[HOE SEASON] hoe.Season.AddPoints недоступна в Shipping"));
#endif
	}

	static void ConsoleFlagList()
	{
		TSet<FName> Names;
		for (const FHoeFeatureFlag& Flag : UHoeLiveOpsSettings::Get().FeatureFlags)
		{
			Names.Add(Flag.Name);
		}
		for (const TPair<FName, bool>& Pair : FlagOverrides)
		{
			Names.Add(Pair.Key);
		}
		for (const FName& Name : Names)
		{
			const bool* Override = FlagOverrides.Find(Name);
			UE_LOG(LogHoeSeason, Display, TEXT("[HOE FLAG] %s = %d%s"),
				*Name.ToString(), UHoeSeasonSubsystem::IsFeatureEnabled(Name) ? 1 : 0, Override ? TEXT(" (override)") : TEXT(""));
		}
		ScreenNote(FColor::Cyan, FString::Printf(TEXT("[FLAG] флагов: %d (список в логе)"), Names.Num()));
	}

	static void ConsoleFlagSet(const TArray<FString>& Args)
	{
		if (Args.Num() < 2)
		{
			UE_LOG(LogHoeSeason, Warning, TEXT("[HOE FLAG] hoe.Flag.Set <Name> <0|1|reset>"));
			return;
		}
		const FName Name(*Args[0]);
		if (Args[1].Equals(TEXT("reset"), ESearchCase::IgnoreCase))
		{
			UHoeSeasonSubsystem::ClearFeatureFlagOverride(Name);
		}
		else
		{
			UHoeSeasonSubsystem::SetFeatureFlagOverride(Name, Args[1] != TEXT("0"));
		}
		ScreenNote(FColor::Cyan, FString::Printf(TEXT("[FLAG] %s = %d"), *Name.ToString(), UHoeSeasonSubsystem::IsFeatureEnabled(Name) ? 1 : 0));
	}

	static FAutoConsoleCommand CCmdSeasonStatus(
		TEXT("hoe.Season.Status"),
		TEXT("Состояние контент-волн: режим, открытые волны, активный Game Feature-плагин сезона, флаги."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleStatus));

	static FAutoConsoleCommand CCmdSeasonActivate(
		TEXT("hoe.Season.Activate"),
		TEXT("Принудительно включить сезон: hoe.Season.Activate [GF_Season1_Ashes] (без аргумента — плагин первой волны)."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&ConsoleActivate));

	static FAutoConsoleCommand CCmdSeasonDeactivate(
		TEXT("hoe.Season.Deactivate"),
		TEXT("Принудительно выключить сезонный контент (прогресс сохраняется в region_ashwood.json)."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleDeactivate));

	static FAutoConsoleCommand CCmdSeasonSchedule(
		TEXT("hoe.Season.Schedule"),
		TEXT("Вернуть управление сезоном расписанию ContentWaves из DefaultGame.ini."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleSchedule));

	static FAutoConsoleCommand CCmdSeasonAddPoints(
		TEXT("hoe.Season.AddPoints"),
		TEXT("Отладка: hoe.Season.AddPoints <craft|recon|combat> <N> — начислить очки активному сезону (не Shipping)."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&ConsoleAddPoints));

	static FAutoConsoleCommand CCmdFlagList(
		TEXT("hoe.Flag.List"),
		TEXT("Список серверных флагов фич и их значений."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleFlagList));

	static FAutoConsoleCommand CCmdFlagSet(
		TEXT("hoe.Flag.Set"),
		TEXT("hoe.Flag.Set <Name> <0|1|reset> — переопределить серверный флаг фичи на время процесса."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&ConsoleFlagSet));
}

// ============================================================================
// Жизненный цикл подсистемы мира
// ============================================================================

bool UHoeSeasonSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	if (!World)
	{
		return false;
	}
	return World->WorldType == EWorldType::Game
		|| World->WorldType == EWorldType::PIE;
}

void UHoeSeasonSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	HoeSeasonState::ParseCommandLineOnce();
	CachedSnapshots.Reset();
}

void UHoeSeasonSubsystem::Deinitialize()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ScheduleTimerHandle);
	}
	CachedSnapshots.Reset();
	Super::Deinitialize();
}

void UHoeSeasonSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	if (IsRunningCommandlet())
	{
		return;
	}

	// Клиент тоже приводит плагины к расписанию: классы сезона (менеджер, шрам) должны существовать для репликации.
	ApplyDesiredState(TEXT("WorldBeginPlay"));

	if (HoeSeasonState::Provider && HoeSeasonState::IsAuthorityWorld(&InWorld))
	{
		HoeSeasonState::Provider->OnWorldReady(&InWorld);
	}

	const float Interval = FMath::Clamp(UHoeLiveOpsSettings::Get().ScheduleCheckIntervalSeconds, 5.0f, 3600.0f);
	InWorld.GetTimerManager().SetTimer(ScheduleTimerHandle, this, &UHoeSeasonSubsystem::OnScheduleTimer, Interval, true);
}

void UHoeSeasonSubsystem::OnScheduleTimer()
{
	ApplyDesiredState(TEXT("ScheduleTimer"));
}

void UHoeSeasonSubsystem::CacheSnapshot(const FString& Key, const TSharedPtr<FJsonObject>& Snapshot)
{
	if (!Key.IsEmpty() && Snapshot.IsValid())
	{
		CachedSnapshots.Add(Key, Snapshot);
	}
}

// ============================================================================
// Реестр провайдера
// ============================================================================

void UHoeSeasonSubsystem::RegisterProvider(IHoeSeasonProvider* InProvider, const FString& PluginName)
{
	if (!InProvider)
	{
		return;
	}
	if (HoeSeasonState::Provider == InProvider)
	{
		return;
	}
	if (HoeSeasonState::Provider)
	{
		UE_LOG(LogHoeSeason, Warning, TEXT("[HOE SEASON] Сезон %s заменяет активный %s (одновременно активен один сезон)"),
			*InProvider->GetSeasonId().ToString(), *HoeSeasonState::Provider->GetSeasonId().ToString());
		UnregisterProvider(HoeSeasonState::Provider);
	}

	HoeSeasonState::Provider = InProvider;
	HoeSeasonState::ProviderPlugin = PluginName;
	UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] Зарегистрирован сезон %s (%s) из плагина %s"),
		*InProvider->GetSeasonId().ToString(), *InProvider->GetDisplayName(), *PluginName);

	const FString Key = InProvider->GetSnapshotKey();
	HoeSeasonState::ForEachSeasonWorld([InProvider, &Key](UWorld& World, UHoeSeasonSubsystem& Season)
	{
		if (!HoeSeasonState::IsAuthorityWorld(&World) || !World.HasBegunPlay())
		{
			return;
		}
		InProvider->OnWorldReady(&World);
		if (const TSharedPtr<FJsonObject>* Cached = Season.CachedSnapshots.Find(Key))
		{
			if (Cached->IsValid())
			{
				InProvider->RestoreSnapshot(&World, *Cached->Get());
			}
		}
		HoeSeasonState::BroadcastToast(World, FColor::Cyan,
			FString::Printf(TEXT("[КОНТЕНТ-ВОЛНА] Открыт %s — Стенд Летописца и [Enter] принимают вклад."), *InProvider->GetDisplayName()));
	});
}

void UHoeSeasonSubsystem::UnregisterProvider(IHoeSeasonProvider* InProvider)
{
	if (!InProvider || HoeSeasonState::Provider != InProvider)
	{
		return;
	}

	const FString Key = InProvider->GetSnapshotKey();
	const FString Title = InProvider->GetDisplayName();
	TArray<TWeakObjectPtr<UWorld>> WorldsToSave;

	HoeSeasonState::ForEachSeasonWorld([InProvider, &Key, &Title, &WorldsToSave](UWorld& World, UHoeSeasonSubsystem& Season)
	{
		if (!HoeSeasonState::IsAuthorityWorld(&World))
		{
			return;
		}
		Season.CacheSnapshot(Key, InProvider->CaptureSnapshot(&World));
		InProvider->OnWorldTeardown(&World);
		WorldsToSave.Add(&World);
		HoeSeasonState::BroadcastToast(World, FColor::Silver,
			FString::Printf(TEXT("[КОНТЕНТ-ВОЛНА] %s закрыт. Прогресс сохранён до следующей активации."), *Title));
	});

	HoeSeasonState::Provider = nullptr;
	HoeSeasonState::ProviderPlugin.Reset();
	UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] Сезон %s снят"), *InProvider->GetSeasonId().ToString());

	for (const TWeakObjectPtr<UWorld>& WeakWorld : WorldsToSave)
	{
		if (UWorld* World = WeakWorld.Get())
		{
			if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persist->SaveAllActiveSnapshots(TEXT("SeasonDeactivated"));
			}
		}
	}
}

void UHoeSeasonSubsystem::ForgetProvider(IHoeSeasonProvider* InProvider)
{
	if (InProvider && HoeSeasonState::Provider == InProvider)
	{
		HoeSeasonState::Provider = nullptr;
		HoeSeasonState::ProviderPlugin.Reset();
	}
}

IHoeSeasonProvider* UHoeSeasonSubsystem::GetProvider()
{
	return HoeSeasonState::Provider;
}

bool UHoeSeasonSubsystem::IsSeasonActive()
{
	return HoeSeasonState::Provider != nullptr;
}

// ============================================================================
// Маршрутизация из ядра
// ============================================================================

void UHoeSeasonSubsystem::AddContribution(UWorld* World, APawn* ContributorPawn, EHoeCampaignRoleTrack Track, int32 Points, const TCHAR* SourceLabel, bool bSilentMinor)
{
	if (!HoeSeasonState::Provider || !HoeSeasonState::IsAuthorityWorld(World) || Points <= 0)
	{
		return;
	}
	if (!IsFeatureEnabled(HoeSeasonState::FlagContributions))
	{
		return;
	}
	HoeSeasonState::Provider->AddContribution(World, ContributorPawn, Track, Points, SourceLabel, bSilentMinor);
	// Спринт 30 / F4.5: в топологии шарда вклад зоны суммируется в метасервере (общая кампания всех процессов).
	UHoeShardSubsystem::ReportCampaignContribution(World, Track, Points);
}

FString UHoeSeasonSubsystem::GetOffSeasonMessage()
{
	return TEXT("[ЛЕТОПИСЕЦ] Межсезонье: контент-волна не активна. Хроника прошлых сезонов сохранена, вклад откроется со следующей волной.");
}

bool UHoeSeasonSubsystem::SubmitDirectSupply(UWorld* World, APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor)
{
	if (!HoeSeasonState::Provider)
	{
		OutColor = FColor::Silver;
		OutDispatchMessage = GetOffSeasonMessage();
		return false;
	}
	if (!IsFeatureEnabled(HoeSeasonState::FlagDirectSupply))
	{
		OutColor = FColor::Orange;
		OutDispatchMessage = FString::Printf(TEXT("[ЛЕТОПИСЕЦ] Поставки в фонд %s временно закрыты (флаг Season.DirectSupply)."),
			*HoeSeasonState::Provider->GetDisplayName());
		return false;
	}
	if (!HoeSeasonState::IsAuthorityWorld(World))
	{
		return false;
	}
	return HoeSeasonState::Provider->SubmitDirectSupply(World, ContributorPawn, OutDispatchMessage, OutColor);
}

FString UHoeSeasonSubsystem::BuildHudSnippet(const UWorld* World, bool& bOutHighlight)
{
	bOutHighlight = false;
	if (!HoeSeasonState::Provider)
	{
		return TEXT("Сезон: межсезонье (контент-волна не активна)");
	}
	return HoeSeasonState::Provider->BuildHudSnippet(World, bOutHighlight);
}

void UHoeSeasonSubsystem::FillMetrics(const UWorld* World, FJsonObject& OutJson)
{
	OutJson.SetStringField(TEXT("season_active_id"), HoeSeasonState::Provider ? HoeSeasonState::Provider->GetSeasonId().ToString() : FString(TEXT("none")));
	OutJson.SetStringField(TEXT("season_control_mode"), HoeSeasonState::ModeName(HoeSeasonState::Mode));
	OutJson.SetStringField(TEXT("season_wave_reason"), HoeSeasonState::LastDecisionReason);
	if (HoeSeasonState::Provider)
	{
		HoeSeasonState::Provider->FillMetrics(World, OutJson);
		return;
	}
	// Совместимость схемы KPI G3 (Спринт 24): поля S1 присутствуют и вне сезона.
	OutJson.SetNumberField(TEXT("season_s1_points"), 0);
	OutJson.SetStringField(TEXT("season_s1_stage"), TEXT("inactive"));
	OutJson.SetBoolField(TEXT("season_s1_world_scar_active"), false);
}

void UHoeSeasonSubsystem::EnsureSeasonDirectors(UWorld* World)
{
	if (HoeSeasonState::Provider && HoeSeasonState::IsAuthorityWorld(World))
	{
		HoeSeasonState::Provider->OnWorldReady(World);
	}
}

void UHoeSeasonSubsystem::WriteRegionSnapshot(UWorld* World, FJsonObject& Root)
{
	UHoeSeasonSubsystem* Season = World ? World->GetSubsystem<UHoeSeasonSubsystem>() : nullptr;
	if (HoeSeasonState::Provider)
	{
		const TSharedPtr<FJsonObject> Fresh = HoeSeasonState::Provider->CaptureSnapshot(World);
		if (Fresh.IsValid())
		{
			if (Season)
			{
				Season->CacheSnapshot(HoeSeasonState::Provider->GetSnapshotKey(), Fresh);
			}
			else
			{
				Root.SetObjectField(HoeSeasonState::Provider->GetSnapshotKey(), Fresh);
			}
		}
	}
	if (Season)
	{
		for (const TPair<FString, TSharedPtr<FJsonObject>>& Pair : Season->CachedSnapshots)
		{
			if (Pair.Value.IsValid())
			{
				Root.SetObjectField(Pair.Key, Pair.Value);
			}
		}
	}
}

void UHoeSeasonSubsystem::ReadRegionSnapshot(UWorld* World, const FJsonObject& Root)
{
	UHoeSeasonSubsystem* Season = World ? World->GetSubsystem<UHoeSeasonSubsystem>() : nullptr;
	const FString ActiveKey = HoeSeasonState::Provider ? HoeSeasonState::Provider->GetSnapshotKey() : FString();

	for (const TPair<FString, TSharedPtr<FJsonValue>>& Field : Root.Values)
	{
		if (!Field.Key.StartsWith(TEXT("season_")) || !Field.Value.IsValid() || Field.Value->Type != EJson::Object)
		{
			continue;
		}
		const TSharedPtr<FJsonObject> Obj = Field.Value->AsObject();
		if (!Obj.IsValid())
		{
			continue;
		}
		if (Season)
		{
			Season->CacheSnapshot(Field.Key, Obj);
		}
		if (HoeSeasonState::Provider && Field.Key == ActiveKey && HoeSeasonState::IsAuthorityWorld(World))
		{
			HoeSeasonState::Provider->RestoreSnapshot(World, *Obj);
		}
	}
}

// ============================================================================
// Контент-волны
// ============================================================================

EHoeSeasonControlMode UHoeSeasonSubsystem::GetControlMode()
{
	return HoeSeasonState::Mode;
}

void UHoeSeasonSubsystem::SetControlMode(EHoeSeasonControlMode NewMode, const FString& ForcedPluginName)
{
	HoeSeasonState::Mode = NewMode;
	HoeSeasonState::ForcedPlugin = (NewMode == EHoeSeasonControlMode::ForcedOn) ? ForcedPluginName : FString();
	UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] Режим %s %s"), HoeSeasonState::ModeName(NewMode), *HoeSeasonState::ForcedPlugin);
	ApplyDesiredState(TEXT("Console"));
}

bool UHoeSeasonSubsystem::IsWaveOpen(const FHoeContentWave& Wave, const FDateTime& NowUtc)
{
	if (!Wave.bEnabled || Wave.GameFeaturePlugin.IsEmpty())
	{
		return false;
	}
	FDateTime Start;
	if (!Wave.StartUtc.IsEmpty())
	{
		if (!FDateTime::ParseIso8601(*Wave.StartUtc, Start))
		{
			UE_LOG(LogHoeSeason, Warning, TEXT("[HOE SEASON] Волна %s: StartUtc «%s» не ISO-8601 — волна закрыта"), *Wave.WaveId.ToString(), *Wave.StartUtc);
			return false;
		}
		if (NowUtc < Start)
		{
			return false;
		}
	}
	FDateTime End;
	if (!Wave.EndUtc.IsEmpty())
	{
		if (!FDateTime::ParseIso8601(*Wave.EndUtc, End))
		{
			UE_LOG(LogHoeSeason, Warning, TEXT("[HOE SEASON] Волна %s: EndUtc «%s» не ISO-8601 — волна закрыта"), *Wave.WaveId.ToString(), *Wave.EndUtc);
			return false;
		}
		if (NowUtc >= End)
		{
			return false;
		}
	}
	return true;
}

FString UHoeSeasonSubsystem::ResolveDesiredPlugin(FString& OutReason)
{
	switch (HoeSeasonState::Mode)
	{
		case EHoeSeasonControlMode::ForcedOff:
			OutReason = TEXT("forced_off");
			return FString();
		case EHoeSeasonControlMode::ForcedOn:
			OutReason = TEXT("forced_on");
			return HoeSeasonState::ForcedPlugin;
		case EHoeSeasonControlMode::Schedule:
		default:
			break;
	}

	const UHoeLiveOpsSettings& Settings = UHoeLiveOpsSettings::Get();
	if (!Settings.bSeasonsEnabled)
	{
		OutReason = TEXT("kill_switch");
		return FString();
	}
	const FDateTime NowUtc = FDateTime::UtcNow();
	for (const FHoeContentWave& Wave : Settings.ContentWaves)
	{
		if (IsWaveOpen(Wave, NowUtc))
		{
			OutReason = FString::Printf(TEXT("wave:%s"), *Wave.WaveId.ToString());
			return Wave.GameFeaturePlugin;
		}
	}
	OutReason = TEXT("no_open_wave");
	return FString();
}

void UHoeSeasonSubsystem::ApplyDesiredState(const TCHAR* Trigger)
{
	if (!GEngine || IsRunningCommandlet())
	{
		return;
	}
	HoeSeasonState::ParseCommandLineOnce();

	FString Reason;
	const FString Desired = ResolveDesiredPlugin(Reason);
	if (Desired != HoeSeasonState::LastDesiredPlugin || Reason != HoeSeasonState::LastDecisionReason)
	{
		UE_LOG(LogHoeSeason, Display, TEXT("[HOE SEASON] Решение (%s): %s — %s"),
			Trigger, Desired.IsEmpty() ? TEXT("межсезонье") : *Desired, *Reason);
	}
	HoeSeasonState::LastDesiredPlugin = Desired;
	HoeSeasonState::LastDecisionReason = Reason;

	// Все известные сезонные плагины: волны расписания + принудительный + текущий провайдер.
	TSet<FString> Known;
	for (const FHoeContentWave& Wave : UHoeLiveOpsSettings::Get().ContentWaves)
	{
		if (!Wave.GameFeaturePlugin.IsEmpty())
		{
			Known.Add(Wave.GameFeaturePlugin);
		}
	}
	if (!HoeSeasonState::ForcedPlugin.IsEmpty())
	{
		Known.Add(HoeSeasonState::ForcedPlugin);
	}
	if (!HoeSeasonState::ProviderPlugin.IsEmpty())
	{
		Known.Add(HoeSeasonState::ProviderPlugin);
	}

	for (const FString& PluginName : Known)
	{
		if (PluginName != Desired && HoeSeasonState::IsPluginActive(PluginName, true))
		{
			HoeSeasonState::DeactivatePlugin(PluginName, Trigger);
		}
	}
	if (!Desired.IsEmpty() && !HoeSeasonState::IsPluginActive(Desired, true))
	{
		HoeSeasonState::ActivatePlugin(Desired, Trigger);
	}
}

// ============================================================================
// Флаги фич
// ============================================================================

bool UHoeSeasonSubsystem::IsFeatureEnabled(FName Flag, bool bDefault)
{
	HoeSeasonState::ParseCommandLineOnce();
	if (const bool* Override = HoeSeasonState::FlagOverrides.Find(Flag))
	{
		return *Override;
	}
	for (const FHoeFeatureFlag& Entry : UHoeLiveOpsSettings::Get().FeatureFlags)
	{
		if (Entry.Name == Flag)
		{
			return Entry.bEnabled;
		}
	}
	return bDefault;
}

void UHoeSeasonSubsystem::SetFeatureFlagOverride(FName Flag, bool bEnabled)
{
	HoeSeasonState::FlagOverrides.Add(Flag, bEnabled);
	UE_LOG(LogHoeSeason, Display, TEXT("[HOE FLAG] %s = %d (override)"), *Flag.ToString(), bEnabled ? 1 : 0);
}

void UHoeSeasonSubsystem::ClearFeatureFlagOverride(FName Flag)
{
	HoeSeasonState::FlagOverrides.Remove(Flag);
	UE_LOG(LogHoeSeason, Display, TEXT("[HOE FLAG] %s: override снят -> %d"), *Flag.ToString(), IsFeatureEnabled(Flag) ? 1 : 0);
}

FString UHoeSeasonSubsystem::BuildStatusReport()
{
	FString Reason;
	const FString Desired = ResolveDesiredPlugin(Reason);
	FString Out = FString::Printf(TEXT("[HOE SEASON] режим %s · нужно: %s (%s) · активен: %s%s"),
		HoeSeasonState::ModeName(HoeSeasonState::Mode),
		Desired.IsEmpty() ? TEXT("межсезонье") : *Desired,
		*Reason,
		HoeSeasonState::Provider ? *HoeSeasonState::Provider->GetSeasonId().ToString() : TEXT("нет"),
		HoeSeasonState::Provider ? *FString::Printf(TEXT(" (%s)"), *HoeSeasonState::ProviderPlugin) : TEXT(""));

	const UHoeLiveOpsSettings& Settings = UHoeLiveOpsSettings::Get();
	Out += FString::Printf(TEXT("\n  kill-switch bSeasonsEnabled=%d · пересчёт каждые %.0f с · UTC %s"),
		Settings.bSeasonsEnabled ? 1 : 0, Settings.ScheduleCheckIntervalSeconds, *FDateTime::UtcNow().ToIso8601());

	const FDateTime NowUtc = FDateTime::UtcNow();
	for (const FHoeContentWave& Wave : Settings.ContentWaves)
	{
		const bool bPluginActive = HoeSeasonState::IsPluginActive(Wave.GameFeaturePlugin, false);
		Out += FString::Printf(TEXT("\n  волна %s: %s [%s .. %s] %s · плагин %s"),
			*Wave.WaveId.ToString(),
			*Wave.GameFeaturePlugin,
			Wave.StartUtc.IsEmpty() ? TEXT("-") : *Wave.StartUtc,
			Wave.EndUtc.IsEmpty() ? TEXT("-") : *Wave.EndUtc,
			IsWaveOpen(Wave, NowUtc) ? TEXT("ОТКРЫТА") : TEXT("закрыта"),
			bPluginActive ? TEXT("Active") : TEXT("не активен"));
	}
	for (const FHoeFeatureFlag& Flag : Settings.FeatureFlags)
	{
		Out += FString::Printf(TEXT("\n  флаг %s = %d"), *Flag.Name.ToString(), IsFeatureEnabled(Flag.Name) ? 1 : 0);
	}
	return Out;
}
