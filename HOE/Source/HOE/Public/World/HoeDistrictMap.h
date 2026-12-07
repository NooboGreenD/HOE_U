#pragma once

#include "GameFramework/Actor.h"
#include "HoeDistrictMap.generated.h"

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
};

/**
 * Районы провинции (docs/41 §5.2). Лежит на карте один, по сети не передаётся: данные у клиента и сервера общие.
 * Название при входе показывает AHoeHUD.
 */
UCLASS()
class HOE_API AHoeDistrictMap : public AActor
{
	GENERATED_BODY()

public:
	AHoeDistrictMap();

	static const AHoeDistrictMap* Find(const UWorld* World);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	FString ProvinceTitle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District")
	TArray<FHoeDistrict> Districts;

	/** Запас у границы: район меняется, только когда чужая точка ближе своей на столько. Иначе уведомления мигали бы. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|District", meta = (ClampMin = "0"))
	float BorderMarginCm = 10000.0f;

	/** Номер района в этом месте. Current: прошлый район игрока или INDEX_NONE. */
	UFUNCTION(BlueprintCallable, Category = "HOE|District")
	int32 FindDistrict(const FVector& Location, int32 Current = -1) const;
};
