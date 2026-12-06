#include "Train/HoeTrainSegment.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Campaign/HoeCampaignChronicleBoard.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Train/HoeCompartmentRack.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTavernCounter.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainControlLever.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeContractBoard.h"
#include "Interaction/HoeCraftingBench.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeTrain, Log, All);

AHoeTrainSegment::AHoeTrainSegment()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AHoeTrainSegment::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeTrainSegment, StationHub);
	DOREPLIFETIME(AHoeTrainSegment, Cars);
	DOREPLIFETIME(AHoeTrainSegment, TrainState);
	DOREPLIFETIME(AHoeTrainSegment, ReplicatedDistanceCm);
	DOREPLIFETIME(AHoeTrainSegment, ReplicatedSpeedCmPerSec);
	DOREPLIFETIME(AHoeTrainSegment, CurrentSubzoneIndex);
}

void AHoeTrainSegment::InitStationHub(AHoeStationHub* InHub)
{
	StationHub = InHub;
	if (StationHub)
	{
		ReplicatedDistanceCm = StationHub->GetDockDistanceCm();
		LocalDistanceCm = ReplicatedDistanceCm;
	}
}

void AHoeTrainSegment::BeginPlay()
{
	Super::BeginPlay();

	if (!HasAuthority() || !StationHub)
	{
		if (StationHub)
		{
			LocalDistanceCm = ReplicatedDistanceCm;
			bClientDistanceInitialized = true;
			UpdateCarsAlongSpline(LocalDistanceCm, ReplicatedSpeedCmPerSec);
		}
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	ReplicatedDistanceCm = StationHub->GetDockDistanceCm();
	LocalDistanceCm = ReplicatedDistanceCm;
	TrainState = EHoeTrainState::Docked;

	// Спавн 4 вагонов сегмента «Вечного Состава» (0: Касса, 1: Таверна+Летописец S1, 2: Лазарет+Цех, 3: Купе VWS+Платформа цеха).
	UHoeSeasonSubsystem::EnsureSeasonDirectors(World);
	Cars.Reset();
	for (int32 Index = 0; Index < 4; ++Index)
	{
		AHoeTrainCar* Car = World->SpawnActorDeferred<AHoeTrainCar>(
			AHoeTrainCar::StaticClass(),
			GetActorTransform(),
			this,
			nullptr,
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (Car)
		{
			Car->SetFlags(RF_Transient);
			Car->InitCarRole(Index);
			Car->SetOwningSegment(this);
			Car->FinishSpawning(GetActorTransform());
			Cars.Add(Car);
		}
	}

	// Выставляем все 4 вагона вдоль перрона до прикрепления интерактивов.
	UpdateCarsAlongSpline(LocalDistanceCm, 0.0f);

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParams.ObjectFlags |= RF_Transient;

	AHoeContractBoard* SpawnedBoard = nullptr;

	// Вагон 0 (головной): пост хода/барометр Резонанса (+250) + касса контрактов (-220).
	if (Cars.IsValidIndex(0) && Cars[0])
	{
		AHoeTrainControlLever* Lever = World->SpawnActor<AHoeTrainControlLever>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Lever)
		{
			Lever->AttachToActor(Cars[0], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Lever->SetActorRelativeLocation(FVector(250.0f, 95.0f, 90.0f));
			Lever->SetTrainSegment(this);
		}

		SpawnedBoard = World->SpawnActor<AHoeContractBoard>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (SpawnedBoard)
		{
			SpawnedBoard->bAlwaysRelevant = true;
			SpawnedBoard->AttachToActor(Cars[0], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			SpawnedBoard->SetActorRelativeLocation(FVector(-220.0f, 95.0f, 90.0f));
		}
	}

	// Вагон 1: вагон-таверна — стойка слухов (+120) + Стенд Летописца кампании S1 «Пепел» (-230, docs/11 §4.3).
	if (Cars.IsValidIndex(1) && Cars[1])
	{
		AHoeTavernCounter* Tavern = World->SpawnActor<AHoeTavernCounter>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Tavern)
		{
			Tavern->AttachToActor(Cars[1], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Tavern->SetActorRelativeLocation(FVector(120.0f, 95.0f, 90.0f));
			Tavern->SetLinkedBoard(SpawnedBoard);
		}

		AHoeCampaignChronicleBoard* Chronicle = World->SpawnActor<AHoeCampaignChronicleBoard>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Chronicle)
		{
			Chronicle->AttachToActor(Cars[1], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Chronicle->SetActorRelativeLocation(FVector(-230.0f, 95.0f, 90.0f));
		}
	}

	// Вагон 2: стол Жестянщицы Агры / Отца Меди (+220) + вагонный верстак (-240).
	if (Cars.IsValidIndex(2) && Cars[2])
	{
		AHoeInfirmaryTable* Infirmary = World->SpawnActor<AHoeInfirmaryTable>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Infirmary)
		{
			Infirmary->AttachToActor(Cars[2], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Infirmary->SetActorRelativeLocation(FVector(220.0f, 95.0f, 90.0f));
		}

		AHoeCraftingBench* Bench = World->SpawnActor<AHoeCraftingBench>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Bench)
		{
			Bench->bAlwaysRelevant = true;
			Bench->AttachToActor(Cars[2], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Bench->SetActorRelativeLocation(FVector(-240.0f, 95.0f, 90.0f));
		}
	}

	// Вагон 3 (хвостовой VWS — спринт 24 / F3.6): личное купе резонатора (+210) + цеховая платформа (+станок/знамя -215).
	if (Cars.IsValidIndex(3) && Cars[3])
	{
		AHoeCompartmentRack* Compartment = World->SpawnActor<AHoeCompartmentRack>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Compartment)
		{
			Compartment->AttachToActor(Cars[3], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Compartment->SetActorRelativeLocation(FVector(210.0f, 95.0f, 84.0f));
		}

		AHoeGuildPlatformAnvil* GuildAnvil = World->SpawnActor<AHoeGuildPlatformAnvil>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (GuildAnvil)
		{
			GuildAnvil->AttachToActor(Cars[3], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			GuildAnvil->SetActorRelativeLocation(FVector(-215.0f, 95.0f, 84.0f));
		}
	}

	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Вечный Состав (4 вагона: Касса / Таверна+Летописец S1 / Лазарет+Цех / Купе VWS) подан к перрону"));
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(161, 5.0f, FColor::Cyan,
			TEXT("Станция: подан Вечный Состав (4 вагона: Касса / Таверна+Летописец S1 / Лазарет / Купе VWS)"));
	}
}

void AHoeTrainSegment::RequestDepartOrToggleStop()
{
	if (!HasAuthority() || !StationHub)
	{
		return;
	}

	if (TrainState == EHoeTrainState::Docked)
	{
		ServerLapTravelledCm = 0.0f;
		DockDwellElapsed = 0.0f;
		CurrentSubzoneIndex = 0;
		TrainState = EHoeTrainState::Departing;
		OnRep_TrainState();
		const FVector SoundPos = (Cars.Num() > 0 && Cars[0]) ? Cars[0]->GetActorLocation() : GetActorLocation();
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			GetWorld(),
			EHoeSoundCue::TrainDepart,
			SoundPos,
			1.15f,
			EHoeTactileImpulse::ResonanceTremor,
			1150.0f);
	}
	else if (TrainState == EHoeTrainState::Departing || TrainState == EHoeTrainState::Cruising)
	{
		TrainState = EHoeTrainState::Halted;
		OnRep_TrainState();
		const FVector SoundPos = (Cars.Num() > 0 && Cars[0]) ? Cars[0]->GetActorLocation() : GetActorLocation();
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::SteamBurst, SoundPos, 1.0f);
	}
	else if (TrainState == EHoeTrainState::Halted)
	{
		TrainState = EHoeTrainState::Cruising;
		OnRep_TrainState();
		const FVector SoundPos = (Cars.Num() > 0 && Cars[0]) ? Cars[0]->GetActorLocation() : GetActorLocation();
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			GetWorld(),
			EHoeSoundCue::TrainDepart,
			SoundPos,
			1.05f,
			EHoeTactileImpulse::ResonanceTremor,
			950.0f);
	}
}

