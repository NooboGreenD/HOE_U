#include "Train/HoeStationHub.h"
#include "Bestiary/HoeBellbirdPerch.h"
#include "Bestiary/HoeBrassStagEnemy.h"
#include "Bestiary/HoeBurrowerEnemy.h"
#include "Bestiary/HoeEchoPilgrim.h"
#include "Bestiary/HoeMycoBearEnemy.h"
#include "Contracts/HoeSurveyBeacon.h"
#include "Economy/HoeAuctionKiosk.h"
#include "Economy/HoeGuildChest.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeTelegraphPost.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeSteamVent.h"
#include "Train/HoeStationSignal.h"
#include "Train/HoeTrainSegment.h"
#include "Visual/HoeAshwoodAtmosphere.h"
#include "Visual/HoePaletteHelper.h"
#include "World/HoeBiomeManager.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

	// Перрон «Бор-Пассаж» (36 x 3.15 x 0.36 м, кратно сетке 400 см): вмещает все 4 вагона включая VWS (-2760..0 см).
	PlatformMesh = CreatePart(TEXT("PlatformMesh"), FVector(-1200.0f, -62.5f, 18.0f), FVector(36.0f, 3.15f, 0.36f), true);

	// Внешняя ступень +18 см (подъём пешком без прыжка: 18 + 18 < MaxStepHeight 45 см).
	StepRampMesh = CreatePart(TEXT("StepRampMesh"), FVector(-1200.0f, -245.0f, 9.0f), FVector(36.0f, 0.50f, 0.18f), true);

	// Навес станции на трёх опорах (docs/13 §5: стандарт станций; NoCollision — не блокирует 3PP камеру).
	CanopyRoofMesh = CreatePart(TEXT("CanopyRoofMesh"), FVector(-1200.0f, -55.0f, 340.0f), FVector(32.0f, 3.40f, 0.18f), false);
	PillarLeft = CreatePart(TEXT("PillarLeft"), FVector(-2500.0f, -190.0f, 188.0f), FVector(0.24f, 0.24f, 3.04f), false);
	PillarCenter = CreatePart(TEXT("PillarCenter"), FVector(-1200.0f, -190.0f, 188.0f), FVector(0.24f, 0.24f, 3.04f), false);
	PillarRight = CreatePart(TEXT("PillarRight"), FVector(250.0f, -190.0f, 188.0f), FVector(0.24f, 0.24f, 3.04f), false);

	// Замкнутая узкоколейная ветка Пепельного бора (~175 м): прямой участок вдоль перрона + дуга через 3 подзоны.
	RailSpline = CreateDefaultSubobject<USplineComponent>(TEXT("RailSpline"));
	RailSpline->SetupAttachment(RootComponent);
	RailSpline->SetMobility(EComponentMobility::Movable);
	RailSpline->ClearSplinePoints(false);
	RailSpline->AddSplinePoint(FVector(-3250.0f, 260.0f, 0.0f), ESplineCoordinateSpace::Local, false); // Вагон 3 (купе VWS)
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

	// Инстансированные шпалы (смолёный тёс) и стальные рельсы вдоль всего кольца (2 draw calls).
	RailTrackISM = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("RailTrackISM"));
	RailTrackISM->SetupAttachment(RootComponent);
	RailTrackISM->SetMobility(EComponentMobility::Movable);
	RailTrackISM->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	SleeperTrackISM = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("SleeperTrackISM"));
	SleeperTrackISM->SetupAttachment(RootComponent);
	SleeperTrackISM->SetMobility(EComponentMobility::Movable);
	SleeperTrackISM->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	if (CubeMesh.Succeeded())
	{
		RailTrackISM->SetStaticMesh(CubeMesh.Object);
		SleeperTrackISM->SetStaticMesh(CubeMesh.Object);
	}

	auto CreatePlatformLantern = [this](const TCHAR* Name, const FVector& RelLoc) -> UPointLightComponent*
	{
		UPointLightComponent* Light = CreateDefaultSubobject<UPointLightComponent>(Name);
		Light->SetupAttachment(RootComponent);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(RelLoc);
		Light->SetLightColor(FLinearColor(1.0f, 0.58f, 0.18f));
		Light->SetIntensity(5800.0f);
		Light->SetAttenuationRadius(950.0f);
		Light->SetCastShadows(false);
		return Light;
	};

	CanopyLanternLeft = CreatePlatformLantern(TEXT("CanopyLanternLeft"), FVector(-1550.0f, -65.0f, 295.0f));
	CanopyLanternCenter = CreatePlatformLantern(TEXT("CanopyLanternCenter"), FVector(-700.0f, -65.0f, 295.0f));
	CanopyLanternRight = CreatePlatformLantern(TEXT("CanopyLanternRight"), FVector(180.0f, -65.0f, 295.0f));
}

