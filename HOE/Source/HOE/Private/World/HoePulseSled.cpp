#include "World/HoePulseSled.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Visual/HoeArtKit.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoePulseSled, Log, All);

namespace
{
	/** Канон (docs/22): сани около 50, поезд около 60. У поезда здесь 22 м/с. */
	constexpr float StartSpeedCm = 1400.0f;
	constexpr float MinSpeedCm = 1100.0f;
	constexpr float MaxSpeedCm = 2600.0f;
	constexpr float HookGainCm = 220.0f;
	constexpr float MissLossCm = 120.0f;
	constexpr float SlipLossCm = 350.0f;
	constexpr float CalmWaveSeconds = 3.0f;
	constexpr float CableSpeedCm = 1200.0f;
	constexpr float CableRampCm = 1500.0f;
	/** Паром: палуба над водой, разгон на километр с лишним, у причала малый ход. */
	constexpr float FerrySeatHeight = 330.0f;
	constexpr float FerryRampCm = 120000.0f;
	constexpr float FerrySlowCm = 500.0f;
	constexpr float StallOnMissSeconds = 2.5f;
	constexpr double LagGraceSeconds = 0.15;
	constexpr float SqueezeEverySeconds = 5.0f;
	constexpr int32 SqueezeTaint = 2;
	constexpr float SeatHeight = 35.0f;
	constexpr float RingTravelCm = 2400.0f;

	double ServerTime(const UObject* Context)
	{
		const UWorld* World = Context->GetWorld();
		const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
		return GameState ? GameState->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0;
	}

	EHoeResonanceState WeatherAt(const AActor* Actor)
	{
		const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(Actor, AHoeWeatherDirector::StaticClass()));
		return Weather ? Weather->GetStateAt(Actor->GetActorLocation()) : EHoeResonanceState::Calm;
	}

	UStaticMeshComponent* MakeBody(AActor* Owner, const TCHAR* Name, const FVector& At, const FVector& Scale)
	{
		UStaticMeshComponent* Body = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Body->SetupAttachment(Owner->GetRootComponent());
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetRelativeLocation(At);
		Body->SetRelativeScale3D(Scale);
		static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
		if (CubeMesh.Succeeded())
		{
			Body->SetStaticMesh(CubeMesh.Object);
		}
		return Body;
	}
}

// ------------------------------------------------------------------ стоянка

AHoePulseSledStop::AHoePulseSledStop()
{
	InteractableTag = TEXT("PulseSledStop");
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	StopBody = MakeBody(this, TEXT("StopBody"), FVector(0.0f, 0.0f, 25.0f), FVector(2.2f, 1.1f, 0.5f));
	StopBody->SetCollisionProfileName(TEXT("BlockAll"));
}

bool AHoePulseSledStop::IsPulseLeaving() const
{
	const bool bEven = (static_cast<int64>(FMath::FloorToDouble(ServerTime(this) / TurnSeconds)) % 2) == 0;
	return bEven == bEvenPulse;
}

float AHoePulseSledStop::GetSecondsToTurn() const
{
	return static_cast<float>(TurnSeconds - FMath::Fmod(ServerTime(this), TurnSeconds));
}

bool AHoePulseSledStop::IsSqueezed() const
{
	return WeatherAt(this) == EHoeResonanceState::Manifest;
}