void AHoeTrainSegment::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!StationHub || !StationHub->GetRailSpline())
	{
		return;
	}

	const USplineComponent* Spline = StationHub->GetRailSpline();
	const float LoopLen = Spline->GetSplineLength();
	if (LoopLen <= 1.0f)
	{
		return;
	}

	if (HasAuthority())
	{
		const UHoeCombatSettings& S = UHoeCombatSettings::Get();
		const float DockDist = StationHub->GetDockDistanceCm();
		const float CruiseSpeed = FMath::Max(100.0f, S.TrainCruiseSpeedCm);
		const float Accel = FMath::Max(50.0f, S.TrainAccelCmPerSecSq);

		switch (TrainState)
		{
		case EHoeTrainState::Docked:
		{
			ReplicatedSpeedCmPerSec = 0.0f;
			ReplicatedDistanceCm = DockDist;
			LocalDistanceCm = DockDist;
			if (S.bTrainAutoLoop)
			{
				DockDwellElapsed += DeltaTime;
				if (DockDwellElapsed >= FMath::Max(1.0f, S.TrainStationDwellSeconds))
				{
					RequestDepartOrToggleStop();
				}
			}
			break;
		}
		case EHoeTrainState::Departing:
		case EHoeTrainState::Cruising:
		{
			ReplicatedSpeedCmPerSec = FMath::Min(CruiseSpeed, ReplicatedSpeedCmPerSec + Accel * DeltaTime);
			if (TrainState == EHoeTrainState::Departing && ReplicatedSpeedCmPerSec >= CruiseSpeed * 0.95f)
			{
				TrainState = EHoeTrainState::Cruising;
			}

			ServerLapTravelledCm += ReplicatedSpeedCmPerSec * DeltaTime;

			// Путевые подзоны Пепельного бора (docs/06: Лес Осколков -> Вырубка -> Капище-озеро).
			const float Progress = ServerLapTravelledCm / LoopLen;
			int32 TargetSubzone = CurrentSubzoneIndex;
			if (Progress >= 0.72f)
			{
				TargetSubzone = 3;
			}
			else if (Progress >= 0.46f)
			{
				TargetSubzone = 2;
			}
			else if (Progress >= 0.18f)
			{
				TargetSubzone = 1;
			}
			if (TargetSubzone != CurrentSubzoneIndex)
			{
				CurrentSubzoneIndex = TargetSubzone;
				OnRep_SubzoneIndex();
			}

			const float RemainingCm = LoopLen - ServerLapTravelledCm;
			const float BrakeDistCm = (ReplicatedSpeedCmPerSec * ReplicatedSpeedCmPerSec) / (2.0f * Accel);
			if (ServerLapTravelledCm > LoopLen * 0.35f && RemainingCm <= BrakeDistCm + 15.0f)
			{
				TrainState = EHoeTrainState::Braking;
				OnRep_TrainState();
			}

			ReplicatedDistanceCm = WrapSplineDistance(DockDist + ServerLapTravelledCm, LoopLen);
			LocalDistanceCm = ReplicatedDistanceCm;
			break;
		}
		case EHoeTrainState::Braking:
		{
			const float RemainingCm = LoopLen - ServerLapTravelledCm;
			if (RemainingCm <= 8.0f)
			{
				ServerLapTravelledCm = 0.0f;
				DockDwellElapsed = 0.0f;
				ReplicatedSpeedCmPerSec = 0.0f;
				ReplicatedDistanceCm = DockDist;
				LocalDistanceCm = DockDist;
				CurrentSubzoneIndex = 0;
				TrainState = EHoeTrainState::Docked;
				OnRep_TrainState();
			}
			else
			{
				const float TargetSpeed = FMath::Clamp(FMath::Sqrt(2.0f * Accel * RemainingCm), 55.0f, CruiseSpeed);
				ReplicatedSpeedCmPerSec = FMath::Min(ReplicatedSpeedCmPerSec, TargetSpeed);
				const float Step = FMath::Min(RemainingCm, ReplicatedSpeedCmPerSec * DeltaTime);
				ServerLapTravelledCm += Step;
				ReplicatedDistanceCm = WrapSplineDistance(DockDist + ServerLapTravelledCm, LoopLen);
				LocalDistanceCm = ReplicatedDistanceCm;

				if (ServerLapTravelledCm >= LoopLen - 1.0f)
				{
					ServerLapTravelledCm = 0.0f;
					DockDwellElapsed = 0.0f;
					ReplicatedSpeedCmPerSec = 0.0f;
					ReplicatedDistanceCm = DockDist;
					LocalDistanceCm = DockDist;
					CurrentSubzoneIndex = 0;
					TrainState = EHoeTrainState::Docked;
					OnRep_TrainState();
				}
			}
			break;
		}
		case EHoeTrainState::Halted:
		{
			if (ReplicatedSpeedCmPerSec > 0.0f)
			{
				ReplicatedSpeedCmPerSec = FMath::Max(0.0f, ReplicatedSpeedCmPerSec - Accel * 1.5f * DeltaTime);
				ServerLapTravelledCm = FMath::Min(LoopLen - 20.0f, ServerLapTravelledCm + ReplicatedSpeedCmPerSec * DeltaTime);
				ReplicatedDistanceCm = WrapSplineDistance(DockDist + ServerLapTravelledCm, LoopLen);
				LocalDistanceCm = ReplicatedDistanceCm;
			}
			break;
		}
		}

		UpdateCarsAlongSpline(LocalDistanceCm, ReplicatedSpeedCmPerSec);
		if (ReplicatedSpeedCmPerSec > 30.0f)
		{
			SweepAndClearTrackObstacles();
		}
		return;
	}

	// Клиент: плавный 60+ FPS ход по тому же детерминированному сплайну с мягкой коррекцией к серверу.
	if (!bClientDistanceInitialized)
	{
		LocalDistanceCm = ReplicatedDistanceCm;
		bClientDistanceInitialized = true;
	}

	if (TrainState == EHoeTrainState::Docked)
	{
		LocalDistanceCm = ReplicatedDistanceCm;
	}
	else
	{
		LocalDistanceCm = WrapSplineDistance(LocalDistanceCm + ReplicatedSpeedCmPerSec * DeltaTime, LoopLen);
		const float Drift = ShortestLoopDelta(LocalDistanceCm, ReplicatedDistanceCm, LoopLen);
		if (FMath::Abs(Drift) > 400.0f)
		{
			LocalDistanceCm = ReplicatedDistanceCm;
		}
		else
		{
			LocalDistanceCm = WrapSplineDistance(LocalDistanceCm + Drift * FMath::Min(1.0f, DeltaTime * 2.5f), LoopLen);
		}
	}

	UpdateCarsAlongSpline(LocalDistanceCm, ReplicatedSpeedCmPerSec);
}

