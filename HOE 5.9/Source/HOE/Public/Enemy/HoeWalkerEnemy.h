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

	/** Натравить на цель: держит её EnemyAlertSeconds, даже если она далеко (удар издалека, толпа; сервер). */
	void AlertTo(APawn* Target);

	/** > 0: кружить на этом расстоянии от цели и не бить (токены толпы). 0 — обычная атака. */
	void SetHoldDistance(float DistanceCm) { HoldDistanceCm = DistanceCm; }

	APawn* GetChaseTarget() const { return ChaseTarget.Get(); }

protected:
	virtual void BeginPlay() override;
	virtual void HandleDied() override;
	/** Переопределяется наследниками (Pressurer: финты; Shieldbearer: двойной износ блока; фауна бора: гон/ярость). */
	virtual void AttackCycle();
	virtual void ExecuteStrike();

	/** Найти ближайшего живого игрока в мире (корректно работает в мультиоконном PIE на 2+ игрока). */
	APawn* FindNearestPlayerPawn() const;

	/** Гонится ли враг за замеченным игроком прямо сейчас. Мирная фауна включает погоню после провокации. */
	virtual bool WantsToChase() const { return true; }

	/** Скорость погони, см/с (ходьба игрока 420, бег 600). */
	float ChaseSpeedCm = 330.0f;

private:
	void StartLoop();

	// --- Погоня (сервер) ---
	void TickChase();
	/** Вдали от игроков спокойный враг обновляется 4 раза в секунду, а не каждый кадр. */
	void UpdateTickRate(bool bIdle);
	APawn* FindVisiblePlayer() const;
	bool IsValidTarget(const APawn* Pawn) const;
	void StopChaseMove();
	friend class AHoeCrowdManager;

	FTimerHandle LoopTimerHandle;
	FTimerHandle StrikeTimerHandle;
	FTimerHandle BlindTimerHandle;
	bool bAttacksPaused = false;

	FTimerHandle ChaseTimerHandle;
	TWeakObjectPtr<APawn> ChaseTarget;
	FVector HomeLocation = FVector::ZeroVector;
	FRotator HomeRotation = FRotator::ZeroRotator;
	double AlertUntil = 0.0;
	float LastSeenHealth = 0.0f;
	float HoldDistanceCm = 0.0f;
	bool bReturningHome = false;
};
