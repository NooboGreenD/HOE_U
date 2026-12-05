#include "Train/HoeTrainSegment.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTavernCounter.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainControlLever.h"
#include "Interaction/HoeContractBoard.h"
#include "Interaction/HoeCraftingBench.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeTrain, Log, All);

AHoeTrainSegment::AHoeTrainSegment()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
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
			UpdateCarsAlongSpline(LocalDistanceCm);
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

	// Спавн 3 вагонов сегмента «Вечного Состава» (0: Касса, 1: Таверна, 2: Лазарет+Цех).
	Cars.Reset();
	for (int32 Index = 0; Index < 3; ++Index)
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
			Car->FinishSpawning(GetActorTransform());
			Cars.Add(Car);
		}
	}

	// Выставляем все 3 вагона вдоль перрона «Бор-Пассаж» до прикрепления интерактивов.
	UpdateCarsAlongSpline(LocalDistanceCm);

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

	// Вагон 1 (средний): вагон-таверна — стойка слухов (0), генерирует контракты в кассу Вагона 0.
	if (Cars.IsValidIndex(1) && Cars[1])
	{
		AHoeTavernCounter* Tavern = World->SpawnActor<AHoeTavernCounter>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
		if (Tavern)
		{
			Tavern->AttachToActor(Cars[1], FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Tavern->SetActorRelativeLocation(FVector(0.0f, 95.0f, 90.0f));
			Tavern->SetLinkedBoard(SpawnedBoard);
		}
	}

	// Вагон 2 (хвостовой): стол Жестянщицы Агры / Отца Меди (+220) + вагонный верстак (-240).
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

	UE_LOG(LogHoeTrain, Log, TEXT("[HOE] Вечный Состав (3 вагона: Касса / Таверна / Лазарет+Цех) подан к перрону «Бор-Пассаж»"));
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(161, 5.0f, FColor::Cyan,
			TEXT("Станция «Бор-Пассаж»: подан Вечный Состав (3 вагона: Касса / Таверна / Лазарет+Цех)"));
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
	}
	else if (TrainState == EHoeTrainState::Departing || TrainState == EHoeTrainState::Cruising)
	{
		TrainState = EHoeTrainState::Halted;
		OnRep_TrainState();
	}
	else if (TrainState == EHoeTrainState::Halted)
	{
		TrainState = EHoeTrainState::Cruising;
		OnRep_TrainState();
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

		UpdateCarsAlongSpline(LocalDistanceCm);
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
			LocalDistanceCm = WrapSplineDistance(LocalDistanceCm + Drift * FMath::Min(1.0f, DeltaTime * 6.0f), LoopLen);
		}
	}

	UpdateCarsAlongSpline(LocalDistanceCm);
}

void AHoeTrainSegment::UpdateCarsAlongSpline(float HeadSplineDistanceCm)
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
		Car->SetActorLocationAndRotation(WorldLoc, WorldRot, false, nullptr, ETeleportType::None);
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
		UpdateCarsAlongSpline(LocalDistanceCm);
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