void AHoeTrainSegment::UpdateCarsAlongSpline(float HeadSplineDistanceCm, float SpeedCmPerSec)
{
	if (!StationHub || !StationHub->GetRailSpline())
	{
		return;
	}

	const USplineComponent* Spline = StationHub->GetRailSpline();
	const float LoopLen = Spline->GetSplineLength();
	if (LoopLen <= 1.0f)
	{
		return;
	}

	for (int32 Index = 0; Index < Cars.Num(); ++Index)
	{
		AHoeTrainCar* Car = Cars[Index];
		if (!Car)
		{
			continue;
		}

		const float CarDist = WrapSplineDistance(HeadSplineDistanceCm - Index * CarSpacingCm, LoopLen);
		const FVector WorldLoc = Spline->GetLocationAtDistanceAlongSpline(CarDist, ESplineCoordinateSpace::World);
		const FRotator WorldRot = Spline->GetRotationAtDistanceAlongSpline(CarDist, ESplineCoordinateSpace::World);
		const FVector WorldVel = WorldRot.Vector() * SpeedCmPerSec;
		Car->MoveCarAlongTrack(WorldLoc, WorldRot, WorldVel);
	}
}

void AHoeTrainSegment::SweepAndClearTrackObstacles()
{
	UWorld* World = GetWorld();
	if (!World || Cars.Num() == 0)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const double Now = World->GetTimeSeconds();

	FCollisionQueryParams Params(TEXT("HoeTrainCowcatcher"), false, this);
	for (const AHoeTrainCar* Car : Cars)
	{
		if (Car)
		{
			Params.AddIgnoredActor(Car);
		}
	}

	auto HandleHitCharacter = [this, &S, Now](ACharacter* HitChar, const AHoeTrainCar* Car, bool bIsNoseSweep)
	{
		if (!HitChar || !Car)
		{
			return;
		}

		// Пассажиры, стоящие на любом вагоне состава, неприкосновенны.
		if (Cast<AHoeTrainCar>(APawn::GetMovementBaseActor(HitChar)) != nullptr)
		{
			return;
		}

		AHoeDummyEnemy* Enemy = Cast<AHoeDummyEnemy>(HitChar);
		// Для живых игроков реагируем только строго перед носовым скотосбрасывателем снаружи вагона (прыжок внутри вагона безопасен!).
		if (!Enemy)
		{
			if (!bIsNoseSweep)
			{
				return;
			}
			const FVector LocalPos = Car->GetActorTransform().InverseTransformPosition(HitChar->GetActorLocation());
			if (LocalPos.X < 405.0f)
			{
				return;
			}
		}

		if (const double* PrevHit = LastCowcatcherHitTime.Find(HitChar))
		{
			if (Now - *PrevHit < 0.6)
			{
				return;
			}
		}
		LastCowcatcherHitTime.Add(HitChar, Now);

		// Мгновенно выталкиваем капсулу с рельсового габарита вбок, чтобы враг никогда не прошил вагон и не толкнул пассажира.
		const FTransform CarXf = Car->GetActorTransform();
		const FVector LocalHit = CarXf.InverseTransformPosition(HitChar->GetActorLocation());
		const float SideSign = (LocalHit.Y >= 0.0f) ? 1.0f : -1.0f;
		const FVector CarRight = Car->GetActorRightVector();
		const FVector CarForward = Car->GetActorForwardVector();

		FVector SafeWorldPos = Car->GetActorLocation()
			+ CarForward * FMath::Clamp(LocalHit.X, -420.0f, 480.0f)
			+ CarRight * (SideSign * 275.0f)
			+ FVector(0.0f, 0.0f, 115.0f);
		HitChar->SetActorLocation(SafeWorldPos, false, nullptr, ETeleportType::TeleportPhysics);
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(HitChar, TEXT("Cowcatcher"));  // Спринт 30: хвост F4.4 — отбойник не даёт ложный teleport

		const FVector LaunchDir = (CarRight * SideSign * 0.85f + CarForward * 0.50f).GetSafeNormal();
		HitChar->LaunchCharacter(LaunchDir * S.TrainCowcatcherLaunchSpeed + FVector(0.0f, 0.0f, 340.0f), true, true);

		const float ImpactDamage = Enemy ? S.TrainCowcatcherDamage : 35.0f;
		HitChar->TakeDamage(ImpactDamage, FDamageEvent(), nullptr, this);

		UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Скотосбрасыватель Вечного Состава сбил с путей: %s (%.0f урона)"),
			*GetNameSafe(HitChar), ImpactDamage);
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(165, 2.5f, FColor::Orange,
				FString::Printf(TEXT("Скотосбрасыватель состава сбил с путей: %s (-%.0f HP)"), *HitChar->GetName(), ImpactDamage));
		}
	};

	// 1) Носовой скотосбрасыватель перед головным вагоном (X = +350..+550 см — ловит любую цель заранее до входа в корпус).
	if (const AHoeTrainCar* HeadCar = Cars[0])
	{
		const FVector NoseCenter = HeadCar->GetActorTransform().TransformPosition(FVector(450.0f, 0.0f, 110.0f));
		const FQuat NoseRot = HeadCar->GetActorQuat();
		TArray<FHitResult> NoseHits;
		if (World->SweepMultiByChannel(
				NoseHits,
				NoseCenter,
				NoseCenter,
				NoseRot,
				ECC_Pawn,
				FCollisionShape::MakeBox(FVector(100.0f, 195.0f, 115.0f)),
				Params))
		{
			for (const FHitResult& Hit : NoseHits)
			{
				if (ACharacter* HitChar = Cast<ACharacter>(Hit.GetActor()))
				{
					HandleHitCharacter(HitChar, HeadCar, true);
				}
			}
		}

		// Скотосбрасыватель головного вагона также разносит любые смолёные баррикады на путях!
		TArray<FHitResult> DynamicNoseHits;
		if (World->SweepMultiByChannel(
				DynamicNoseHits,
				NoseCenter,
				NoseCenter,
				NoseRot,
				ECC_WorldDynamic,
				FCollisionShape::MakeBox(FVector(105.0f, 195.0f, 115.0f)),
				Params))
		{
			for (const FHitResult& DHit : DynamicNoseHits)
			{
				if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(DHit.GetActor()))
				{
					Barricade->OnShovedOrRammed(this);
				}
			}
		}
	}

	// 2) Габарит всех 3 вагонов (на случай спавна/входа AI-врага сбоку или между вагонами на ходу).
	for (const AHoeTrainCar* Car : Cars)
	{
		if (!Car)
		{
			continue;
		}

		const FVector HullCenter = Car->GetActorTransform().TransformPosition(FVector(0.0f, 0.0f, 110.0f));
		TArray<FHitResult> HullHits;
		if (World->SweepMultiByChannel(
				HullHits,
				HullCenter,
				HullCenter,
				Car->GetActorQuat(),
				ECC_Pawn,
				FCollisionShape::MakeBox(FVector(410.0f, 185.0f, 115.0f)),
				Params))
		{
			for (const FHitResult& Hit : HullHits)
			{
				if (ACharacter* HitChar = Cast<ACharacter>(Hit.GetActor()))
				{
					HandleHitCharacter(HitChar, Car, false);
				}
			}
		}
	}
}