float AHoeStationHub::GetDockDistanceCm() const
{
	return RailSpline ? RailSpline->GetDistanceAlongSplineAtSplinePoint(3) : 0.0f;
}

void AHoeStationHub::ApplyBiomeSkin(EHoeBiomeId BiomeId)
{
	const FHoeStationSkinPalette Skin = FHoeBiomeLibrary::GetStationSkin(BiomeId);
	FHoePaletteHelper::ApplySwatch(PlatformMesh, Skin.PlatformSwatch);
	FHoePaletteHelper::ApplySwatch(StepRampMesh, Skin.PlatformSwatch);
	FHoePaletteHelper::ApplySwatch(CanopyRoofMesh, Skin.CanopyRoofSwatch);
	FHoePaletteHelper::ApplySwatch(PillarLeft, Skin.PillarSwatch);
	FHoePaletteHelper::ApplySwatch(PillarCenter, Skin.PillarSwatch);
	FHoePaletteHelper::ApplySwatch(PillarRight, Skin.PillarSwatch);
	FHoePaletteHelper::ApplySwatch(RailTrackISM, EHoePaletteSwatch::RailSteel);
	FHoePaletteHelper::ApplySwatch(SleeperTrackISM, Skin.SleeperSwatch);

	if (CanopyLanternLeft)   CanopyLanternLeft->SetLightColor(Skin.CanopyLanternColor);
	if (CanopyLanternCenter) CanopyLanternCenter->SetLightColor(Skin.CanopyLanternColor);
	if (CanopyLanternRight)  CanopyLanternRight->SetLightColor(Skin.CanopyLanternColor);
}

void AHoeStationHub::RefreshWorldStationSkins(UWorld* World, EHoeBiomeId BiomeId)
{
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	for (TActorIterator<AHoeStationHub> It(World); It; ++It)
	{
		if (AHoeStationHub* Hub = *It)
		{
			Hub->ApplyBiomeSkin(BiomeId);
		}
	}
}

