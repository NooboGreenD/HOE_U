#include "Train/HoeStationHub.h"
#include "Bestiary/HoeBellbirdPerch.h"
#include "Economy/HoeAuctionKiosk.h"
#include "Economy/HoeGuildChest.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeTelegraphPost.h"
#include "Story/HoeStoryComponent.h"
#include "Story/HoeStoryPerson.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationSignal.h"
#include "Train/HoeTrainSegment.h"
#include "Visual/HoeArtKit.h"
#include "World/HoeBiomeManager.h"

#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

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

	auto CreateFloor = [this](const TCHAR* Name, const FVector& Location, const FVector& Size)
	{
		UBoxComponent* Box = CreateDefaultSubobject<UBoxComponent>(Name);
		Box->SetupAttachment(RootComponent);
		Box->SetMobility(EComponentMobility::Movable);
		Box->SetRelativeLocation(Location);
		Box->SetBoxExtent(Size * 0.5);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Box->SetGenerateOverlapEvents(false);
		Box->CanCharacterStepUpOn = ECB_Yes;
		return Box;
	};
	// Перрон 88 x 4,9 м напротив четырёх рабочих вагонов, верх на высоте пола вагона.
	PlatformFloor = CreateFloor(TEXT("PlatformFloor"), FVector(-3800.0, 25.0, 55.0), FVector(8800.0, 490.0, 110.0));
	// Две ступени вдоль всего перрона: подъёмы по 37 см меньше MaxStepHeight 45 см.
	LowerStep = CreateFloor(TEXT("LowerStep"), FVector(-3800.0, -275.0, 18.5), FVector(8800.0, 110.0, 37.0));
	UpperStep = CreateFloor(TEXT("UpperStep"), FVector(-3800.0, -247.5, 55.0), FVector(8800.0, 55.0, 37.0));

	auto CreateView = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* View = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		View->SetupAttachment(RootComponent);
		View->SetMobility(EComponentMobility::Movable);
		View->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		View->SetGenerateOverlapEvents(false);
		View->SetCanEverAffectNavigation(false);
		return View;
	};
	PlatformView = CreateView(TEXT("PlatformView"));
	CanopyView = CreateView(TEXT("CanopyView"));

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

FVector AHoeStationHub::GetDockLocation() const
{
	return GetActorTransform().TransformPosition(FVector(-2000.0f, ActorHasTag(TEXT("ET20_Berth")) ? 1185.0f : 545.0f, 0.0f));
}

void AHoeStationHub::LoadModels()
{
	PlatformView->SetStaticMesh(FHoeArtKit::Load(GetWorld(), PlatformModel.IsEmpty() ? FString(TEXT("SM_Kit_StationPlatform")) : PlatformModel));
	CanopyView->SetStaticMesh(FHoeArtKit::Load(GetWorld(), CanopyMesh));
}

void AHoeStationHub::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	LoadModels();
}

void AHoeStationHub::ApplyBiomeSkin(EHoeBiomeId BiomeId)
{
	if (!PlatformModel.IsEmpty())
	{
		return; // у станции своя кожа
	}
	const FHoeStationSkinPalette Skin = FHoeBiomeLibrary::GetStationSkin(BiomeId);

	// Модели сделаны под «Пепельный бор»; в других биомах перекрашиваются камень перрона, столбы и кровля.
	auto Skinned = [BiomeId](EHoePaletteSwatch Swatch) -> TOptional<EHoePaletteSwatch>
	{
		return BiomeId == EHoeBiomeId::Ashwood ? TOptional<EHoePaletteSwatch>() : TOptional<EHoePaletteSwatch>(Swatch);
	};
	FHoeArtKit::SetSlotSwatch(PlatformView, TEXT("Stone"), Skinned(Skin.PlatformSwatch));
	FHoeArtKit::SetSlotSwatch(CanopyView, TEXT("SkinPillar"), Skinned(Skin.PillarSwatch));
	FHoeArtKit::SetSlotSwatch(CanopyView, TEXT("SkinRoof"), Skinned(Skin.CanopyRoofSwatch));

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

	LoadModels();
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
	AHoeTrainSegment* Train = !bHomeStation || !AHoeRailNetwork::Find(World) ? nullptr : World->SpawnActorDeferred<AHoeTrainSegment>(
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

	// Звонари поют в Покое и смолкают в Тревогу: пассажиры слышат перемену раньше колокола (docs/12 §4.1).
	if (bHomeStation)
	{
		if (AHoeBellbirdPerch* Perch = World->SpawnActor<AHoeBellbirdPerch>(FVector::ZeroVector, FRotator::ZeroRotator, SignalParams))
		{
			Perch->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Perch->SetActorRelativeLocation(FVector(760.0f, -145.0f, 0.0f));
		}
	}
	// Задания 4–6 стартовой истории идут у станции, где нашли новичка (docs/45).
	if (StationTitle == HoeStory::HomeStation)
	{
		AHoeStoryPerson::PopulateStation(*this);
	}
	UE_LOG(LogHoeStation, Log, TEXT("[HOE] Станция «%s» открыта%s"), *StationTitle, Train ? TEXT(", Вечный Состав подан") : TEXT(""));
}
