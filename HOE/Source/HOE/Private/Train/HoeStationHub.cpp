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
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationSignal.h"
#include "Train/HoeTrainSegment.h"
#include "Visual/HoeAshwoodAtmosphere.h"
#include "Visual/HoeArtKit.h"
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
#if WITH_EDITORONLY_DATA
	// Поезду нужны все остановки маршрута, в том числе за пределами загруженных ячеек.
	bIsSpatiallyLoaded = false;
#endif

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

	// Перрон 88 x 4.9 м напротив четырёх рабочих вагонов. Верх на высоте пола вагона.
	PlatformMesh = CreatePart(TEXT("PlatformMesh"), FVector(-3800.0f, 25.0f, 55.0f), FVector(88.0f, 4.90f, 1.10f), true);

	// Две ступени вдоль всего перрона: подъёмы по 37 см меньше MaxStepHeight 45 см.
	StepRampMesh = CreatePart(TEXT("StepRampMesh"), FVector(-3800.0f, -275.0f, 18.5f), FVector(88.0f, 1.10f, 0.37f), true);
	UpperStepMesh = CreatePart(TEXT("UpperStepMesh"), FVector(-3800.0f, -247.5f, 55.0f), FVector(88.0f, 0.55f, 0.37f), true);

	// Навес станции на трёх опорах (docs/13 §5: стандарт станций; NoCollision — не блокирует 3PP камеру).
	CanopyRoofMesh = CreatePart(TEXT("CanopyRoofMesh"), FVector(-3800.0f, -20.0f, 560.0f), FVector(84.0f, 4.60f, 0.18f), false);
	PillarLeft = CreatePart(TEXT("PillarLeft"), FVector(-7600.0f, -190.0f, 330.0f), FVector(0.30f, 0.30f, 4.40f), false);
	PillarCenter = CreatePart(TEXT("PillarCenter"), FVector(-3800.0f, -190.0f, 330.0f), FVector(0.30f, 0.30f, 4.40f), false);
	PillarRight = CreatePart(TEXT("PillarRight"), FVector(250.0f, -190.0f, 330.0f), FVector(0.30f, 0.30f, 4.40f), false);

	// Кольцо Пепельного бора: 900 м, радиус дуг не меньше 66 м, чтобы вписался 240-метровый состав.
	// 32 точки через равные 28 м: автокасательные не дают изломов. Точка 2: стыковка вагона 0.
	// Те же точки в мировых осях держит RAIL в tools/ue-editor/dress_borpassazh_level.py.
	RailSpline = CreateDefaultSubobject<USplineComponent>(TEXT("RailSpline"));
	RailSpline->SetupAttachment(RootComponent);
	RailSpline->SetMobility(EComponentMobility::Movable);
	RailSpline->ClearSplinePoints(false);
	static const FVector2D RailPoints[] =
	{
		{ -7625.0f, 545.0f }, { -4813.0f, 545.0f }, { -2000.0f, 545.0f }, { 813.0f, 545.0f },
		{ 3625.0f, 545.0f }, { 6438.0f, 545.0f }, { 9217.0f, 896.0f }, { 11734.0f, 2123.0f },
		{ 13715.0f, 4102.0f }, { 14946.0f, 6617.0f }, { 15300.0f, 9395.0f }, { 15026.0f, 12184.0f },
		{ 13885.0f, 14741.0f }, { 11975.0f, 16788.0f }, { 9503.0f, 18104.0f }, { 6738.0f, 18545.0f },
		{ 3925.0f, 18545.0f }, { 1113.0f, 18545.0f }, { -1700.0f, 18545.0f }, { -4513.0f, 18545.0f },
		{ -7325.0f, 18545.0f }, { -10138.0f, 18545.0f }, { -12917.0f, 18194.0f }, { -15434.0f, 16967.0f },
		{ -17415.0f, 14988.0f }, { -18646.0f, 12473.0f }, { -19000.0f, 9695.0f }, { -18726.0f, 6906.0f },
		{ -17585.0f, 4349.0f }, { -15675.0f, 2302.0f }, { -13203.0f, 986.0f }, { -10438.0f, 545.0f },
	};
	for (const FVector2D& Point : RailPoints)
	{
		RailSpline->AddSplinePoint(FVector(Point.X, Point.Y, 0.0f), ESplineCoordinateSpace::Local, false);
	}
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
		Light->SetIntensity(9000.0f);
		Light->SetAttenuationRadius(1500.0f);
		Light->SetCastShadows(false);
		return Light;
	};

	CanopyLanternLeft = CreatePlatformLantern(TEXT("CanopyLanternLeft"), FVector(-5600.0f, -20.0f, 480.0f));
	CanopyLanternCenter = CreatePlatformLantern(TEXT("CanopyLanternCenter"), FVector(-2600.0f, -20.0f, 480.0f));
	CanopyLanternRight = CreatePlatformLantern(TEXT("CanopyLanternRight"), FVector(0.0f, -20.0f, 480.0f));
}

