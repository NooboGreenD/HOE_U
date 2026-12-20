#include "Components/HoeMetricsLogger.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Contracts/HoeContractLibrary.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Weather/HoeManifestationSite.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeManager.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeMetrics, Log, All);

namespace
{
	float ComputeMedianFloat(const TArray<float>& Values)
	{
		if (Values.Num() == 0)
		{
			return 0.0f;
		}
		TArray<float> Sorted = Values;
		Sorted.Sort();
		const int32 Mid = Sorted.Num() / 2;
		if ((Sorted.Num() % 2) == 1)
		{
			return Sorted[Mid];
		}
		return 0.5f * (Sorted[Mid - 1] + Sorted[Mid]);
	}

	double ComputeMedianDouble(const TArray<double>& Values)
	{
		if (Values.Num() == 0)
		{
			return 0.0;
		}
		TArray<double> Sorted = Values;
		Sorted.Sort();
		const int32 Mid = Sorted.Num() / 2;
		if ((Sorted.Num() % 2) == 1)
		{
			return Sorted[Mid];
		}
		return 0.5 * (Sorted[Mid - 1] + Sorted[Mid]);
	}

	FString GetMetricsDirectory()
	{
		const FString Dir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("PlaytestMetrics"));
		IFileManager::Get().MakeDirectory(*Dir, true);
		return Dir;
	}
}

UHoeMetricsLogger::UHoeMetricsLogger()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeMetricsLogger::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeMetricsLogger, CraftedItemsCount);
	DOREPLIFETIME(UHoeMetricsLogger, CraftedImplantsCount);
	DOREPLIFETIME(UHoeMetricsLogger, PeakEquippedImplants);
	DOREPLIFETIME(UHoeMetricsLogger, EconomyEventsCount);
	DOREPLIFETIME(UHoeMetricsLogger, ContractsCompletedCount);
	DOREPLIFETIME(UHoeMetricsLogger, ManifestationsResolvedCount);
	DOREPLIFETIME(UHoeMetricsLogger, TrainBoardingsCount);
	DOREPLIFETIME(UHoeMetricsLogger, BugMarkersCount);
	DOREPLIFETIME(UHoeMetricsLogger, bSliceImplantKpiReached);
	DOREPLIFETIME(UHoeMetricsLogger, bCohortD1Retained);
	DOREPLIFETIME(UHoeMetricsLogger, TotalCohortSessions);
	DOREPLIFETIME(UHoeMetricsLogger, LastSampledFps);
}

void UHoeMetricsLogger::BeginPlay()
{
	Super::BeginPlay();

	SessionStartRealSeconds = FPlatformTime::Seconds();

	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	LoadOrInitCohortProfile();

	LastPerfSampleRealTime = FPlatformTime::Seconds();
	LastPerfSampleFrame = static_cast<uint64>(FMath::Max(UKismetSystemLibrary::GetFrameCount(), 0));

	if (UWorld* World = GetWorld())
	{
		const float Interval = FMath::Max(1.0f, UHoeCombatSettings::Get().MetricsFpsSampleIntervalSeconds);
		World->GetTimerManager().SetTimer(
			PerfSampleTimerHandle,
			this,
			&UHoeMetricsLogger::SamplePerformanceTick,
			Interval,
			true);
	}
}

void UHoeMetricsLogger::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(PerfSampleTimerHandle);
	}

	AActor* OwnerActor = GetOwner();
	if (OwnerActor && OwnerActor->HasAuthority() && UHoeCombatSettings::Get().bAutoExportMetricsOnEndPlay)
	{
		ExportSessionReportJson(TEXT("EndPlay"), false);
	}

	Super::EndPlay(EndPlayReason);
}

FString UHoeMetricsLogger::ResolveTesterSlug() const
{
	AActor* OwnerActor = GetOwner();
	if (OwnerActor)
	{
		if (UHoeSocialEconomyComponent* Econ = OwnerActor->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			if (OwnerActor->HasAuthority())
			{
				Econ->EnsureWorldCallsignAssigned();
			}
			const FString Slug = Econ->GetSlotSlug();
			if (!Slug.IsEmpty())
			{
				return Slug;
			}
		}
		return FString::Printf(TEXT("Resonator_UID%u"), OwnerActor->GetUniqueID());
	}
	return TEXT("Resonator_0");
}

void UHoeMetricsLogger::LoadOrInitCohortProfile()
{
	const FString CohortFile = FPaths::Combine(GetMetricsDirectory(), TEXT("tester_cohort.json"));
	const FString TodayUtc = FDateTime::UtcNow().ToString(TEXT("%Y-%m-%d"));
	const FString Slug = ResolveTesterSlug();

	TSharedPtr<FJsonObject> RootObj;
	FString ExistingJson;
	if (FFileHelper::LoadFileToString(ExistingJson, *CohortFile) && !ExistingJson.IsEmpty())
	{
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(ExistingJson);
		FJsonSerializer::Deserialize(Reader, RootObj);
	}
	if (!RootObj.IsValid())
	{
		RootObj = MakeShared<FJsonObject>();
	}

	const TSharedPtr<FJsonObject>* ExistingTesterPtr = nullptr;
	if (RootObj->TryGetObjectField(Slug, ExistingTesterPtr) && ExistingTesterPtr && (*ExistingTesterPtr).IsValid())
	{
		const TSharedPtr<FJsonObject>& TesterObj = *ExistingTesterPtr;
		TesterObj->TryGetStringField(TEXT("tester_uuid"), TesterUuid);
		TesterObj->TryGetStringField(TEXT("first_seen_utc"), FirstSeenUtcDate);

		double PrevSessions = 0.0;
		if (TesterObj->TryGetNumberField(TEXT("total_sessions"), PrevSessions))
		{
			TotalCohortSessions = FMath::Max(1, static_cast<int32>(PrevSessions) + 1);
		}

		bool bPrevD1 = false;
		TesterObj->TryGetBoolField(TEXT("d1_retained"), bPrevD1);
		bCohortD1Retained = bPrevD1 || (!FirstSeenUtcDate.IsEmpty() && FirstSeenUtcDate != TodayUtc);

		const TArray<TSharedPtr<FJsonValue>>* DurationsArr = nullptr;
		if (TesterObj->TryGetArrayField(TEXT("session_durations_min"), DurationsArr) && DurationsArr)
		{
			TArray<double> PastDurations;
			for (const TSharedPtr<FJsonValue>& Val : *DurationsArr)
			{
				if (Val.IsValid())
				{
					PastDurations.Add(Val->AsNumber());
				}
			}
			CohortMedianSessionMinutes = ComputeMedianDouble(PastDurations);
		}
	}

	if (TesterUuid.IsEmpty())
	{
		TesterUuid = FGuid::NewGuid().ToString();
	}
	if (FirstSeenUtcDate.IsEmpty())
	{
		FirstSeenUtcDate = TodayUtc;
	}
}

