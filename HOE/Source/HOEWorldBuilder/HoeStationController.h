#pragma once

#include "GameFramework/Actor.h"
#include "HoeStationController.generated.h"

class AHoeRailPathController;
class AHoeStationHub;
class UArrowComponent;
class USceneComponent;

/** Привязывает существующий AHoeStationHub к сплайну, сохраняя его игровые компоненты и коллизию. */
UCLASS(Blueprintable, BlueprintType)
class HOEWORLDBUILDER_API AHoeStationController : public AActor
{
	GENERATED_BODY()

public:
	AHoeStationController();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Station")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	TObjectPtr<AHoeRailPathController> RailPath;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	TObjectPtr<AHoeStationHub> ManagedStation;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	FString StationTitle = TEXT("Новая станция");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	FString PlatformModel = TEXT("SM_Kit_StationPlatform");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	FString CanopyMesh = TEXT("SM_Kit_StationCanopy");

	/** Ложь по умолчанию: не создаёт второй «Вечный Состав». */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Station")
	bool bHomeStation = false;

	/** Дистанция точки стыковки Dock вдоль сплайна. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Alignment", meta = (ClampMin = "0.0", Units = "cm"))
	double DockDistanceCm = 6000.0;

	/** +1 — перрон слева от направления; -1 — справа с разворотом станции на 180 градусов. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Alignment", meta = (ClampMin = "-1", ClampMax = "1"))
	int32 PlatformSide = 1;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	FString LastReport;

	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void AlignToRail();

	/** Повторное нажатие обновляет ту же станцию, не создавая дубль. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void CreateOrUpdateStation();

private:
	bool CalculateTransform(FTransform& OutTransform);

	UPROPERTY(VisibleAnywhere, Category = "Station")
	TObjectPtr<UArrowComponent> DockMarker;
};
