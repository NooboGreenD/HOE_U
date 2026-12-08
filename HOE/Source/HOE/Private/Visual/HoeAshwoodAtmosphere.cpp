#include "Visual/HoeAshwoodAtmosphere.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeStationHub.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"
#include "World/HoeBiomeManager.h"
#include "World/HoeDistrictMap.h"
#include "World/HoeWorldClock.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/UObjectIterator.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeAtmosphere, Log, All);

AHoeAshwoodAtmosphere::AHoeAshwoodAtmosphere()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	PrimaryActorTick.TickInterval = 0.1f;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	FallbackFogComp = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("FallbackFogComp"));
	FallbackFogComp->SetupAttachment(RootComponent);
	FallbackFogComp->SetMobility(EComponentMobility::Movable);
	FallbackFogComp->SetFogDensity(0.014f);
	FallbackFogComp->SetFogHeightFalloff(0.16f);
	FallbackFogComp->SetFogInscatteringColor(FLinearColor(0.26f, 0.11f, 0.045f, 1.0f));

	PostProcessComp = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PostProcessComp"));
	PostProcessComp->SetupAttachment(RootComponent);
	PostProcessComp->bUnbound = true;
	PostProcessComp->BlendWeight = 1.0f;
	PostProcessComp->Priority = 1.0f;

	MoonLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("MoonLight"));
	MoonLight->SetupAttachment(RootComponent);
	MoonLight->SetMobility(EComponentMobility::Movable);
	MoonLight->SetUsingAbsoluteRotation(true);
	MoonLight->SetAtmosphereSunLight(true);
	MoonLight->SetAtmosphereSunLightIndex(1);
	MoonLight->SetAtmosphereSunDiskColorScale(FLinearColor::Black);
	MoonLight->SetVisibility(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	auto CreateLayerISM = [this](const TCHAR* Name, UStaticMesh* MeshAsset) -> UInstancedStaticMeshComponent*
	{
		UInstancedStaticMeshComponent* Comp = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetCastShadow(false);
		if (MeshAsset)
		{
			Comp->SetStaticMesh(MeshAsset);
		}
		return Comp;
	};

	TimberISM = CreateLayerISM(TEXT("TimberISM"), CylinderMesh.Succeeded() ? CylinderMesh.Object : nullptr);
	LarchFoliageISM = CreateLayerISM(TEXT("LarchFoliageISM"), ConeMesh.Succeeded() ? ConeMesh.Object : nullptr);
	FieldstoneISM = CreateLayerISM(TEXT("FieldstoneISM"), CubeMesh.Succeeded() ? CubeMesh.Object : nullptr);
	KilnBrickISM = CreateLayerISM(TEXT("KilnBrickISM"), CylinderMesh.Succeeded() ? CylinderMesh.Object : nullptr);
	ShrineMetalISM = CreateLayerISM(TEXT("ShrineMetalISM"), ConeMesh.Succeeded() ? ConeMesh.Object : nullptr);
	LakeWaterISM = CreateLayerISM(TEXT("LakeWaterISM"), CylinderMesh.Succeeded() ? CylinderMesh.Object : nullptr);
	WarmEmberISM = CreateLayerISM(TEXT("WarmEmberISM"), SphereMesh.Succeeded() ? SphereMesh.Object : nullptr);
	ColdVeinISM = CreateLayerISM(TEXT("ColdVeinISM"), SphereMesh.Succeeded() ? SphereMesh.Object : nullptr);

	auto CreateAccentLight = [this](const TCHAR* Name, const FVector& RelLoc, const FLinearColor& Color, float Intensity, float Radius) -> UPointLightComponent*
	{
		UPointLightComponent* Light = CreateDefaultSubobject<UPointLightComponent>(Name);
		Light->SetupAttachment(RootComponent);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(RelLoc);
		Light->SetLightColor(Color);
		Light->SetIntensity(Intensity);
		Light->SetAttenuationRadius(Radius);
		Light->SetCastShadows(false);
		Light->SetVisibility(false);
		return Light;
	};

	// Тёплый горн смолокуренной вырубки (Подзона 2) vs кольцо огней и холодное ядро Капища (Подзона 3).
	KilnHearthLight = CreateAccentLight(
		TEXT("KilnHearthLight"),
		AHoeStationHub::GetSubzoneOffset(2) + FVector(3820.0f, 3920.0f, 180.0f),
		FLinearColor(1.0f, 0.52f, 0.14f),
		12000.0f,
		1600.0f);

	ShrineVotiveLight = CreateAccentLight(
		TEXT("ShrineVotiveLight"),
		AHoeStationHub::GetSubzoneOffset(3) + FVector(-950.0f, 5450.0f, 220.0f),
		FLinearColor(1.0f, 0.58f, 0.18f),
		14000.0f,
		1800.0f);

	ShrineShardColdLight = CreateAccentLight(
		TEXT("ShrineShardColdLight"),
		AHoeStationHub::GetSubzoneOffset(3) + FVector(-950.0f, 6500.0f, 2600.0f),
		FLinearColor(0.12f, 0.92f, 0.95f),
		24000.0f,
		2800.0f);
}

