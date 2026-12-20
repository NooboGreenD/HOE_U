#pragma once

#include "GameFramework/Actor.h"
#include "HoeCliffArena.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

/**
 * Тестовый обрыв (docs/10 §5): платформа + пропасть + KillVolume ниже.
 * Пинок (G) сбрасывает врага в пропасть — килл-скрипт.
 */
UCLASS()
class HOE_API AHoeCliffArena : public AActor
{
	GENERATED_BODY()

public:
	AHoeCliffArena();

protected:
	virtual void BeginPlay() override;
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> Platform;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UBoxComponent> KillBox;

private:
	UFUNCTION()
	void HandleKillOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);
};
