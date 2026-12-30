#include "Visual/HoeAshwoodAtmosphere.h"
#include "Visual/HoeLocalWeather.h"
#include "Settings/HoeCombatSettings.h"
#include "Visual/HoeArtKit.h"
#include "World/HoeBiomeManager.h"
#include "World/HoeDistrictMap.h"
#include "World/HoeWorldClock.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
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
}

AHoeAshwoodAtmosphere* AHoeAshwoodAtmosphere::GetOrSpawn(UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}

	if (AHoeAshwoodAtmosphere* Existing = Cast<AHoeAshwoodAtmosphere>(
			UGameplayStatics::GetActorOfClass(World, AHoeAshwoodAtmosphere::StaticClass())))
	{
		return Existing;
	}

	if (World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	return World->SpawnActor<AHoeAshwoodAtmosphere>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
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
		RefreshWorldAtmosphere(GetWorld());
		if (UHoeCombatSettings::Get().bEnableAshwoodAtmosphere)
		{
			FindSky();
			SetActorTickEnabled(true);
		}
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
	const FHoeBiomeProfile& BiomeProf = FHoeBiomeLibrary::GetProfile(RegionClimate.Get(ActiveBiome));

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
}

void AHoeAshwoodAtmosphere::ApplyLook()
{
	const HoeLocalWeather::FState& Weather = HoeLocalWeather::Get(GetWorld());
	// Ночью туман тёмный и синий, но Явь всё равно светится холодным.
	const FLinearColor NightFog = FMath::Lerp(FLinearColor(0.10f, 0.17f, 0.34f), FLinearColor(0.30f, 0.34f, 0.40f), FMath::Clamp(Look.Fringe, 0.0f, 1.0f));
	const FLinearColor FogColor = Look.FogColor * FMath::Lerp(NightFog, FLinearColor::White, Daylight);
	for (const TWeakObjectPtr<UExponentialHeightFogComponent>& Weak : MapFogs)
	{
		if (UExponentialHeightFogComponent* Fog = Weak.Get())
		{
			Fog->SetFogDensity(Look.FogDensity + Weather.Fog);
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
		PP.SceneColorTint = Look.Tint * FMath::Lerp(FLinearColor(0.86f, 0.95f, 1.12f), FLinearColor::White, Daylight)
			* FMath::Lerp(FLinearColor::White, FLinearColor(.79f,.89f,1.f), Weather.Cover);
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
	APlayerController* Viewer = GetWorld()->GetFirstPlayerController();
	if (Viewer && Viewer->PlayerCameraManager)
	{
		HoeLocalWeather::Advance(this, Viewer, DeltaSeconds, Look.Fringe);
		// Лист и район ищем раз в полсекунды: районов много, а климат меняется только на границе провинции.
		ClimateCheck -= DeltaSeconds;
		if (ClimateCheck <= 0.0f)
		{
			ClimateCheck = 0.5f;
			const FVector Camera = Viewer->PlayerCameraManager->GetCameraLocation();
			const AHoeDistrictMap* Here = AHoeDistrictMap::Find(GetWorld(), Camera);
			TOptional<EHoeBiomeId> Climate;
			if (Here)
			{
				constexpr EHoeBiomeId None = static_cast<EHoeBiomeId>(255);
				const EHoeBiomeId Found = Here->GetClimateAt(Camera, None);
				Climate = Found == None ? TOptional<EHoeBiomeId>() : TOptional<EHoeBiomeId>(Found);
			}
			if (Here != Region.Get() || Climate != RegionClimate)
			{
				Region = Here;
				RegionClimate = Climate;
				RefreshWorldAtmosphere(GetWorld());
			}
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
	HoeLocalWeather::FState& Weather = HoeLocalWeather::Get(GetWorld());
	if (FMath::Abs(Angle - ShownSunAngle) >= SunStep || FMath::Abs(Weather.LastGain - Weather.SunGain) >= .012f)
	{
		Weather.LastGain = Weather.SunGain;
		ShownSunAngle = Angle;
		if (UDirectionalLightComponent* Light = Sun.Get())
		{
			const float Power = static_cast<float>(FMath::SmoothStep(-13.0, -1.0, Elevation));
			Light->SetVisibility(Power > 0.0f);
			Light->SetCastShadows(Elevation > -1.0);
			Light->SetWorldRotation((-ToSun).Rotation());
			Light->SetIntensity(FMath::Lerp(7.5f, 5.6f, High) * Power * Weather.SunGain);
			Light->SetLightColor(FMath::Lerp(FLinearColor(1.0f, 0.60f, 0.33f), FLinearColor(1.0f, 0.82f, 0.62f), High));
		}
		const float MoonPower = Night * Night;
		MoonLight->SetVisibility(Sun.IsValid() && MoonPower > 0.01f);
		MoonLight->SetWorldRotation((-ToMoon).Rotation());
		MoonLight->SetIntensity((0.9f + 0.5f * Tide) * MoonPower * (1.f - .58f * Weather.Cover));
		MoonLight->SetLightColor(FMath::Lerp(FLinearColor(0.50f, 0.66f, 1.0f), FLinearColor(1.0f, 0.80f, 0.58f), Tide * 0.7f));
		if (USkyLightComponent* Light = SkyLight.Get())
		{
			Light->SetIntensity(MapSkyLightIntensity * FMath::Lerp(1.0f, 0.7f, High) * (1.f - .22f * Weather.Cover));
			Light->SetLightColor(FMath::Lerp(FLinearColor(0.62f, 0.76f, 1.0f), MapSkyLightColor, Daylight));
		}
		if (USkyAtmosphereComponent* Air = SkyAir.Get())
		{
			Air->SetSkyLuminanceFactor(FMath::Lerp(FLinearColor(0.36f, 0.30f, 0.27f), FLinearColor::White, Daylight) * (1.f - .48f * Weather.Cover));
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
		const float Fade = bStars ? Night * Night * (1.f - Weather.Cover) : 1.0f;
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
