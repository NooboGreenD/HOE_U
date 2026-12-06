#include "Weather/HoeWeatherDirector.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "Interaction/HoeSteamVent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeTrainCar.h"
#include "Visual/HoeAshwoodAtmosphere.h"
#include "World/HoeBiomeManager.h"

#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeWeather, Log, All);

AHoeWeatherDirector::AHoeWeatherDirector()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	// Root обязателен: без него репликация спамит 'has no root component in Actor::IsNetRelevantFor'.
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeWeatherDirector::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeWeatherDirector, CurrentState);
	DOREPLIFETIME(AHoeWeatherDirector, ActiveManifestation);
}

const TCHAR* AHoeWeatherDirector::GetStateName(EHoeResonanceState State)
{
	switch (State)
	{
		case EHoeResonanceState::Calm:     return TEXT("Покой");
		case EHoeResonanceState::Alarm:    return TEXT("Тревога");
		case EHoeResonanceState::Manifest: return TEXT("Явь");
		default:                           return TEXT("—");
	}
}

void AHoeWeatherDirector::RefreshCharacterGravity(UWorld* World)
{
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
		UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()));

	const float BaseScale = (Director && Director->GetState() == EHoeResonanceState::Manifest)
		? S.ManifestGravityScale
		: 1.0f;

	TArray<FVector> ShardCenters;
	for (TActorIterator<AHoeManifestationSite> It(World); It; ++It)
	{
		const AHoeManifestationSite* Site = *It;
		if (Site && !Site->IsResolved() && Site->GetManifestationType() == EHoeManifestationType::ShardBreath)
		{
			ShardCenters.Add(Site->GetActorLocation());
		}
	}

	constexpr float DomeRadiusSq = AHoeManifestationSite::ShardGravityRadiusCm * AHoeManifestationSite::ShardGravityRadiusCm;
	for (TActorIterator<AHoeCharacter> It(World); It; ++It)
	{
		AHoeCharacter* Char = *It;
		UCharacterMovementComponent* CMC = Char ? Char->GetCharacterMovement() : nullptr;
		if (!CMC)
		{
			continue;
		}

		float TargetGravity = BaseScale;
		for (const FVector& Center : ShardCenters)
		{
			if (FVector::DistSquared(Char->GetActorLocation(), Center) <= DomeRadiusSq)
			{
				TargetGravity = FMath::Min(TargetGravity, S.ShardBreathGravityScale);
				break;
			}
		}
		CMC->GravityScale = TargetGravity;
	}
}

void AHoeWeatherDirector::BeginPlay()
{
	Super::BeginPlay();

	RefreshCharacterGravity(GetWorld());
	if (HasAuthority())
	{
		AHoeAshwoodAtmosphere::GetOrSpawn(GetWorld(), FTransform::Identity, false);
	}
	AHoeAshwoodAtmosphere::RefreshWorldAtmosphere(GetWorld());

	if (!HasAuthority())
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Погода: старт в «%s»"), GetStateName(CurrentState));

	if (!S.MetaServerUrl.IsEmpty())
	{
		// Метасервер-мок (docs/07 §4): опрос 1 Гц, RTT логируется (цель гейта < 200 мс).
		UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Погода: источник — метасервер %s"), *S.MetaServerUrl);
		GetWorldTimerManager().SetTimer(PollTimerHandle, this, &AHoeWeatherDirector::PollMetaServer, 1.0f, true);
	}
	else if (S.bWeatherAutoCycle)
	{
		ScheduleCycleTimer();
	}
}

void AHoeWeatherDirector::ScheduleCycleTimer()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	float Duration = S.CalmSeconds;
	if (CurrentState == EHoeResonanceState::Alarm)
	{
		Duration = S.AlarmSeconds;
	}
	else if (CurrentState == EHoeResonanceState::Manifest)
	{
		Duration = S.ManifestSeconds;
	}

	GetWorldTimerManager().SetTimer(CycleTimerHandle, this, &AHoeWeatherDirector::AdvanceState, Duration, false);
	UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Погода: «%s» на %.0f с"), GetStateName(CurrentState), Duration);
}

