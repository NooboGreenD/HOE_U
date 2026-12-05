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
};