void AHoePulseSledStop::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	ACharacter* Char = HasAuthority() ? Cast<ACharacter>(Interactor) : nullptr;
	if (!Char || Route.Num() < 2 || Char->GetAttachParentActor())
	{
		return;
	}
	if (bFerry)
	{
		BoardFerry(*Char);
		return;
	}
	if (IsSqueezed())
	{
		AHoeCharacter::NotifyActorToast(Char, 230, 4.0f, FColor::Red, bCableway ? TEXT("Явь: канатка стоит, пока не стихнет") : TEXT("Явь: стенки туннеля сжались, сани не пойдут"));
		return;
	}
	if (!bCableway && !IsPulseLeaving())
	{
		AHoeCharacter::NotifyActorToast(Char, 230, 4.0f, FColor::Silver,
			FString::Printf(TEXT("Пульс идёт сюда. Он повернёт через %d с"), FMath::CeilToInt(GetSecondsToTurn())));
		return;
	}

	const UHoeFactionComponent* Factions = Char->FindComponentByClass<UHoeFactionComponent>();
	const bool bFriend = Factions && Factions->GetRep(bCableway ? UHoeFactionComponent::TinkersFactionId : UHoeFactionComponent::CarversFactionId) >= FriendRep;
	UHoeSocialEconomyComponent* Economy = Char->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (!bFriend && (!Economy || Economy->GetWheels() < TollWheels))
	{
		AHoeCharacter::NotifyActorToast(Char, 230, 4.0f, FColor::Orange, FString::Printf(TEXT("%s берут за проезд %d колёс"), bCableway ? TEXT("Жестянщики") : TEXT("Резчики"), TollWheels));
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AHoePulseSled* Sled = GetWorld()->SpawnActor<AHoePulseSled>(AHoePulseSled::StaticClass(), Route[0], (Route[1] - Route[0]).Rotation(), Params);
	if (!Sled)
	{
		return;
	}
	if (!bFriend)
	{
		Economy->TrySpendWheels(TollWheels, TEXT("PulseSledToll"));
	}
	Sled->Launch(Char, Route, bCableway);
	if (bCableway)
	{
		AHoeCharacter::NotifyActorToast(Char, 230, 5.0f, FColor::Yellow, bFriend ? FString(TEXT("Своих Жестянщики возят даром"))
			: FString::Printf(TEXT("Плата Жестянщикам: %d колёс. Канатка через хребет"), TollWheels));
		return;
	}
	AHoeCharacter::NotifyActorToast(Char, 230, 6.0f, FColor::Cyan, FString::Printf(TEXT("%s Цепляйте крюк (E), когда волна светлая"),
		bFriend ? TEXT("Своих Резчики возят даром.") : *FString::Printf(TEXT("Плата Резчикам: %d колёс."), TollWheels)));
}

void AHoePulseSledStop::BoardFerry(ACharacter& Char)
{
	if (IsSqueezed())
	{
		AHoeCharacter::NotifyActorToast(&Char, 230, 4.0f, FColor::Red, TEXT("Явь: паром не выйдет, пока не стихнет"));
		return;
	}
	UHoeSocialEconomyComponent* Economy = Char.FindComponentByClass<UHoeSocialEconomyComponent>();
	if (FerryFare > 0 && (!Economy || Economy->GetWheels() < FerryFare))
	{
		AHoeCharacter::NotifyActorToast(&Char, 230, 4.0f, FColor::Orange, FString::Printf(TEXT("Палубный билет стоит %d колёс"), FerryFare));
		return;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AHoePulseSled* Ferry = GetWorld()->SpawnActor<AHoePulseSled>(AHoePulseSled::StaticClass(), Route[0], (Route[1] - Route[0]).Rotation(), Params);
	if (!Ferry)
	{
		return;
	}
	if (FerryFare > 0)
	{
		Economy->TrySpendWheels(FerryFare, TEXT("FerryTicket"));
	}
	Ferry->LaunchFerry(&Char, Route, FerrySeconds, FerryLanding);
	AHoeCharacter::NotifyActorToast(&Char, 230, 6.0f, FColor::Yellow, FString::Printf(TEXT("%s В пути около %d мин"),
		FerryFare > 0 ? *FString::Printf(TEXT("Палубный билет, %d колёс: %s."), FerryFare, *FerryTitle) : *FString::Printf(TEXT("Досмотр пройден: %s."), *FerryTitle),
		FMath::RoundToInt32(FerrySeconds / 60.0f)));
}

// ------------------------------------------------------------------ сани

AHoePulseSled::AHoePulseSled()
{
	InteractableTag = TEXT("PulseSled");
	bReplicates = true;
	bAlwaysRelevant = false;
	SetNetUpdateFrequency(10.0f);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	SledBody = MakeBody(this, TEXT("SledBody"), FVector(0.0f, 0.0f, 18.0f), FVector(2.2f, 1.1f, 0.3f));
	SledBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	WaveLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("WaveLight"));
	WaveLight->SetupAttachment(RootComponent);
	WaveLight->SetRelativeLocation(FVector(250.0f, 0.0f, 300.0f));
	WaveLight->SetIntensityUnits(ELightUnits::Candelas);
	WaveLight->SetAttenuationRadius(2600.0f);
	WaveLight->SetLightColor(FLinearColor(0.10f, 0.90f, 0.95f));
	WaveLight->SetCastShadows(false);
}

void AHoePulseSled::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoePulseSled, Rider);
	DOREPLIFETIME_CONDITION(AHoePulseSled, Route, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AHoePulseSled, bCableway, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(AHoePulseSled, bFerry, COND_InitialOnly);
	DOREPLIFETIME(AHoePulseSled, Distance);
	DOREPLIFETIME(AHoePulseSled, SpeedCm);
	DOREPLIFETIME(AHoePulseSled, WaveStart);
	DOREPLIFETIME(AHoePulseSled, WaveSeconds);
	DOREPLIFETIME(AHoePulseSled, bHooked);
}

