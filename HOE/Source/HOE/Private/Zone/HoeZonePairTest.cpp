#include "Zone/HoeZonePairTest.h"
#include "Zone/HoeZoneVolume.h"
#include "Zone/HoeZoneVolumeBeta.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeZonePair, Log, All);

AHoeZonePairTest::AHoeZonePairTest()
{
	PrimaryActorTick.bCanEverTick = false;

	// Root обязателен для реплицируемого актора (IsNetRelevantFor).
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeZonePairTest::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: спавн пары зон — только на сервере.
	if (!HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
	const float Gap = UHoeCombatSettings::Get().ZoneGapCm;

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	AHoeZoneVolume* Alpha = World->SpawnActor<AHoeZoneVolume>(GetActorLocation(), FRotator::ZeroRotator, Params);
	AHoeZoneVolume* Beta = World->SpawnActor<AHoeZoneVolumeBeta>(GetActorLocation() + Forward * Gap, FRotator::ZeroRotator, Params);

	UE_LOG(LogHoeZonePair, Log, TEXT("[HOE] Пара зон готова: %s @ %s, %s @ %s (зазор %.0f см) — пройди из одной в другую"),
		Alpha ? *Alpha->GetZoneName().ToString() : TEXT("?"), *GetActorLocation().ToString(),
		Beta ? *Beta->GetZoneName().ToString() : TEXT("?"), *(GetActorLocation() + Forward * Gap).ToString(), Gap);
}
