#include "Zone/HoeBotSwarm.h"
#include "Zone/HoeZoneBot.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeSwarm, Log, All);

AHoeBotSwarm::AHoeBotSwarm()
{
	PrimaryActorTick.bCanEverTick = false;

	// Root обязателен для реплицируемого актора (IsNetRelevantFor).
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeBotSwarm::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: спавн роя — только на сервере.
	if (!HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	int32 Count = SpawnCountOverride > 0
		? SpawnCountOverride
		: FMath::Max(UHoeCombatSettings::Get().ZoneBotCount, 1);
	Count = FMath::Min(Count, UHoeCombatSettings::Get().StressMaxBots);

	for (int32 i = 0; i < Count; ++i)
	{
		// Детерминированный разброс кругом (радиус 300..2000 см) — боты накрывают обе зоны.
		const float Angle = static_cast<float>(i) * UE_TWO_PI / static_cast<float>(Count);
		const float Radius = 300.0f + FMath::Fmod(static_cast<float>(i) * 173.0f, 1700.0f);
		const FVector Location = GetActorLocation() + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0f) * Radius;

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;

		AHoeZoneBot* Bot = World->SpawnActor<AHoeZoneBot>(Location, FRotator::ZeroRotator, Params);
		if (Bot)
		{
			SpawnedBots.Add(Bot);
		}
	}

	UE_LOG(LogHoeSwarm, Log, TEXT("[HOE] Рой ботов заспавнен: %d (цель замера — stat fps на сервере)"), SpawnedBots.Num());
}

void AHoeBotSwarm::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Сервер: убрать ботов роя (клиент их не спавнил — боты реплицируются).
	for (const TWeakObjectPtr<AHoeZoneBot>& Entry : SpawnedBots)
	{
		if (AHoeZoneBot* Bot = Entry.Get())
		{
			Bot->Destroy();
		}
	}
	SpawnedBots.Empty();

	Super::EndPlay(EndPlayReason);
}