void UHoeMetricsLogger::UpdateCohortProfileOnExport(double SessionMinutes)
{
	const FString CohortFile = FPaths::Combine(GetMetricsDirectory(), TEXT("tester_cohort.json"));
	const FString TodayUtc = FDateTime::UtcNow().ToString(TEXT("%Y-%m-%d"));
	const FString Slug = ResolveTesterSlug();

	TSharedPtr<FJsonObject> RootObj;
	FString ExistingJson;
	if (FFileHelper::LoadFileToString(ExistingJson, *CohortFile) && !ExistingJson.IsEmpty())
	{
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(ExistingJson);
		FJsonSerializer::Deserialize(Reader, RootObj);
	}
	if (!RootObj.IsValid())
	{
		RootObj = MakeShared<FJsonObject>();
	}

	TSharedPtr<FJsonObject> TesterObj;
	const TSharedPtr<FJsonObject>* ExistingTesterPtr = nullptr;
	if (RootObj->TryGetObjectField(Slug, ExistingTesterPtr) && ExistingTesterPtr && (*ExistingTesterPtr).IsValid())
	{
		TesterObj = *ExistingTesterPtr;
	}
	else
	{
		TesterObj = MakeShared<FJsonObject>();
	}

	TArray<double> AllDurations;
	const TArray<TSharedPtr<FJsonValue>>* PrevArr = nullptr;
	if (TesterObj->TryGetArrayField(TEXT("session_durations_min"), PrevArr) && PrevArr)
	{
		for (const TSharedPtr<FJsonValue>& Val : *PrevArr)
		{
			if (Val.IsValid())
			{
				AllDurations.Add(Val->AsNumber());
			}
		}
	}

	if (!bCohortSessionRecorded)
	{
		AllDurations.Add(SessionMinutes);
		bCohortSessionRecorded = true;
	}
	else if (AllDurations.Num() > 0)
	{
		AllDurations.Last() = SessionMinutes;
	}
	else
	{
		AllDurations.Add(SessionMinutes);
	}

	CohortMedianSessionMinutes = ComputeMedianDouble(AllDurations);
	bCohortD1Retained = bCohortD1Retained || (!FirstSeenUtcDate.IsEmpty() && FirstSeenUtcDate != TodayUtc);

	TArray<TSharedPtr<FJsonValue>> JsonDurations;
	for (double Dur : AllDurations)
	{
		JsonDurations.Add(MakeShared<FJsonValueNumber>(Dur));
	}

	// Спринт 31 / F4.6 (гейт G4, docs/16 §7.3): дни активности тестера (UTC, без повторов) — по ним агрегатор G4
	// считает классические D1/D7. Старые профили без массива дополняются first_seen/today.
	TArray<FString> ActiveDays;
	const TArray<TSharedPtr<FJsonValue>>* PrevDaysArr = nullptr;
	if (TesterObj->TryGetArrayField(TEXT("active_days_utc"), PrevDaysArr) && PrevDaysArr)
	{
		for (const TSharedPtr<FJsonValue>& Val : *PrevDaysArr)
		{
			if (Val.IsValid())
			{
				const FString Day = Val->AsString();
				if (!Day.IsEmpty())
				{
					ActiveDays.AddUnique(Day);
				}
			}
		}
	}
	if (!FirstSeenUtcDate.IsEmpty())
	{
		ActiveDays.AddUnique(FirstSeenUtcDate);
	}
	ActiveDays.AddUnique(TodayUtc);
	ActiveDays.Sort();
	TArray<TSharedPtr<FJsonValue>> JsonActiveDays;
	for (const FString& Day : ActiveDays)
	{
		JsonActiveDays.Add(MakeShared<FJsonValueString>(Day));
	}

	TesterObj->SetStringField(TEXT("tester_uuid"), TesterUuid);
	TesterObj->SetStringField(TEXT("first_seen_utc"), FirstSeenUtcDate);
	TesterObj->SetArrayField(TEXT("active_days_utc"), JsonActiveDays);
	TesterObj->SetStringField(TEXT("last_seen_utc"), TodayUtc);
	TesterObj->SetNumberField(TEXT("total_sessions"), AllDurations.Num());
	TesterObj->SetBoolField(TEXT("d1_retained"), bCohortD1Retained);
	TesterObj->SetBoolField(TEXT("implant_kpi_ever_reached"), bSliceImplantKpiReached);
	TesterObj->SetNumberField(TEXT("median_session_min"), CohortMedianSessionMinutes);
	TesterObj->SetArrayField(TEXT("session_durations_min"), JsonDurations);

	RootObj->SetObjectField(Slug, TesterObj);

	FString OutputJson;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&OutputJson);
	if (FJsonSerializer::Serialize(RootObj.ToSharedRef(), Writer))
	{
		FFileHelper::SaveStringToFile(OutputJson, *CohortFile, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}
}

