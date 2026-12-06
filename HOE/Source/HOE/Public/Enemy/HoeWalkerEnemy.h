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
	virtual void SetAttacksPaused(float Seconds);

	bool IsAttacksPaused() const { return bAttacksPaused; }

protected:
	virtual void BeginPlay() override;
	virtual void HandleDied() override;
	/** Переопределяется наследниками (Pressurer: финты; Shieldbearer: двойной износ блока; фауна бора: гон/ярость). */
	virtual void AttackCycle();
	virtual void ExecuteStrike();

	/** Найти ближайшего живого игрока в мире (корректно работает в мультиоконном PIE на 2+ игрока). */
	APawn* FindNearestPlayerPawn() const;

private:
	void StartLoop();
	friend class AHoeCrowdManager;

	FTimerHandle LoopTimerHandle;
	FTimerHandle StrikeTimerHandle;
	FTimerHandle BlindTimerHandle;
	bool bAttacksPaused = false;
};
