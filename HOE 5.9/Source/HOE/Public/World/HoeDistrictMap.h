#pragma once

#include "GameFramework/Actor.h"
#include "World/HoeBiomeProfile.h"
#include "HoeDistrictMap.generated.h"

/** Что отмечено на карте материка. Станции и поезд карта находит в мире сама. */
UENUM(BlueprintType)
enum class EHoeMapMarkKind : uint8
{
	Landmark,
	Village,
	Town,
	Shard,
	Station,
	Train,
	/** Метка, которую поставил игрок. */
	Goal,
	/** Промысел: точки добычи сырья (AHoeHarvestPoint). */
	Craft,
	/** Паром на линии (AHoeFerry). */
	Ferry,
	/** Транспорт игрока: арендованный или свой жилолёт (AHoeMount). */
	Mount,
	/** Лайнер Воздушного бюро (AHoeAirship). */
	Airship,
	/** Причальная мачта (AHoeAirMast). */
	AirMast
};

USTRUCT(BlueprintType)
struct FHoeMapMark
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	FString Title;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	EHoeMapMarkKind Kind = EHoeMapMarkKind::Landmark;

	/** В осях мира, см. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	FVector2D Location = FVector2D::ZeroVector;
};

/** Район провинции. На бесшовной карте районы нескольких провинций лежат в одном списке. */
USTRUCT(BlueprintType)
struct FHoeDistrict
{
	GENERATED_BODY()

	/** Постоянный код района: на него смогут ссылаться задания и правила, название можно менять. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	FName Id;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	FString Title;

	/** Провинция района; пусто: ProvinceTitle карты. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	FString Province;

	/** Строка под названием: чем район известен. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	FString Subtitle;

	/** Опорные точки в осях мира, см. Место относится к району, чья точка ближе всего. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	TArray<FVector2D> Points;
	/** Свой климат района (туман, свет, оттенок): у провинций одного листа биомы разные (docs/46). Иначе климат листа. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	bool bOwnClimate = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District", meta = (EditCondition = "bOwnClimate"))
	EHoeBiomeId Climate = EHoeBiomeId::Ashwood;
};

/**
 * Районы и лист карты одного материка (docs/41 §5.2, §6.11). По сети не передаётся: данные у клиента и сервера общие.
 * Листов в мире может быть несколько: действует тот, на котором стоит игрок.
 * Название при входе показывает AHoeHUD.
 */
UCLASS()
class HOE_API AHoeDistrictMap : public AActor
{
	GENERATED_BODY()

public:
	AHoeDistrictMap();

	/**
	 * Лист этого места. В открытом море морской лист, на нём только очертания материков; у берега местный, а вне листов ближайший.
	 * Known: лист, который уже показан. Где местные листы перекрываются, он остаётся.
	 */
	static const AHoeDistrictMap* Find(const UWorld* World, const FVector& Place, const AHoeDistrictMap* Known = nullptr);

	/** Морской лист: действует не дальше SeaReachCm от точек SeaPoints, без путей, станций и поезда. Пусто: местный лист. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	TArray<FVector2D> SeaPoints;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map", meta = (Units = "cm"))
	float SeaReachCm = 100000.0f;

	/** Морской лист мира, где бы ни стоял игрок. */
	static const AHoeDistrictMap* FindSea(const UWorld* World);

	bool IsSeaSheet() const { return !SeaPoints.IsEmpty(); }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	FString ProvinceTitle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	TArray<FHoeDistrict> Districts;

	/** Карта материка (docs/40 §5): картинка из HoeUiArt, её левый верхний угол и размер в мире, см. Пусто: карты нет. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	FString MapArt;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	FString MapTitle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	FVector2D MapOrigin = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	FVector2D MapSize = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	TArray<FHoeMapMark> Marks;

	/** Туман и свет этого края берутся из профиля биома Climate (docs/06 §2), а не из общего биома мира. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Climate")
	bool bOwnClimate = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Climate", meta = (EditCondition = "bOwnClimate"))
	EHoeBiomeId Climate = EHoeBiomeId::Ashwood;

	/** Подписи провинций на карте; Kind не нужен. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Map")
	TArray<FHoeMapMark> Provinces;

	/** От места до края листа, см; внутри листа ноль. */
	double GetDistanceTo(const FVector2D& Place) const;

	bool HasMap() const { return !MapArt.IsEmpty() && MapSize.X > 0.0 && MapSize.Y > 0.0; }

	/** Запас у границы: район меняется, только когда чужая точка ближе своей на столько. Иначе уведомления мигали бы. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District", meta = (ClampMin = "0"))
	float BorderMarginCm = 10000.0f;

	/** Номер района в этом месте. Current: прошлый район игрока или INDEX_NONE. */
	UFUNCTION(BlueprintCallable, Category = "HOE|District")
	int32 FindDistrict(const FVector& Location, int32 Current = -1) const;

	/** Климат в точке: свой у района, если задан, иначе листа; Fallback, если у листа своего нет. */
	EHoeBiomeId GetClimateAt(const FVector& Location, EHoeBiomeId Fallback) const;

	/** Optional authoritative province grid. 0 = unknown, 1..254 = district index + 1,
	 * 255 = prefer this sheet but use its existing local district lookup. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Map", meta = (DevelopmentOnly))
	bool SetProvinceGrid(const FVector2D& Origin, double StepCm, int32 SizeX, int32 SizeY, const TArray<uint8>& Samples);

private:
	uint8 GetProvinceSample(const FVector2D& Place) const;

	UPROPERTY()
	FVector2D ProvinceGridOrigin = FVector2D::ZeroVector;
	UPROPERTY()
	double ProvinceGridStepCm = 0.0;
	UPROPERTY()
	FIntPoint ProvinceGridSize = FIntPoint::ZeroValue;
	UPROPERTY()
	TArray<uint8> ProvinceGrid;
};