void UHoeMetricsLogger::SamplePerformanceTick()
{
	const double NowReal = FPlatformTime::Seconds();
	const uint64 NowFrame = static_cast<uint64>(FMath::Max(UKismetSystemLibrary::GetFrameCount(), 0));
	if (LastPerfSampleRealTime > 0.0 && NowFrame > LastPerfSampleFrame)
	{
		const double DeltaSec = NowReal - LastPerfSampleRealTime;
		if (DeltaSec > 0.25)
		{
			const float SampleFps = static_cast<float>(static_cast<double>(NowFrame - LastPerfSampleFrame) / DeltaSec);
			LastSampledFps = SampleFps;
			FpsSamples.Add(SampleFps);
		}
	}
	LastPerfSampleRealTime = NowReal;
	LastPerfSampleFrame = NowFrame;

	if (const UWorld* SampleWorld = GetWorld())
	{
		const int32 BiomeBit = 1 << FMath::Clamp(static_cast<int32>(AHoeBiomeManager::FindActiveBiome(SampleWorld)), 0, 8);
		VisitedBiomesMask |= BiomeBit;
	}
}

void UHoeMetricsLogger::LogAttackPerformed(bool bHeavy, int32 Hits)
{
	++TotalAttackSwings;
	if (Hits > 0)
	{
		TotalAttackHits += Hits;
	}
}

void UHoeMetricsLogger::LogEnemyKilled(float ActualTtkSeconds)
{
	++KillCount;
	if (ActualTtkSeconds > 0.0f)
	{
		TtkSamples.Add(ActualTtkSeconds);
	}

	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Килл #%d: реальный TTK %.2f с (медиана сессии %.2f с, цель 3.5–5.0 с)"),
			KillCount, ActualTtkSeconds, GetMedianTtkSeconds());
	}
}

void UHoeMetricsLogger::LogParryAttempt(bool bSuccess)
{
	++ParryAttempts;
	if (bSuccess)
	{
		++ParrySuccesses;
	}
	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Парирование: %d/%d (%.0f%%, цель ≥%.0f%%)"),
			ParrySuccesses, ParryAttempts, GetParrySuccessPct(), UHoeCombatSettings::Get().TargetParrySuccessPct);
	}
}

void UHoeMetricsLogger::LogDeath(float StaminaAtDeath)
{
	++DeathsCount;
	if (StaminaAtDeath < 1.0f)
	{
		++DeathsAtZeroStamina;
	}

	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Смерть #%d (стамина %.0f); нулевая стамина %d/%d (%.0f%%, цель ≤%.0f%%)"),
			DeathsCount, StaminaAtDeath, DeathsAtZeroStamina, DeathsCount,
			GetZeroStaminaDeathPct(), UHoeCombatSettings::Get().TargetMaxZeroStaminaDeathPct);
	}

	AHoeCharacter::NotifyActorToast(
		GetOwner(),
		120,
		7.0f,
		FColor::White,
		FString::Printf(TEXT("Сессия: киллов %d (TTK мед. %.1fс) | парир. %.0f%% | смертей %d | импл. %d/3 | контр. %d"),
			KillCount, GetMedianTtkSeconds(), GetParrySuccessPct(), DeathsCount, PeakEquippedImplants, ContractsCompletedCount));
}

void UHoeMetricsLogger::LogItemCrafted(FName ItemId, const FString& DisplayName, bool bImplant, int32 EquippedImplants, int32 TotalVeinWeight)
{
	++CraftedItemsCount;
	if (bImplant)
	{
		++CraftedImplantsCount;
	}
	PeakEquippedImplants = FMath::Max(PeakEquippedImplants, EquippedImplants);
	PeakVeinWeight = FMath::Max(PeakVeinWeight, TotalVeinWeight);

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (S.bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Крафт #%d (%s): %s [%s] | имплантов в теле: %d/8 (вес жилы %d/%d)"),
			CraftedItemsCount,
			bImplant ? TEXT("имплант") : TEXT("ремесло"),
			*DisplayName,
			*ItemId.ToString(),
			EquippedImplants,
			TotalVeinWeight,
			S.MaxVeinWeight);
	}

	const double ElapsedMin = GetSessionMinutes();
	if (EquippedImplants >= S.TargetImplantsForKpi && !bSliceImplantKpiReached && ElapsedMin <= S.TargetImplantWindowMinutes)
	{
		bSliceImplantKpiReached = true;
		ImplantKpiReachedMinutes = ElapsedMin;

		UE_LOG(LogHoeMetrics, Log,
			TEXT("[METRIC] KPI СЛАЙСА ВЫПОЛНЕН (docs/07 §3): установлено %d импланта за %.1f мин сессии (вес жилы %d/%d)!"),
			EquippedImplants, ElapsedMin, TotalVeinWeight, S.MaxVeinWeight);

		AHoeCharacter::NotifyActorToast(
			GetOwner(),
			168,
			6.0f,
			FColor::Yellow,
			FString::Printf(TEXT("[KPI СЛАЙСА G2 ✅] Вживлено %d импланта за %.1f мин (вес жилы %d/%d)!"),
				EquippedImplants, ElapsedMin, TotalVeinWeight, S.MaxVeinWeight));
	}
}

void UHoeMetricsLogger::LogEconomyEvent(const TCHAR* EventKind, int32 WheelsDelta)
{
	++EconomyEventsCount;
	TotalWheelsVolume += FMath::Abs(WheelsDelta);
	if (WheelsDelta > 0)
	{
		TotalWheelsGenerated += WheelsDelta;
	}
	else if (WheelsDelta < 0)
	{
		TotalWheelsSunk += FMath::Abs(WheelsDelta);
	}

	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Экономика #%d (%s): дельта колёс %+d (оборот %d)"),
			EconomyEventsCount, EventKind ? EventKind : TEXT("OP"), WheelsDelta, TotalWheelsVolume);
	}
}