double AHoePulseSled::ServerNow() const
{
	return ServerTime(this);
}

float AHoePulseSled::WaveAt(double SecondsAgo) const
{
	const double Phase = (ServerNow() - SecondsAgo - WaveStart) / FMath::Max(WaveSeconds, 0.5f);
	return (Phase <= 0.0 || Phase >= 1.0) ? 0.0f : static_cast<float>(0.5 - 0.5 * FMath::Cos(UE_DOUBLE_TWO_PI * Phase));
}

void AHoePulseSled::Launch(ACharacter* InRider, const TArray<FVector>& InRoute, bool bInCableway)
{
	Route = InRoute;
	bCableway = bInCableway;
	SpeedCm = bCableway ? 100.0f : StartSpeedCm;
	Rider = InRider;
	WaveStart = ServerNow() + 1.0;
	PlaceOnRoute();
	Seat(Rider);
	UE_LOG(LogHoePulseSled, Log, TEXT("[HOE] Пульс-сани: выезд, %s"), *GetNameSafe(InRider));
}

void AHoePulseSled::LaunchFerry(ACharacter* InRider, const TArray<FVector>& InRoute, float Seconds, const FVector& InLanding)
{
	bFerry = true;
	FerryLanding = InLanding;
	double Total = 0.0;
	for (int32 i = 0; i + 1 < InRoute.Num(); ++i)
	{
		Total += FVector::Dist(InRoute[i], InRoute[i + 1]);
	}
	// На разгоне ход растёт с расстоянием, поэтому время разгона зависит от полного хода через логарифм: несколько приближений.
	const double Ramp = FMath::Min<double>(FerryRampCm, Total * 0.5);
	double Cruise = FMath::Max<double>(Total / Seconds, FerrySlowCm);
	for (int32 Step = 0; Step < 8; ++Step)
	{
		Cruise = FMath::Max<double>((Total + 2.0 * Ramp * FMath::Loge(Cruise / FerrySlowCm)) / Seconds, FerrySlowCm);
	}
	FerryCruiseCm = static_cast<float>(Cruise);
	Launch(InRider, InRoute, false);
	SpeedCm = FerrySlowCm;
	UE_LOG(LogHoePulseSled, Log, TEXT("[HOE] Паром: %.1f км, полный ход %.0f м/с"), Total / 100000.0, Cruise / 100.0);
}

void AHoePulseSled::OnRep_Rider(ACharacter* Old)
{
	if (Old && Old != Rider)
	{
		Unseat(Old);
	}
	if (Rider)
	{
		Seat(Rider);
	}
}

void AHoePulseSled::Seat(ACharacter* Char)
{
	if (!Char)
	{
		return;
	}
	// Движение персонажа выключено на обеих сторонах: его везут сани, поправлять позицию сети нечего.
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
		Move->StopMovementImmediately();
		Move->DisableMovement();
		Move->SetComponentTickEnabled(false);
		// Камера и меш клиента не должны доезжать за капсулой со сглаживанием.
		Move->NetworkSmoothingMode = ENetworkSmoothingMode::Disabled;
	}
	if (USpringArmComponent* Boom = bFerry ? Char->FindComponentByClass<USpringArmComponent>() : nullptr)
	{
		// На полном ходу камера отстала бы внутрь надстройки; на земле её вернёт AHoeCharacter::BaseChange.
		Boom->bEnableCameraLag = false;
	}
	Char->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	if (HasAuthority())
	{
		const float Half = Char->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Char->AttachToActor(this, FAttachmentTransformRules::KeepWorldTransform);
		Char->SetActorRelativeLocation(bFerry ? FVector(900.0f, 0.0f, FerrySeatHeight + Half) : FVector(-20.0f, 0.0f, SeatHeight + Half));
		Char->SetActorRelativeRotation(FRotator::ZeroRotator);
	}
}

void AHoePulseSled::Unseat(ACharacter* Char)
{
	if (!Char)
	{
		return;
	}
	if (HasAuthority())
	{
		Char->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		const FRotator Yaw(0.0f, GetActorRotation().Yaw, 0.0f);
		Char->SetActorRotation(Yaw);
	}
	Char->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
		Move->NetworkSmoothingMode = GetDefault<UCharacterMovementComponent>(Move->GetClass())->NetworkSmoothingMode;
		Move->PendingLaunchVelocity = FVector::ZeroVector;
		Move->SetComponentTickEnabled(true);
		Move->SetMovementMode(MOVE_Falling);
	}
}

