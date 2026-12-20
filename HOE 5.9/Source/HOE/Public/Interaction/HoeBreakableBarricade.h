#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HoeBreakableBarricade.generated.h"

class AController;
class APawn;
class UBoxComponent;
class UDamageType;
class UStaticMeshComponent;

/**
 * Предфрактурируемая смолёная баррикада «Пепельного бора» (спринт 18, этап F2.2 — docs/04 §3, docs/13 §6, docs/14 §11).
 * Перекрывает проходы в Лесу Осколков и на Смолокуренной вырубке, скрывая за досками жильный тайник.
 * Системно проламывается:
 *  - тяжёлым ударом оружия [ПКМ] (мгновенно) или серией лёгких ударов (надлом -> пролом);
 *  - плечевым толчком резонатора [G];
 *  - паровым взрывом бочки / шлюза или огнём;
 *  - тараном крупного зверя (Медведь-грибник, Олень-латунник) или скотосбрасывателем «Вечного Состава».
 */
UCLASS()
class HOE_API AHoeBreakableBarricade : public AActor
{
	GENERATED_BODY()

public:
	AHoeBreakableBarricade();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Настроить наличие жильного тайника за переборкой до или после спавна (сервер). */
	void SetContainsHiddenCache(bool bInHasCache);

	/** Пролом плечевым толчком [G], крупным зверем или поездом (сервер). */
	void OnShovedOrRammed(AActor* BreakerActor);

	bool IsShattered() const { return bShattered; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void HandleAnyDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser);

	UFUNCTION()
	void OnRep_BarricadeState();

	void ShatterBarricade(APawn* BreacherPawn);
	void ApplyVisualState();
	void StartLocalScatterAnim();
	void TickLocalScatterAnim();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UBoxComponent> BarrierBox;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> PostLeftMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> PostRightMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> PlankMesh0;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> PlankMesh1;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> PlankMesh2;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> PlankMesh3;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> StrapLeftMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> StrapRightMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Barricade")
	TObjectPtr<UStaticMeshComponent> CacheSealMesh;

	UPROPERTY(ReplicatedUsing = OnRep_BarricadeState)
	bool bCracked = false;

	UPROPERTY(ReplicatedUsing = OnRep_BarricadeState)
	bool bShattered = false;

	UPROPERTY(EditAnywhere, ReplicatedUsing = OnRep_BarricadeState, Category = "HOE|Barricade")
	bool bContainsHiddenCache = true;

	float Integrity = 60.0f;
	bool bScatterPlayedLocally = false;
	float ScatterElapsedSec = 0.0f;
	FTimerHandle ScatterTimerHandle;
};
