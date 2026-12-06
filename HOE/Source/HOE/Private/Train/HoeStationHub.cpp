#include "Train/HoeStationHub.h"
#include "Contracts/HoeSurveyBeacon.h"
#include "Economy/HoeAuctionKiosk.h"
#include "Economy/HoeGuildChest.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeTelegraphPost.h"
#include "Train/HoeStationSignal.h"
#include "Train/HoeTrainSegment.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeStation, Log, All);

AHoeStationHub::AHoeStationHub()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* MeshAsset = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;

	auto CreatePart = [this, MeshAsset](const TCHAR* Name, const FVector& Loc, const FVector& Scale, bool bWalkable) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetRelativeLocation(Loc);
		Comp->SetRelativeScale3D(Scale);
		if (MeshAsset)
		{
			Comp->SetStaticMesh(MeshAsset);
		}
		if (bWalkable)
		{
			Comp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			Comp->SetCollisionObjectType(ECC_WorldStatic);
			Comp->SetCollisionResponseToAllChannels(ECR_Block);
			Comp->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		}
		else
		{
			Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		return Comp;
	};

	// Перрон «Бор-Пассаж» (26 x 3.15 x 0.36 м): верх на +36 см, вровень с полом вагонов (зазор 5 см).
	PlatformMesh = CreatePart(TEXT("PlatformMesh"), FVector(-700.0f, -62.5f, 18.0f), FVector(26.0f, 3.15f, 0.36f), true);

	// Внешняя ступень +18 см (подъём пешком без прыжка: 18 + 18 < MaxStepHeight 45 см).
	StepRampMesh = CreatePart(TEXT("StepRampMesh"), FVector(-700.0f, -245.0f, 9.0f), FVector(26.0f, 0.50f, 0.18f), true);

	// Навес станции на трёх опорах (docs/13 §5: стандарт станций; NoCollision — не блокирует 3PP камеру).
	CanopyRoofMesh = CreatePart(TEXT("CanopyRoofMesh"), FVector(-700.0f, -55.0f, 340.0f), FVector(22.0f, 3.40f, 0.18f), false);
	PillarLeft = CreatePart(TEXT("PillarLeft"), FVector(-1650.0f, -190.0f, 188.0f), FVector(0.24f, 0.24f, 3.04f), false);
	PillarCenter = CreatePart(TEXT("PillarCenter"), FVector(-700.0f, -190.0f, 188.0f), FVector(0.24f, 0.24f, 3.04f), false);
	PillarRight = CreatePart(TEXT("PillarRight"), FVector(250.0f, -190.0f, 188.0f), FVector(0.24f, 0.24f, 3.04f), false);

	// Замкнутая узкоколейная ветка Пепельного бора (~175 м): прямой участок вдоль перрона + дуга через 3 подзоны.
	RailSpline = CreateDefaultSubobject<USplineComponent>(TEXT("RailSpline"));
	RailSpline->SetupAttachment(RootComponent);
	RailSpline->SetMobility(EComponentMobility::Movable);
	RailSpline->ClearSplinePoints(false);
	RailSpline->AddSplinePoint(FVector(-2800.0f, 260.0f, 0.0f), ESplineCoordinateSpace::Local, false);
	RailSpline->AddSplinePoint(FVector(-1900.0f, 260.0f, 0.0f), ESplineCoordinateSpace::Local, false); // Вагон 2 (лазарет)
	RailSpline->AddSplinePoint(FVector(-950.0f, 260.0f, 0.0f), ESplineCoordinateSpace::Local, false);  // Вагон 1 (таверна)
	RailSpline->AddSplinePoint(FVector(0.0f, 260.0f, 0.0f), ESplineCoordinateSpace::Local, false);     // Вагон 0 (касса — точка стыковки #3)
	RailSpline->AddSplinePoint(FVector(1100.0f, 260.0f, 0.0f), ESplineCoordinateSpace::Local, false);
	RailSpline->AddSplinePoint(FVector(2800.0f, 1400.0f, 0.0f), ESplineCoordinateSpace::Local, false);  // Подзона 1: Лес Осколков
	RailSpline->AddSplinePoint(FVector(2800.0f, 3800.0f, 0.0f), ESplineCoordinateSpace::Local, false); // Подзона 2: Смолокуренная вырубка
	RailSpline->AddSplinePoint(FVector(-900.0f, 4400.0f, 0.0f), ESplineCoordinateSpace::Local, false); // Подзона 3: Капище-озеро
	RailSpline->AddSplinePoint(FVector(-3200.0f, 3200.0f, 0.0f), ESplineCoordinateSpace::Local, false);
	RailSpline->AddSplinePoint(FVector(-3600.0f, 1100.0f, 0.0f), ESplineCoordinateSpace::Local, false);
	RailSpline->SetClosedLoop(true, false);
	RailSpline->UpdateSpline();

	// Инстансированные шпалы и рельсы вдоль всего кольца (1 draw call).
	RailTrackISM = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("RailTrackISM"));
	RailTrackISM->SetupAttachment(RootComponent);
	RailTrackISM->SetMobility(EComponentMobility::Movable);
	RailTrackISM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		RailTrackISM->SetStaticMesh(CubeMesh.Object);
	}
}

float AHoeStationHub::GetDockDistanceCm() const
{
	return RailSpline ? RailSpline->GetDistanceAlongSplineAtSplinePoint(3) : 0.0f;
}

