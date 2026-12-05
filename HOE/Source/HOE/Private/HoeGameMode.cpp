#include "HoeGameMode.h"
#include "Character/HoeCharacter.h"
#include "HoeHUD.h"
#include "Weather/HoeWeatherDirector.h"

#include "Engine/World.h"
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