void AHoeAshwoodAtmosphere::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeAshwoodAtmosphere, bBuildSubzoneLandmarks);
}

AHoeAshwoodAtmosphere* AHoeAshwoodAtmosphere::GetOrSpawn(UWorld* World, const FTransform& Transform, bool bWithLandmarks)
{
	if (!World)
	{
		return nullptr;
	}

	if (AHoeAshwoodAtmosphere* Existing = Cast<AHoeAshwoodAtmosphere>(
			UGameplayStatics::GetActorOfClass(World, AHoeAshwoodAtmosphere::StaticClass())))
	{
		if (bWithLandmarks && !Existing->bBuildSubzoneLandmarks && Existing->HasAuthority())
		{
			Existing->SetActorTransform(Transform);
			Existing->bBuildSubzoneLandmarks = true;
			Existing->RebuildBiomeLandmarks();
		}
		return Existing;
	}

	if (World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}

	AHoeAshwoodAtmosphere* Spawned = World->SpawnActorDeferred<AHoeAshwoodAtmosphere>(
		AHoeAshwoodAtmosphere::StaticClass(),
		Transform,
		nullptr,
		nullptr,
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Spawned)
	{
		Spawned->SetFlags(RF_Transient);
		Spawned->SetBuildSubzoneLandmarks(bWithLandmarks);
		Spawned->FinishSpawning(Transform);
	}
	return Spawned;
}