FVector AHoeStationHub::GetSubzoneOffset(int32 SubzoneIndex)
{
	switch (SubzoneIndex)
	{
	case 1:  return FVector(8300.0f, 5200.0f, 0.0f);  // Лес Осколков: южная дуга
	case 2:  return FVector(-500.0f, 10800.0f, 0.0f);  // Смолокуренная вырубка: дальняя прямая
	case 3:  return FVector(-14200.0f, 5500.0f, 0.0f); // Капище-озеро: северная дуга
	default: return FVector::ZeroVector;
	}
}

FVector AHoeStationHub::GetDockLocation() const
{
	return GetActorTransform().TransformPosition(FVector(-2000.0f, 545.0f, 0.0f));
}

float AHoeStationHub::GetDockDistanceCm(const USplineComponent* Track) const
{
	if (!Track)
	{
		return 0.0f;
	}
	if (Track == RailSpline)
	{
		return RailSpline->GetDistanceAlongSplineAtSplinePoint(2);
	}
	return Track->GetDistanceAlongSplineAtLocation(GetDockLocation(), ESplineCoordinateSpace::World);
}

void AHoeStationHub::ApplyBiomeSkin(EHoeBiomeId BiomeId)
{
	const FHoeStationSkinPalette Skin = FHoeBiomeLibrary::GetStationSkin(BiomeId);
	FHoePaletteHelper::ApplySwatch(PlatformMesh, Skin.PlatformSwatch);
	FHoePaletteHelper::ApplySwatch(StepRampMesh, Skin.PlatformSwatch);
	FHoePaletteHelper::ApplySwatch(UpperStepMesh, Skin.PlatformSwatch);
	FHoePaletteHelper::ApplySwatch(CanopyRoofMesh, Skin.CanopyRoofSwatch);
	FHoePaletteHelper::ApplySwatch(PillarLeft, Skin.PillarSwatch);
	FHoePaletteHelper::ApplySwatch(PillarCenter, Skin.PillarSwatch);
	FHoePaletteHelper::ApplySwatch(PillarRight, Skin.PillarSwatch);
	if (!bTrackFromKit)
	{
		FHoePaletteHelper::ApplySwatch(RailTrackISM, EHoePaletteSwatch::RailSteel);
		FHoePaletteHelper::ApplySwatch(SleeperTrackISM, Skin.SleeperSwatch);
	}

	if (!PlatformModel.IsEmpty())
	{
		return; // у станции своя кожа
	}

	// Модели сделаны под «Пепельный бор»; в других биомах перекрашиваются камень перрона, столбы и кровля.
	auto Skinned = [BiomeId](EHoePaletteSwatch Swatch) -> TOptional<EHoePaletteSwatch>
	{
		return BiomeId == EHoeBiomeId::Ashwood ? TOptional<EHoePaletteSwatch>() : TOptional<EHoePaletteSwatch>(Swatch);
	};
	FHoeArtKit::SetSlotSwatch(PlatformKit, TEXT("Stone"), Skinned(Skin.PlatformSwatch));
	FHoeArtKit::SetSlotSwatch(CanopyKit, TEXT("SkinPillar"), Skinned(Skin.PillarSwatch));
	FHoeArtKit::SetSlotSwatch(CanopyKit, TEXT("SkinRoof"), Skinned(Skin.CanopyRoofSwatch));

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
	PlatformKit = FHoeArtKit::Dress(this, RootComponent, PlatformModel.IsEmpty() ? FString(TEXT("SM_Kit_StationPlatform")) : PlatformModel, FTransform::Identity,
		{ PlatformMesh.Get(), StepRampMesh.Get(), UpperStepMesh.Get() });
	CanopyKit = FHoeArtKit::Dress(this, RootComponent, CanopyMesh, FTransform::Identity,
		{ CanopyRoofMesh.Get(), PillarLeft.Get(), PillarCenter.Get(), PillarRight.Get() });
	if (!AHoeRailNetwork::Find(GetWorld()))
	{
		BuildRailTrackInstances();
	}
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

	// Deferred-спавн «Вечного Состава» (StationHub валиден до BeginPlay поезда).
	AHoeTrainSegment* Train = !bHomeStation ? nullptr : World->SpawnActorDeferred<AHoeTrainSegment>(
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

	// Семафор-колокол на краю перрона.
	FActorSpawnParameters SignalParams;
	SignalParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SignalParams.ObjectFlags |= RF_Transient;

	AHoeStationSignal* Signal = World->SpawnActor<AHoeStationSignal>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams);
	if (Signal)
	{
		Signal->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		Signal->SetActorRelativeLocation(FVector(480.0f, -140.0f, 164.0f));
		Signal->SetTrainSegment(Train);
		Signal->SetStation(this);
	}

	// MMO-контур станции «Бор-Пассаж» (спринт 13, эпик E7): региональный аукцион, сундук цеха и почта-телеграф под навесом перрона.
	AHoeRegionEconomyManager::GetOrSpawn(World);

	const FRotator FacingPlatform(0.0f, 90.0f, 0.0f);
	if (AHoeGuildChest* GuildChest = World->SpawnActor<AHoeGuildChest>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		GuildChest->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		GuildChest->SetActorRelativeLocation(FVector(-1200.0f, -145.0f, 149.0f));
		GuildChest->SetActorRelativeRotation(FacingPlatform);
	}
	if (AHoeAuctionKiosk* AuctionKiosk = World->SpawnActor<AHoeAuctionKiosk>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		AuctionKiosk->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		AuctionKiosk->SetActorRelativeLocation(FVector(-320.0f, -145.0f, 158.0f));
		AuctionKiosk->SetActorRelativeRotation(FacingPlatform);
	}
	if (AHoeTelegraphPost* TelegraphPost = World->SpawnActor<AHoeTelegraphPost>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		TelegraphPost->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		TelegraphPost->SetActorRelativeLocation(FVector(80.0f, -145.0f, 158.0f));
		TelegraphPost->SetActorRelativeRotation(FacingPlatform);
	}

	if (!bHomeStation)
	{
		UE_LOG(LogHoeStation, Log, TEXT("[HOE] Станция «%s» открыта"), *StationTitle);
		return;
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
		GetSubzoneOffset(1) + FVector(3040.0f, 1400.0f, 0.0f),
		TEXT("ShardWoods"),
		TEXT("Веха «Лес Осколков»"),
		TEXT("Обшивка Ковчега поёт на низкой ноте — сто лет назад здесь осел первый осколок"));
	SpawnSubzoneBeacon(
		GetSubzoneOffset(2) + FVector(3040.0f, 3800.0f, 0.0f),
		TEXT("PitchKiln"),
		TEXT("Веха «Смолокуренная вырубка»"),
		TEXT("В зарубках рельса застыла тёплая живица и клеймо третьей смены жестянщиков"));
	SpawnSubzoneBeacon(
		GetSubzoneOffset(3) + FVector(-900.0f, 4640.0f, 0.0f),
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
		PlatformPerch->SetActorRelativeLocation(FVector(760.0f, -145.0f, 0.0f));
	}
	if (AHoeBellbirdPerch* WoodsPerch = World->SpawnActor<AHoeBellbirdPerch>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		WoodsPerch->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		WoodsPerch->SetActorRelativeLocation(GetSubzoneOffset(1) + FVector(2680.0f, 1240.0f, 0.0f));
	}
	if (AHoeSteamVent* ShrineSteamVent = World->SpawnActor<AHoeSteamVent>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
	{
		ShrineSteamVent->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		ShrineSteamVent->SetActorRelativeLocation(GetSubzoneOffset(3) + FVector(-1060.0f, 4220.0f, 0.0f));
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
		ResolveHabitatSpawnPos(GetSubzoneOffset(1) + FVector(2560.0f, 1580.0f, 0.0f), 94.0f),
		GetActorRotation() + FRotator(0.0f, -135.0f, 0.0f),
		FaunaParams);
	World->SpawnActor<AHoeBurrowerEnemy>(
		ResolveHabitatSpawnPos(GetSubzoneOffset(2) + FVector(2580.0f, 3960.0f, 0.0f), 90.0f),
		GetActorRotation() + FRotator(0.0f, 160.0f, 0.0f),
		FaunaParams);
	World->SpawnActor<AHoeMycoBearEnemy>(
		ResolveHabitatSpawnPos(GetSubzoneOffset(3) + FVector(-1280.0f, 4320.0f, 0.0f), 96.0f),
		GetActorRotation() + FRotator(0.0f, 35.0f, 0.0f),
		FaunaParams);
	World->SpawnActor<AHoeEchoPilgrim>(
		ResolveHabitatSpawnPos(GetSubzoneOffset(3) + FVector(-620.0f, 4520.0f, 0.0f), 92.0f),
		GetActorRotation() + FRotator(0.0f, -90.0f, 0.0f),
		FaunaParams);

	// Предфрактурируемые смолёные баррикады с жильными тайниками (спринт 18, docs/04 §3, docs/13 §6):
	// 1) на путях за выездом со станции (её разносит паровоз),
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
	SpawnSubzoneBarricade(FVector(4600.0f, 545.0f, 0.0f), 90.0f);
	SpawnSubzoneBarricade(GetSubzoneOffset(1) + FVector(2840.0f, 1180.0f, 0.0f), -40.0f);
	SpawnSubzoneBarricade(GetSubzoneOffset(2) + FVector(2860.0f, 3640.0f, 0.0f), 65.0f);

	UE_LOG(LogHoeStation, Log, TEXT("[HOE] Станция «Бор-Пассаж» открыта: длина рельсового кольца %.0f м, стыковка %.0f см (Аукцион / Цех / Телеграф + 3 вехи + 5 видов фауны + 3 баррикады развёрнуты)"),
		RailSpline ? RailSpline->GetSplineLength() / 100.0f : 0.0f, GetDockDistanceCm(RailSpline));
}

void AHoeStationHub::BuildRailTrackInstances()
{
	if (!RailSpline || !RailTrackISM || RailTrackISM->GetInstanceCount() > 0)
	{
		return;
	}

	const float TotalLen = RailSpline->GetSplineLength();
	if (UStaticMesh* TrackMesh = FHoeArtKit::Load(GetWorld(), TEXT("SM_Kit_TrackSegment")))
	{
		bTrackFromKit = true;
		RailTrackISM->SetStaticMesh(TrackMesh);
		RailTrackISM->SetCastShadow(false);
		// Целое число звеньев на кольцо: стык начала и конца не виден.
		const int32 Count = FMath::CeilToInt(TotalLen / 120.0f);
		TArray<FTransform> Segments;
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const float Dist = TotalLen * Index / Count;
			Segments.Emplace(
				RailSpline->GetRotationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local),
				RailSpline->GetLocationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local));
		}
		RailTrackISM->AddInstances(Segments, false);
		return;
	}

	for (float Dist = 0.0f; Dist < TotalLen; Dist += 120.0f)
	{
		const FVector LocalPos = RailSpline->GetLocationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local);
		const FRotator LocalRot = RailSpline->GetRotationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local);
		const FVector RightAxis = FRotationMatrix(LocalRot).GetScaledAxis(EAxis::Y);

		// Деревянная шпала (3.6 м шириной, смолёный тёс).
		if (SleeperTrackISM)
		{
			SleeperTrackISM->AddInstance(FTransform(LocalRot, LocalPos + FVector(0.0f, 0.0f, 3.0f), FVector(0.32f, 3.60f, 0.06f)), false);
		}

		// Левая и правая стальные рельсовые нитки (колея 2.6 м).
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos - RightAxis * 130.0f + FVector(0.0f, 0.0f, 9.0f), FVector(1.24f, 0.12f, 0.10f)), false);
		RailTrackISM->AddInstance(FTransform(LocalRot, LocalPos + RightAxis * 130.0f + FVector(0.0f, 0.0f, 9.0f), FVector(1.24f, 0.12f, 0.10f)), false);
	}
}
