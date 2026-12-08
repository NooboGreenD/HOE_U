#pragma once

#include "GameFramework/Actor.h"
#include "World/HoeBiomeProfile.h"
#include "HoeStationHub.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class USplineComponent;
class UStaticMeshComponent;

/**
 * Станция (спринт 11, docs/07 §3, docs/13 §5-6, docs/14 E1/E4). На карте с AHoeRailNetwork станций может быть несколько,
 * поезд ходит по сети, а собственное тестовое кольцо станции не используется.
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

	/** Название станции для игроков. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	FString StationTitle = TEXT("Бор-Пассаж");

	/** Перрон в коже провинции (station_meshes.py). Станция с таким перроном не перекрашивается под активный биом. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	FString PlatformModel;

	/** Навес с вывеской этой станции (station_meshes.py, для тестовых карт build_kit_meshes.py). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	FString CanopyMesh = TEXT("SM_Kit_StationCanopy");

	/**
	 * Домашняя станция Пепельного бора: подаёт «Вечный Состав» и населяет три подзоны.
	 * У остальных станций сети только перрон, аукцион, сундук цеха, телеграф и колокол.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	bool bHomeStation = true;

	/** Где у перрона встаёт центр вагона 0. */
	FVector GetDockLocation() const;

	/** Дистанция этой точки вдоль пути. */
	float GetDockDistanceCm(const USplineComponent* Track) const;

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
