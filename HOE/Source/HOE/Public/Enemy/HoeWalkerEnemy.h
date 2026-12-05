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

public:
	/** «Слепота» от пара (docs/10 §5): пауза цикла атак на N секунд. */
	void SetAttacksPaused(float Seconds);

protected:
	virtual void BeginPlay() override;
	virtual void HandleDied() override;
	/** Переопределяется наследниками (Pressurer: финты; Shieldbearer: двойной износ блока). */
	virtual void AttackCycle();
	virtual void ExecuteStrike();

private:
	void StartLoop();
	friend class AHoeCrowdManager;

	FTimerHandle LoopTimerHandle;
	FTimerHandle StrikeTimerHandle;
	FTimerHandle BlindTimerHandle;
	bool bAttacksPaused = false;
};