void AHoeStationHub::BeginPlay()
{
	Super::BeginPlay();

	// Визуальное рельсовое полотно и биомный скин станции (docs/13 §5: «один кит — девять кож») строятся и на сервере, и на клиентах.
	BuildRailTrackInstances();
	ApplyBiomeSkin(AHoeBiomeManager::FindActiveBiome(GetWorld()));

	if (!HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	AHoeBiomeManager::GetOrSpawn(World);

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

	// Атмосферный контур фаз Резонанса + 3D-диорама ландмарков 3 подзон «Пепельного бора» (спринт 16, docs/13 §6).
	AHoeAshwoodAtmosphere::GetOrSpawn(World, GetActorTransform(), true);

	// Экология и бестиарий «Пепельного бора» по подзонам (спринт 17, docs/12 §1–5, §4.1):
	// 1) Перрон «Бор-Пассаж» + Лес Осколков — насесты Звонарей [I] (поют в Покое, смолкают в Тревоге) и Олень-латунник [II];
	// 2) Смолокуренная вырубка — Борсуч-копатель [II] (роет норы мёртвой руды каждые 14 с);
	// 3) Капище-озеро — Медведь-грибник [II->III] + вентиль пара для ожога спор + Паломник-Эхо [III] (обряд пощады [E]).
	if (AHoeBellbirdPerch* PlatformPerch = World->SpawnActor<AHoeBellbirdPerch>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		PlatformPerch->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		PlatformPerch->SetActorRelativeLocation(FVector(660.0f, -145.0f, 80.0f));
	}
	if (AHoeBellbirdPerch* WoodsPerch = World->SpawnActor<AHoeBellbirdPerch>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		WoodsPerch->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		WoodsPerch->SetActorRelativeLocation(FVector(2680.0f, 1240.0f, 0.0f));
	}
	if (AHoeSteamVent* ShrineSteamVent = World->SpawnActor<AHoeSteamVent>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		ShrineSteamVent->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		ShrineSteamVent->SetActorRelativeLocation(FVector(-1060.0f, 4220.0f, 20.0f));
	}

	auto ResolveHabitatSpawnPos = [this, World](const FVector& LocalOffset, float CapsuleHalfHeight) -> FVector
	{
		FVector WorldPos = GetActorTransform().TransformPosition(LocalOffset);
		FHitResult GroundHit;
		FCollisionQueryParams TraceParams(TEXT("HoeBestiaryGround"), false, this);
		if (World->LineTraceSingleByChannel(
				GroundHit,
				WorldPos + FVector(0.0f, 0.0f, 500.0f),
				WorldPos - FVector(0.0f, 0.0f, 1200.0f),
				ECC_WorldStatic,
				TraceParams))
		{
			WorldPos.Z = GroundHit.ImpactPoint.Z + CapsuleHalfHeight;
		}
		else
		{
			WorldPos.Z += CapsuleHalfHeight;
		}
		return WorldPos;
	};

	FActorSpawnParameters FaunaParams;
	FaunaParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	FaunaParams.ObjectFlags |= RF_Transient;

	World->SpawnActor<AHoeBrassStagEnemy>(
		ResolveHabitatSpawnPos(FVector(2560.0f, 1580.0f, 0.0f), 94.0f),
		GetActorRotation() + FRotator(0.0f, -135.0f, 0.0f),
		FaunaParams);
	World->SpawnActor<AHoeBurrowerEnemy>(
		ResolveHabitatSpawnPos(FVector(2580.0f, 3960.0f, 0.0f), 90.0f),
		GetActorRotation() + FRotator(0.0f, 160.0f, 0.0f),
		FaunaParams);
	World->SpawnActor<AHoeMycoBearEnemy>(
		ResolveHabitatSpawnPos(FVector(-1280.0f, 4320.0f, 0.0f), 96.0f),
		GetActorRotation() + FRotator(0.0f, 35.0f, 0.0f),
		FaunaParams);
	World->SpawnActor<AHoeEchoPilgrim>(
		ResolveHabitatSpawnPos(FVector(-620.0f, 4520.0f, 0.0f), 92.0f),
		GetActorRotation() + FRotator(0.0f, -90.0f, 0.0f),
		FaunaParams);

	// Предфрактурируемые смолёные баррикады с жильными тайниками (спринт 18, docs/04 §3, docs/13 §6):
	// 1) у схода с перрона «Бор-Пассажа» (сразу перед глазами на плейтесте),
	// 2) на тропе «Леса Осколков»,
	// 3) у печей «Смолокуренной вырубки».
	auto SpawnSubzoneBarricade = [this, World, &ResolveHabitatSpawnPos, &FaunaParams](const FVector& LocalOffset, float LocalYaw)
	{
		if (AHoeBreakableBarricade* Barricade = World->SpawnActor<AHoeBreakableBarricade>(
				ResolveHabitatSpawnPos(LocalOffset, 0.0f),
				GetActorRotation() + FRotator(0.0f, LocalYaw, 0.0f),
				FaunaParams))
		{
			Barricade->SetContainsHiddenCache(true);
		}
	};
	SpawnSubzoneBarricade(FVector(920.0f, 210.0f, 0.0f), 15.0f);
	SpawnSubzoneBarricade(FVector(2840.0f, 1180.0f, 0.0f), -40.0f);
	SpawnSubzoneBarricade(FVector(2860.0f, 3640.0f, 0.0f), 65.0f);

	UE_LOG(LogHoeStation, Log, TEXT("[HOE] Станция «Бор-Пассаж» открыта: длина рельсового кольца %.0f м, стыковка %.0f см (Аукцион / Цех / Телеграф + 3 вехи + 5 видов фауны + 3 баррикады развёрнуты)"),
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

		// Деревянная шпала (2.1 м шириной, смолёный тёс).
		if (SleeperTrackISM)
		{
			SleeperTrackISM->AddInstance(FTransform(LocalRot, LocalPos + FVector(0.0f, 0.0f, 3.0f), FVector(0.28f, 2.10f, 0.06f)), false);
		}

		// Левая и правая стальные рельсовые нитки (колея 1.5 м).
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos - RightAxis * 75.0f + FVector(0.0f, 0.0f, 9.0f), FVector(1.24f, 0.08f, 0.08f)), false);
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos + RightAxis * 75.0f + FVector(0.0f, 0.0f, 9.0f), FVector(1.24f, 0.08f, 0.08f)), false);
	}
}
