#include "Train/HoeTrainSegment.h"
#include "Character/HoeCharacter.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Campaign/HoeCampaignChronicleBoard.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Train/HoeCompartmentRack.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeRailNetwork.h"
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

#include "Algo/BinarySearch.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

	// Точки маршрута мировые: спауном поезда у повёрнутой станции их не сдвинуть.
	RouteSpline = CreateDefaultSubobject<USplineComponent>(TEXT("RouteSpline"));
	RouteSpline->SetupAttachment(RootComponent);
	RouteSpline->SetMobility(EComponentMobility::Movable);
	RouteSpline->SetUsingAbsoluteLocation(true);
	RouteSpline->SetUsingAbsoluteRotation(true);
	RouteSpline->SetUsingAbsoluteScale(true);
}

void AHoeTrainSegment::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeTrainSegment, StationHub);
	DOREPLIFETIME(AHoeTrainSegment, Network);
	DOREPLIFETIME(AHoeTrainSegment, RouteSwitches);
	DOREPLIFETIME(AHoeTrainSegment, StopTitle);
	DOREPLIFETIME(AHoeTrainSegment, Cars);
	DOREPLIFETIME(AHoeTrainSegment, TrainState);
	DOREPLIFETIME(AHoeTrainSegment, ReplicatedDistanceCm);
	DOREPLIFETIME(AHoeTrainSegment, ReplicatedSpeedCmPerSec);
	DOREPLIFETIME(AHoeTrainSegment, CurrentSubzoneIndex);
}