void UHoeMetricsLogger::LogContractCompleted(uint8 ContractTypeRaw, FName FactionId, int32 RepGain, int32 NewStepIndex)
{
	++ContractsCompletedCount;
	const EHoeContractType Type = static_cast<EHoeContractType>(ContractTypeRaw);
	if (Type == EHoeContractType::Collect)      { ++CollectContractsCount; }
	else if (Type == EHoeContractType::Kill)    { ++KillContractsCount; }
	else if (Type == EHoeContractType::Explore) { ++ExploreContractsCount; }

	PeakFactionStep = FMath::Max(PeakFactionStep, NewStepIndex);

	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Контракт #%d сдан (%s, фракция %s +%d -> ст.%d; Collect=%d Kill=%d Explore=%d)"),
			ContractsCompletedCount,
			FHoeContractLibrary::GetTypeLabel(Type),
			*FactionId.ToString(),
			RepGain,
			NewStepIndex,
			CollectContractsCount,
			KillContractsCount,
			ExploreContractsCount);
	}
}

void UHoeMetricsLogger::LogBeaconSurveyed(FName LandmarkTag)
{
	++SurveyBeaconsCount;
	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Промер вехи Чутьём #%d (%s)"),
			SurveyBeaconsCount, *LandmarkTag.ToString());
	}
}

void UHoeMetricsLogger::LogManifestationResolved(const TCHAR* ManifestationName, bool bPrimaryResolver)
{
	++ManifestationsResolvedCount;
	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Публичное Явление #%d укрощено: «%s» (%s)"),
			ManifestationsResolvedCount,
			ManifestationName ? ManifestationName : TEXT("Явление"),
			bPrimaryResolver ? TEXT("основной резонатор") : TEXT("содействие"));
	}
}

void UHoeMetricsLogger::LogTrainBoarded()
{
	++TrainBoardingsCount;
	if (UHoeCombatSettings::Get().bEnableMetricsLog)
	{
		UE_LOG(LogHoeMetrics, Log, TEXT("[METRIC] Посадка на «Вечный Состав» #%d"), TrainBoardingsCount);
	}
}

float UHoeMetricsLogger::GetSessionMinutes() const
{
	if (SessionStartRealSeconds <= 0.0)
	{
		return 0.0f;
	}
	return static_cast<float>(FMath::Max(0.0, (FPlatformTime::Seconds() - SessionStartRealSeconds) / 60.0));
}

float UHoeMetricsLogger::GetMedianTtkSeconds() const
{
	return ComputeMedianFloat(TtkSamples);
}

float UHoeMetricsLogger::GetParrySuccessPct() const
{
	return ParryAttempts > 0 ? (100.0f * static_cast<float>(ParrySuccesses) / static_cast<float>(ParryAttempts)) : 0.0f;
}

float UHoeMetricsLogger::GetZeroStaminaDeathPct() const
{
	return DeathsCount > 0 ? (100.0f * static_cast<float>(DeathsAtZeroStamina) / static_cast<float>(DeathsCount)) : 0.0f;
}

float UHoeMetricsLogger::GetAverageFps() const
{
	if (FpsSamples.Num() == 0)
	{
		return LastSampledFps;
	}
	double Sum = 0.0;
	for (float Sample : FpsSamples)
	{
		Sum += Sample;
	}
	return static_cast<float>(Sum / static_cast<double>(FpsSamples.Num()));
}

float UHoeMetricsLogger::GetMinFps() const
{
	if (FpsSamples.Num() == 0)
	{
		return LastSampledFps;
	}
	float MinVal = FpsSamples[0];
	for (float Sample : FpsSamples)
	{
		MinVal = FMath::Min(MinVal, Sample);
	}
	return MinVal;
}