float AHoeTrainSegment::WrapSplineDistance(float DistanceCm, float LoopLengthCm)
{
	if (LoopLengthCm <= 0.0f)
	{
		return 0.0f;
	}
	float Result = FMath::Fmod(DistanceCm, LoopLengthCm);
	if (Result < 0.0f)
	{
		Result += LoopLengthCm;
	}
	return Result;
}

float AHoeTrainSegment::ShortestLoopDelta(float FromCm, float ToCm, float LoopLengthCm)
{
	if (LoopLengthCm <= 0.0f)
	{
		return 0.0f;
	}
	float Delta = WrapSplineDistance(ToCm - FromCm, LoopLengthCm);
	if (Delta > LoopLengthCm * 0.5f)
	{
		Delta -= LoopLengthCm;
	}
	return Delta;
}

const TCHAR* AHoeTrainSegment::GetTrainStateName(EHoeTrainState State)
{
	switch (State)
	{
	case EHoeTrainState::Docked:    return TEXT("У перрона «Бор-Пассаж»");
	case EHoeTrainState::Departing: return TEXT("Отправление");
	case EHoeTrainState::Cruising:  return TEXT("В пути");
	case EHoeTrainState::Braking:   return TEXT("Подход к станции");
	case EHoeTrainState::Halted:    return TEXT("Стоп-кран (высадка в зону)");
	default:                        return TEXT("?");
	}
}

