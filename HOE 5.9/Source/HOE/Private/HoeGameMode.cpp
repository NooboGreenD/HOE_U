#include "HoeGameMode.h"
#include "Character/HoeCharacter.h"
#include "HoeHUD.h"
#include "Weather/HoeWeatherDirector.h"
#include "Zone/HoeShardSubsystem.h"

#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeGameMode, Log, All);

AHoeGameMode::AHoeGameMode()
{
	DefaultPawnClass = AHoeCharacter::StaticClass();
	HUDClass = AHoeHUD::StaticClass();
}

void AHoeGameMode::StartPlay()
{
	Super::StartPlay();

	// Резонанс-погода (спринт 6): режиссёр один на мир, спавнится сервером.
	UWorld* World = GetWorld();
	if (World && !UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()))
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		World->SpawnActor<AHoeWeatherDirector>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
		UE_LOG(LogHoeGameMode, Log, TEXT("[HOE] Режиссёр погоды заспавнен"));
	}
}

FString AHoeGameMode::InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal)
{
	const FString Error = Super::InitNewPlayer(NewPlayerController, UniqueId, Options, Portal);
	if (Error.IsEmpty())
	{
		if (UHoeShardSubsystem* Shard = UHoeShardSubsystem::Get(this))
		{
			Shard->OnPlayerLogin(NewPlayerController, Options);
		}
	}
	return Error;
}

void AHoeGameMode::RestartPlayer(AController* NewPlayer)
{
	Super::RestartPlayer(NewPlayer);
	if (UHoeShardSubsystem* Shard = UHoeShardSubsystem::Get(this))
	{
		Shard->OnPlayerPawnReady(Cast<APlayerController>(NewPlayer));
	}
}

void AHoeGameMode::Logout(AController* Exiting)
{
	if (UHoeShardSubsystem* Shard = UHoeShardSubsystem::Get(this))
	{
		Shard->OnPlayerLogout(Exiting);
	}
	Super::Logout(Exiting);
}
