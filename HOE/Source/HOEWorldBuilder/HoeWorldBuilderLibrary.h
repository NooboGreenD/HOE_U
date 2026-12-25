#pragma once

#include "Kismet/BlueprintFunctionLibrary.h"
#include "HoeWorldBuilderLibrary.generated.h"

class ALandscape;
class ALandscapeProxy;
class AHoeDistrictMap;
class UHoeBiomeMap;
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

	/** Fit the Z transform to the final carved heights instead of using the legacy range around Z=0. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE")
	bool bFitHeightRange = false;
};

/** Measurements of the saved height textures, including both copies of each shared component edge. */
USTRUCT(BlueprintType)
struct FHoeLandscapeAudit
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 Components = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 MissingComponents = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 DuplicateComponents = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 EdgePairs = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 MismatchedEdgeSamples = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 LowLimitSamples = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	int32 HighLimitSamples = 0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	double MinHeightCm = 0.0;
	UPROPERTY(BlueprintReadOnly, Category = "HOE")
	double MaxHeightCm = 0.0;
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

	/** Restore authored detail from another loaded Landscape, feathered over a coarse fallback already in HeightsCm. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static ALandscape* CreateLandscapeWithDetail(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
		const FHoeLandscapeGrid& Grid, const TArray<float>& HeightsCm, const TArray<FHoeCarveLine>& Carves, const TArray<FHoeTrackStroke>& Strokes,
		ALandscape* Detail, const TArray<float>& DetailWeights, const TArray<float>& DetailFallbackCm);

	/** Includes the root and only loaded proxies of its GUID, not neighboring landscapes. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World")
	static TArray<ALandscapeProxy*> LandscapeFamily(ALandscape* Landscape);

	UFUNCTION(BlueprintCallable, Category = "HOE|World")
	static FHoeLandscapeAudit AuditLandscape(ALandscape* Landscape, int32 ExpectedComponentsX, int32 ExpectedComponentsY);

	/** Read the final combined heightmap in world space, not the coarse generator or edit layer. NaN means out of bounds. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World")
	static TArray<float> SampleSavedLandscape(ALandscape* Landscape, const TArray<FVector2D>& Points);

	/** Read-only snapshot for the common sea. Requires every landscape component. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World")
	static bool ExportSeaFloor(ALandscape* Landscape, int32 ComponentsX, int32 ComponentsY);

	/** Cut real landscape visibility/collision holes along centre lines; existing mask data is preserved. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static int32 CutLandscapeHoles(UObject* WorldContext, const FHoeLandscapeGrid& Grid, const TArray<FHoeTrackStroke>& Holes, bool bRestore = false);

	/** Read the saved visibility mask at world positions: 255 is a hole, 0 is intact landscape. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World")
	static TArray<uint8> SampleLandscapeVisibility(ALandscape* Landscape, const TArray<FVector2D>& Points);

	/** The exact same map lookup used by both the HUD minimap and the full map. */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static AHoeDistrictMap* MapAtLocation(UObject* WorldContext, const FVector& Place);

	/**
	 * Подровнять готовый ландшафт под поселение и протоптать улицы (docs/41 §5.4). Меняет только землю под линиями.
	 * Круг задаётся линией из двух почти совпадающих точек.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static bool ShapeLandscape(UObject* WorldContext, const FString& LayerPackage, const FHoeLandscapeGrid& Grid,
		const TArray<FHoeCarveLine>& Carves, const TArray<FHoeTrackStroke>& Strokes);

	/**
	 * Заполнить карту природы (docs/41 §5.3). Высоты берутся с ландшафта открытого мира, вместе с ручными правками.
	 * Forest: густота леса 0..1 на сетке CoarseX x CoarseY. Obstacles: дороги, рельсы, реки, ограды и дома с их полушириной.
	 * Одна точка в линии означает круг. Biomes: номера биомов на той же сетке, пусто, если на карте один бор.
	 * Water: уровень воды на той же сетке. Затопленная земля считается помехой, поэтому в воде ничего не растёт.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static bool FillBiomeMap(UObject* WorldContext, UHoeBiomeMap* Map, const FHoeLandscapeGrid& Grid, const TArray<float>& Forest,
		const TArray<FHoeTrackStroke>& Obstacles, const TArray<uint8>& Biomes, const TArray<float>& Water);

	/**
	 * Размер ячейки и радиус подгрузки основной сетки World Partition (из Python эти настройки закрыты).
	 * FarLayer: слой HLOD, который загружен всегда; он заменяет сетки HLOD из шаблона карты.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|World", meta = (WorldContext = "WorldContext"))
	static bool SetStreamingGrid(UObject* WorldContext, int32 CellSizeCm, int32 LoadingRangeCm, const class UHLODLayer* FarLayer = nullptr);
};