void AHoeAshwoodAtmosphere::RefreshWorldAtmosphere(UWorld* World)
{
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	EHoeResonanceState State = EHoeResonanceState::Calm;
	if (const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
			UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
	{
		State = Director->GetState();
	}

	for (TActorIterator<AHoeAshwoodAtmosphere> It(World); It; ++It)
	{
		if (AHoeAshwoodAtmosphere* Atmo = *It)
		{
			Atmo->ApplyResonancePhase(State);
		}
	}
}

void AHoeAshwoodAtmosphere::BeginPlay()
{
	Super::BeginPlay();

	if (GetWorld() && GetWorld()->GetNetMode() != NM_DedicatedServer)
	{
		FHoePaletteHelper::ApplySwatch(TimberISM, EHoePaletteSwatch::TarredTimber);
		FHoePaletteHelper::ApplySwatch(LarchFoliageISM, EHoePaletteSwatch::AshwoodLarchFoliage);
		FHoePaletteHelper::ApplySwatch(FieldstoneISM, EHoePaletteSwatch::Fieldstone);
		FHoePaletteHelper::ApplySwatch(KilnBrickISM, EHoePaletteSwatch::KilnBrick);
		FHoePaletteHelper::ApplySwatch(ShrineMetalISM, EHoePaletteSwatch::ShrineBlackMetal);
		FHoePaletteHelper::ApplySwatch(LakeWaterISM, EHoePaletteSwatch::ShrineLakeWater);
		FHoePaletteHelper::ApplySwatch(WarmEmberISM, EHoePaletteSwatch::WarmLanternGlow);
		FHoePaletteHelper::ApplySwatch(ColdVeinISM, EHoePaletteSwatch::ColdVeinPulse);

		if (bBuildSubzoneLandmarks)
		{
			RebuildBiomeLandmarks();
		}

		RefreshWorldAtmosphere(GetWorld());
		if (UHoeCombatSettings::Get().bEnableAshwoodAtmosphere)
		{
			FindSky();
			SetActorTickEnabled(true);
		}
	}
}

void AHoeAshwoodAtmosphere::OnRep_BuildLandmarks()
{
	if (bBuildSubzoneLandmarks)
	{
		RebuildBiomeLandmarks();
	}
}

void AHoeAshwoodAtmosphere::ApplyResonancePhase(EHoeResonanceState State)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	const bool bEnabled = UHoeCombatSettings::Get().bEnableAshwoodAtmosphere;
	if (!bEnabled)
	{
		if (FallbackFogComp)
		{
			FallbackFogComp->SetVisibility(false);
		}
		if (PostProcessComp)
		{
			PostProcessComp->bEnabled = false;
		}
		return;
	}

	// Параметры фаз по канону docs/03 §5, §8, §10 и профилю активного биома docs/06 §2 / docs/13 §5:
	const EHoeBiomeId ActiveBiome = AHoeBiomeManager::FindActiveBiome(World);
	const AHoeDistrictMap* Here = Region.Get();
	const FHoeBiomeProfile& BiomeProf = FHoeBiomeLibrary::GetProfile(Here && Here->bOwnClimate ? Here->Climate : ActiveBiome);
	const FHoeStationSkinPalette Skin = FHoeBiomeLibrary::GetStationSkin(ActiveBiome);
	FHoePaletteHelper::ApplySwatch(LarchFoliageISM, Skin.FoliageAccentSwatch);

	float TargetFogDensity = BiomeProf.CalmFogDensity;
	float TargetFogFalloff = 0.16f;
	FLinearColor TargetFogColor = BiomeProf.CalmFogColor;
	float TargetChromaticFringe = 0.0f;                      // Хроматика строго 0 вне Яви (docs/03 §10)
	float TargetVignette = 0.36f;
	FLinearColor TargetSceneTint = BiomeProf.CalmSceneTint;

	if (State == EHoeResonanceState::Alarm)
	{
		TargetFogDensity = FMath::Max(0.024f, BiomeProf.CalmFogDensity * 1.65f);
		TargetFogFalloff = 0.12f;
		TargetFogColor = BiomeProf.AlarmFogColor;
		TargetChromaticFringe = 0.0f;
		TargetVignette = 0.48f;
		TargetSceneTint = FLinearColor(0.98f, 0.95f, 0.92f, 1.0f);
	}
	else if (State == EHoeResonanceState::Manifest)
	{
		TargetFogDensity = 0.046f;
		TargetFogFalloff = 0.09f;
		TargetFogColor = FLinearColor(0.032f, 0.175f, 0.215f, 1.0f); // «Звенящий туман» холодного тона Жилы
		TargetChromaticFringe = 1.85f;                               // Канон docs/03 §10: хроматика только в Яви!
		TargetVignette = 0.62f;
		TargetSceneTint = FLinearColor(0.90f, 1.02f, 1.05f, 1.0f);
	}

	WantedLook.FogColor = TargetFogColor;
	WantedLook.Tint = TargetSceneTint;
	WantedLook.FogDensity = TargetFogDensity;
	WantedLook.FogFalloff = TargetFogFalloff;
	WantedLook.Fringe = TargetChromaticFringe;
	WantedLook.Vignette = TargetVignette;
	if (!bLookKnown)
	{
		bLookKnown = true;
		Look = WantedLook;
	}

	// Туман карты ведём мы, запасной горит, только если своего у карты нет.
	MapFogs.Reset();
	for (TObjectIterator<UExponentialHeightFogComponent> It; It; ++It)
	{
		if (*It != FallbackFogComp && It->GetWorld() == World && !It->HasAnyFlags(RF_ClassDefaultObject))
		{
			MapFogs.Add(*It);
		}
	}
	if (FallbackFogComp)
	{
		FallbackFogComp->SetVisibility(MapFogs.IsEmpty());
		if (MapFogs.IsEmpty())
		{
			MapFogs.Add(FallbackFogComp);
		}
	}
	ApplyLook();

	if (ShrineShardColdLight && bLandmarksBuilt)
	{
		ShrineShardColdLight->SetIntensity(State == EHoeResonanceState::Manifest ? 42000.0f : 22000.0f);
	}
}

