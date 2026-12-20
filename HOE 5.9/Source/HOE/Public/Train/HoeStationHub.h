#pragma once

#include "GameFramework/Actor.h"
#include "World/HoeBiomeProfile.h"
#include "HoeStationHub.generated.h"

class UBoxComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Станция: перрон с навесом, фонари, колокол, аукцион, сундук цеха и телеграф (docs/13 §5, docs/41 §4).
 * Пути, посёлок, звери и межевые вехи стоят на карте сами по себе. Поезд ходит по AHoeRailNetwork.
 */
UCLASS()
class HOE_API AHoeStationHub : public AActor
{
	GENERATED_BODY()

public:
	AHoeStationHub();

	/** Название станции для игроков. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	FString StationTitle = TEXT("Бор-Пассаж");

	/** Перрон в коже провинции (station_meshes.py). Станция с таким перроном не перекрашивается под активный биом. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	FString PlatformModel;

	/** Навес с вывеской этой станции (station_meshes.py, для тестовых карт build_kit_meshes.py). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	FString CanopyMesh = TEXT("SM_Kit_StationCanopy");

	/** Домашняя станция: сюда подают «Вечный Состав», если на карте есть сеть путей. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Station")
	bool bHomeStation = true;

	/** Где у перрона встаёт центр вагона 0. */
	FVector GetDockLocation() const;

	/** Наложить скин конкретного биома на стандартный кит станции («один кит — девять кож», docs/13 §5). */
	void ApplyBiomeSkin(EHoeBiomeId BiomeId);

	/** Обновить скин всех станций в мире при смене активной провинции. */
	static void RefreshWorldStationSkins(UWorld* World, EHoeBiomeId BiomeId);

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

private:
	/** Модели перрона и навеса по именам из PlatformModel и CanopyMesh: видны и в редакторе. */
	void LoadModels();

	/** По перрону и двум ступеням ходят: модели набора столкновений не держат, на сервере их нет. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UBoxComponent> PlatformFloor;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UBoxComponent> LowerStep;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UBoxComponent> UpperStep;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> PlatformView;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UStaticMeshComponent> CanopyView;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UPointLightComponent> CanopyLanternLeft;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UPointLightComponent> CanopyLanternCenter;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Station")
	TObjectPtr<UPointLightComponent> CanopyLanternRight;
};
