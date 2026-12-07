#pragma once

#include "Kismet/BlueprintFunctionLibrary.h"
#include "HoeWorldBuilderLibrary.generated.h"

class ALandscape;
class UMaterialInterface;

/** Ломаная, вдоль которой земля закрашивается слоем «Track» (тропа, дорога, полотно). */
USTRUCT(BlueprintType)
struct FHoeTrackStroke
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	TArray<FVector2D> Points;

	/** Полная краска до этого расстояния от оси, дальше плавно сходит до удвоенного. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	float HalfWidthCm = 200.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	float Strength = 1.0f;
};

UCLASS()
class UHoeWorldBuilderLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Создать в открытом мире ландшафт 4032 x 4032 м с центром в нуле: 2 м на клетку, участки по 504 м отдельными файлами.
	 * HeightsCm: 505 x 505 высот через 8 м (строка за строкой по Y, внутри строки по X), между ними сглаживание.
	 * Весь рельеф загружен всегда, чтобы был виден горизонт. Слой «Track» кладётся в LayerPackage.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static ALandscape* CreateProvinceLandscape(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
		const TArray<float>& HeightsCm, const TArray<FHoeTrackStroke>& Strokes);

	/**
	 * Размер ячейки и радиус подгрузки основной сетки World Partition (из Python эти настройки закрыты).
	 * FarLayer: слой HLOD, который загружен всегда; он заменяет сетки HLOD из шаблона карты.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static bool SetStreamingGrid(UObject* WorldContext, int32 CellSizeCm, int32 LoadingRangeCm, const class UHLODLayer* FarLayer = nullptr);
};