void AHoeWeatherDirector::AdvanceState()
{
	// Цикл Мельницы: Покой -> Тревога -> Явь -> Покой (docs/01 §47, docs/04 §8).
	const EHoeResonanceState Next =
		CurrentState == EHoeResonanceState::Calm     ? EHoeResonanceState::Alarm :
		CurrentState == EHoeResonanceState::Alarm    ? EHoeResonanceState::Manifest :
		                                               EHoeResonanceState::Calm;
	SetState(Next);
}

void AHoeWeatherDirector::ForceSetState(EHoeResonanceState NewState)
{
	SetState(NewState);
}

void AHoeWeatherDirector::SetState(EHoeResonanceState NewState)
{
	if (!HasAuthority())
	{
		return;
	}

	// Средовые правила активной провинции (docs/06 §3.5 Валт, §3.7 Грибные низины, §3.9 Полоса Шва).
	const FHoeBiomeProfile& BiomeProf = AHoeBiomeManager::FindActiveProfile(GetWorld());
	if (BiomeProf.bSuppressResonanceToCalm)
	{
		NewState = EHoeResonanceState::Calm;
	}
	else if (static_cast<uint8>(NewState) < static_cast<uint8>(BiomeProf.MinimumResonanceState))
	{
		NewState = BiomeProf.MinimumResonanceState;
	}

	// Авто-цикл перезапускается с длительностью нового состояния (без рестарта мира — критерий гейта).
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (NewState == CurrentState)
	{
		if (S.bWeatherAutoCycle && S.MetaServerUrl.IsEmpty())
		{
			ScheduleCycleTimer();
		}
		return;
	}

	CurrentState = NewState;
	ApplyState();

	if (S.bWeatherAutoCycle && S.MetaServerUrl.IsEmpty())
	{
		ScheduleCycleTimer();
	}
}

void AHoeWeatherDirector::ApplyState()
{
	RefreshCharacterGravity(GetWorld());
	AHoeAshwoodAtmosphere::RefreshWorldAtmosphere(GetWorld());
	OnResonanceChanged.Broadcast(CurrentState);

	if (GEngine)
	{
		const FColor Color = CurrentState == EHoeResonanceState::Calm     ? FColor::White :
		                     CurrentState == EHoeResonanceState::Alarm    ? FColor::Orange :
			                                                    FColor::Cyan;
		const TCHAR* EffectNote =
			CurrentState == EHoeResonanceState::Calm     ? TEXT("птицы-звонари поют · гравитация 1.0 · добыча ×1") :
			CurrentState == EHoeResonanceState::Alarm    ? TEXT("звонари смолкли · жила ×1.5 · сбои швов при Тлене ≥25") :
			                                               TEXT("аномальная тяга · добыча ×3 · пробуждение Явлений");
		GEngine->AddOnScreenDebugMessage(150, 3.5f, Color,
			FString::Printf(TEXT("Резонанс: %s (%s)"), GetStateName(CurrentState), EffectNote));
	}

	if (HasAuthority())
	{
		ApplyServerEffects();
	}
}