void AHoePulseSled::PlaceOnRoute()
{
	if (Route.Num() < 2)
	{
		return;
	}
	float Left = ShownDistance >= 0.0f ? ShownDistance : Distance;
	for (int32 i = 0; i + 1 < Route.Num(); ++i)
	{
		const FVector Step = Route[i + 1] - Route[i];
		const float Length = static_cast<float>(Step.Size());
		if (Left <= Length || i + 2 == Route.Num())
		{
			// Поворот сглаживается к следующему звену, иначе сани дёргаются на стыках.
			const float Share = FMath::Clamp(Left / FMath::Max(Length, 1.0f), 0.0f, 1.0f);
			const FVector Next = i + 2 < Route.Num() ? Route[i + 2] - Route[i + 1] : Step;
			const FVector Prev = i > 0 ? Route[i] - Route[i - 1] : Step;
			const FVector Dir = Share < 0.5f
				? FMath::Lerp(Prev.GetSafeNormal() + Step.GetSafeNormal(), 2.0 * Step.GetSafeNormal(), Share * 2.0f)
				: FMath::Lerp(2.0 * Step.GetSafeNormal(), Next.GetSafeNormal() + Step.GetSafeNormal(), Share * 2.0f - 1.0f);
			SetActorLocationAndRotation(Route[i] + Step * Share, IsSmooth() ? FRotator(0.0f, Dir.Rotation().Yaw, 0.0f) : Dir.Rotation(), false, nullptr, ETeleportType::TeleportPhysics);
			return;
		}
		Left -= Length;
	}
}

void AHoePulseSled::NextWave(double Now)
{
	const EHoeResonanceState State = WeatherAt(this);
	++Waves;
	if (!bHooked)
	{
		SpeedCm = FMath::Max(MinSpeedCm, SpeedCm - MissLossCm);
		if (State != EHoeResonanceState::Calm)
		{
			StallSeconds = StallOnMissSeconds;
			AHoeCharacter::NotifyActorToast(Rider, 230, 2.5f, FColor::Orange, TEXT("Пульс сбился: сани встали рывком"));
		}
	}
	bHooked = false;
	WaveStart = Now + (State == EHoeResonanceState::Calm ? 0.0 : FMath::FRandRange(0.2, 1.6));
	WaveSeconds = State == EHoeResonanceState::Calm ? CalmWaveSeconds : FMath::FRandRange(1.8f, 3.6f);
}

