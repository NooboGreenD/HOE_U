#pragma once

#include "GameFramework/GameModeBase.h"
#include "HoeGameMode.generated.h"

/**
 * Игровой режим прототипа (спринты 0-2): спавнит резонатора.
 * По мере сборки контента заменяется AHoeGameMode_Session (docs/05 §2).
 */
UCLASS()
class HOE_API AHoeGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AHoeGameMode();

	virtual void StartPlay() override;

	// Спринт 30 / F4.5: топология шарда — ?HoePlayerId / ?HoeHandoff из URL логина, claim снапшота после спавна.
	virtual FString InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal = TEXT("")) override;
	virtual void RestartPlayer(AController* NewPlayer) override;
	virtual void Logout(AController* Exiting) override;
};
