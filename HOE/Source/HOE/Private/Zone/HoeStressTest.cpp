#include "Zone/HoeStressTest.h"
#include "Zone/HoeBotSwarm.h"
#include "Zone/HoeZonePairTest.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeStress, Log, All);

AHoeStressTest::AHoeStressTest()
{
	PrimaryActorTick.bCanEverTick = false;

	// Сеть: стресс-конфигурация ставится сервером.
	bReplicates = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
}

void AHoeStressTest::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: спавн нагрузки — только на сервере.
	if (!HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const int32 BotCount = FMath::Min(
		FMath::Max(S.ZoneBotCount, 1) * FMath::Max(S.StressBotMultiplier, 1),
		FMath::Max(S.StressMaxBots, 1));

	// Пара зон как структура рукопожатия зон (пройди между ними под нагрузкой).
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	World->SpawnActor<AHoeZonePairTest>(GetActorLocation(), GetActorRotation(), Params);

	// Рой с переопределённым размером — в центр зазора, чтобы боты накрыли обе зоны.
	// ВАЖНО (профиль #4/#5): обычный SpawnActor выполняет BeginPlay роя синхронно,
	// ДО SetSpawnCountOverride — рой заспавнил бы ZoneBotCount (100) вместо BotCount.
	// SpawnActorDeferred (5.8: UWorld::SpawnActorDeferred + FinishSpawning) даёт окно
	// для setup до BeginPlay.
	const FTransform SwarmTransform(FRotator::ZeroRotator, GetActorLocation() + GetActorForwardVector() * S.ZoneGapCm * 0.5f);
	AHoeBotSwarm* Swarm = World->SpawnActorDeferred<AHoeBotSwarm>(
		AHoeBotSwarm::StaticClass(),
		SwarmTransform,
		nullptr,
		nullptr,
		Params.SpawnCollisionHandlingOverride);
	if (Swarm)
	{
		Swarm->SetSpawnCountOverride(BotCount);
		Swarm->FinishSpawning(SwarmTransform);
	}

	UE_LOG(LogHoeStress, Log, TEXT("[HOE] STRESS: %d ботов (~60 игроков эквивалент) — замеры: stat fps / stat net / stat unit; протокол — QUICKSTART_IRIS"), BotCount);
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(157, 5.0f, FColor::Yellow,
			FString::Printf(TEXT("STRESS: %d ботов — stat fps / stat net"), BotCount));
	}
}