void AHoeWeatherDirector::ApplyServerEffects()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	// Тревога: «Звон тумана» по всей зоне + спавн-таблица (+1 Walker каждому игроку, docs/02 §73, docs/03 §8).
	if (CurrentState == EHoeResonanceState::Alarm)
	{
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::FogChimeAlarm,
			GetActorLocation(),
			0.95f,
			EHoeTactileImpulse::ResonanceTremor,
			0.0f,
			0.0f);
	}

	if (CurrentState == EHoeResonanceState::Alarm && S.bSpawnEnemyOnAlarm)
	{
		int32 Spawned = 0;
		for (int32 i = 0; i < UGameplayStatics::GetNumPlayerControllers(World); ++i)
		{
			APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
			APawn* Player = PC ? PC->GetPawn() : nullptr;
			if (!Player)
			{
				continue;
			}

			// Если игрок едет на борту «Вечного Состава», спавним гончую сбоку от насыпи, а не в коридоре вагона.
			const bool bOnTrain = (Cast<AHoeTrainCar>(APawn::GetMovementBaseActor(Player)) != nullptr);
			const FVector Offset = bOnTrain
				? (Player->GetActorRightVector() * 520.0f)
				: (Player->GetActorForwardVector() * 600.0f);
			const FVector Location = Player->GetActorLocation() + Offset;
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
			Params.ObjectFlags |= RF_Transient;

			if (World->SpawnActor<AHoeWalkerEnemy>(Location, (Player->GetActorLocation() - Location).GetSafeNormal2D().Rotation(), Params))
			{
				++Spawned;
			}
		}
		UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Тревога: зона реагирует — спавн %d врагов"), Spawned);
	}

	// Явь: «зона просыпается» — аккорд Яви по всей зоне + открытие всех пар-шлюзов + публичное «Явление» (1 из 6).
	if (CurrentState == EHoeResonanceState::Manifest)
	{
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::FogChimeManifest,
			GetActorLocation(),
			1.10f,
			EHoeTactileImpulse::ResonanceTremor,
			0.0f,
			0.0f);

		if (S.bOpenVentsOnManifest)
		{
			int32 Opened = 0;
			if (UHoeInteractableRegistry* Registry = World->GetSubsystem<UHoeInteractableRegistry>())
			{
				for (AHoeInteractable* Item : Registry->GetAllActive())
				{
					if (AHoeSteamVent* Vent = Cast<AHoeSteamVent>(Item))
					{
						Vent->Interact(nullptr);
						++Opened;
					}
				}
			}
			UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Явь: зона просыпается — шлюзы открыты: %d"), Opened);
		}

		if (S.bSpawnManifestationOnManifest && (!ActiveSite.IsValid() || ActiveSite->IsResolved()))
		{
			SpawnNextManifestation(nullptr, false);
		}
	}

	if (CurrentState == EHoeResonanceState::Calm)
	{
		UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Покой: зона стихает"));
	}
}

AHoeManifestationSite* AHoeWeatherDirector::SpawnNextManifestation(APawn* PreferredAnchorPawn, bool bForceReplaceExisting)
{
	if (!HasAuthority())
	{
		return nullptr;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}

	// Ручной вызов (клавиша O) гарантирует вход зоны в фазу «Явь».
	if (bForceReplaceExisting && CurrentState != EHoeResonanceState::Manifest)
	{
		// Временно глушим авто-спавн внутри SetState, чтобы не заспавнить дважды.
		CurrentState = EHoeResonanceState::Manifest;
		RefreshCharacterGravity(World);
		OnResonanceChanged.Broadcast(CurrentState);
		const UHoeCombatSettings& S = UHoeCombatSettings::Get();
		if (S.bWeatherAutoCycle && S.MetaServerUrl.IsEmpty())
		{
			ScheduleCycleTimer();
		}
	}

	if (ActiveSite.IsValid() && !ActiveSite->IsResolved())
	{
		if (!bForceReplaceExisting)
		{
			return ActiveSite.Get();
		}
		ActiveSite->Destroy();
		ActiveSite.Reset();
	}

	APawn* AnchorPawn = PreferredAnchorPawn;
	if (!AnchorPawn)
	{
		if (APlayerController* FirstPC = UGameplayStatics::GetPlayerController(World, 0))
		{
			AnchorPawn = FirstPC->GetPawn();
		}
	}

	FVector SpawnLoc = GetActorLocation() + FVector(650.0f, 0.0f, 0.0f);
	FRotator SpawnRot = FRotator::ZeroRotator;
	if (AnchorPawn)
	{
		const bool bOnTrain = (Cast<AHoeTrainCar>(APawn::GetMovementBaseActor(AnchorPawn)) != nullptr);
		const FVector Offset = bOnTrain
			? (AnchorPawn->GetActorRightVector() * 680.0f)
			: (AnchorPawn->GetActorForwardVector() * 560.0f);
		SpawnLoc = AnchorPawn->GetActorLocation() + Offset;
		SpawnRot = (AnchorPawn->GetActorLocation() - SpawnLoc).GetSafeNormal2D().Rotation();

		// Привязка основания очага к рельефу/полу.
		FHitResult GroundHit;
		FCollisionQueryParams TraceParams(TEXT("ManifestGroundTrace"), false, AnchorPawn);
		if (World->LineTraceSingleByChannel(
				GroundHit,
				SpawnLoc + FVector(0.0f, 0.0f, 400.0f),
				SpawnLoc - FVector(0.0f, 0.0f, 900.0f),
				ECC_WorldStatic,
				TraceParams))
		{
			SpawnLoc.Z = GroundHit.ImpactPoint.Z;
		}
		else
		{
			SpawnLoc.Z = FMath::Max(0.0f, AnchorPawn->GetActorLocation().Z - 90.0f);
		}
	}

	static const EHoeManifestationType AllSix[6] =
	{
		EHoeManifestationType::FogChime,
		EHoeManifestationType::ColonyStack,
		EHoeManifestationType::CrownDrop,
		EHoeManifestationType::VeinRift,
		EHoeManifestationType::ShardBreath,
		EHoeManifestationType::MirrorTide
	};

	const int32 ChosenSlot = NextManifestationIndex % 6;
	const EHoeManifestationType ChosenType = AllSix[ChosenSlot];
	++NextManifestationIndex;

	const FTransform SiteTransform(SpawnRot, SpawnLoc);
	AHoeManifestationSite* Site = World->SpawnActorDeferred<AHoeManifestationSite>(
		AHoeManifestationSite::StaticClass(),
		SiteTransform,
		this,
		nullptr,
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Site)
	{
		return nullptr;
	}

	Site->SetFlags(RF_Transient);
	Site->InitManifestation(ChosenType);
	Site->FinishSpawning(SiteTransform);

	ActiveSite = Site;
	ActiveManifestation = ChosenType;
	RefreshCharacterGravity(World);

	const FString Announce = FString::Printf(
		TEXT("Явление [%d/6 · %s]: %s"),
		ChosenSlot + 1,
		AHoeManifestationSite::GetTypeName(ChosenType),
		AHoeManifestationSite::GetTypeLoreHint(ChosenType));

	UE_LOG(LogHoeWeather, Log, TEXT("[HOE] %s"), *Announce);
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(151, 5.0f, FColor::Cyan, Announce);
	}
	if (PreferredAnchorPawn)
	{
		AHoeCharacter::NotifyActorToast(PreferredAnchorPawn, 178, 4.8f, FColor::Cyan, Announce);
	}

	return Site;
}

