#pragma once

#include "PCGElement.h"
#include "PCGSettings.h"
#include "HoePlantingSettings.generated.h"

class UHoeBiomeMap;

UENUM()
enum class EHoePlantingPlace : uint8
{
	Forest UMETA(DisplayName = "В лесу"),
	Edge UMETA(DisplayName = "На опушке"),
	Open UMETA(DisplayName = "В поле"),
	Anywhere UMETA(DisplayName = "Везде")
};

/**
 * Узел PCG «HOE: посадка»: точки по общей для мира решётке со случайным сдвигом, отобранные по карте природы (docs/41 §5.3).
 * Место точки зависит только от решётки, поэтому слои с одинаковыми Step, Salt и отбором совпадают на любой сетке PCG,
 * а сервер получает те же деревья, что и клиент.
 */
UCLASS(BlueprintType, ClassGroup = (Procedural))
class UHoePlantingSettings : public UPCGSettings
{
	GENERATED_BODY()

public:
#if WITH_EDITOR
	virtual FName GetDefaultNodeName() const override { return FName(TEXT("HoePlanting")); }
	virtual FText GetDefaultNodeTitle() const override { return INVTEXT("HOE: посадка"); }
	virtual EPCGSettingsType GetType() const override { return EPCGSettingsType::Sampler; }
#endif

	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	TObjectPtr<UHoeBiomeMap> Map;

	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	EHoePlantingPlace Place = EHoePlantingPlace::Forest;

	/** В каких биомах сажать: сумма степеней двойки по номерам UHoeBiomeMap (1 бор, 2 вереск, 4 грибная низина, 8 луг). 0: везде. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings, meta = (ClampMin = "0"))
	int32 Biomes = 0;

	/** Шаг решётки. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings, meta = (ClampMin = "50"))
	double StepCm = 600.0;

	/** Доля занятых мест там, где растёт гуще всего. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings, meta = (ClampMin = "0", ClampMax = "1"))
	float Fill = 1.0f;

	/** Сдвиг от узла решётки в долях шага. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings, meta = (ClampMin = "0", ClampMax = "0.5"))
	float Jitter = 0.42f;

	/** Разные числа дают разную расстановку. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	int32 Salt = 1;

	/** Ближе этого к дорогам, рельсам, воде и домам не сажать. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	float MinClearCm = 300.0f;

	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	float MaxSlope = 0.9f;

	/** Полуширина предмета: больше нуля у куртин дальнего леса. Куртина проверяет лес по углам и ложится по склону. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	double FootprintCm = 0.0;

	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	float MinScale = 0.8f;

	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	float MaxScale = 1.25f;

	/** Случайный наклон, градусы. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	float Tilt = 2.0f;

	/** Уклон, по которому ложится мелочь: 1 точно по склону, 0 всегда вертикально. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings, meta = (ClampMin = "0", ClampMax = "1"))
	float FollowSlope = 0.0f;

	/** Сажать и на выделенном сервере. Нужно только слоям, которые останавливают игрока и пули. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = Settings)
	bool bOnServer = false;

protected:
	virtual TArray<FPCGPinProperties> InputPinProperties() const override;
	virtual TArray<FPCGPinProperties> OutputPinProperties() const override { return Super::DefaultPointOutputPinProperties(); }
	virtual FPCGElementPtr CreateElement() const override;
};

class FHoePlantingElement : public IPCGElement
{
public:
	/** Ответ зависит от границ участка, которых нет во входных данных. */
	virtual bool IsCacheable(const UPCGSettings* InSettings) const override { return false; }

protected:
	virtual bool ExecuteInternal(FPCGContext* Context) const override;
};
