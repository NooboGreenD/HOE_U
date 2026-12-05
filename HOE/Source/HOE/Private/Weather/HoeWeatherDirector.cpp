#include "Weather/HoeWeatherDirector.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "Interaction/HoeSteamVent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeTrainCar.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Components/SceneComponent.h"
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

	// Root обязателен: без него репликация спамит 'has no root component in Actor::IsNetRelevantFor'.
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeWeatherDirector::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeWeatherDirector, CurrentState);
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

void AHoeWeatherDirector::BeginPlay()
{
	Super::BeginPlay();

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
	// Цикл Мельницы прототипа: Покой -> Тревога -> Явь -> Покой (docs/01 §47).
	const EHoeResonanceState Next =
		CurrentState == EHoeResonanceState::Calm     ? EHoeResonanceState::Alarm :
		CurrentState == EHoeResonanceState::Alarm    ? EHoeResonanceState::Manifest :
		                                               EHoeResonanceState::Calm;
	SetState(Next);
}

void AHoeWeatherDirector::SetState(EHoeResonanceState NewState)
{
	if (!HasAuthority() || NewState == CurrentState)
	{
		return;
	}

	CurrentState = NewState;
	ApplyState();

	// Авто-цикл перезапускается с длительностью нового состояния (без рестарта мира — критерий гейта).
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (S.bWeatherAutoCycle && S.MetaServerUrl.IsEmpty())
	{
		ScheduleCycleTimer();
	}
}

void AHoeWeatherDirector::ApplyState()
{
	OnResonanceChanged.Broadcast(CurrentState);

	if (GEngine)
	{
		const FColor Color = CurrentState == EHoeResonanceState::Calm     ? FColor::White :
		                     CurrentState == EHoeResonanceState::Alarm    ? FColor::Orange :
			                                                    FColor::Cyan;
		GEngine->AddOnScreenDebugMessage(150, 3.0f, Color,
			FString::Printf(TEXT("Резонанс: %s"), GetStateName(CurrentState)));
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

	// Тревога: спавн-таблица прототипа — +1 Walker каждому игроку (docs/02 §73 «спавны»).
	if (CurrentState == EHoeResonanceState::Alarm && S.bSpawnEnemyOnAlarm)
	{
		int32 Spawned = 0;
		for (int32 i = 0; i < UGameplayStatics::GetNumPlayerControllers(World); ++i)
		{
			const APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
			const APawn* Player = PC ? PC->GetPawn() : nullptr;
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

	// Явь: «зона просыпается» — открытие всех пар-шлюзов через реестр интерактивов.
	if (CurrentState == EHoeResonanceState::Manifest && S.bOpenVentsOnManifest)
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

	if (CurrentState == EHoeResonanceState::Calm)
	{
		UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Покой: зона стихает"));
	}
}

void AHoeWeatherDirector::OnRep_State()
{
	ApplyState();
	UE_LOG(LogHoeWeather, Log, TEXT("[HOE] Погода (реплика): %s"), GetStateName(CurrentState));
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
