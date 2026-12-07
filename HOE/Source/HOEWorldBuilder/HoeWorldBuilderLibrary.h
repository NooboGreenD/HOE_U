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

/** Линия, вдоль которой земля подводится к заданной высоте: русло реки или полотно дороги. */
USTRUCT(BlueprintType)
struct FHoeCarveLine
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	TArray<FVector> Points;

	/** До этого расстояния от оси высота равна высоте линии. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	float HalfWidthCm = 600.0f;

	/** Ширина откоса за пределами HalfWidthCm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	float SlopeCm = 1200.0f;
};

/** Размеры ландшафта: высоты заданы сеткой CoarseX x CoarseY, между ними Upsample клеток по QuadCm. */
USTRUCT(BlueprintType)
struct FHoeLandscapeGrid
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	int32 CoarseX = 505;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	int32 CoarseY = 505;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	int32 Upsample = 4;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	double QuadCm = 200.0;

	/** Северо-западный угол. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	FVector2D Origin = FVector2D(-201600.0, -201600.0);

	/** Участков ландшафта по стороне одного файла. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	int32 ProxyComponents = 2;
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
	 * То же для ландшафта любого размера. Число клеток по стороне, (Coarse - 1) * Upsample, должно делиться на 126.
	 * Carves прорезаются по порядку на полной сетке: следующая линия ложится поверх предыдущей.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static ALandscape* CreateLandscape(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
		const FHoeLandscapeGrid& Grid, const TArray<float>& HeightsCm, const TArray<FHoeCarveLine>& Carves, const TArray<FHoeTrackStroke>& Strokes);

	/**
	 * Размер ячейки и радиус подгрузки основной сетки World Partition (из Python эти настройки закрыты).
	 * FarLayer: слой HLOD, который загружен всегда; он заменяет сетки HLOD из шаблона карты.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static bool SetStreamingGrid(UObject* WorldContext, int32 CellSizeCm, int32 LoadingRangeCm, const class UHLODLayer* FarLayer = nullptr);
};
