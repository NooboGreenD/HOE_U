#pragma once

#include "GameFramework/Actor.h"
#include "World/HoeBiomeProfile.h"
#include "HoeStationHub.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class USplineComponent;
class UStaticMeshComponent;

/**
 * Станция «Бор-Пассаж» (спринт 11, docs/07 §3, docs/13 §5-6, docs/14 E1/E4).
 * Собирает грейбокс перрона с навесом, замкнутую ветку USplineComponent
 * через 3 подзоны Пепельного бора (Лес Осколков -> Вырубка -> Капище-озеро)
 * и на сервере спавнит семафор-колокол + «Вечный Состав».
 */
UCLASS()
class HOE_API AHoeStationHub : public AActor
{
	GENERATED_BODY()

public:
	AHoeStationHub();

	USplineComponent* GetRailSpline() const { return RailSpline; }

	/** Дистанция вдоль сплайна, где головной вагон стыкуется с перроном «Бор-Пассаж». */
	float GetDockDistanceCm() const;

	/** Сдвиг подзоны 1..3 к её участку 900-метрового кольца (оси станции). Им же пользуются ландмарки AHoeAshwoodAtmosphere. */
	static FVector GetSubzoneOffset(int32 SubzoneIndex);

	/** Наложить скин конкретного биома на стандартный кит станции («один кит — девять кож», docs/13 §5). */
	void ApplyBiomeSkin(EHoeBiomeId BiomeId);

	/** Обновить скин всех станций в мире при смене активной провинции. */
	static void RefreshWorldStationSkins(UWorld* World, EHoeBiomeId BiomeId);

protected:
	virtual void BeginPlay() override;

private:
	void BuildRailTrackInstances();

	/** Модели набора FHoeArtKit; пусто, если ассетов нет или это dedicated-сервер. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> PlatformKit;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> CanopyKit;

	bool bTrackFromKit = false;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> PlatformMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> StepRampMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> UpperStepMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> CanopyRoofMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> PillarLeft;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> PillarCenter;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> PillarRight;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<USplineComponent> RailSpline;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UInstancedStaticMeshComponent> RailTrackISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UInstancedStaticMeshComponent> SleeperTrackISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UPointLightComponent> CanopyLanternLeft;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UPointLightComponent> CanopyLanternCenter;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UPointLightComponent> CanopyLanternRight;
};