FString UHoeMetricsLogger::FilePlaytestBugMarker(const FString& OptionalNote)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return FString();
	}

	SamplePerformanceTick();
	++BugMarkersCount;

	const FVector Loc = OwnerActor->GetActorLocation();
	const APawn* OwnerPawn = Cast<APawn>(OwnerActor);
	const bool bOnTrain = OwnerPawn && (Cast<AHoeTrainCar>(APawn::GetMovementBaseActor(OwnerPawn)) != nullptr);

	FString WeatherName = TEXT("Покой");
	FString ManifName = TEXT("нет");
	if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
			UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
	{
		WeatherName = AHoeWeatherDirector::GetStateName(Weather->GetState());
		ManifName = AHoeManifestationSite::GetTypeName(Weather->GetActiveManifestation());
	}

	const UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>();
	const UHoeHealthComponent* Health = OwnerActor->FindComponentByClass<UHoeHealthComponent>();
	const UHoeStaminaComponent* Stamina = OwnerActor->FindComponentByClass<UHoeStaminaComponent>();
	const UHoeSocialEconomyComponent* Econ = OwnerActor->FindComponentByClass<UHoeSocialEconomyComponent>();

	TSharedRef<FJsonObject> BugObj = MakeShared<FJsonObject>();
	BugObj->SetStringField(TEXT("timestamp_utc"), FDateTime::UtcNow().ToIso8601());
	BugObj->SetStringField(TEXT("tester_slug"), ResolveTesterSlug());
	BugObj->SetStringField(TEXT("tester_uuid"), TesterUuid);
	BugObj->SetNumberField(TEXT("marker_index"), BugMarkersCount);
	BugObj->SetNumberField(TEXT("session_min"), GetSessionMinutes());
	BugObj->SetNumberField(TEXT("x"), Loc.X);
	BugObj->SetNumberField(TEXT("y"), Loc.Y);
	BugObj->SetNumberField(TEXT("z"), Loc.Z);
	BugObj->SetBoolField(TEXT("on_train"), bOnTrain);
	BugObj->SetStringField(TEXT("weather"), WeatherName);
	BugObj->SetStringField(TEXT("manifestation"), ManifName);
	BugObj->SetNumberField(TEXT("fps_current"), LastSampledFps);
	BugObj->SetNumberField(TEXT("hp"), Health ? Health->GetCurrent() : 0.0f);
	BugObj->SetNumberField(TEXT("stamina"), Stamina ? Stamina->GetCurrent() : 0.0f);
	BugObj->SetNumberField(TEXT("taint"), Taint ? Taint->GetTaint() : 0);
	BugObj->SetNumberField(TEXT("wheels"), Econ ? Econ->GetWheels() : 0);
	BugObj->SetStringField(TEXT("note"), OptionalNote.IsEmpty() ? TEXT("Ручная баг-метка тестера [/]") : OptionalNote);

	FString OneLineJson;
	const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&OneLineJson);
	FJsonSerializer::Serialize(BugObj, Writer);
	OneLineJson += LINE_TERMINATOR;

	const FString BugFile = FPaths::Combine(GetMetricsDirectory(), TEXT("bug_reports.jsonl"));
	FFileHelper::SaveStringToFile(
		OneLineJson,
		*BugFile,
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,
		&IFileManager::Get(),
		FILEWRITE_Append);

	UE_LOG(LogHoeMetrics, Warning, TEXT("[BUG-MARKER #%d] (%.0f, %.0f, %.0f) | погода=%s (%s) | FPS=%.0f -> %s"),
		BugMarkersCount, Loc.X, Loc.Y, Loc.Z, *WeatherName, *ManifName, LastSampledFps, *BugFile);

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		181,
		5.0f,
		FColor::Orange,
		FString::Printf(TEXT("[ТЕСТ-ТРЕКЕР G2] Баг-метка #%d сохранена (коорд. %.0f/%.0f, %s, FPS %.0f) -> Saved/PlaytestMetrics/bug_reports.jsonl"),
			BugMarkersCount, Loc.X, Loc.Y, *WeatherName, LastSampledFps));

	return BugFile;
}