void AHoeStationHub::BeginPlay()
{
	Super::BeginPlay();

	// Визуальное рельсовое полотно строится детерминированно и на сервере, и на клиентах.
	BuildRailTrackInstances();

	if (!HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Deferred-спавн 3-вагонного сегмента «Вечного Состава» (StationHub валиден до BeginPlay поезда).
	AHoeTrainSegment* Train = World->SpawnActorDeferred<AHoeTrainSegment>(
		AHoeTrainSegment::StaticClass(),
		GetActorTransform(),
		this,
		nullptr,
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Train)
	{
		Train->SetFlags(RF_Transient);
		Train->InitStationHub(this);
		Train->FinishSpawning(GetActorTransform());
	}

	// Семафор-колокол на краю перрона «Бор-Пассаж».
	FActorSpawnParameters SignalParams;
	SignalParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SignalParams.ObjectFlags |= RF_Transient;

	AHoeStationSignal* Signal = World->SpawnActor<AHoeStationSignal>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams);
	if (Signal)
	{
		Signal->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		Signal->SetActorRelativeLocation(FVector(480.0f, -140.0f, 90.0f));
		Signal->SetTrainSegment(Train);
	}

	// MMO-контур станции «Бор-Пассаж» (спринт 13, эпик E7): региональный аукцион, сундук цеха и почта-телеграф под навесом перрона.
	AHoeRegionEconomyManager::GetOrSpawn(World);

	const FRotator FacingPlatform(0.0f, 90.0f, 0.0f);
	if (AHoeGuildChest* GuildChest = World->SpawnActor<AHoeGuildChest>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		GuildChest->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		GuildChest->SetActorRelativeLocation(FVector(-1200.0f, -145.0f, 75.0f));
		GuildChest->SetActorRelativeRotation(FacingPlatform);
	}
	if (AHoeAuctionKiosk* AuctionKiosk = World->SpawnActor<AHoeAuctionKiosk>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		AuctionKiosk->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		AuctionKiosk->SetActorRelativeLocation(FVector(-320.0f, -145.0f, 84.0f));
		AuctionKiosk->SetActorRelativeRotation(FacingPlatform);
	}
	if (AHoeTelegraphPost* TelegraphPost = World->SpawnActor<AHoeTelegraphPost>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		TelegraphPost->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		TelegraphPost->SetActorRelativeLocation(FVector(80.0f, -145.0f, 84.0f));
		TelegraphPost->SetActorRelativeRotation(FacingPlatform);
	}

	// Межевые вехи трёх подзон «Пепельного бора» вдоль узкоколейного кольца (спринт 14, эпик E3: Explore-контракты).
	auto SpawnSubzoneBeacon = [this, World, &SignalParams](const FVector& RelPos, FName Tag, const TCHAR* Title, const TCHAR* Lore)
	{
		if (AHoeSurveyBeacon* Beacon = World->SpawnActor<AHoeSurveyBeacon>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
		{
			Beacon->ConfigureLandmark(Tag, Title, Lore, false);
			Beacon->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Beacon->SetActorRelativeLocation(RelPos);
		}
	};

	SpawnSubzoneBeacon(
		FVector(3040.0f, 1400.0f, 0.0f),
		TEXT("ShardWoods"),
		TEXT("Веха «Лес Осколков»"),
		TEXT("Обшивка Ковчега поёт на низкой ноте — сто лет назад здесь осел первый осколок"));
	SpawnSubzoneBeacon(
		FVector(3040.0f, 3800.0f, 0.0f),
		TEXT("PitchKiln"),
		TEXT("Веха «Смолокуренная вырубка»"),
		TEXT("В зарубках рельса застыла тёплая живица и клеймо третьей смены жестянщиков"));
	SpawnSubzoneBeacon(
		FVector(-900.0f, 4640.0f, 0.0f),
		TEXT("ShrineLake"),
		TEXT("Веха «Капище-озеро»"),
		TEXT("Металл влажный и зеркальный: со дна поднимается тихий звон старого капища"));

	UE_LOG(LogHoeStation, Log, TEXT("[HOE] Станция «Бор-Пассаж» открыта: длина рельсового кольца %.0f м, стыковка %.0f см (Аукцион / Цех / Телеграф + 3 вехи подзон развёрнуты)"),
		RailSpline ? RailSpline->GetSplineLength() / 100.0f : 0.0f, GetDockDistanceCm());
}

void AHoeStationHub::BuildRailTrackInstances()
{
	if (!RailSpline || !RailTrackISM || RailTrackISM->GetInstanceCount() > 0)
	{
		return;
	}

	const float TotalLen = RailSpline->GetSplineLength();
	for (float Dist = 0.0f; Dist < TotalLen; Dist += 120.0f)
	{
		const FVector LocalPos = RailSpline->GetLocationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local);
		const FRotator LocalRot = RailSpline->GetRotationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local);
		const FVector RightAxis = FRotationMatrix(LocalRot).GetScaledAxis(EAxis::Y);

		// Шпала (2.1 м шириной).
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos + FVector(0.0f, 0.0f, 3.0f), FVector(0.28f, 2.10f, 0.06f)), false);

		// Левая и правая рельсовые нитки (колея 1.5 м).
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos - RightAxis * 75.0f + FVector(0.0f, 0.0f, 9.0f), FVector(1.24f, 0.08f, 0.08f)), false);
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos + RightAxis * 75.0f + FVector(0.0f, 0.0f, 9.0f), FVector(1.24f, 0.08f, 0.08f)), false);
	}
}