const TCHAR* AHoeTrainSegment::GetSubzoneName(int32 SubzoneIndex)
{
	switch (SubzoneIndex)
	{
	case 0:  return TEXT("Станция «Бор-Пассаж»");
	case 1:  return TEXT("Редкий лес Осколков");
	case 2:  return TEXT("Смолокуренная вырубка");
	case 3:  return TEXT("Капище-озеро");
	default: return TEXT("Пепельный бор");
	}
}

void AHoeTrainSegment::OnRep_StationHub()
{
	if (StationHub)
	{
		LocalDistanceCm = ReplicatedDistanceCm;
		bClientDistanceInitialized = true;
		UpdateCarsAlongSpline(LocalDistanceCm, ReplicatedSpeedCmPerSec);
	}
}

void AHoeTrainSegment::OnRep_Cars()
{
	for (AHoeTrainCar* Car : Cars)
	{
		if (Car)
		{
			Car->SetOwningSegment(this);
		}
	}
	if (StationHub)
	{
		UpdateCarsAlongSpline(LocalDistanceCm, ReplicatedSpeedCmPerSec);
	}
}

void AHoeTrainSegment::OnRep_TrainState()
{
	const FString Msg = FString::Printf(TEXT("Вечный Состав: %s (%s)"),
		GetTrainStateName(TrainState), GetSubzoneName(CurrentSubzoneIndex));
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] %s"), *Msg);
	if (GEngine)
	{
		const FColor Color = (TrainState == EHoeTrainState::Docked) ? FColor::Green : FColor::Cyan;
		GEngine->AddOnScreenDebugMessage(161, 4.0f, Color, Msg);
	}
}

void AHoeTrainSegment::OnRep_SubzoneIndex()
{
	if (CurrentSubzoneIndex <= 0)
	{
		return;
	}

	const FString Msg = FString::Printf(TEXT("Вечный Состав -> подзона %d/3: %s (E на рычаге Вагона 1 — стоп-кран)"),
		CurrentSubzoneIndex, GetSubzoneName(CurrentSubzoneIndex));
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] %s"), *Msg);
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(161, 4.0f, FColor::Turquoise, Msg);
	}
}
