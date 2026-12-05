#pragma once

#include "GameFramework/Character.h"
#include "HoeDummyEnemy.generated.h"

class UHoeHealthComponent;
class UStaticMeshComponent;

/**
 * Манекен (docs/10 §6): стоит, HP 100 — мишень для замеров TTK.
 * Серый куб — серобокс-визуал из Engine BasicShapes (без бинарных ассетов).
 */
UCLASS()
class HOE_API AHoeDummyEnemy : public ACharacter
{
	GENERATED_BODY()

public:
	AHoeDummyEnemy();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE")
	TObjectPtr<UHoeHealthComponent> Health;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	virtual void HandleDied();
};
