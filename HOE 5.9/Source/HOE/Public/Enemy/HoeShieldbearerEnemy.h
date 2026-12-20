#pragma once

#include "Enemy/HoeWalkerEnemy.h"
#include "HoeShieldbearerEnemy.generated.h"

/**
 * Shieldbearer (docs/10 §6): держит блок 120° с собственным пулом стамины.
 * Ломается по пуле — проверка толчка и обхода блока.
 */
UCLASS()
class HOE_API AHoeShieldbearerEnemy : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoeShieldbearerEnemy();

protected:
	virtual void BeginPlay() override;

private:
	void AttackCycle() override;
	void ExecuteStrike() override;
	/** UFUNCTION обязателен: биндится через Combat->OnAttackPerformed.AddDynamic. */
	UFUNCTION()
	void OnPlayerLightAttack(bool bHeavy, int32 Hits);

	bool bShieldUp = false;
	float ShieldStamina = 100.0f;
};
