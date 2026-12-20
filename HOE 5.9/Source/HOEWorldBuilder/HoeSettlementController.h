#pragma once

#include "GameFramework/Actor.h"
#include "HoeWorldBuilderLibrary.h"
#include "HoeSettlementController.generated.h"

class ALandscape;
class AStaticMeshActor;
class USceneComponent;
class UStaticMesh;

/** Детерминированная небольшая планировка: площадь, улицы, отдельные площадки и проверка железной дороги. */
UCLASS(Blueprintable, BlueprintType)
class HOEWORLDBUILDER_API AHoeSettlementController : public AActor
{
	GENERATED_BODY()

public:
	AHoeSettlementController();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Settlement")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settlement")
	FString SettlementTitle = TEXT("Новое поселение");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settlement")
	int32 RandomSeed = 8100;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Settlement", meta = (ClampMin = "1", ClampMax = "100"))
	int32 BuildingCount = 12;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Layout", meta = (ClampMin = "2000.0", Units = "cm"))
	double OuterRadiusCm = 9000.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Layout", meta = (ClampMin = "500.0", Units = "cm"))
	double InnerRadiusCm = 3500.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Layout", meta = (ClampMin = "200.0", Units = "cm"))
	double StreetWidthCm = 500.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Layout", meta = (ClampMin = "0.0", Units = "cm"))
	double BuildingGapCm = 250.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Layout", meta = (ClampMin = "100.0", Units = "cm"))
	double RailClearanceCm = 600.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Assets")
	TArray<TObjectPtr<UStaticMesh>> HouseMeshes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Assets")
	TArray<TObjectPtr<UStaticMesh>> CivicMeshes;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Assets")
	TArray<TObjectPtr<UStaticMesh>> UtilityMeshes;

	/** Площадки не должны стоять на склоне, если выравнивание выключено. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain", meta = (ClampMin = "0.0", Units = "cm"))
	double MaxGroundDeltaCm = 300.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain")
	bool bFlattenBuildingPads = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain")
	TObjectPtr<ALandscape> Landscape;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain")
	FHoeLandscapeGrid LandscapeGrid;

	/** Существующий слой проекта; пустое значение запрещает правку земли. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain")
	FString TrackLayerPackage;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain", meta = (ClampMin = "0.0", Units = "cm"))
	double PadSlopeCm = 400.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain")
	bool bRejectBelowWaterLevel = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Terrain", meta = (EditCondition = "bRejectBelowWaterLevel", Units = "cm"))
	double WaterLevelCm = 0.0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	FString LastReport;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	FString LastPlanHash;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	int32 PreviewPlacementCount = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	TArray<TObjectPtr<AStaticMeshActor>> GeneratedActors;

	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void PreviewSettlement();

	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void GenerateSettlement();

	/** Удаляет только созданные этим экземпляром контроллера дома, не трогая остальную сцену. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void ClearSettlement();

private:
	struct FPlacement
	{
		UStaticMesh* Mesh = nullptr;
		FTransform Transform;
		FVector2D Half;
		FVector2D XAxis;
		FVector2D YAxis;
		double GroundMin = 0.0;
		double GroundMax = 0.0;
	};

	bool BuildPlan(TArray<FPlacement>& OutPlacements);
	bool SamplePad(FPlacement& Placement) const;
	void ClearGenerated();
};