void AHoeWeatherDirector::NotifyManifestationEnded(AHoeManifestationSite* EndedSite)
{
	if (!HasAuthority())
	{
		return;
	}

	if (!ActiveSite.IsValid() || ActiveSite.Get() == EndedSite)
	{
		ActiveSite.Reset();
		ActiveManifestation = EHoeManifestationType::None;
	}
}

void AHoeWeatherDirector::OnRep_State()
{
	ApplyState();
	UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Погода (реплика): %s"), GetStateName(CurrentState));
}

void AHoeWeatherDirector::OnRep_ActiveManifestation()
{
	RefreshCharacterGravity(GetWorld());
}

void AHoeWeatherDirector::ServerAdvanceState_Implementation()
{
	AdvanceState();
}

void AHoeWeatherDirector::PollMetaServer()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Request = FHttpModule::Get().CreateRequest();
	Request->SetURL(S.MetaServerUrl);
	Request->SetVerb(TEXT("GET"));
	Request->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	Request->OnProcessRequestComplete().BindUObject(this, &AHoeWeatherDirector::OnMetaServerResponse);

	PollStartRealTime = FPlatformTime::Seconds();
	Request->ProcessRequest();
}

void AHoeWeatherDirector::OnMetaServerResponse(FHttpRequestPtr Request, FHttpResponsePtr Response, bool bWasSuccessful)
{
	const double RttMs = (FPlatformTime::Seconds() - PollStartRealTime) * 1000.0;

	if (!bWasSuccessful || !Response.IsValid())
	{
		UE_LOG(LogHoeWeather, Warning, TEXT("[HOE] Метасервер: нет ответа"));
		return;
	}

	UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Метасервер: RTT %.1f мс (цель гейта < 200)"), RttMs);

	// Ожидаемый формат мока: {"state": 0|1|2, "ts": ...}
	TSharedPtr<FJsonObject> JsonObject;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Response->GetContentAsString());
	if (FJsonSerializer::Deserialize(Reader, JsonObject) && JsonObject.IsValid())
	{
		double StateNumber = 0.0;
		if (JsonObject->TryGetNumberField(TEXT("state"), StateNumber))
		{
			// NB: FMath::TruncateToInt32 не существует; усечение double->int32 — static_cast.
			const int32 Clamped = FMath::Clamp(static_cast<int32>(StateNumber), 0, 2);
			SetState(static_cast<EHoeResonanceState>(Clamped));
		}
	}
}