void AHoeAshwoodAtmosphere::ApplyLook()
{
	// Ночью туман тёмный и синий, но Явь всё равно светится холодным.
	const FLinearColor NightFog = FMath::Lerp(FLinearColor(0.10f, 0.17f, 0.34f), FLinearColor(0.30f, 0.34f, 0.40f), FMath::Clamp(Look.Fringe, 0.0f, 1.0f));
	const FLinearColor FogColor = Look.FogColor * FMath::Lerp(NightFog, FLinearColor::White, Daylight);
	for (const TWeakObjectPtr<UExponentialHeightFogComponent>& Weak : MapFogs)
	{
		if (UExponentialHeightFogComponent* Fog = Weak.Get())
		{
			Fog->SetFogDensity(Look.FogDensity);
			Fog->SetFogHeightFalloff(Look.FogFalloff);
			Fog->SetFogInscatteringColor(FogColor);
		}
	}
	if (PostProcessComp)
	{
		PostProcessComp->bEnabled = true;
		FPostProcessSettings& PP = PostProcessComp->Settings;
		PP.bOverride_SceneFringeIntensity = true;
		PP.SceneFringeIntensity = Look.Fringe;
		PP.bOverride_VignetteIntensity = true;
		PP.VignetteIntensity = Look.Vignette;
		PP.bOverride_SceneColorTint = true;
		PP.SceneColorTint = Look.Tint * FMath::Lerp(FLinearColor(0.86f, 0.95f, 1.12f), FLinearColor::White, Daylight);
	}
}

void AHoeAshwoodAtmosphere::FindSky()
{
	UWorld* World = GetWorld();
	const auto IsOfMap = [this, World](const UActorComponent* Component)
	{
		return Component->GetWorld() == World && Component->GetOwner() != this && !Component->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject);
	};
	for (TObjectIterator<UDirectionalLightComponent> It; It && !Sun.IsValid(); ++It)
	{
		if (IsOfMap(*It))
		{
			Sun = *It;
			It->SetMobility(EComponentMobility::Movable);
		}
	}
	for (TObjectIterator<USkyLightComponent> It; It && !SkyLight.IsValid(); ++It)
	{
		if (IsOfMap(*It))
		{
			SkyLight = *It;
			MapSkyLightIntensity = It->Intensity;
			MapSkyLightColor = It->GetLightColor();
		}
	}
	for (TObjectIterator<USkyAtmosphereComponent> It; It && !SkyAir.IsValid(); ++It)
	{
		if (IsOfMap(*It))
		{
			SkyAir = *It;
		}
	}

	// Порядок рисования: звёзды, дальняя половина кольца, Мельница, ближняя половина.
	static const TCHAR* const Names[] = { TEXT("SM_Sky_Stars"), TEXT("SM_Sky_RingBack"), TEXT("SM_Sky_Moon"), TEXT("SM_Sky_RingFront") };
	TArray<const UStaticMesh*> Models;
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Names); ++Index)
	{
		UStaticMesh* Model = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/HOE/Art/Environment/Province/Meshes/%s.%s"), Names[Index], Names[Index]));
		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(this);
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetUsingAbsoluteLocation(true);
		Mesh->SetUsingAbsoluteRotation(true);
		Mesh->SetUsingAbsoluteScale(true);
		Mesh->SetupAttachment(RootComponent);
		Mesh->SetStaticMesh(Model);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetCastShadow(false);
		Mesh->bAffectDynamicIndirectLighting = false;
		Mesh->bAffectDistanceFieldLighting = false;
		Mesh->SetVisibleInRayTracing(false);
		Mesh->SetCanEverAffectNavigation(false);
		Mesh->SetTranslucentSortPriority(-31 + Index);
		Mesh->RegisterComponent();
		SkyMeshes.Add(Mesh);
		SkyMaterials.Add(Model ? Mesh->CreateDynamicMaterialInstance(0) : nullptr);
		Models.Add(Model);
	}
	// На карте Пепельного бора Мельница стояла неподвижно.
	for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
	{
		const UStaticMesh* Model = It->GetStaticMeshComponent()->GetStaticMesh();
		if (Model && Models.Contains(Model))
		{
			It->SetActorHiddenInGame(true);
		}
	}
}

void AHoeAshwoodAtmosphere::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!UHoeCombatSettings::Get().bEnableAshwoodAtmosphere)
	{
		return;
	}
	const APlayerController* Viewer = GetWorld()->GetFirstPlayerController();
	if (Viewer && Viewer->PlayerCameraManager)
	{
		const AHoeDistrictMap* Here = AHoeDistrictMap::Find(GetWorld(), Viewer->PlayerCameraManager->GetCameraLocation());
		if (Here != Region.Get())
		{
			Region = Here;
			RefreshWorldAtmosphere(GetWorld());
		}
	}
	// Фаза Резонанса и туман другого края проступают за несколько секунд.
	const float Alpha = 1.0f - FMath::Exp(-DeltaSeconds / 3.0f);
	Look.FogColor = FMath::Lerp(Look.FogColor, WantedLook.FogColor, Alpha);
	Look.Tint = FMath::Lerp(Look.Tint, WantedLook.Tint, Alpha);
	Look.FogDensity = FMath::Lerp(Look.FogDensity, WantedLook.FogDensity, Alpha);
	Look.FogFalloff = FMath::Lerp(Look.FogFalloff, WantedLook.FogFalloff, Alpha);
	Look.Fringe = FMath::Abs(Look.Fringe - WantedLook.Fringe) < 0.02f ? WantedLook.Fringe : FMath::Lerp(Look.Fringe, WantedLook.Fringe, Alpha);
	Look.Vignette = FMath::Lerp(Look.Vignette, WantedLook.Vignette, Alpha);
	UpdateSky();
	ApplyLook();
}

