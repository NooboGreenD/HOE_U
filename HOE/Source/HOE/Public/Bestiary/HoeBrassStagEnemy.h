#pragma once

#include "Enemy/HoeWalkerEnemy.h"
#include "HoeBrassStagEnemy.generated.h"

class UStaticMeshComponent;

/**
 * Олень-латунник (спринт 17, docs/12 §4.1: Класс угрозы II — территория и «память металла»).
 * Канон: «гон по циклу Мельницы; латунные рога „помнят“ удар | мясо, рога-материал; индикатор Тревоги».
 * - В фазе «Покой» пасётся мирно и не атакует первым, пока игрок сам не ударит его;
 * - В «Тревоге» и «Яви» входит в гон и атакует нарушителей территории;
 * - Попадание в лоб заряжает латунные рога «памятью удара» (циан-отсвет): повторный лобовой удар
 *   отражается с отдачей атакующему! Заход во фланг [Ctrl] или толчок [G] сбивает память рогов.
 */
UCLASS()
class HOE_API AHoeBrassStagEnemy : public AHoeWalkerEnemy
{
	GENERATED_BODY()

public:
	AHoeBrassStagEnemy();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	virtual float ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser) override;
	virtual void GrantBestiaryDrops(APawn* KillerPawn) override;
	virtual void OnShovedByPlayer(APawn* ShoverPawn) override;

protected:
	virtual void BeginPlay() override;
	virtual bool WantsToChase() const override { return IsInRutOrProvoked(); }
	virtual void AttackCycle() override;

private:
	UFUNCTION()
	void OnRep_AntlerMemory();

	void RefreshAntlerVisuals();
	bool IsInRutOrProvoked() const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> AntlerLeftMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> AntlerRightMesh;

	UPROPERTY(ReplicatedUsing = OnRep_AntlerMemory)
	bool bAntlerMemoryCharged = false;

	bool bProvoked = false;
};
