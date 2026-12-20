#pragma once

#include "Enemy/HoeWalkerEnemy.h"
#include "HoeBurrowerEnemy.generated.h"

class UStaticMeshComponent;

/**
 * Борсуч-копатель (спринт 17, docs/12 §1.4, §4.1: Класс угрозы II — роет к мёртвой руде).
 * Канон: «роет к мёртвой руде; агрессивен на своих тропах | шкура, клык; вскрытые норы = входы к руде».
 * Игрок может использовать экологию зверя без убийства: раз в 14 с живой борсуч вскрывает рядом
 * свежую рудную жилу латуни (`AHoeResourceNode`), а в бой вступает только при вторжении вплотную к норе.
 */
UCLASS()
class HOE_API AHoeBurrowerEnemy : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoeBurrowerEnemy();

	virtual float ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser) override;
	virtual void GrantBestiaryDrops(APawn* KillerPawn) override;
	virtual void OnShovedByPlayer(APawn* ShoverPawn) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual bool WantsToChase() const override { return bProvoked; }
	virtual void AttackCycle() override;

private:
	void ExcavateOreBurrowTick();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> ClawsMesh;

	FTimerHandle BurrowDigTimerHandle;
	int32 ExcavatedBurrowsCount = 0;
	bool bProvoked = false;
};
