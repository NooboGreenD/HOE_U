#pragma once

#include "GameFramework/Actor.h"
#include "HoeRailNetwork.generated.h"

class AHoeStationHub;
class UInstancedStaticMeshComponent;
class USplineComponent;

/** Один путь между двумя стрелками. */
USTRUCT(BlueprintType)
struct FHoeRailLine
{
	GENERATED_BODY()

	/** Как назвать направление игрокам. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail")
	FString Title;

	/** Номер перегона. Несколько линий с одним номером: варианты, между которыми выбирает стрелка. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail", meta = (ClampMin = "0"))
	int32 Section = 0;

	/** Точки по ходу движения в осях актора, примерно через 20 м. Линии перегона начинаются и кончаются в общих точках стрелок. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail", meta = (MakeEditWidget = true))
	TArray<FVector> Points;
};

/**
 * Сеть путей провинции (docs/17 §4). Маршрут поезда: по одной линии каждого перегона подряд, последний смыкается с первым.
 * Положение стрелок хранит сервер; поезд принимает его, когда отходит от станции, и реплицирует вместе со своей дистанцией.
 */
UCLASS()
class HOE_API AHoeRailNetwork : public AActor
{
	GENERATED_BODY()

public:
	AHoeRailNetwork();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static AHoeRailNetwork* Find(const UWorld* World);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail")
	TArray<FHoeRailLine> Lines;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail", meta = (ClampMin = "100"))
	float CruiseSpeedCm = 2200.0f;

	int32 GetNumSections() const;
	const TArray<uint8>& GetSwitches() const { return Switches; }

	/** Название линии, на которую сейчас ведёт стрелка перегона. */
	FString GetSelectedTitle(int32 Section) const;

	/** Сервер: перевести стрелку перегона на следующий вариант. */
	void CycleSwitch(int32 Section);

	/** Собрать замкнутый маршрут. OutSectionStarts: дистанция начала каждого перегона. */
	void BuildRoute(const TArray<uint8>& Variants, USplineComponent* OutRoute, TArray<float>& OutSectionStarts) const;

protected:
	virtual void BeginPlay() override;

private:
	const FHoeRailLine* FindLine(int32 Section, int32 Variant) const;
	int32 CountVariants(int32 Section) const;

	/** Выбранный вариант каждого перегона. */
	UPROPERTY(Replicated)
	TArray<uint8> Switches;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> TrackMeshes;
};
