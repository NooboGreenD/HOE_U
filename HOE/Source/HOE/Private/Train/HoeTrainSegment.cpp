#include "Train/HoeTrainSegment.h"
#include "Train/HoeTrainFittings.h"
#include "Story/HoeStoryComponent.h"
#include "Story/HoeStoryPerson.h"
#include "Character/HoeCharacter.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Campaign/HoeCampaignChronicleBoard.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Train/HoeCompartmentRack.h"
#include "Interaction/HoeBench.h"
#include "Economy/HoeAuctionKiosk.h"
#include "Economy/HoeTelegraphPost.h"
#include "Train/HoeContinentalDispatcher.h"
#include "Train/HoeDriverSeat.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTavernCounter.h"
#include "Train/HoeTrainCar.h"
#include "HoeET20.h"
#include "HoeWestMotion.h"
#include "Components/StaticMeshComponent.h"
#include "Train/HoeTrainControlLever.h"
#include "Train/HoeTrainMap.h"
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

void AHoeTrainSegment::EndPlay(const EEndPlayReason::Type Reason)
{
	if (HasAuthority()) AHoeContinentalDispatcher::ReleaseBlocks(GetWorld(), TEXT("Eternal"));
	Super::EndPlay(Reason);
}

void AHoeTrainSegment::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeTrainSegment, StationHub);
	DOREPLIFETIME(AHoeTrainSegment, Network);
	DOREPLIFETIME(AHoeTrainSegment, RouteSwitches);
	DOREPLIFETIME(AHoeTrainSegment, StopTitle);
	DOREPLIFETIME(AHoeTrainSegment, Destination);
	DOREPLIFETIME(AHoeTrainSegment, Cars);
	DOREPLIFETIME(AHoeTrainSegment, TrainState);
	DOREPLIFETIME(AHoeTrainSegment, ReplicatedDistanceCm);
	DOREPLIFETIME(AHoeTrainSegment, ReplicatedSpeedCmPerSec);
	DOREPLIFETIME(AHoeTrainSegment, Regulator);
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

	// Рабочие и жилые секции, затем тендер и паровоз. Рабочие вагоны сегмента «Вечного Состава» (0: Касса, 1: Таверна+Летописец S1, 2: Лазарет+Цех, 3: Купе VWS+Платформа цеха).
	UHoeSeasonSubsystem::EnsureSeasonDirectors(World);
	Cars.Reset();
	TArray<int32> Roles;
	const bool bCity = HoeET20::Active(this);
	const int32 CoachCount = bCity ? HoeET20::Coaches : AHoeTrainCar::NumCars;
	for (int32 Index = 0; Index < CoachCount; ++Index)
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
			Car->SetOwningSegment(this);
			Car->InitCarRole(CarRole);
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

	// Жители стоят у борта, лицом к проходу.
	const auto AddPerson = [World, &SpawnParams, bCity](AHoeTrainCar* Car, FName Who, const FVector2D& Place, float Yaw)
	{
		if (AHoeStoryPerson* Person = World->SpawnActor<AHoeStoryPerson>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams))
		{
			Person->AttachToActor(Car, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Person->SetActorRelativeLocation(bCity ? FVector(Place.X+590, Place.Y, 790+AHoeStoryPerson::HalfHeightCm) : FVector(Place.X, Place.Y, AHoeTrainCar::DeckHeightCm + AHoeStoryPerson::HalfHeightCm));
			Person->SetActorRelativeRotation(FRotator(0.0f, Yaw, 0.0f));
			Person->SetWho(Who);
		}
	};

	// Вагон 0 (головной): пост хода/барометр Резонанса (+250) + касса контрактов (-220).
	if (Cars.IsValidIndex(0) && Cars[0])
	{
		AHoeTrainControlLever* Lever = World->SpawnActor<AHoeTrainControlLever>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Lever)
		{
			Lever->AttachToActor(Cars[0], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Lever->SetActorRelativeLocation(bCity ? FVector(935,-213,844) : FVector(620.0f, 170.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
			Lever->SetTrainSegment(this);
		}

		// Карта путей на стене со стороны перрона, в простенке между крайними окнами.
		if (AHoeTrainMap* WallMap = World->SpawnActor<AHoeTrainMap>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams))
		{
			WallMap->AttachToActor(Cars[0], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			WallMap->SetActorRelativeLocation(bCity ? FVector(612,-268,882) : FVector(470.0f, -AHoeTrainCar::CarHalfWidthCm + 17.0f, AHoeTrainCar::DeckHeightCm + 96.0f));
			WallMap->SetTrainSegment(this);
		}

		SpawnedBoard = World->SpawnActor<AHoeContractBoard>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (SpawnedBoard)
		{
			SpawnedBoard->bAlwaysRelevant = true;
			SpawnedBoard->AttachToActor(Cars[0], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			SpawnedBoard->SetActorRelativeLocation(bCity ? FVector(1433,217,844) : FVector(400.0f, 190.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
		}
		AddPerson(Cars[0], HoeStory::Dar, bCity ? FVector2D(702,461) : FVector2D(528.0, 195.0), -100.0f);
	}

	// The compact legacy consist shares rooms. On the western train these are independent districts.
	const int32 MarketIndex = bCity ? 6 : 1;
	const int32 ChronicleIndex = bCity ? 13 : 1;
	const int32 MedicalIndex = bCity ? 10 : 2;
	const int32 CompartmentIndex = bCity ? 14 : 3;
	if (Cars.IsValidIndex(MarketIndex) && Cars[MarketIndex] && Cars.IsValidIndex(ChronicleIndex) && Cars[ChronicleIndex])
	{
		AHoeTavernCounter* Tavern = World->SpawnActor<AHoeTavernCounter>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Tavern)
		{
			Tavern->AttachToActor(Cars[MarketIndex], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Tavern->SetActorRelativeLocation(bCity ? FVector(688,304,844) : FVector(450.0f, 180.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
			Tavern->SetLinkedBoard(SpawnedBoard);
		}

		AHoeCampaignChronicleBoard* Chronicle = World->SpawnActor<AHoeCampaignChronicleBoard>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Chronicle)
		{
			Chronicle->AttachToActor(Cars[ChronicleIndex], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Chronicle->SetActorRelativeLocation(bCity ? FVector(-934,-307,855) : FVector(-450.0f, -190.0f, AHoeTrainCar::DeckHeightCm + 65.0f));
			Chronicle->SetActorRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
		}
	}

	// Clinic and infirmary. The crafting bench stays in the workshop.
	if (Cars.IsValidIndex(MedicalIndex) && Cars[MedicalIndex] && Cars.IsValidIndex(2) && Cars[2])
	{
		AHoeInfirmaryTable* Infirmary = World->SpawnActor<AHoeInfirmaryTable>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Infirmary)
		{
			Infirmary->AttachToActor(Cars[MedicalIndex], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Infirmary->SetActorRelativeLocation(bCity ? FVector(831,352,844) : FVector(450.0f, 180.0f, AHoeTrainCar::DeckHeightCm + 54.0f));
		}
		AddPerson(Cars[MedicalIndex], HoeStory::Agra, FVector2D(490.0, -128.0), 95.0f);
		// Край стола выше скамьи.
		if (AHoeSickbed* Bed = World->SpawnActor<AHoeSickbed>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams))
		{
			Bed->AttachToActor(Cars[MedicalIndex], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Bed->SetActorRelativeLocation(bCity ? FVector(-714,-304,832) : FVector(450.0f, 150.0f, AHoeTrainCar::DeckHeightCm + 42.0f));
			Bed->SetActorRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
		}

		AHoeCraftingBench* Bench = World->SpawnActor<AHoeCraftingBench>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Bench)
		{
			Bench->bAlwaysRelevant = true;
			Bench->AttachToActor(Cars[2], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Bench->SetActorRelativeLocation(bCity ? FVector(-524,-300,790) : FVector(-450.0f, -190.0f, AHoeTrainCar::DeckHeightCm));
			Bench->SetActorRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
		}
	}

	// Private VWS compartment in the sleeper. Guild equipment belongs in the forge.
	if (Cars.IsValidIndex(CompartmentIndex) && Cars[CompartmentIndex] && Cars.IsValidIndex(3) && Cars[3])
	{
		AHoeCompartmentRack* Compartment = World->SpawnActor<AHoeCompartmentRack>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Compartment)
		{
			Compartment->AttachToActor(Cars[CompartmentIndex], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Compartment->SetActorRelativeLocation(bCity ? FVector(803,241,838) : FVector(450.0f, 180.0f, AHoeTrainCar::DeckHeightCm + 48.0f));
		}

		AHoeGuildPlatformAnvil* GuildAnvil = World->SpawnActor<AHoeGuildPlatformAnvil>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (GuildAnvil)
		{
			GuildAnvil->AttachToActor(Cars[3], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			GuildAnvil->SetActorRelativeLocation(bCity ? FVector(-525,-239,838) : FVector(-450.0f, -190.0f, AHoeTrainCar::DeckHeightCm + 48.0f));
			GuildAnvil->SetActorRelativeRotation(FRotator(0.0f, 90.0f, 0.0f));
		}
	}

	if (bCity && Cars.Num()==HoeET20::Coaches+2)
	{
		auto Mount=[&](AActor* A,int32 Index,const FVector& Location,float Yaw)
		{
			if (!A || !Cars.IsValidIndex(Index) || !Cars[Index]) return;
			A->AttachToActor(Cars[Index],FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			A->SetActorRelativeLocation(Location);
			A->SetActorRelativeRotation(FRotator(0,Yaw,0));
		};
		for (const FVector& Handle:{FVector(-1790,399,880),FVector(964,399,880),FVector(-1335,-399,880),FVector(1476,-399,880)})
		{
			Mount(World->SpawnActor<AHoeLibraryLadder>(FVector::ZeroVector,FRotator::ZeroRotator,SpawnParams),13,Handle,Handle.Y>0 ? 0.f : 180.f);
		}
		Mount(World->SpawnActor<AHoeBlowdownValve>(FVector::ZeroVector,FRotator::ZeroRotator,SpawnParams),HoeET20::Coaches+1,FVector(312,357,267),90.f);
		Mount(World->SpawnActor<AHoeAuctionKiosk>(FVector::ZeroVector,FRotator::ZeroRotator,SpawnParams),8,FVector(1430,-247,844),180);
		Mount(World->SpawnActor<AHoeTelegraphPost>(FVector::ZeroVector,FRotator::ZeroRotator,SpawnParams),4,FVector(688,304,844),-90);
		for (int32 Index : {0,12})
		{
			for (double X : {-1810.,-795.,0.,716.})
			for (int32 D : {-1,1})
			{
				if ((D<0 && X>=0) || (D>0 && X<0 && X>-1580)) continue;
				Mount(World->SpawnActor<AHoeBench>(FVector::ZeroVector,FRotator::ZeroRotator,SpawnParams),Index,FVector(X,713*D,790),-90.f*D);
			}
			for (int32 D : {-1,1})
			{
				AHoeBench* Scope=World->SpawnActor<AHoeBench>(FVector::ZeroVector,FRotator::ZeroRotator,SpawnParams);
				if (!Scope) continue;
				Scope->Tags.Add(D<0 ? TEXT("ET20Bow") : TEXT("ET20Stern"));
				Scope->Tags.Add(TEXT("RoomSeat"));
				Mount(Scope,Index,FVector(2380,505+152*D,2164),0);
			}
		}
	}
	// Кресло машиниста в кабине паровоза.
	if (AHoeTrainCar* Engine = FindLocomotive())
	{
		if (AHoeDriverSeat* Seat = World->SpawnActor<AHoeDriverSeat>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams))
		{
			Seat->AttachToEngine(*this, *Engine);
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

	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] %s | units=%d | head=%.0f tail=%.0f | dock=%.0f"), bCity ? TEXT("ET20 HL-01") : TEXT("Legacy"), Cars.Num(), GetHeadOffsetCm(), GetTailOffsetCm(), LocalDistanceCm);
	if (GEngine)
	{
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 161, 5.0f, FColor::Cyan,
			bCity ? TEXT("Подан Вечный Состав • HL-01 • 20 секций") : TEXT("Станция: подан Вечный Состав (паровоз и 12 вагонов; рабочие: Касса / Таверна / Лазарет / Купе VWS)"));
	}
}

void AHoeTrainSegment::RequestDepartOrToggleStop()
{
	if (!HasAuthority() || !StationHub)
	{
		return;
	}

	Regulator = RegulatorNotches;
	if (TrainState == EHoeTrainState::Docked)
	{
		bOnWay = bViaHome = false;
		UpdateDestination();
		if (!bOnWay && !bViaHome)
		{
			ApplySwitches();
			StartTrip();
		}
		DockDwellElapsed = 0.0f;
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
		Regulator = 0;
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

void AHoeTrainSegment::MoveRegulator(int32 Notches)
{
	const int32 Wanted = FMath::Clamp(Regulator + Notches, 0, RegulatorNotches);
	// К перрону состав подходит сам.
	if (!HasAuthority() || Wanted == Regulator || TrainState == EHoeTrainState::Braking)
	{
		return;
	}
	const bool bStart = Regulator == 0;
	if (bStart || Wanted == 0)
	{
		RequestDepartOrToggleStop();
	}
	Regulator = Wanted;
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Регулятор: %d из %d"), Regulator, RegulatorNotches);
}

void AHoeTrainSegment::SetDriven(bool bInDriven)
{
	bDriven = bInDriven;
	// Без машиниста состав идёт полным ходом, как шёл.
	if (!bDriven && Regulator > 0)
	{
		Regulator = RegulatorNotches;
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
		const float CruiseSpeed = GetCruiseSpeedCm();
		const float Accel = FMath::Max(50.0f, S.TrainAccelCmPerSecSq);
		const double BlockLimit = ReserveRouteBlocks();
		const double BlockRemaining = BlockLimit - LocalDistanceCm;
		if (BlockRemaining <= 1.0) ReplicatedSpeedCmPerSec = 0.0f;
		if (ReplicatedSpeedCmPerSec > 0.0f && BlockRemaining < TNumericLimits<double>::Max())
		{
			// Do not let a low frame rate carry the locomotive through a reserved boundary.
			DeltaTime = FMath::Min(DeltaTime, static_cast<float>(FMath::Max(0.0, BlockRemaining) / ReplicatedSpeedCmPerSec));
		}

		switch (TrainState)
		{
		case EHoeTrainState::Docked:
		{
			ReplicatedSpeedCmPerSec = 0.0f;
			ReplicatedDistanceCm = TripStartCm;
			LocalDistanceCm = TripStartCm;
			if (!bDriven && (S.bTrainAutoLoop || !Destination.IsEmpty()))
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
			const float Wanted = FMath::Min(CruiseSpeed * FMath::Max(1, Regulator) / RegulatorNotches,
				static_cast<float>(FMath::Sqrt(2.0 * Accel * FMath::Max(0.0, BlockRemaining))));
			ReplicatedSpeedCmPerSec = ReplicatedSpeedCmPerSec > Wanted
				? FMath::Max(Wanted, ReplicatedSpeedCmPerSec - Accel * DeltaTime)
				: FMath::Min(Wanted, ReplicatedSpeedCmPerSec + Accel * DeltaTime);
			if (TrainState == EHoeTrainState::Departing && ReplicatedSpeedCmPerSec >= Wanted * 0.95f)
			{
				TrainState = EHoeTrainState::Cruising;
			}

			TripTravelledCm += ReplicatedSpeedCmPerSec * DeltaTime;

			PlanElapsed += DeltaTime;
			if (!Destination.IsEmpty() && !bOnWay && PlanElapsed >= 0.5f)
			{
				PlanElapsed = 0.0f;
				LocalDistanceCm = WrapSplineDistance(TripStartCm + TripTravelledCm, LoopLen);
				UpdateDestination();
			}


			const double RemainingCm = TripLengthCm - TripTravelledCm;
			const float BrakeDistCm = (ReplicatedSpeedCmPerSec * ReplicatedSpeedCmPerSec) / (2.0f * Accel);
			if (TripTravelledCm > TripLengthCm * 0.35f && RemainingCm <= BrakeDistCm + 15.0f)
			{
				TrainState = EHoeTrainState::Braking;
				OnRep_TrainState();
			}

			// Маршрут мог смениться в этом кадре, длина круга тоже.
			ReplicatedDistanceCm = WrapSplineDistance(TripStartCm + TripTravelledCm, GetTrackLengthCm());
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
				const float TargetSpeed = FMath::Clamp(static_cast<float>(FMath::Sqrt(2.0 * Accel * FMath::Min(RemainingCm, FMath::Max(0.0, BlockRemaining)))), 0.0f, CruiseSpeed);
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
	return Network ? RouteSpline.Get() : nullptr;
}

double AHoeTrainSegment::GetTrackLengthCm() const
{
	return Network && PointStartsCm.Num() > 3 ? PointStartsCm.Last() : 0.0;
}

FVector AHoeTrainSegment::GetTrackLocation(double DistanceCm) const
{
	const USplineComponent* Track = GetTrack();
	const double Wrapped = WrapSplineDistance(DistanceCm, GetTrackLengthCm());
	if (!Track || PointStartsCm.Num() < 2)
	{
		return GetActorLocation();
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
	if (!Track || PointStartsCm.Num() < 2)
	{
		return 0.0;
	}
	const float Key = Track->FindInputKeyClosestToWorldLocation(Hub.GetDockLocation());
	const int32 Index = FMath::Clamp(FMath::FloorToInt32(Key), 0, PointStartsCm.Num() - 2);
	const double Shift = Hub.bHomeStation && HoeET20::Active(this) ? HoeET20::StopShift : 0.;
	return PointStartsCm[Index] + AHoeRailNetwork::GetRouteSegmentLength(*Track, Index, FMath::Clamp(Key - Index, 0.0f, 1.0f)) + Shift;
}

void AHoeTrainSegment::RefreshRoute()
{
	if (!Network || (!SectionStartsCm.IsEmpty() && BuiltSwitches == RouteSwitches))
	{
		return;
	}
	// Маршрут меняется и на ходу: поезд остаётся на своём перегоне, а дистанция от начала круга становится другой.
	const bool bMoved = !SectionStartsCm.IsEmpty() && GetTrackLengthCm() > 1.0;
	const int32 Section = bMoved ? SectionAt(LocalDistanceCm) : 0;
	const double OffsetCm = bMoved ? WrapSplineDistance(LocalDistanceCm, GetTrackLengthCm()) - SectionStartsCm[Section] : 0.0;
	Network->BuildRoute(RouteSwitches, RouteSpline, SectionStartsCm, PointStartsCm);
	BuiltSwitches = RouteSwitches;
	if (bMoved && SectionStartsCm.IsValidIndex(Section) && SectionStartsCm[Section] >= 0.0)
	{
		LocalDistanceCm = SectionStartsCm[Section] + OffsetCm;
	}
}

int32 AHoeTrainSegment::SectionAt(double DistanceCm) const
{
	const double Wrapped = WrapSplineDistance(DistanceCm, GetTrackLengthCm());
	int32 Best = 0;
	for (int32 Section = 1; Section < SectionStartsCm.Num(); ++Section)
	{
		const double StartCm = SectionStartsCm[Section];
		if (StartCm >= 0.0 && StartCm <= Wrapped && StartCm > SectionStartsCm[Best])
		{
			Best = Section;
		}
	}
	return Best;
}

double AHoeTrainSegment::GetHeadOffsetCm() const
{
	if (HoeET20::Active(this)) return HoeET20::Offset(AHoeTrainCar::LocomotiveRole) + HoeET20::Engine / 2 + 300.;
	// С запасом: под вагонами стрелку не переводят.
	return GetTrackOffsetCm(AHoeTrainCar::LocomotiveRole) + 2000.0;
}

double AHoeTrainSegment::GetTailOffsetCm() const
{
	if (HoeET20::Active(this)) return HoeET20::Offset(HoeET20::Coaches - 1) - HoeET20::Coach / 2 - 300.;
	return GetTrackOffsetCm(AHoeTrainCar::NumCars - 1) - 2000.0;
}

double AHoeTrainSegment::GetMinAheadCm() const
{
	const double Accel = FMath::Max(50.0f, UHoeCombatSettings::Get().TrainAccelCmPerSecSq);
	return FMath::Max(5000.0, FMath::Square<double>(ReplicatedSpeedCmPerSec) / Accel);
}

float AHoeTrainSegment::GetCruiseSpeedCm() const
{
	return FMath::Max(100.0f, Network ? Network->CruiseSpeedCm : UHoeCombatSettings::Get().TrainCruiseSpeedCm);
}

void AHoeTrainSegment::ApplyRoute(const TArray<uint8>& NewSwitches)
{
	RouteSwitches = NewSwitches;
	RefreshRoute();
	TripStartCm = LocalDistanceCm;
	ReplicatedDistanceCm = LocalDistanceCm;
}

void AHoeTrainSegment::ApplySwitches()
{
	const TArray<int32> Current = Network ? Network->GetRouteLines(RouteSwitches) : TArray<int32>();
	if (Current.IsEmpty())
	{
		return;
	}

	TSet<int32> Occupied;
	for (double Dist = LocalDistanceCm + GetTailOffsetCm(); Dist < LocalDistanceCm + GetHeadOffsetCm(); Dist += 500.0)
	{
		Occupied.Add(SectionAt(Dist));
	}
	Occupied.Add(SectionAt(LocalDistanceCm + GetHeadOffsetCm()));

	TArray<int32> Held;
	for (const int32 Line : Current)
	{
		if (Occupied.Contains(Network->Lines[Line].Section))
		{
			Held.Add(Line);
		}
	}
	TArray<uint8> Wanted = Network->GetSwitches();
	Network->SelectLines(Held, Wanted);
	const TArray<int32> Next = Network->GetRouteLines(Wanted);
	if (Held.ContainsByPredicate([&Next](int32 Line) { return !Next.Contains(Line); }))
	{
		// Новый маршрут идёт мимо места, где стоит состав: развилки подействуют, когда он вернётся к ним.
		// Перрон или обход он выбирает по стрелкам уже сейчас.
		TArray<int32> Kept = Current;
		for (int32& Line : Kept)
		{
			const int32 Section = Network->Lines[Line].Section;
			const TArray<uint8>& Set = Network->GetSwitches();
			const int32 Choice = Network->GetLineIndex(Section, Set.IsValidIndex(Section) ? Set[Section] : 0);
			if (!Held.Contains(Line) && Choice != INDEX_NONE && Network->GetNextSection(Choice) == Network->GetNextSection(Line))
			{
				Line = Choice;
			}
		}
		Wanted = RouteSwitches;
		Network->SelectLines(Kept, Wanted);
	}
	ApplyRoute(Wanted);
}

void AHoeTrainSegment::StartTrip()
{
	AHoeStationHub* NextHub = nullptr;
	TripLengthCm = FindNextStop(NextHub);
	TripTravelledCm = 0.0;
	// По дороге через узел остановок нет: поезд перестроит маршрут раньше, чем пройдёт круг.
	TargetHub = (NextHub || !Destination.IsEmpty()) ? NextHub : StationHub.Get();
	StopTitle = TargetHub.IsValid() ? TargetHub->StationTitle : Destination;
}

bool AHoeTrainSegment::FindPlan(const FString& Title, FHoeTrainPlan& Out) const
{
	Out = FHoeTrainPlan();
	const double LoopLen = GetTrackLengthCm();
	const TArray<int32> Route = Network ? Network->GetRouteLines(RouteSwitches) : TArray<int32>();
	if (Route.IsEmpty() || LoopLen <= 1.0 || Title.IsEmpty())
	{
		return false;
	}

	const double PosCm = WrapSplineDistance(LocalDistanceCm, LoopLen);
	const double HeadCm = PosCm + GetHeadOffsetCm();
	const double TailCm = PosCm + GetTailOffsetCm();
	Out.bWait = TailCm < 0.0 || HeadCm >= LoopLen;
	const auto IndexAt = [&](double DistanceCm)
	{
		const int32 Section = SectionAt(DistanceCm);
		return Route.IndexOfByPredicate([&](int32 Line) { return Network->Lines[Line].Section == Section; });
	};
	const auto StartOf = [&](int32 Index) { return SectionStartsCm[Network->Lines[Route[Index]].Section]; };
	const auto EndOf = [&](int32 Index) { return Index + 1 < Route.Num() ? StartOf(Index + 1) : LoopLen; };

	FHoeRailWay FromHome;
	const bool bFromHome = Network->FindWay(0, {}, Title, FromHome);
	if (Out.bWait)
	{
		Out.Lines = FromHome.Lines;
		Out.LengthCm = FMath::Max(0.0, FromHome.LengthCm + (HeadCm >= LoopLen ? LoopLen - PosCm : -PosCm));
		return bFromHome;
	}

	const int32 Here = IndexAt(PosCm);
	const int32 Head = IndexAt(HeadCm);
	const int32 Tail = IndexAt(TailCm);
	if (Here == INDEX_NONE || Head == INDEX_NONE || Tail == INDEX_NONE)
	{
		return false;
	}

	// Станция на тех линиях, где поезд уже стоит.
	for (int32 Index = Here; Index <= Head; ++Index)
	{
		for (const FHoeRailStop& Stop : Network->GetStops())
		{
			const double AheadCm = StartOf(Index) + Stop.AlongCm - PosCm;
			if (Stop.Line == Route[Index] && Stop.Title == Title && AheadCm > GetMinAheadCm() + 100.0)
			{
				Out.Switches = RouteSwitches;
				Out.Lines.Append(Route.GetData() + Here, Index - Here + 1);
				Out.LengthCm = AheadCm;
				Out.bDirect = true;
				return true;
			}
		}
	}

	TSet<int32> Blocked;
	for (int32 Index = 0; Index <= Head; ++Index)
	{
		Blocked.Add(Network->Lines[Route[Index]].Section);
	}
	TArray<int32> Chosen(Route.GetData(), Head + 1);
	Out.Lines.Append(Route.GetData() + Here, Head - Here + 1);
	const int32 From = Network->GetNextSection(Route[Head]);
	const double AheadCm = EndOf(Head) - PosCm;

	FHoeRailWay Way;
	if (Network->FindWay(From, Blocked, Title, Way) && AheadCm + Way.LengthCm > GetMinAheadCm() + 100.0)
	{
		// Путь у стрелки 0 под хвостом поезда уже не выбрать.
		const int32 Last = Way.Lines.Last();
		if (Network->Lines[Last].Section != 0 || Tail > 0 || Last == Route[0])
		{
			Chosen.Append(Way.Lines);
			Chosen.Append(Way.Rest);
			Out.Switches = RouteSwitches;
			Network->SelectLines(Chosen, Out.Switches);
			Out.Lines.Append(Way.Lines);
			Out.LengthCm = AheadCm + Way.LengthCm;
			Out.bDirect = true;
			return true;
		}
	}

	if (!bFromHome || !Network->FindWay(From, Blocked, FString(), Way))
	{
		return false;
	}
	Chosen.Append(Way.Lines);
	if (Tail > 0)
	{
		Chosen.Add(FromHome.Lines[0]);
	}
	Out.Switches = RouteSwitches;
	Network->SelectLines(Chosen, Out.Switches);
	Out.Lines.Append(Way.Lines);
	Out.Lines.Append(FromHome.Lines);
	Out.LengthCm = AheadCm + Way.LengthCm + FromHome.LengthCm;
	return true;
}

FString AHoeTrainSegment::SetDestination(const FString& Title)
{
	if (!HasAuthority() || !Network)
	{
		return TEXT("Здесь состав ходит по кольцу, станцию не выбрать");
	}
	const bool bMoving = TrainState != EHoeTrainState::Docked && TrainState != EHoeTrainState::Braking;
	if (Title.IsEmpty() || Title == Destination)
	{
		Destination.Reset();
		bOnWay = bViaHome = false;
		if (bMoving)
		{
			ApplySwitches();
			StartTrip();
		}
		UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Назначение снято"));
		return TEXT("Назначение снято: состав идёт по стрелкам и встаёт у каждой станции");
	}
	const AHoeStationHub* Docked = GetDockedHub();
	if (Docked && Docked->StationTitle == Title)
	{
		return FString::Printf(TEXT("Состав уже стоит у станции «%s»"), *Title);
	}
	if (TrainState == EHoeTrainState::Braking && TargetHub.IsValid() && TargetHub->StationTitle == Title)
	{
		return FString::Printf(TEXT("Состав уже подходит к станции «%s»"), *Title);
	}
	FHoeTrainPlan Plan;
	if (!FindPlan(Title, Plan))
	{
		return FString::Printf(TEXT("К станции «%s» отсюда нет пути"), *Title);
	}

	Destination = Title;
	bOnWay = bViaHome = false;
	DockDwellElapsed = 0.0f;
	if (bMoving)
	{
		UpdateDestination();
	}
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Назначение: %s, %.1f км%s"), *Title, Plan.LengthCm / 100000.0, Plan.bDirect ? TEXT("") : TEXT(", через Бор-Пассаж"));
	const TCHAR* When = TrainState == EHoeTrainState::Docked ? TEXT("Отправление через несколько секунд, рычаг хода отправит сразу")
		: TrainState == EHoeTrainState::Halted ? TEXT("Отпустите стоп-кран рычагом хода")
		: TrainState == EHoeTrainState::Braking ? TEXT("Состав отправится туда после остановки")
		: TEXT("Состав уже в пути");
	return FString::Printf(TEXT("Следующая остановка: «%s». %s"), *Title, When);
}

void AHoeTrainSegment::UpdateDestination()
{
	if (!Network || Destination.IsEmpty() || bOnWay)
	{
		return;
	}
	if (TrainState != EHoeTrainState::Docked && TargetHub.IsValid() && TargetHub->StationTitle == Destination)
	{
		bOnWay = true;
		return;
	}
	FHoeTrainPlan Plan;
	if (!FindPlan(Destination, Plan) || Plan.bWait || (!Plan.bDirect && bViaHome))
	{
		return;
	}
	ApplyRoute(Plan.Switches);
	StartTrip();
	bOnWay = Plan.bDirect;
	bViaHome = !Plan.bDirect;
	Network->ThrowSwitches(Network->GetRouteLines(RouteSwitches));
	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Маршрут к станции %s: %s, %.1f км"), *Destination, bOnWay ? TEXT("прямо") : TEXT("через Бор-Пассаж"), Plan.LengthCm / 100000.0);
}

double AHoeTrainSegment::FindNextStop(AHoeStationHub*& OutHub) const
{
	const double LoopLen = GetTrackLengthCm();
	OutHub = nullptr;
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
		if (AheadCm > GetMinAheadCm() && AheadCm < BestCm)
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
	Regulator = 0;
	ReplicatedDistanceCm = TripStartCm;
	LocalDistanceCm = TripStartCm;
	TrainState = EHoeTrainState::Docked;
	if (TargetHub.IsValid() && TargetHub->StationTitle == Destination)
	{
		Destination.Reset();
	}
	bOnWay = bViaHome = false;
	OnRep_TrainState();
}

AHoeStationHub* AHoeTrainSegment::GetDockedHub() const
{
	return (TrainState == EHoeTrainState::Docked) ? TargetHub.Get() : nullptr;
}

FString AHoeTrainSegment::GetPlaceName() const
{
	return FString::Printf(TEXT("станция «%s»"), *StopTitle);
}

double AHoeTrainSegment::ReserveRouteBlocks()
{
	if (!HasAuthority() || !Network || SectionStartsCm.IsEmpty()) return TNumericLimits<double>::Max();
	const FString ReservationOwner = TEXT("Eternal");
	AHoeContinentalDispatcher::ReleaseBlocks(GetWorld(), ReservationOwner);
	ReservedLines.Reset();
	const TArray<int32> Route = Network->GetRouteLines(RouteSwitches);
	const double Loop = GetTrackLengthCm();
	if (Route.IsEmpty() || Loop <= 1.0) return LocalDistanceCm;
	const double Tail = LocalDistanceCm + GetTailOffsetCm();
	const double Head = LocalDistanceCm + GetHeadOffsetCm();
	const double Accel = FMath::Max(50.0f, UHoeCombatSettings::Get().TrainAccelCmPerSecSq);
	const double Horizon = Head + FMath::Max(5000.0, FMath::Square<double>(ReplicatedSpeedCmPerSec) / (2.0 * Accel)) + 1800.0;
	const int32 TailSection = SectionAt(Tail);
	double Limit = TNumericLimits<double>::Max();
	for (const int32 Line : Route)
	{
		if (!Network->Lines.IsValidIndex(Line)) continue;
		const int32 Section = Network->Lines[Line].Section;
		if (!SectionStartsCm.IsValidIndex(Section) || SectionStartsCm[Section] < 0.0) continue;
		double Begin = SectionStartsCm[Section];
		if (Section == TailSection) Begin += FMath::Floor((Tail - Begin) / Loop) * Loop;
		else Begin = Tail + WrapSplineDistance(Begin - Tail, Loop);
		const double End = Begin + Network->GetLineLengthCm(Line);
		if (End < Tail || Begin > Horizon) continue;
		if (AHoeContinentalDispatcher::ReserveBlock(Network, Line, ReservationOwner)) ReservedLines.Add(Line);
		else if (Begin < Head) Limit = LocalDistanceCm;
		else Limit = FMath::Min(Limit, FMath::Max(LocalDistanceCm, Begin - GetHeadOffsetCm() - 1800.0));
	}
	return Limit;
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
		const float BogieCm = HoeET20::Active(this) ? (Car->GetCarRoleIndex()==AHoeTrainCar::LocomotiveRole ? 1490.f : 1800.f) : Car->GetHalfLengthCm() * .68f;
		const FVector Front = GetTrackLocation(CarDist + BogieCm);
		const FVector Rear = GetTrackLocation(CarDist - BogieCm);
		const FVector WorldLoc = (Front + Rear) * 0.5f;
		const FRotator WorldRot = (Front - Rear).Rotation();
		const FVector WorldVel = WorldRot.Vector() * SpeedCmPerSec;
		Car->MoveCarAlongTrack(WorldLoc, WorldRot, WorldVel);
		if (HoeET20::Active(this) && GetNetMode()!=NM_DedicatedServer)
		{
			const int32 CarType = Car->GetCarRoleIndex();
			const double RearX = CarType==AHoeTrainCar::TenderRole ? -1190. : -BogieCm;
			const bool bEngineAxles=CarType==AHoeTrainCar::LocomotiveRole;
			const double Drivers[]={-1798.,-1182.,1030.,1490.,1950.};
			const double Trailers[]={RearX-122.,RearX+122.,BogieCm-122.,BogieCm+122.};
			const int32 Count=bEngineAxles ? 5 : 4;
			TArray<FTransform> Frames;
			Frames.Reserve(Count);
			for (int32 J=0;J<Count;++J)
			{
				const double At = CarDist + (bEngineAxles ? Drivers[J] : Trailers[J]);
				const FVector P = GetTrackLocation(At);
				const FRotator R = (GetTrackLocation(At+12.)-GetTrackLocation(At-12.)).Rotation();
				Frames.Emplace(R,P);
			}
			Car->PoseWideGear(Frames);
		}
	}
	if (HoeET20::Active(this) && Cars.Num()==HoeET20::Coaches+2)
	{
		// Cars are replicated in service order with the two power sections appended.
		for (int32 I=0; I<Cars.Num(); ++I)
		{
			const int32 Behind = I==HoeET20::Coaches ? 0 : (I==HoeET20::Coaches+1 ? HoeET20::Coaches : I+1);
			if (Cars[I] && I!=HoeET20::Coaches-1) Cars[I]->AlignGangway(Cars[Behind]);
		}
	}
}

float AHoeTrainSegment::GetTrackOffsetCm(int32 RoleIndex) const
{
	if (HoeET20::Active(this)) return HoeET20::Offset(RoleIndex);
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
			+ CarRight * (SideSign * ((HoeET20::Active(this) ? 900.f : AHoeTrainCar::CarHalfWidthCm) + 110.0f))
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
				FCollisionShape::MakeBox(FVector(130.0f, HoeET20::Active(this) ? 869.f : 240.f, 115.0f)),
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
				FCollisionShape::MakeBox(FVector(135.0f, HoeET20::Active(this) ? 869.f : 240.f, 115.0f)),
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
				FCollisionShape::MakeBox(FVector(Car->GetHalfLengthCm() + 10.0f, (HoeET20::Active(this) ? 900.f : AHoeTrainCar::CarHalfWidthCm) + 25.0f, 115.0f)),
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

#if WITH_EDITOR
TArray<double> AHoeTrainSegment::AuditWesternLoop(const TArray<int32>& LineIndices)
{
	// Exercise the actual UE spline, including both tangents at each turnout and the
	// closed-loop seam. This is intentionally unavailable to normal game worlds.
	if (!HoeET20::Active(this) || GetWorld()->WorldType!=EWorldType::PIE || GetNetMode()!=NM_Standalone ||
		!Network || !RouteSpline || Cars.Num()!=20 || TrainState!=EHoeTrainState::Docked ||
		LineIndices.IsEmpty() || LineIndices[0]!=0) return {};
	for (const auto& Car:Cars) if (!IsValid(Car) || Car->Parts.Num()<34) return {};
	int32 Expected=0;
	TSet<int32> Seen;
	for (const int32 Index:LineIndices)
	{
		if (!Network->Lines.IsValidIndex(Index) || Expected<0 || Expected>=200 ||
			Seen.Contains(Expected) || Network->Lines[Index].Section!=Expected) return {};
		Seen.Add(Expected);
		Expected=Network->GetNextSection(Index);
	}
	if (Expected!=0) return {};
	RefreshRoute();
	const double SavedDistance=LocalDistanceCm;
	TArray<double> Odometers;
	for (const auto& Car:Cars) Odometers.Add(Car->RolledCm);
	Network->BuildClosedPath(LineIndices,RouteSpline,SectionStartsCm,PointStartsCm);
	const double Length=GetTrackLengthCm();
	auto Body=[this](double Distance,double Half)
	{
		const FVector F=GetTrackLocation(Distance+Half), R=GetTrackLocation(Distance-Half);
		return FTransform((F-R).Rotation(),(F+R)*.5);
	};
	double MaxAngle=0., MinGap=1.e10, MinOverlap=1.e10, MaxKink=0., MinSpan=1.e10, MaxSpan=0.;
	double Critical=0., EngineBend=0., WorstEngine=0., MaxPitch=0.;
	int32 Samples=0, Invalid=0;
	for (double D=0.;D<Length;D+=132.)
	{
		// All coach-to-coach couplings share the same rigid-body solution, simply
		// time-shifted along the curve. The engine has a shorter bogie baseline.
		const auto Rear=Body(D-2640.,1800.);
		for (const double Half:{1800.,1490.})
		{
			const auto Front=Body(D+2640.,Half);
			const auto Relative=Rear.GetRelativeTransform(Front);
			const HoeWestMotion::FSpan Join(Relative);
			const double Span=FVector::Distance(Join.A,Join.B);
			const double Angle=FMath::RadiansToDegrees(Relative.GetRotation().GetAngle());
			const double Turn=FMath::Min(Angle,360.-Angle);
			const double Pitch=FMath::Abs(Relative.Rotator().Pitch);
			const FVector F=Front.GetUnitAxis(EAxis::X), R=Rear.GetUnitAxis(EAxis::X);
			const FVector H=(F+R).GetSafeNormal();
			// Project both oriented bodies onto the separating plane, including
			// balconies, roof eaves and relative pitch. Fwd overhangs above adjacent
			// roofs and the pilot in free space are not part of this body envelope.
			auto Extent=[&](const FTransform& T)
			{
				return 2405.*FMath::Abs(H.Dot(T.GetUnitAxis(EAxis::X)))+
					1122.*FMath::Abs(H.Dot(T.GetUnitAxis(EAxis::Y)))+
					1375.*FMath::Abs(H.Dot(T.GetUnitAxis(EAxis::Z)));
			};
			const double Gap=(Front.TransformPosition(FVector(0,0,1375))-Rear.TransformPosition(FVector(0,0,1375))).Dot(H)-Extent(Front)-Extent(Rear);
			if (Half==1800. && Turn>MaxAngle) { MaxAngle=Turn; Critical=D; }
			if (Half==1490. && Turn>WorstEngine) { WorstEngine=Turn; EngineBend=D; }
			MaxPitch=FMath::Max(MaxPitch,Pitch);
			MinGap=FMath::Min(MinGap,Gap);
			MinSpan=FMath::Min(Span,MinSpan);
			MaxSpan=FMath::Max(Span,MaxSpan);
			HoeWestMotion::FFold Folds[HoeWestMotion::Count];
			Join.Fit(Folds);
			FTransform Last=Relative;
			double LastLap=1.e10;
			double Lap=1.e10;
			for (int32 I=0;I<=HoeWestMotion::Count;++I)
			{
				const FTransform Current=I==HoeWestMotion::Count ? FTransform::Identity : Folds[I].Pose;
				const double Kink=Last.GetRotation().AngularDistance(Current.GetRotation());
				// Independently project the rim's extreme corners onto the opposite plane.
				double Travel=0.;
				for (const double Y:{-245.,245.})
				{
					const FVector P(0,Y,440.);
					Travel=FMath::Max3(Travel,FMath::Abs(Last.TransformVector(P).Dot(Current.GetUnitAxis(EAxis::X))),
						FMath::Abs(Current.TransformVector(P).Dot(Last.GetUnitAxis(EAxis::X))));
				}
				const double Extra=I==HoeWestMotion::Count ? 1.e10 : (HoeWestMotion::FoldEnd*Folds[I].Stretch-.5)*100.*Current.GetScale3D().X;
				const double Margin=FMath::Min(Extra,LastLap)*(I==0 || I==HoeWestMotion::Count ? 1. : 2.)*FMath::Cos(Kink)-Travel;
				Lap=FMath::Min(Lap,Margin);
				MaxKink=FMath::Max(MaxKink,FMath::RadiansToDegrees(Kink));
				Last=Current;
				LastLap=Extra;
			}
			MinOverlap=FMath::Min(MinOverlap,Lap);
			if (!FMath::IsFinite(Gap+Span+Lap) || Gap<=0. || Span>=1200. || Span<500. || Lap<=0.) ++Invalid;
			++Samples;
		}
	}
	// Reposition the actual 20 actors across every joint on the worst curve and
	// on every turnout. Compare the rendered and walkable transforms with the solver.
	int32 Poses=0, Faults=0;
	double WorstSkin=0., WorstSlide=0.;
	auto Exercise=[&](double Head)
	{
		UpdateCarsAlongSpline(Head,0.f);
		++Poses;
		for (int32 I=0;I<Cars.Num();++I)
		{
			if (I==17) continue;
			const auto& Car=Cars[I];
			const auto& Back=Cars[I==19 ? 18 : I==18 ? 0 : I+1];
			const HoeWestMotion::FSpan Span(Back->GetActorTransform().GetRelativeTransform(Car->GetActorTransform()));
			if (Car->Parts.Num()<41) { ++Faults; continue; }
			HoeWestMotion::FFold Folds[HoeWestMotion::Count];
			Span.Fit(Folds);
			for (int32 J=0;J<HoeWestMotion::Count;++J)
			{
				const auto* Fold=Car->Parts[23+J].Get();
				const auto* Floor=Car->Parts[J ? 33+J : 0].Get();
				if (!Fold->IsVisible() || !Fold->GetStaticMesh() || !Floor->GetStaticMesh() ||
					Floor->GetCollisionEnabled()==ECollisionEnabled::NoCollision) ++Faults;
				for (int32 End=0;End<2;++End)
				{
					const double X=(End ? 50. : -50.)/Folds[J].Stretch;
					const FVector P=Span.Knot(J+End);
					WorstSkin=FMath::Max(WorstSkin,FVector::Dist(P,Fold->GetRelativeTransform().TransformPosition(FVector(X,0,0))));
					WorstSkin=FMath::Max(WorstSkin,FVector::Dist(P,Floor->GetRelativeTransform().TransformPosition(FVector(X/1.52,0,0))));
				}
			}
		}
		const auto& Engine=Cars.Last();
		if (Engine->Parts.Num()<47) { ++Faults; return; }
		for (int32 I=0;I<4;++I)
		{
			const auto* Link=Engine->Parts[17+I].Get();
			const auto* Guide=Engine->Parts[41+I].Get();
			const double X=Guide->GetRelativeLocation().X*(I<2 ? -1. : 1.);
			if (X<335. || X>834.) ++Faults;
			const double Nominal=I<2 ? 594. : 453.;
			WorstSlide=FMath::Max(WorstSlide,FMath::Abs(FVector::Dist(Link->GetRelativeLocation(),Guide->GetRelativeLocation())-Nominal));
		}
	};
	for (int32 I=0;I<19;++I) Exercise(Critical-7920.+I*5280.);
	for (int32 J=-3;J<=3;++J) Exercise(EngineBend-7920.+J*132.);
	for (const double Start:SectionStartsCm) if (Start>=0.) Exercise(Start+2640.);
	Network->BuildRoute(RouteSwitches,RouteSpline,SectionStartsCm,PointStartsCm);
	UpdateCarsAlongSpline(SavedDistance,0.f);
	for (int32 I=0;I<Cars.Num();++I) Cars[I]->RolledCm=Odometers[I];
	UpdateCarsAlongSpline(SavedDistance,0.f);
	return {Length,double(Samples),MaxAngle,WorstEngine,MaxPitch,MinGap,MinSpan,MaxSpan,MaxKink,MinOverlap,
		Critical,EngineBend,double(Invalid),double(Poses),double(Faults),WorstSkin,WorstSlide};
}
#endif