FString UHoeMetricsLogger::ExportSessionReportJson(const TCHAR* TriggerReason, bool bNotifyPlayerToast)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return FString();
	}

	SamplePerformanceTick();

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const double SessionMin = GetSessionMinutes();
	UpdateCohortProfileOnExport(SessionMin);

	const UHoeSocialEconomyComponent* Econ = OwnerActor->FindComponentByClass<UHoeSocialEconomyComponent>();
	const UHoeFactionComponent* Factions = OwnerActor->FindComponentByClass<UHoeFactionComponent>();
	const UHoeInventoryComponent* Inv = OwnerActor->FindComponentByClass<UHoeInventoryComponent>();
	const UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>();

	const float AvgFps = GetAverageFps();
	const float MinFps = GetMinFps();
	const float MedTtk = GetMedianTtkSeconds();
	const float ParryPct = GetParrySuccessPct();
	const float ZeroStamPct = GetZeroStaminaDeathPct();

	// Оценка индикаторов G2 (docs/07 §3, docs/10 §7).
	const bool bPassImplants = bSliceImplantKpiReached;
	const bool bPassParry = (ParryAttempts == 0) || (ParryPct >= S.TargetParrySuccessPct);
	const bool bPassZeroStam = (DeathsCount == 0) || (ZeroStamPct <= S.TargetMaxZeroStaminaDeathPct);
	const bool bPassBugs = (BugMarkersCount < S.TargetMaxWeeklyCritBugs);
	const bool bPassFps = (AvgFps <= 0.1f) || (AvgFps >= S.TargetFps);

	const int32 ActivityScore =
		CraftedItemsCount * 5 +
		ContractsCompletedCount * 10 +
		ManifestationsResolvedCount * 10 +
		EconomyEventsCount * 3 +
		KillCount * 3 +
		BugMarkersCount * 4 +
		TrainBoardingsCount * 3 +
		SurveyBeaconsCount * 3 +
		TotalAttackSwings;

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("schema"), TEXT("hoe_g2_slice_session_v1"));
	Root->SetStringField(TEXT("exported_utc"), FDateTime::UtcNow().ToIso8601());
	Root->SetStringField(TEXT("trigger"), TriggerReason ? TriggerReason : TEXT("Manual"));
	Root->SetStringField(TEXT("tester_slug"), ResolveTesterSlug());
	Root->SetStringField(TEXT("tester_uuid"), TesterUuid);
	Root->SetStringField(TEXT("callsign"), Econ ? Econ->GetCallsign() : ResolveTesterSlug());
	Root->SetNumberField(TEXT("activity_score"), ActivityScore);

	// 1. Когорта и удержание (D1 + сессия)
	TSharedRef<FJsonObject> CohortJson = MakeShared<FJsonObject>();
	CohortJson->SetStringField(TEXT("first_seen_utc"), FirstSeenUtcDate);
	CohortJson->SetNumberField(TEXT("total_sessions"), TotalCohortSessions);
	CohortJson->SetBoolField(TEXT("d1_retained"), bCohortD1Retained);
	CohortJson->SetNumberField(TEXT("current_session_min"), SessionMin);
	CohortJson->SetNumberField(TEXT("cohort_median_session_min"), CohortMedianSessionMinutes);
	CohortJson->SetNumberField(TEXT("target_median_session_min"), S.TargetMedianSessionMinutes);
	Root->SetObjectField(TEXT("cohort_retention"), CohortJson);

	// 2. Крафт, импланты и Тлен (E5)
	TSharedRef<FJsonObject> CraftJson = MakeShared<FJsonObject>();
	CraftJson->SetNumberField(TEXT("crafted_items_total"), CraftedItemsCount);
	CraftJson->SetNumberField(TEXT("crafted_implants_total"), CraftedImplantsCount);
	CraftJson->SetNumberField(TEXT("peak_equipped_implants"), PeakEquippedImplants);
	CraftJson->SetNumberField(TEXT("current_equipped_implants"), Inv ? Inv->GetEquippedImplantCount() : 0);
	CraftJson->SetNumberField(TEXT("peak_vein_weight"), PeakVeinWeight);
	CraftJson->SetNumberField(TEXT("current_taint"), Taint ? Taint->GetTaint() : 0);
	CraftJson->SetBoolField(TEXT("kpi_3_implants_in_3h_reached"), bPassImplants);
	CraftJson->SetNumberField(TEXT("kpi_reached_at_min"), ImplantKpiReachedMinutes);
	Root->SetObjectField(TEXT("craft_and_implants"), CraftJson);

	// 3. Боевой контур (F1 / docs/10 §7)
	TSharedRef<FJsonObject> CombatJson = MakeShared<FJsonObject>();
	CombatJson->SetNumberField(TEXT("swings"), TotalAttackSwings);
	CombatJson->SetNumberField(TEXT("hits"), TotalAttackHits);
	CombatJson->SetNumberField(TEXT("kills"), KillCount);
	CombatJson->SetNumberField(TEXT("median_ttk_sec"), MedTtk);
	CombatJson->SetNumberField(TEXT("parry_attempts"), ParryAttempts);
	CombatJson->SetNumberField(TEXT("parry_successes"), ParrySuccesses);
	CombatJson->SetNumberField(TEXT("parry_success_pct"), ParryPct);
	CombatJson->SetNumberField(TEXT("deaths"), DeathsCount);
	CombatJson->SetNumberField(TEXT("deaths_zero_stamina"), DeathsAtZeroStamina);
	CombatJson->SetNumberField(TEXT("deaths_zero_stamina_pct"), ZeroStamPct);
	CombatJson->SetBoolField(TEXT("pass_parry_target"), bPassParry);
	CombatJson->SetBoolField(TEXT("pass_zero_stamina_target"), bPassZeroStam);
	Root->SetObjectField(TEXT("combat"), CombatJson);

	// 4. Активности провинции «Пепельный бор» (E1–E4, E6, E7)
	TSharedRef<FJsonObject> WorldJson = MakeShared<FJsonObject>();
	WorldJson->SetNumberField(TEXT("contracts_completed_total"), ContractsCompletedCount);
	WorldJson->SetNumberField(TEXT("contracts_collect"), CollectContractsCount);
	WorldJson->SetNumberField(TEXT("contracts_kill"), KillContractsCount);
	WorldJson->SetNumberField(TEXT("contracts_explore"), ExploreContractsCount);
	WorldJson->SetNumberField(TEXT("peak_faction_step_0_24"), PeakFactionStep);
	WorldJson->SetNumberField(TEXT("rep_tinkers"), Factions ? Factions->GetRep(UHoeFactionComponent::TinkersFactionId) : 0);
	WorldJson->SetNumberField(TEXT("rep_synod"), Factions ? Factions->GetRep(UHoeFactionComponent::SynodFactionId) : 0);
	WorldJson->SetNumberField(TEXT("rep_train"), Factions ? Factions->GetRep(UHoeFactionComponent::EternalTrainFactionId) : 0);
	WorldJson->SetNumberField(TEXT("survey_beacons_read"), SurveyBeaconsCount);
	WorldJson->SetNumberField(TEXT("manifestations_resolved"), ManifestationsResolvedCount);
	WorldJson->SetNumberField(TEXT("train_boardings"), TrainBoardingsCount);
	WorldJson->SetNumberField(TEXT("economy_events"), EconomyEventsCount);
	WorldJson->SetNumberField(TEXT("wheels_balance"), Econ ? Econ->GetWheels() : 0);
	WorldJson->SetNumberField(TEXT("wheels_volume"), TotalWheelsVolume);
	Root->SetObjectField(TEXT("slice_activities"), WorldJson);

	// 5. Перфоманс и стабильность закрытого теста (E8)
	TSharedRef<FJsonObject> PerfJson = MakeShared<FJsonObject>();
	PerfJson->SetNumberField(TEXT("fps_samples_count"), FpsSamples.Num());
	PerfJson->SetNumberField(TEXT("fps_avg"), AvgFps);
	PerfJson->SetNumberField(TEXT("fps_min"), MinFps);
	PerfJson->SetNumberField(TEXT("fps_median"), ComputeMedianFloat(FpsSamples));
	PerfJson->SetNumberField(TEXT("target_fps"), S.TargetFps);
	PerfJson->SetBoolField(TEXT("pass_fps_target"), bPassFps);
	PerfJson->SetNumberField(TEXT("bug_markers_filed"), BugMarkersCount);
	PerfJson->SetNumberField(TEXT("target_max_weekly_crit_bugs"), S.TargetMaxWeeklyCritBugs);
	PerfJson->SetBoolField(TEXT("pass_bug_budget"), bPassBugs);
	Root->SetObjectField(TEXT("perf_and_stability"), PerfJson);

	// 6. Сводный Альфа-гейт G3 фазы F3 (спринт 24 / F3.6 — docs/07 §8, docs/15):
	const UWorld* RepWorld = GetWorld();
	if (RepWorld)
	{
		VisitedBiomesMask |= (1 << FMath::Clamp(static_cast<int32>(AHoeBiomeManager::FindActiveBiome(RepWorld)), 0, 8));
	}
	int32 VisitedBiomesCount = 0;
	for (int32 Bit = 0; Bit < FHoeBiomeLibrary::BiomeCount; ++Bit)
	{
		if ((VisitedBiomesMask & (1 << Bit)) != 0)
		{
			++VisitedBiomesCount;
		}
	}

	const UHoeMasteryComponent* MasteryComp = OwnerActor->FindComponentByClass<UHoeMasteryComponent>();
	const UHoeVwsCompartmentComponent* VwsComp = OwnerActor->FindComponentByClass<UHoeVwsCompartmentComponent>();
	const UHoeCombatComponent* CombatComp = OwnerActor->FindComponentByClass<UHoeCombatComponent>();
	const UHoeResonanceToolComponent* ToolComp = OwnerActor->FindComponentByClass<UHoeResonanceToolComponent>();
	const UHoePvpTerritoryComponent* PvpComp = OwnerActor->FindComponentByClass<UHoePvpTerritoryComponent>();
	const AHoeRegionEconomyManager* RegMgr = AHoeRegionEconomyManager::Find(RepWorld);

	int32 GuildPlatformTier = 0;
	if (RegMgr && Econ && Econ->GetGuildId() > 0)
	{
		if (const FHoeGuildRecord* GRec = RegMgr->FindGuildById(Econ->GetGuildId()))
		{
			GuildPlatformTier = GRec->PlatformTier;
		}
	}

	const float SinkToGenRatio = (TotalWheelsGenerated > 0)
		? (static_cast<float>(TotalWheelsSunk) / static_cast<float>(TotalWheelsGenerated))
		: 1.0f;

	TSharedRef<FJsonObject> G3Json = MakeShared<FJsonObject>();
	G3Json->SetStringField(TEXT("gate_id"), TEXT("G3_Production_Alpha_Readiness"));
	G3Json->SetNumberField(TEXT("release_biomes_catalog_total"), FHoeBiomeLibrary::BiomeCount);
	G3Json->SetNumberField(TEXT("visited_biomes_in_session"), VisitedBiomesCount);
	G3Json->SetStringField(TEXT("active_biome"), AHoeBiomeManager::FindActiveProfile(RepWorld).BiomeTitle.ToString());
	G3Json->SetStringField(TEXT("equipped_weapon_class"), CombatComp ? UHoeCombatComponent::GetWeaponDisplayName(CombatComp->GetWeaponClass()) : TEXT("SwordAndShield"));
	G3Json->SetStringField(TEXT("active_resonance_tool"), ToolComp ? UHoeResonanceToolComponent::GetToolDisplayName(ToolComp->GetActiveTool()) : TEXT("PullHook"));
	G3Json->SetNumberField(TEXT("mastery_total_tiers_sum"), MasteryComp ? MasteryComp->GetTotalTiersSum() : 0);
	G3Json->SetBoolField(TEXT("echo_path_active"), Taint ? Taint->IsEchoPathActive() : false);
	G3Json->SetBoolField(TEXT("pvp_flagged"), PvpComp ? PvpComp->IsPvpFlagged() : false);
	G3Json->SetBoolField(TEXT("expedition_insured"), PvpComp ? PvpComp->IsExpeditionInsured() : false);
	G3Json->SetNumberField(TEXT("wheels_generated"), TotalWheelsGenerated);
	G3Json->SetNumberField(TEXT("wheels_sunk"), TotalWheelsSunk);
	G3Json->SetNumberField(TEXT("economy_sink_to_gen_ratio"), SinkToGenRatio);
	G3Json->SetStringField(TEXT("vws_compartment_style"), VwsComp ? UHoeVwsCompartmentComponent::GetStyleDisplayName(VwsComp->GetCompartmentStyle()) : TEXT("AshwoodTimber"));
	G3Json->SetNumberField(TEXT("vws_trophies_unlocked"), VwsComp ? VwsComp->GetUnlockedTrophyCount() : 0);
	G3Json->SetNumberField(TEXT("vws_guild_platform_tier"), GuildPlatformTier);
	// Спринт 28 / F4.3: поля сезона даёт активный Game Feature-плагин; вне сезона — season_s1_stage="inactive".
	UHoeSeasonSubsystem::FillMetrics(RepWorld, *G3Json);
	// Спринт 29 / F4.4: счётчики анти-чита контура 1 (на клиенте — нули, проверка живёт на сервере).
	UHoeAntiCheatSubsystem::FillMetrics(RepWorld, *G3Json);
	G3Json->SetBoolField(TEXT("g3_all_f3_systems_online"), bPassBugs && bPassFps);
	Root->SetObjectField(TEXT("f3_g3_alpha_gate"), G3Json);

	FString PrettyJson;
	const TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&PrettyJson);
	FJsonSerializer::Serialize(Root, Writer);

	const FString BaseDir = GetMetricsDirectory();
	const FString SessionsDir = FPaths::Combine(BaseDir, TEXT("sessions"));
	IFileManager::Get().MakeDirectory(*SessionsDir, true);

	const FString Stamp = FDateTime::UtcNow().ToString(TEXT("%Y%m%d_%H%M%S"));
	const FString Slug = ResolveTesterSlug();
	const FString SessionPath = FPaths::Combine(SessionsDir, FString::Printf(TEXT("session_%s_%s.json"), *Stamp, *Slug));
	const FString PerPlayerLatestPath = FPaths::Combine(BaseDir, FString::Printf(TEXT("latest_g2_%s.json"), *Slug));
	const FString LatestPath = FPaths::Combine(BaseDir, TEXT("latest_g2_report.json"));
	const FString LatestG3Path = FPaths::Combine(BaseDir, TEXT("latest_g3_alpha_gate.json"));

	FFileHelper::SaveStringToFile(PrettyJson, *SessionPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	FFileHelper::SaveStringToFile(PrettyJson, *PerPlayerLatestPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

	// В 2-оконном PIE EndPlay уничтожает пешки подряд в один кадр: не даём пассивному окну #2 затереть сводку активного игрока #1.
	bool bWriteGlobalLatest = true;
	if (!bNotifyPlayerToast)
	{
		static double LastEndPlayExportRealSec = 0.0;
		static int32 LastEndPlayActivityScore = -1;
		const double NowSec = FPlatformTime::Seconds();
		if (NowSec - LastEndPlayExportRealSec < 3.0 && ActivityScore < LastEndPlayActivityScore)
		{
			bWriteGlobalLatest = false;
		}
		else
		{
			LastEndPlayExportRealSec = NowSec;
			LastEndPlayActivityScore = ActivityScore;
		}
	}

	if (bWriteGlobalLatest)
	{
		FFileHelper::SaveStringToFile(PrettyJson, *LatestPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		FFileHelper::SaveStringToFile(PrettyJson, *LatestG3Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	UE_LOG(LogHoeMetrics, Log,
		TEXT("[G2 REPORT | %s] Сессия %.1f мин (сессий %d, D1=%s) | Импл. %d/3 (%s) | Контр. %d (C:%d/K:%d/E:%d, ст.%d) | Явл. %d | Поезд %d | Экон. %d | Киллы %d (TTK мед. %.2fс) | Парир. %.0f%% | FPS ср. %.0f (мин. %.0f) | Баг-меток %d -> %s"),
		TriggerReason ? TriggerReason : TEXT("Manual"),
		SessionMin,
		TotalCohortSessions,
		bCohortD1Retained ? TEXT("ДА") : TEXT("День 0"),
		PeakEquippedImplants,
		bPassImplants ? TEXT("PASS") : TEXT("в процессе"),
		ContractsCompletedCount,
		CollectContractsCount,
		KillContractsCount,
		ExploreContractsCount,
		PeakFactionStep,
		ManifestationsResolvedCount,
		TrainBoardingsCount,
		EconomyEventsCount,
		KillCount,
		MedTtk,
		ParryPct,
		AvgFps,
		MinFps,
		BugMarkersCount,
		*LatestPath);

	if (bNotifyPlayerToast)
	{
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			182,
			6.5f,
			bPassImplants ? FColor::Green : FColor::Yellow,
			FString::Printf(TEXT("[G2 KPI 1/3 · ПРОГРЕССИЯ] Сессия %.1f мин (сессий %d, D1: %s) · Импланты %d/%d [%s] · Ранг макс. ст.%d"),
				SessionMin,
				TotalCohortSessions,
				bCohortD1Retained ? TEXT("ДА") : TEXT("День 0"),
				PeakEquippedImplants,
				S.TargetImplantsForKpi,
				bPassImplants ? TEXT("KPI ВЫПОЛНЕН") : TEXT("в работе"),
				PeakFactionStep));

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			183,
			6.5f,
			FColor::Cyan,
			FString::Printf(TEXT("[G2 KPI 2/3 · СЛАЙС И БОЙ] Контр. %d (Сб:%d Зач:%d Разв:%d) · Явлений %d · Состав %d · Экон. %d | Киллов %d (TTK %.1fс, парир. %.0f%%)"),
				ContractsCompletedCount,
				CollectContractsCount,
				KillContractsCount,
				ExploreContractsCount,
				ManifestationsResolvedCount,
				TrainBoardingsCount,
				EconomyEventsCount,
				KillCount,
				MedTtk,
				ParryPct));

		// Спринт 28 / F4.3: очки и шрам сезона берём из полей, которые заполнил UHoeSeasonSubsystem::FillMetrics.
		double SeasonPoints = 0.0;
		bool bSeasonScar = false;
		G3Json->TryGetNumberField(TEXT("season_s1_points"), SeasonPoints);
		G3Json->TryGetBoolField(TEXT("season_s1_world_scar_active"), bSeasonScar);

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			184,
			6.5f,
			(bPassBugs && bPassFps) ? FColor::Green : FColor::Orange,
			FString::Printf(TEXT("[ГЕЙТ G3 · F3->F4 ГОТОВНОСТЬ] Биомов %d/9 · Мастерство Σ%d · Купе троф. %d/4 · S1 %d/400%s | Колёсы +%d/−%d · FPS %.0f -> latest_g3_alpha_gate.json"),
				VisitedBiomesCount,
				MasteryComp ? MasteryComp->GetTotalTiersSum() : 0,
				VwsComp ? VwsComp->GetUnlockedTrophyCount() : 0,
				static_cast<int32>(SeasonPoints),
				bSeasonScar ? TEXT(" [ШРАМ✓]") : TEXT(""),
				TotalWheelsGenerated,
				TotalWheelsSunk,
				AvgFps));
	}

	return LatestG3Path;
}

void UHoeMetricsLogger::SyncRestoredProgression(int32 EquippedImplants)
{
	PeakEquippedImplants = FMath::Max(0, EquippedImplants);
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	bSliceImplantKpiReached = (PeakEquippedImplants >= S.TargetImplantsForKpi);
}

FString UHoeMetricsLogger::BuildG2HudLine() const
{
	return FString::Printf(
		TEXT("G3 [.] %.1fм · импл.%d/3%s · контр.%d · явл.%d · FPS %.0f · баг.%d | [,] полигон F3 · [Ins] 9 зон · [Del] Босс IV · [Bksp] VWS · [Enter] S1"),
		GetSessionMinutes(),
		PeakEquippedImplants,
		bSliceImplantKpiReached ? TEXT("✓") : TEXT(""),
		ContractsCompletedCount,
		ManifestationsResolvedCount,
		LastSampledFps,
		BugMarkersCount);
}
