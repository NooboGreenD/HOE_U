#pragma once

#include "Engine/DataAsset.h"
#include "HoeBiomeMap.generated.h"

/**
 * Что где растёт в провинции: высота земли, густота леса и расстояние до дорог, рек и домов (docs/41 §5.3).
 * Файл пишет tools/ue-editor/build_west_nature.py, читает узел PCG «HOE: посадка». Не зависит от видеокарты,
 * поэтому сервер и клиент сажают одинаковый лес.
 */
UCLASS(BlueprintType)
class HOE_API UHoeBiomeMap : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Forest: 0 поле, 1 чаща. Clear: сантиметры до ближайшей помехи, не больше MaxClearCm. */
	struct FSample
	{
		double Z = 0.0;
		float Forest = 0.0f;
		float ClearCm = 0.0f;
		/** 0 бор, 1 вереск, 2 грибная низина, 3 луг: те же числа в tools/world/west.py. */
		uint8 Biome = 0;
	};

	static constexpr float MaxClearCm = 6375.0f;

	/** Ложь за краем карты. */
	bool Sample(double X, double Y, FSample& Out) const;

	/** Высота земли для скриптов редактора; за краем карты 0. */
	UFUNCTION(BlueprintCallable, Category = "HOE")
	double GetGroundZ(double X, double Y) const;

	/** Расчистить круг: ближе RadiusCm ничего не растёт. Для скриптов редактора, карту потом надо сохранить. */
	UFUNCTION(BlueprintCallable, Category = "HOE")
	bool ClearAround(const FVector2D& Center, double RadiusCm);

	void Store(const FVector2D& InOrigin, double InCellCm, int32 InSizeX, int32 InSizeY, const TArray<float>& HeightsCm,
		const TArray<uint8>& InForest, const TArray<uint8>& InClear, const TArray<uint8>& InBiome);

	virtual void PostLoad() override;

private:
	bool Unpack();

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	FVector2D Origin = FVector2D::ZeroVector;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	double CellCm = 800.0;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	int32 SizeX = 0;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	int32 SizeY = 0;

	UPROPERTY()
	double MinZ = 0.0;

	UPROPERTY()
	double StepZ = 1.0;

	UPROPERTY()
	TArray<uint8> PackedHeights;

	UPROPERTY()
	TArray<uint8> PackedForest;

	UPROPERTY()
	TArray<uint8> PackedClear;

	/** Пусто, если на карте один бор. */
	UPROPERTY()
	TArray<uint8> PackedBiome;

	TArray<uint16> Heights;
	TArray<uint8> Forest;
	TArray<uint8> Clear;
	TArray<uint8> Biome;
};
