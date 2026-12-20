#pragma once

#include "Enemy/HoeWalkerEnemy.h"
#include "HoeMycoBearEnemy.generated.h"

class UStaticMeshComponent;

/**
 * Медведь-грибник (спринт 17, docs/12 §4.1, §5: Класс угрозы II→III — симбионт гриба).
 * Канон: «симбионт гриба; споры в ярости; спокоен до ранения | жир, гриб-ингредиент».
 * - До первого ранения (или тесного вторжения в Тревоге/Яви) пасётся мирно;
 * - После ранения входит в споровую ярость (bEnraged): грибной нарост багровеет/лиловеет,
 *   тяжёлая лапа бьёт на 34 ед. и при прямом попадании без блока/парирования заражает спорами (+2 Тлена);
 * - Средовое противодействие: пар (`AHoeSteamVent`/`AHoeSteamBarrel`) или огонь (`AHoeFireCell`)
 *   ожигают симбионта — гасят споровую ярость и оглушают зверя.
 */
UCLASS()
class HOE_API AHoeMycoBearEnemy : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoeMycoBearEnemy();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual void SetAttacksPaused(float Seconds) override;
	virtual float ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser) override;
	virtual void GrantBestiaryDrops(APawn* KillerPawn) override;

protected:
	virtual void BeginPlay() override;
	virtual bool WantsToChase() const override { return bEnraged; }
	virtual void AttackCycle() override;
	virtual void ExecuteStrike() override;

private:
	UFUNCTION()
	void OnRep_Enraged();

	void RefreshSymbioteVisuals();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> SporeCapMainMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> SporeCapSideMesh;

	UPROPERTY(ReplicatedUsing = OnRep_Enraged)
	bool bEnraged = false;
};
