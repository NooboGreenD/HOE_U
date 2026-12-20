#include "Zone/HoeZonePairTest.h"
#include "Zone/HoeZoneVolume.h"
#include "Zone/HoeZoneVolumeBeta.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"

#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeZonePair, Log, All);

namespace
{
	// Клавиши у пары зон нет: это проверка переходов, а не игра.
	FAutoConsoleCommandWithWorld CmdZonePair(TEXT("hoe.ZonePair"), TEXT("Поставить перед игроком пару проверочных зон (переход из зоны в зону)."),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (Pawn && World->GetNetMode() != NM_Client)
			{
				World->SpawnActor<AHoeZonePairTest>(Pawn->GetActorLocation() + Pawn->GetActorForwardVector() * 450.0, Pawn->GetActorRotation());
			}
		}), ECVF_Cheat);
}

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