void AHoeTrainSegment::InitStationHub(AHoeStationHub* InHub)
{
	StationHub = InHub;
	TargetHub = InHub;
	if (StationHub)
	{
		Network = AHoeRailNetwork::Find(GetWorld());
		RefreshRoute();
		StopTitle = StationHub->StationTitle;
		TripStartCm = GetDockCm(*StationHub);
		ReplicatedDistanceCm = TripStartCm;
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

	TrainState = EHoeTrainState::Docked;

	// Вагоны 0..11, затем тендер и паровоз. Рабочие вагоны сегмента «Вечного Состава» (0: Касса, 1: Таверна+Летописец S1, 2: Лазарет+Цех, 3: Купе VWS+Платформа цеха).
	UHoeSeasonSubsystem::EnsureSeasonDirectors(World);
	Cars.Reset();
	TArray<int32> Roles;
	for (int32 Index = 0; Index < AHoeTrainCar::NumCars; ++Index)
	{
		Roles.Add(Index);
	}
	Roles.Add(AHoeTrainCar::TenderRole);
	Roles.Add(AHoeTrainCar::LocomotiveRole);
	for (const int32 CarRole : Roles)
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
			Car->InitCarRole(CarRole);
			Car->SetOwningSegment(this);
			Car->FinishSpawning(GetActorTransform());
			Cars.Add(Car);
		}
	}

	// Выставляем состав вдоль пути до прикрепления интерактивов.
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
			Lever->SetActorRelativeLocation(FVector(620.0f, 170.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
			Lever->SetTrainSegment(this);
		}

		SpawnedBoard = World->SpawnActor<AHoeContractBoard>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (SpawnedBoard)
		{
			SpawnedBoard->bAlwaysRelevant = true;
			SpawnedBoard->AttachToActor(Cars[0], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			SpawnedBoard->SetActorRelativeLocation(FVector(400.0f, 190.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
		}
	}

	// Вагон 1: вагон-таверна — стойка слухов (+120) + Стенд Летописца кампании S1 «Пепел» (-230, docs/11 §4.3).
	if (Cars.IsValidIndex(1) && Cars[1])
	{
		AHoeTavernCounter* Tavern = World->SpawnActor<AHoeTavernCounter>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Tavern)
		{
			Tavern->AttachToActor(Cars[1], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Tavern->SetActorRelativeLocation(FVector(450.0f, 180.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
			Tavern->SetLinkedBoard(SpawnedBoard);
		}

		AHoeCampaignChronicleBoard* Chronicle = World->SpawnActor<AHoeCampaignChronicleBoard>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Chronicle)
		{
			Chronicle->AttachToActor(Cars[1], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Chronicle->SetActorRelativeLocation(FVector(-450.0f, -190.0f, AHoeTrainCar::DeckHeightCm + 65.0f));
			Chronicle->SetActorRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
		}
	}

	// Вагон 2: стол Жестянщицы Агры / Отца Меди (+220) + вагонный верстак (-240).
	if (Cars.IsValidIndex(2) && Cars[2])
	{
		AHoeInfirmaryTable* Infirmary = World->SpawnActor<AHoeInfirmaryTable>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Infirmary)
		{
			Infirmary->AttachToActor(Cars[2], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Infirmary->SetActorRelativeLocation(FVector(450.0f, 180.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
		}

		AHoeCraftingBench* Bench = World->SpawnActor<AHoeCraftingBench>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Bench)
		{
			Bench->bAlwaysRelevant = true;
			Bench->AttachToActor(Cars[2], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Bench->SetActorRelativeLocation(FVector(-450.0f, -190.0f, AHoeTrainCar::DeckHeightCm));
			Bench->SetActorRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
		}
	}

	// Вагон 3 (хвостовой VWS — спринт 24 / F3.6): личное купе резонатора (+210) + цеховая платформа (+станок/знамя -215).
	if (Cars.IsValidIndex(3) && Cars[3])
	{
		AHoeCompartmentRack* Compartment = World->SpawnActor<AHoeCompartmentRack>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Compartment)
		{
			Compartment->AttachToActor(Cars[3], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Compartment->SetActorRelativeLocation(FVector(450.0f, 180.0f, AHoeTrainCar::DeckHeightCm + 48.0f));
		}

		AHoeGuildPlatformAnvil* GuildAnvil = World->SpawnActor<AHoeGuildPlatformAnvil>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (GuildAnvil)
		{
			GuildAnvil->AttachToActor(Cars[3], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			GuildAnvil->SetActorRelativeLocation(FVector(-450.0f, -190.0f, AHoeTrainCar::DeckHeightCm + 48.0f));
			GuildAnvil->SetActorRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
		}
	}

	// Мебель едет вместе с вагонами: иначе навмеш перестраивался бы под поездом на всём пути.
	for (const AHoeTrainCar* Car : Cars)
	{
		TArray<AActor*> Furniture;
		if (Car)
		{
			Car->GetAttachedActors(Furniture, true, true);
		}
		for (const AActor* Item : Furniture)
		{
			TInlineComponentArray<UPrimitiveComponent*> Primitives(Item);
			for (UPrimitiveComponent* Primitive : Primitives)
			{
				Primitive->SetCanEverAffectNavigation(false);
			}
		}
	}

	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Вечный Состав (паровоз и 12 вагонов; рабочие: Касса / Таверна+Летописец S1 / Лазарет+Цех / Купе VWS) подан к перрону"));
	if (GEngine)
	{
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 161, 5.0f, FColor::Cyan,
			TEXT("Станция: подан Вечный Состав (паровоз и 12 вагонов; рабочие: Касса / Таверна / Лазарет / Купе VWS)"));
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
		ApplySwitches();
		AHoeStationHub* NextHub = nullptr;
		TripLengthCm = FindNextStop(NextHub);
		TripTravelledCm = 0.0f;
		TargetHub = NextHub;
		StopTitle = NextHub ? NextHub->StationTitle : FString();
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

	RefreshRoute();
	const double LoopLen = GetTrackLengthCm();
	if (LoopLen <= 1.0f)
	{
		return;
	}

	if (HasAuthority())
	{
		const UHoeCombatSettings& S = UHoeCombatSettings::Get();
		const float CruiseSpeed = FMath::Max(100.0f, Network ? Network->CruiseSpeedCm : S.TrainCruiseSpeedCm);
		const float Accel = FMath::Max(50.0f, S.TrainAccelCmPerSecSq);

		switch (TrainState)
		{
		case EHoeTrainState::Docked:
		{
			ReplicatedSpeedCmPerSec = 0.0f;
			ReplicatedDistanceCm = TripStartCm;
			LocalDistanceCm = TripStartCm;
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

			TripTravelledCm += ReplicatedSpeedCmPerSec * DeltaTime;

			// Путевые подзоны Пепельного бора (docs/06: Лес Осколков -> Вырубка -> Капище-озеро).
			const double Progress = Network ? 0.0 : TripTravelledCm / TripLengthCm;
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

			const double RemainingCm = TripLengthCm - TripTravelledCm;
			const float BrakeDistCm = (ReplicatedSpeedCmPerSec * ReplicatedSpeedCmPerSec) / (2.0f * Accel);
			if (TripTravelledCm > TripLengthCm * 0.35f && RemainingCm <= BrakeDistCm + 15.0f)
			{
				TrainState = EHoeTrainState::Braking;
				OnRep_TrainState();
			}

			ReplicatedDistanceCm = WrapSplineDistance(TripStartCm + TripTravelledCm, LoopLen);
			LocalDistanceCm = ReplicatedDistanceCm;
			break;
		}
		case EHoeTrainState::Braking:
		{
			const double RemainingCm = TripLengthCm - TripTravelledCm;
			if (RemainingCm <= 8.0f)
			{
				ArriveAtStop();
			}
			else
			{
				const float TargetSpeed = FMath::Clamp(static_cast<float>(FMath::Sqrt(2.0 * Accel * RemainingCm)), 55.0f, CruiseSpeed);
				ReplicatedSpeedCmPerSec = FMath::Min(ReplicatedSpeedCmPerSec, TargetSpeed);
				const double Step = FMath::Min<double>(RemainingCm, ReplicatedSpeedCmPerSec * DeltaTime);
				TripTravelledCm += Step;
				ReplicatedDistanceCm = WrapSplineDistance(TripStartCm + TripTravelledCm, LoopLen);
				LocalDistanceCm = ReplicatedDistanceCm;

				if (TripTravelledCm >= TripLengthCm - 1.0f)
				{
					ArriveAtStop();
				}
			}
			break;
		}
		case EHoeTrainState::Halted:
		{
			if (ReplicatedSpeedCmPerSec > 0.0f)
			{
				ReplicatedSpeedCmPerSec = FMath::Max(0.0f, ReplicatedSpeedCmPerSec - Accel * 1.5f * DeltaTime);
				TripTravelledCm = FMath::Min<double>(TripLengthCm - 20.0, TripTravelledCm + ReplicatedSpeedCmPerSec * DeltaTime);
				ReplicatedDistanceCm = WrapSplineDistance(TripStartCm + TripTravelledCm, LoopLen);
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
		const double Drift = ShortestLoopDelta(LocalDistanceCm, ReplicatedDistanceCm, LoopLen);
		if (FMath::Abs(Drift) > 400.0)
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

const USplineComponent* AHoeTrainSegment::GetTrack() const
{
	if (Network)
	{
		return RouteSpline;
	}
	return StationHub ? StationHub->GetRailSpline() : nullptr;
}

double AHoeTrainSegment::GetTrackLengthCm() const
{
	if (Network)
	{
		return PointStartsCm.Num() > 3 ? PointStartsCm.Last() : 0.0;
	}
	const USplineComponent* Track = GetTrack();
	return (Track && Track->GetNumberOfSplinePoints() > 2) ? Track->GetSplineLength() : 0.0;
}

FVector AHoeTrainSegment::GetTrackLocation(double DistanceCm) const
{
	const USplineComponent* Track = GetTrack();
	const double Wrapped = WrapSplineDistance(DistanceCm, GetTrackLengthCm());
	if (!Network)
	{
		return Track->GetLocationAtDistanceAlongSpline(static_cast<float>(Wrapped), ESplineCoordinateSpace::World);
	}

	// Сплайн принимает дистанцию во float: на маршруте в 80 км вагоны дрожали бы на сантиметр. Считаем от ближайшей точки.
	const int32 Num = PointStartsCm.Num() - 1;
	const int32 Index = FMath::Clamp(Algo::UpperBound(PointStartsCm, Wrapped) - 1, 0, Num - 1);
	const int32 Next = (Index + 1) % Num;
	const double Along = Wrapped - PointStartsCm[Index];
	const double Length = FMath::Max(1.0, PointStartsCm[Index + 1] - PointStartsCm[Index]);
	const FVector P0 = Track->GetLocationAtSplinePoint(Index, ESplineCoordinateSpace::World);
	const FVector P1 = Track->GetLocationAtSplinePoint(Next, ESplineCoordinateSpace::World);
	const FVector T0 = Track->GetLeaveTangentAtSplinePoint(Index, ESplineCoordinateSpace::World);
	const FVector T1 = Track->GetArriveTangentAtSplinePoint(Next, ESplineCoordinateSpace::World);
	double Alpha = Along / Length;
	for (int32 Step = 0; Step < 2; ++Step)
	{
		const double Speed = FMath::CubicInterpDerivative(P0, T0, P1, T1, Alpha).Size();
		Alpha = FMath::Clamp(Alpha + (Along - AHoeRailNetwork::GetRouteSegmentLength(*Track, Index, Alpha)) / FMath::Max(1.0, Speed), 0.0, 1.0);
	}
	return FMath::CubicInterp(P0, T0, P1, T1, Alpha);
}

double AHoeTrainSegment::GetDockCm(const AHoeStationHub& Hub) const
{
	const USplineComponent* Track = GetTrack();
	if (!Network || PointStartsCm.Num() < 2)
	{
		return Hub.GetDockDistanceCm(Track);
	}
	const float Key = Track->FindInputKeyClosestToWorldLocation(Hub.GetDockLocation());
	const int32 Index = FMath::Clamp(FMath::FloorToInt32(Key), 0, PointStartsCm.Num() - 2);
	return PointStartsCm[Index] + AHoeRailNetwork::GetRouteSegmentLength(*Track, Index, FMath::Clamp(Key - Index, 0.0f, 1.0f));
}

void AHoeTrainSegment::RefreshRoute()
{
	if (Network && (SectionStartsCm.IsEmpty() || BuiltSwitches != RouteSwitches))
	{
		Network->BuildRoute(RouteSwitches, RouteSpline, SectionStartsCm, PointStartsCm);
		BuiltSwitches = RouteSwitches;
	}
}

void AHoeTrainSegment::ApplySwitches()
{
	if (!Network)
	{
		return;
	}

	const double LoopLen = GetTrackLengthCm();
	const int32 NumSections = SectionStartsCm.Num();
	auto SectionAt = [this, LoopLen, NumSections](double DistanceCm)
	{
		const double Wrapped = WrapSplineDistance(DistanceCm, LoopLen);
		int32 Best = 0;
		for (int32 Section = 1; Section < NumSections; ++Section)
		{
			const double StartCm = SectionStartsCm[Section];
			if (StartCm >= 0.0 && StartCm <= Wrapped && StartCm > SectionStartsCm[Best])
			{
				Best = Section;
			}
		}
		return Best;
	};

	// Перегоны под составом с запасом: под вагонами стрелку не переводят.
	TSet<int32> Occupied;
	const double HeadCm = TripStartCm + GetTrackOffsetCm(AHoeTrainCar::LocomotiveRole) + 2000.0f;
	const double TailCm = TripStartCm + GetTrackOffsetCm(AHoeTrainCar::NumCars - 1) - 2000.0f;
	for (double Dist = TailCm; Dist < HeadCm; Dist += 500.0)
	{
		Occupied.Add(SectionAt(Dist));
	}
	Occupied.Add(SectionAt(HeadCm));

	TArray<uint8> Wanted = Network->GetSwitches();
	for (const int32 Section : Occupied)
	{
		if (Wanted.IsValidIndex(Section))
		{
			Wanted[Section] = RouteSwitches.IsValidIndex(Section) ? RouteSwitches[Section] : 0;
		}
	}

	const int32 CurrentSection = SectionAt(TripStartCm);
	const double OffsetCm = TripStartCm - SectionStartsCm[CurrentSection];
	const TArray<uint8> Previous = RouteSwitches;
	RouteSwitches = Wanted;
	RefreshRoute();
	// Новый маршрут идёт мимо места, где стоит состав: стрелка подействует, когда он вернётся к развязке.
	for (const int32 Section : Occupied)
	{
		if (SectionStartsCm[Section] < 0.0f)
		{
			RouteSwitches = Previous;
			RefreshRoute();
			break;
		}
	}
	TripStartCm = SectionStartsCm[CurrentSection] + OffsetCm;
	ReplicatedDistanceCm = TripStartCm;
	LocalDistanceCm = TripStartCm;
}

double AHoeTrainSegment::FindNextStop(AHoeStationHub*& OutHub) const
{
	const double LoopLen = GetTrackLengthCm();
	OutHub = StationHub;
	if (!Network)
	{
		return LoopLen;
	}

	double BestCm = LoopLen;
	for (TActorIterator<AHoeStationHub> It(GetWorld()); It; ++It)
	{
		const double DockCm = GetDockCm(**It);
		// Станция стоит на другой ветке: ближайшая точка маршрута далеко от её перрона.
		if (FVector::Dist(GetTrackLocation(DockCm), It->GetDockLocation()) > 400.0f)
		{
			continue;
		}
		const double AheadCm = WrapSplineDistance(DockCm - TripStartCm, LoopLen);
		if (AheadCm > 5000.0f && AheadCm < BestCm)
		{
			BestCm = AheadCm;
			OutHub = *It;
		}
	}
	return BestCm;
}

void AHoeTrainSegment::ArriveAtStop()
{
	TripStartCm = WrapSplineDistance(TripStartCm + TripLengthCm, GetTrackLengthCm());
	TripTravelledCm = 0.0f;
	DockDwellElapsed = 0.0f;
	ReplicatedSpeedCmPerSec = 0.0f;
	ReplicatedDistanceCm = TripStartCm;
	LocalDistanceCm = TripStartCm;
	CurrentSubzoneIndex = 0;
	TrainState = EHoeTrainState::Docked;
	OnRep_TrainState();
}

AHoeStationHub* AHoeTrainSegment::GetDockedHub() const
{
	return (TrainState == EHoeTrainState::Docked) ? TargetHub.Get() : nullptr;
}

FString AHoeTrainSegment::GetPlaceName() const
{
	return Network ? FString::Printf(TEXT("станция «%s»"), *StopTitle) : FString(GetSubzoneName(CurrentSubzoneIndex));
}

void AHoeTrainSegment::UpdateCarsAlongSpline(double HeadSplineDistanceCm, float SpeedCmPerSec)
{
	RefreshRoute();
	if (GetTrackLengthCm() <= 1.0f)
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

		// Обе тележки стоят на рельсах, корпус идёт по хорде между ними: длинный вагон не срезает дугу.
		const double CarDist = HeadSplineDistanceCm + GetTrackOffsetCm(Car->GetCarRoleIndex());
		const float BogieCm = Car->GetHalfLengthCm() * 0.68f;
		const FVector Front = GetTrackLocation(CarDist + BogieCm);
		const FVector Rear = GetTrackLocation(CarDist - BogieCm);
		const FVector WorldLoc = (Front + Rear) * 0.5f;
		const FRotator WorldRot = (Front - Rear).Rotation();
		const FVector WorldVel = WorldRot.Vector() * SpeedCmPerSec;
		Car->MoveCarAlongTrack(WorldLoc, WorldRot, WorldVel);
	}
}

float AHoeTrainSegment::GetTrackOffsetCm(int32 RoleIndex)
{
	constexpr float TenderOffset = AHoeTrainCar::CarHalfLengthCm + AHoeTrainCar::CarGapCm + 400.0f;
	if (RoleIndex == AHoeTrainCar::TenderRole)
	{
		return TenderOffset;
	}
	if (RoleIndex == AHoeTrainCar::LocomotiveRole)
	{
		return TenderOffset + 400.0f + 80.0f + 950.0f;
	}
	return -RoleIndex * (AHoeTrainCar::CarHalfLengthCm * 2.0f + AHoeTrainCar::CarGapCm);
}

AHoeTrainCar* AHoeTrainSegment::FindLocomotive() const
{
	for (AHoeTrainCar* Car : Cars)
	{
		if (Car && Car->GetCarRoleIndex() == AHoeTrainCar::LocomotiveRole)
		{
			return Car;
		}
	}
	return nullptr;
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
			if (LocalPos.X < Car->GetHalfLengthCm())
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
			+ CarForward * FMath::Clamp(LocalHit.X, -Car->GetHalfLengthCm(), Car->GetHalfLengthCm() + 150.0f)
			+ CarRight * (SideSign * (AHoeTrainCar::CarHalfWidthCm + 110.0f))
			+ FVector(0.0f, 0.0f, AHoeTrainCar::DeckHeightCm + 95.0f);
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
			AHoeCharacter::PushLocalPlayerToast(GetWorld(), 165, 2.5f, FColor::Orange,
				FString::Printf(TEXT("Скотосбрасыватель состава сбил с путей: %s (-%.0f HP)"), *HitChar->GetName(), ImpactDamage));
		}
	};

	// 1) Носовой скотосбрасыватель перед паровозом (ловит любую цель заранее до входа в корпус).
	if (const AHoeTrainCar* HeadCar = FindLocomotive())
	{
		const FVector NoseCenter = HeadCar->GetActorTransform().TransformPosition(FVector(HeadCar->GetHalfLengthCm() + 150.0f, 0.0f, 120.0f));
		const FQuat NoseRot = HeadCar->GetActorQuat();
		TArray<FHitResult> NoseHits;
		if (World->SweepMultiByChannel(
				NoseHits,
				NoseCenter,
				NoseCenter,
				NoseRot,
				ECC_Pawn,
				FCollisionShape::MakeBox(FVector(130.0f, 240.0f, 115.0f)),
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
				FCollisionShape::MakeBox(FVector(135.0f, 240.0f, 115.0f)),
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

	// 2) Габарит всего состава (на случай спавна/входа AI-врага сбоку или между вагонами на ходу).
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
				FCollisionShape::MakeBox(FVector(Car->GetHalfLengthCm() + 10.0f, AHoeTrainCar::CarHalfWidthCm + 25.0f, 115.0f)),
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

double AHoeTrainSegment::WrapSplineDistance(double DistanceCm, double LoopLengthCm)
{
	if (LoopLengthCm <= 0.0)
	{
		return 0.0;
	}
	double Result = FMath::Fmod(DistanceCm, LoopLengthCm);
	if (Result < 0.0)
	{
		Result += LoopLengthCm;
	}
	return Result;
}

double AHoeTrainSegment::ShortestLoopDelta(double FromCm, double ToCm, double LoopLengthCm)
{
	if (LoopLengthCm <= 0.0)
	{
		return 0.0;
	}
	double Delta = WrapSplineDistance(ToCm - FromCm, LoopLengthCm);
	if (Delta > LoopLengthCm * 0.5)
	{
		Delta -= LoopLengthCm;
	}
	return Delta;
}

const TCHAR* AHoeTrainSegment::GetTrainStateName(EHoeTrainState State)
{
	switch (State)
	{
	case EHoeTrainState::Docked:    return TEXT("У перрона");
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
		GetTrainStateName(TrainState), *GetPlaceName());
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] %s"), *Msg);
	if (GEngine)
	{
		const FColor Color = (TrainState == EHoeTrainState::Docked) ? FColor::Green : FColor::Cyan;
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 161, 4.0f, Color, Msg);
	}
}

void AHoeTrainSegment::OnRep_SubzoneIndex()
{
	if (CurrentSubzoneIndex <= 0)
	{
		return;
	}

	const FString Msg = FString::Printf(TEXT("Вечный Состав -> подзона %d/3: %s (E на рычаге в вагоне-кассе — стоп-кран)"),
		CurrentSubzoneIndex, GetSubzoneName(CurrentSubzoneIndex));
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] %s"), *Msg);
	if (GEngine)
	{
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 161, 4.0f, FColor::Turquoise, Msg);
	}
}