void AHoePulseSled::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	float Total = 0.0f;
	for (int32 i = 0; i + 1 < Route.Num(); ++i)
	{
		Total += static_cast<float>(FVector::Dist(Route[i], Route[i + 1]));
	}

	if (HasAuthority())
	{
		const UHoeHealthComponent* Health = IsValid(Rider) ? Rider->FindComponentByClass<UHoeHealthComponent>() : nullptr;
		if (!IsValid(Rider) || (Health && !Health->IsAlive()) || Rider->GetAttachParentActor() != this)
		{
			Finish();
			return;
		}
		if (bCableway)
		{
			// Плавный разгон и остановка у станций.
			SpeedCm = FMath::Clamp(CableSpeedCm * FMath::Min(Distance, Total - Distance) / CableRampCm, 150.0f, CableSpeedCm);
		}
		else if (bFerry)
		{
			SpeedCm = FMath::Clamp(FerryCruiseCm * FMath::Min(Distance, Total - Distance) / FMath::Min(FerryRampCm, Total * 0.5f), FerrySlowCm, FerryCruiseCm);
		}
		StallSeconds = FMath::Max(0.0f, StallSeconds - DeltaSeconds);
		if (StallSeconds <= 0.0f)
		{
			Distance += SpeedCm * DeltaSeconds;
		}
		const double Now = ServerNow();
		if (!IsSmooth() && Now > WaveStart + WaveSeconds + LagGraceSeconds)
		{
			NextWave(Now);
		}
		if ((GraceSeconds -= DeltaSeconds) <= 0.0f)
		{
			GraceSeconds = 0.4f;
			UHoeAntiCheatSubsystem::NotifyLegalTeleport(Rider, TEXT("PulseSled"));
		}
		if (!IsSmooth() && WeatherAt(this) == EHoeResonanceState::Manifest && (SqueezeSeconds += DeltaSeconds) >= SqueezeEverySeconds)
		{
			SqueezeSeconds = 0.0f;
			if (UHoeTaintComponent* Taint = Rider->FindComponentByClass<UHoeTaintComponent>())
			{
				Taint->AddTaint(SqueezeTaint);
			}
			AHoeCharacter::NotifyActorToast(Rider, 230, 3.0f, FColor::Red, FString::Printf(TEXT("Явь: стенки сжимаются, Тлен +%d"), SqueezeTaint));
		}
		if (Distance >= Total)
		{
			Distance = Total;
			PlaceOnRoute();
			AHoeCharacter::NotifyActorToast(Rider, 230, 5.0f, FColor::Cyan, bFerry ? FString(TEXT("Паром у причала")) : bCableway ? FString(TEXT("Приехали"))
				: FString::Printf(TEXT("Приехали. Поймано волн: %d из %d"), Caught, Waves + (bHooked ? 1 : 0)));
			ACharacter* Passenger = Rider;
			Finish();
			if (bFerry && !FerryLanding.IsZero())
			{
				Passenger->SetActorLocation(FerryLanding, false, nullptr, ETeleportType::TeleportPhysics);
			}
			return;
		}
	}
	else
	{
		// Клиент ведёт сани сам и мягко подтягивается к серверу.
		ShownDistance = ShownDistance < 0.0f ? Distance : FMath::FInterpTo(ShownDistance + SpeedCm * DeltaSeconds, FMath::Max(Distance, ShownDistance), DeltaSeconds, 2.0f);
		ShownDistance = FMath::Min(ShownDistance, FMath::Min(Distance + SpeedCm * 0.5f, Total));
	}
	PlaceOnRoute();

	if (GetNetMode() != NM_DedicatedServer)
	{
		if (!Ring)
		{
			Ring = FHoeArtKit::Dress(this, RootComponent, bFerry ? TEXT("SM_Kit_Ferry") : bCableway ? TEXT("SM_Kit_CableCabin") : TEXT("SM_Kit_PulseRing"), FTransform::Identity, {});
			if (IsSmooth())
			{
				// Кабина или паром вместо саней: модель саней, поставленную при рождении, прячем.
				TInlineComponentArray<UStaticMeshComponent*> Meshes(this);
				for (UStaticMeshComponent* Mesh : Meshes)
				{
					Mesh->SetVisibility(Mesh == Ring);
				}
			}
		}
		if (IsSmooth())
		{
			WaveLight->SetIntensity(0.0f);
			return;
		}
		const double Phase = (ServerNow() - WaveStart) / FMath::Max(WaveSeconds, 0.5f);
		WaveLight->SetIntensity(14.0f + 70.0f * GetWave());
		if (Ring)
		{
			Ring->SetVisibility(Phase > 0.0 && Phase < 1.0);
			Ring->SetRelativeLocation(FVector((Phase - 0.5) * 2.0 * RingTravelCm, 0.0, 0.0));
		}
	}
}

bool AHoePulseSled::CanInteract(const APawn* Interactor) const
{
	return Super::CanInteract(Interactor) && Interactor && Interactor == Rider && !bHooked && !IsSmooth();
}

void AHoePulseSled::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	if (!HasAuthority() || Interactor != Rider || bHooked)
	{
		return;
	}
	bHooked = true;         // один зацеп на волну
	const bool bBright = WaveAt(0.0) > BrightAbove || WaveAt(LagGraceSeconds) > BrightAbove;
	if (bBright)
	{
		++Caught;
		StallSeconds = 0.0f;
		SpeedCm = FMath::Min(MaxSpeedCm, SpeedCm + HookGainCm);
	}
	else
	{
		SpeedCm = FMath::Max(MinSpeedCm, SpeedCm - SlipLossCm);
	}
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), bBright ? 0.5f : 0.2f, EHoeTactileImpulse::ParrySpark, 400.0f);
	AHoeCharacter::NotifyActorToast(Rider, 230, 2.0f, bBright ? FColor::Cyan : FColor::Orange, bBright
		? FString::Printf(TEXT("Зацеп: %d км/ч"), FMath::RoundToInt(SpeedCm * 0.036f))
		: FString(TEXT("Темно: крюк сорвался")));
}

void AHoePulseSled::Finish()
{
	if (IsValid(Rider))
	{
		ACharacter* Char = Rider;
		Rider = nullptr;
		Unseat(Char);
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("PulseSled"));
		UE_LOG(LogHoePulseSled, Log, TEXT("[HOE] Пульс-сани: конец пути %.0f м, волн %d из %d, %s"), Distance / 100.0f, Caught, Waves + (bHooked ? 1 : 0), *Char->GetActorLocation().ToCompactString());
	}
	bActive = false;
	SetActorTickEnabled(false);
	SetLifeSpan(2.0f);      // клиенты успеют получить высадку
}

void AHoePulseSled::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed && IsValid(Rider))
	{
		Unseat(Rider);
	}
	Super::EndPlay(EndPlayReason);
}
