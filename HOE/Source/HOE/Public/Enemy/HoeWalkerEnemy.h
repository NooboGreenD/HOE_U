#pragma once

#include "Enemy/HoeDummyEnemy.h"
#include "HoeWalkerEnemy.generated.h"

/**
 * Walker (docs/10 §6): замах 0.8 с с телеграфом — эталон для проверки
 * парирования по таймингу и контура «замах-миг».
 */
UCLASS()
class HOE_API AHoeWalkerEnemy : public AHoeDummyEnemy
{
	GENERATED_BODY()

public:
	AHoeWalkerEnemy();

protected:
	virtual void BeginPlay() override;
	virtual void HandleDied() override;

private:
	void StartLoop();
	void AttackCycle();
	void ExecuteStrike();

	FTimerHandle LoopTimerHandle;
	FTimerHandle StrikeTimerHandle;
};
