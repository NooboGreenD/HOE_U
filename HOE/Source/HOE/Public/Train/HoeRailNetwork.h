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

	/** Стрелка, с которой линия начинается. Несколько линий с одним номером: варианты, между которыми она выбирает. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail", meta = (ClampMin = "0"))
	int32 Section = 0;

	/** Стрелка, в которой линия кончается. -1: следующая по номеру, последняя смыкается с нулевой. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail", meta = (ClampMin = "-1"))
	int32 NextSection = INDEX_NONE;

	/** Точки по ходу движения в осях актора, примерно через 20 м. Линии перегона начинаются и кончаются в общих точках стрелок. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Rail", meta = (MakeEditWidget = true))
	TArray<FVector> Points;
};

/**
 * Сеть путей провинции (docs/21 §4): направленный граф без тупиков, по линии ездят только вперёд.
 * Маршрут поезда: от стрелки 0 по выбранным линиям, пока он снова не придёт в стрелку 0.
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

	/** Собрать замкнутый маршрут. OutSectionStarts: дистанция начала каждого перегона, -1 для тех, что не попали в маршрут. */
	void BuildRoute(const TArray<uint8>& Variants, USplineComponent* OutRoute, TArray<float>& OutSectionStarts) const;

protected:
	virtual void BeginPlay() override;

private:
	const FHoeRailLine* FindLine(int32 Section, int32 Variant) const;
	int32 CountVariants(int32 Section) const;

	/** Линии маршрута по порядку; пусто, если выбранные линии не возвращаются в стрелку 0. */
	TArray<const FHoeRailLine*> WalkRoute(const TArray<uint8>& Variants) const;

	/** Выбранный вариант каждого перегона. */
	UPROPERTY(Replicated)
	TArray<uint8> Switches;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> TrackMeshes;
};
