#pragma once

#include "GameFramework/Actor.h"
#include "HoeZoneVolume.generated.h"

class USphereComponent;

/**
 * Зона-объём серого бокса (спринт 7, docs/05 §3): центр + радиус.
 * Трекинг игрока — по дистанции (UHoeZoneSubsystem), без оверлапов.
 */
UCLASS()
class HOE_API AHoeZoneVolume : public AActor
{
	GENERATED_BODY()

public:
	AHoeZoneVolume();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(BlueprintPure, Category = "HOE|Zones")
	FName GetZoneName() const { return ZoneName; }

	UFUNCTION(BlueprintPure, Category = "HOE|Zones")
	float GetRadius() const { return ZoneRadiusCm; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<USphereComponent> Bounds;

	/** Визуализация границы зоны (SetStaticMesh есть только у StaticMeshComponent). */
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> VisualMesh;

	/** Имя зоны для логов handoff (ASCII: ZoneAlpha/ZoneBeta). */
	UPROPERTY(EditDefaultsOnly, Category = "HOE|Zones")
	FName ZoneName = TEXT("ZoneAlpha");

	UPROPERTY(EditDefaultsOnly, Category = "HOE|Zones")
	float ZoneRadiusCm = 800.0f;
};