void AHoeAshwoodAtmosphere::UpdateSky()
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (!Clock)
	{
		return;
	}
	constexpr double NoonElevation = 52.0;
	constexpr double SunStep = 0.04;
	const double Days = Clock->GetWorldDays();
	const double Angle = Clock->GetSunAngle();
	const double Turn = FMath::DegreesToRadians(Angle);
	const double Tilt = FMath::DegreesToRadians(NoonElevation);
	// +X восток, +Y юг: солнце встаёт на востоке и в полдень стоит на юге.
	const FVector ToSun(FMath::Cos(Turn), FMath::Sin(Turn) * FMath::Cos(Tilt), FMath::Sin(Turn) * FMath::Sin(Tilt));
	const double Elevation = FMath::RadiansToDegrees(FMath::Asin(ToSun.Z));
	Daylight = static_cast<float>(FMath::SmoothStep(-11.0, 6.0, Elevation));
	const float Night = 1.0f - Daylight;
	const float High = static_cast<float>(FMath::SmoothStep(12.0, 42.0, Elevation));

	// Мельница висит над северо-востоком и за сутки чуть качается, поэтому видна и днём.
	const double Sway = UE_DOUBLE_TWO_PI * FMath::Frac(Days);
	const FVector ToMoon = FRotator(21.0 + 5.0 * FMath::Cos(Sway), -35.0 + 30.0 * FMath::Sin(Sway), 0.0).Vector();
	const double ToTide = FMath::Abs(FMath::Fmod(Days + 0.5, static_cast<double>(AHoeWorldClock::DaysInMill)) - 0.5);
	const float Tide = static_cast<float>(1.0 - FMath::SmoothStep(0.25, 1.0, ToTide));

	// Солнце двигаем шагами: каждый сдвиг пересчитывает тени всей карты.
	if (FMath::Abs(Angle - ShownSunAngle) >= SunStep)
	{
		ShownSunAngle = Angle;
		if (UDirectionalLightComponent* Light = Sun.Get())
		{
			const float Power = static_cast<float>(FMath::SmoothStep(-13.0, -1.0, Elevation));
			Light->SetVisibility(Power > 0.0f);
			Light->SetCastShadows(Elevation > -1.0);
			Light->SetWorldRotation((-ToSun).Rotation());
			Light->SetIntensity(FMath::Lerp(7.5f, 5.6f, High) * Power);
			Light->SetLightColor(FMath::Lerp(FLinearColor(1.0f, 0.60f, 0.33f), FLinearColor(1.0f, 0.82f, 0.62f), High));
		}
		const float MoonPower = Night * Night;
		MoonLight->SetVisibility(Sun.IsValid() && MoonPower > 0.01f);
		MoonLight->SetWorldRotation((-ToMoon).Rotation());
		MoonLight->SetIntensity((0.9f + 0.5f * Tide) * MoonPower);
		MoonLight->SetLightColor(FMath::Lerp(FLinearColor(0.50f, 0.66f, 1.0f), FLinearColor(1.0f, 0.80f, 0.58f), Tide * 0.7f));
		if (USkyLightComponent* Light = SkyLight.Get())
		{
			Light->SetIntensity(MapSkyLightIntensity * FMath::Lerp(1.0f, 0.7f, High));
			Light->SetLightColor(FMath::Lerp(FLinearColor(0.62f, 0.76f, 1.0f), MapSkyLightColor, Daylight));
		}
		if (USkyAtmosphereComponent* Air = SkyAir.Get())
		{
			Air->SetSkyLuminanceFactor(FMath::Lerp(FLinearColor(0.36f, 0.30f, 0.27f), FLinearColor::White, Daylight));
		}
	}

	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player || !Player->PlayerCameraManager || SkyMeshes.Num() != 4)
	{
		return;
	}
	// Модели построены для взгляда с азимутом 12 и высотой 25 градусов (build_province_landmarks.py).
	constexpr double SkyDistance = 3.0e7;
	const FVector Eye = Player->PlayerCameraManager->GetCameraLocation();
	const FQuat Built = FRotationMatrix::MakeFromXZ(FRotator(25.0, 12.0, 0.0).Vector(), FVector::UpVector).ToQuat();
	const FQuat Wanted = FRotationMatrix::MakeFromXZ(ToMoon, FVector::UpVector).ToQuat();
	const FTransform MoonAt(Wanted * Built.Inverse(), Eye + ToMoon * SkyDistance, FVector(0.8 + 0.35 * Tide));
	const FLinearColor MoonColor = FMath::Lerp(FMath::Lerp(FLinearColor(0.80f, 0.88f, 1.0f), FLinearColor(1.0f, 0.60f, 0.32f), Tide), FLinearColor(0.86f, 0.93f, 1.0f), Daylight * (1.0f - Tide));
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const bool bStars = Index == 0;
		UStaticMeshComponent* Mesh = SkyMeshes[Index];
		const float Fade = bStars ? Night * Night : 1.0f;
		Mesh->SetVisibility(Fade > 0.01f);
		Mesh->SetWorldTransform(bStars ? FTransform(FRotator(0.0, 360.0 * FMath::Frac(Days), 0.0), Eye) : MoonAt);
		if (UMaterialInstanceDynamic* Material = SkyMaterials[Index])
		{
			static const FName ColorName(TEXT("Color"));
			static const FName GlowName(TEXT("Glow"));
			static const FName SolidName(TEXT("Solid"));
			static const FName FadeName(TEXT("Fade"));
			Material->SetVectorParameterValue(ColorName, bStars ? FLinearColor(0.86f, 0.92f, 1.0f) : MoonColor);
			Material->SetScalarParameterValue(GlowName, bStars ? 1.6f * Fade : FMath::Lerp(0.55f, 0.75f, Daylight));
			// Днём сквозь тёмные места видно небо.
			Material->SetScalarParameterValue(SolidName, Night);
			Material->SetScalarParameterValue(FadeName, bStars ? Fade : FMath::Lerp(1.0f, 0.5f, Daylight));
		}
	}
}

