#pragma once

#include "Enemy/HoeWalkerEnemy.h"
#include "HoePressurerEnemy.generated.h"

/**
 * Pressurer (docs/10 §6): цепочка из 2 ударов + финт в 25% циклов.
 * Проверяет цену финтов и отмен у игрока.
 */
UCLASS()
class HOE_API AHoePressurerEnemy : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoePressurerEnemy();

protected:
	virtual void BeginPlay() override;

private:
	void ExecuteStrike() override;
	void ArmFakeCycle();
	void ChainSecondStrike();

	bool bNextCycleIsFake = false;
	bool bAwaitingSecondStrike = false;
	FTimerHandle FakeTimerHandle;
	/** Собственный таймер цепочки: родительский StrikeTimerHandle приватен. */
	FTimerHandle ChainTimerHandle;
};