void AHoeAshwoodAtmosphere::RebuildBiomeLandmarks()
{
	if (bLandmarksBuilt || !GetWorld() || GetWorld()->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	bLandmarksBuilt = true;

	// -------------------------------------------------------------------------
	// 1. Подзона 1: «Лес Осколков» (внешняя дуга от рельсов +2800, +1400; docs/13 §6)
	//    Лиственницы 22–34 м с ржаво-оранжевой неопадающей хвоей + вросшие кольца Жилы у корней.
	// -------------------------------------------------------------------------
	struct FLarchSpec
	{
		FVector2D Pos;
		float HeightMeters;
		float Yaw;
	};
	static const FLarchSpec Larches[] =
	{
		{ FVector2D(3650.0f,  750.0f), 26.0f,  15.0f },
		{ FVector2D(4050.0f, 1080.0f), 32.0f,  48.0f },
		{ FVector2D(3720.0f, 1480.0f), 28.0f, 112.0f },
		{ FVector2D(4280.0f, 1560.0f), 34.0f, 165.0f },
		{ FVector2D(3880.0f, 1960.0f), 25.0f, 220.0f },
		{ FVector2D(4450.0f, 2120.0f), 30.0f, 275.0f },
		{ FVector2D(3550.0f, 2380.0f), 24.0f, 310.0f }
	};

	const FVector WoodsOffset = AHoeStationHub::GetSubzoneOffset(1);
	for (int32 Idx = 0; Idx < UE_ARRAY_COUNT(Larches); ++Idx)
	{
		FLarchSpec T = Larches[Idx];
		T.Pos += FVector2D(WoodsOffset);
		const float TrunkHeightCm = T.HeightMeters * 100.0f;
		const float TrunkRadiusScale = 0.55f + (T.HeightMeters - 22.0f) * 0.025f;

		const bool bLarchModel = FHoeArtKit::Dress(this, RootComponent, TEXT("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Larch_A"),
			FTransform(FRotator(0.0f, T.Yaw, 0.0f), FVector(T.Pos.X, T.Pos.Y, 0.0f), FVector(T.HeightMeters / 29.0f)), {}) != nullptr;

		if (!bLarchModel)
		{
			// Ствол лиственницы (Cylinder 100x100x100 см).
			TimberISM->AddInstance(FTransform(
				FRotator(0.0f, T.Yaw, 0.0f),
				FVector(T.Pos.X, T.Pos.Y, TrunkHeightCm * 0.5f),
				FVector(TrunkRadiusScale, TrunkRadiusScale, TrunkHeightCm / 100.0f)));

			// Три яруса неопадающей ржаво-оранжевой хвои (Cone 100x100x100 см).
			for (int32 Tier = 0; Tier < 3; ++Tier)
			{
				const float TierAlpha = static_cast<float>(Tier) / 2.0f;
				const float CrownZ = TrunkHeightCm * (0.52f + TierAlpha * 0.34f);
				const float CrownXY = (6.8f - TierAlpha * 2.4f) * (T.HeightMeters / 28.0f);
				const float CrownH = (7.5f - TierAlpha * 1.6f) * (T.HeightMeters / 28.0f);
				LarchFoliageISM->AddInstance(FTransform(
					FRotator(0.0f, T.Yaw + Tier * 37.0f, 0.0f),
					FVector(T.Pos.X, T.Pos.Y, CrownZ),
					FVector(CrownXY, CrownXY, CrownH)));
			}

		}

		// Вросшие кольца Жилы с циан-пульсом на части стволов (docs/13 §4, §6).
		if (Idx % 2 == 0)
		{
			ColdVeinISM->AddInstance(FTransform(
				FRotator::ZeroRotator,
				FVector(T.Pos.X, T.Pos.Y, 135.0f),
				FVector(TrunkRadiusScale * 1.45f, TrunkRadiusScale * 1.45f, 0.28f)));
		}
	}

	// Осколок-выход среди корней Леса Осколков.
	ShrineMetalISM->AddInstance(FTransform(
		FRotator(12.0f, 35.0f, -8.0f),
		WoodsOffset + FVector(3920.0f, 1320.0f, 260.0f),
		FVector(2.20f, 2.20f, 5.40f)));
	ColdVeinISM->AddInstance(FTransform(
		FRotator::ZeroRotator,
		WoodsOffset + FVector(3920.0f, 1320.0f, 180.0f),
		FVector(1.35f, 1.35f, 1.35f)));

	// -------------------------------------------------------------------------
	// 2. Подзона 2: «Смолокуренная вырубка» (внешняя дуга от +2800, +3800; docs/13 §6)
	//    Кирпичные смолокуренные печи, закопчённые трубы, штабеля тёса и тёплый горн.
	// -------------------------------------------------------------------------
	const FVector KilnBase = AHoeStationHub::GetSubzoneOffset(2) + FVector(3820.0f, 3920.0f, 0.0f);
	FieldstoneISM->AddInstance(FTransform(
		FRotator(0.0f, -25.0f, 0.0f),
		KilnBase + FVector(0.0f, 0.0f, 22.0f),
		FVector(9.50f, 7.20f, 0.44f)));

	for (int32 k = 0; k < 3; ++k)
	{
		const FVector Offset(-240.0f + k * 240.0f, (k % 2 == 0) ? -70.0f : 65.0f, 0.0f);
		if (FHoeArtKit::Dress(this, RootComponent, TEXT("SM_Kit_TarKiln"), FTransform(KilnBase + Offset), {}))
		{
			continue;
		}
		// Купол смолокуренного котла (кирпич-жжёнка).
		KilnBrickISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			KilnBase + Offset + FVector(0.0f, 0.0f, 145.0f),
			FVector(2.10f, 2.10f, 2.50f)));
		// Высокая вытяжная труба смолокурни (9.5–11.5 м).
		TimberISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			KilnBase + Offset + FVector(0.0f, 35.0f, 540.0f + k * 60.0f),
			FVector(0.42f, 0.42f, 9.20f + k * 1.1f)));
		// Угольное устье топки (тёплый янтарный жар).
		WarmEmberISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			KilnBase + Offset + FVector(-95.0f, 0.0f, 85.0f),
			FVector(0.65f, 0.65f, 0.55f)));
	}

	// Штабеля поваленных брёвен на вырубке.
	for (int32 LogIdx = 0; LogIdx < 5; ++LogIdx)
	{
		TimberISM->AddInstance(FTransform(
			FRotator(90.0f, 20.0f, 0.0f),
			KilnBase + FVector(-340.0f, 380.0f + LogIdx * 48.0f, 55.0f + (LogIdx % 2) * 38.0f),
			FVector(0.44f, 0.44f, 4.60f)));
	}

	// -------------------------------------------------------------------------
	// 3. Подзона 3: «Капище-озеро» (за северной дугой -900, +4400; ref-01, docs/13 §6, §13)
	//    Тёмное водное зеркало, кольцо из 5 обетных огней («Покой») и 46-метровый шпиль-реликварий.
	// -------------------------------------------------------------------------
	const FVector LakeCenter = AHoeStationHub::GetSubzoneOffset(3) + FVector(-950.0f, 5850.0f, 4.0f);
	LakeWaterISM->AddInstance(FTransform(
		FRotator::ZeroRotator,
		LakeCenter,
		FVector(22.0f, 16.0f, 0.08f)));

	// Дуга обетных огней-молелен вдоль берега воды (тёплый свет Синода против холодного Осколка).
	for (int32 PylonIdx = 0; PylonIdx < 5; ++PylonIdx)
	{
		const float AngleRad = FMath::DegreesToRadians(-148.0f + PylonIdx * 29.0f);
		const FVector PylonPos = LakeCenter + FVector(FMath::Cos(AngleRad) * 760.0f, FMath::Sin(AngleRad) * 640.0f, 0.0f);
		FieldstoneISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			PylonPos + FVector(0.0f, 0.0f, 130.0f),
			FVector(0.58f, 0.58f, 2.60f)));
		WarmEmberISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			PylonPos + FVector(0.0f, 0.0f, 278.0f),
			FVector(0.55f, 0.55f, 0.65f)));
	}

	// Готический шпиль-реликварий (каменный низ -> «выросший» чёрный металл вершины + огонь в сердце; модель 78 м, запасной вариант из примитивов 46 м).
	const FVector SpireOrigin = AHoeStationHub::GetSubzoneOffset(3) + FVector(-950.0f, 6550.0f, 0.0f);
	UStaticMeshComponent* SpireKit = FHoeArtKit::Dress(this, RootComponent, TEXT("SM_Kit_ShrineSpire"), FTransform(SpireOrigin), {});
	if (SpireKit)
	{
		SpireKit->SetCollisionProfileName(TEXT("BlockAll"));
	}
	else
	{
		FieldstoneISM->AddInstance(FTransform(
			FRotator(0.0f, 18.0f, 0.0f),
			SpireOrigin + FVector(0.0f, 0.0f, 420.0f),
			FVector(7.40f, 7.40f, 8.40f)));
		FieldstoneISM->AddInstance(FTransform(
			FRotator(0.0f, 63.0f, 0.0f),
			SpireOrigin + FVector(0.0f, 0.0f, 1080.0f),
			FVector(4.80f, 4.80f, 6.20f)));
		ShrineMetalISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			SpireOrigin + FVector(0.0f, 0.0f, 2950.0f),
			FVector(5.20f, 5.20f, 33.0f)));
		// 4 боковых контрфорса-иглы вокруг шпиля.
		for (int32 Rib = 0; Rib < 4; ++Rib)
		{
			const float RibRad = FMath::DegreesToRadians(Rib * 90.0f + 45.0f);
			ShrineMetalISM->AddInstance(FTransform(
				FRotator(0.0f, Rib * 90.0f, 0.0f),
				SpireOrigin + FVector(FMath::Cos(RibRad) * 340.0f, FMath::Sin(RibRad) * 340.0f, 1650.0f),
				FVector(1.85f, 1.85f, 18.0f)));
		}
		ColdVeinISM->AddInstance(FTransform(
			FRotator::ZeroRotator,
			SpireOrigin + FVector(0.0f, 0.0f, 2450.0f),
			FVector(2.80f, 2.80f, 4.20f)));
	}

	if (KilnHearthLight)
	{
		KilnHearthLight->SetVisibility(true);
	}
	if (ShrineVotiveLight)
	{
		ShrineVotiveLight->SetVisibility(true);
	}
	if (ShrineShardColdLight)
	{
		ShrineShardColdLight->SetVisibility(true);
	}

	UE_LOG(LogHoeAtmosphere, Log,
		TEXT("[HOE] Ландмарки «Пепельного бора» построены (ISM): лиственницы=%d, смолокурни=3, Капище-шпиль"),
		UE_ARRAY_COUNT(Larches));
}
