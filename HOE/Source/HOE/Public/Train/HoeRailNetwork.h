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

/** Перрон на линии: где по ней встаёт центр вагона 0. */
struct FHoeRailStop
{
	FString Title;
	int32 Line = INDEX_NONE;
	double AlongCm = 0.0;
};

/** Дорога по графу до перрона. */
struct FHoeRailWay
{
	/** Номера линий по порядку, последняя с перроном. */
	TArray<int32> Lines;
	/** Как ехать дальше, чтобы замкнуть маршрут в стрелке 0. */
	TArray<int32> Rest;
	/** От начала первой линии до перрона. */
	double LengthCm = 0.0;
};

/**
 * Сеть путей провинции (docs/41 §4): направленный граф без тупиков, по линии ездят только вперёд.
 * Маршрут поезда: от стрелки 0 по выбранным линиям, пока он снова не придёт в стрелку 0. Если стрелка ведёт туда, где поезд
 * на этом маршруте уже был, он берёт следующую линию: две ветки не закольцуют его мимо дома.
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

	/** Номера линий замкнутого маршрута от стрелки 0; пусто, если он не замкнут. */
	TArray<int32> GetRouteLines(const TArray<uint8>& Variants) const;

	/** Поставить стрелки Variants на эти линии. */
	void SelectLines(TConstArrayView<int32> LineIndexes, TArray<uint8>& Variants) const;

	/** Сервер: поезд прошёл по карте путей, развилки остаются за ним. Выбор между перроном и обходом не меняется. */
	void ThrowSwitches(TConstArrayView<int32> LineIndexes);

	/**
	 * Кратчайшая дорога от стрелки From до станции Title (docs/41 §4.1). Станции по дороге поезд минует по обходным путям.
	 * Blocked: стрелки, уже занятые маршрутом. Стрелка 0 замыкает круг: дальше неё дорога идёт, только если с неё начата.
	 * Пустой Title: дорога до самой стрелки 0.
	 */
	bool FindWay(int32 From, const TSet<int32>& Blocked, const FString& Title, FHoeRailWay& Out) const;

	const TArray<FHoeRailStop>& GetStops() const;
	double GetLineLengthCm(int32 Line) const;
	int32 GetNextSection(int32 Line) const;

	/** Линия, на которую ведёт стрелка в этом положении. */
	int32 GetLineIndex(int32 Section, int32 Variant) const;

	/**
	 * Собрать замкнутый маршрут. OutSectionStarts: дистанция начала каждого перегона, -1 для тех, что не попали в маршрут.
	 * OutPointStarts: дистанция каждой точки и длина всего маршрута последним числом. На десятках километров float теряет сантиметры.
	 */
	void BuildRoute(const TArray<uint8>& Variants, USplineComponent* OutRoute, TArray<double>& OutSectionStarts, TArray<double>& OutPointStarts) const;

	/** Build the same precise spline from a caller-validated directed ring, not necessarily starting at 0. */
	void BuildClosedPath(TConstArrayView<int32> LineIndexes, USplineComponent* OutRoute, TArray<double>& OutSectionStarts, TArray<double>& OutPointStarts) const;

	/** A dispatching service sets one existing point, including platform/bypass variants. */
	bool SelectServiceLine(int32 LineIndex);

	/** Длина отрезка маршрута от точки Index до доли Alpha, см. Точно на маршрутах в десятки километров, где float сплайна уже груб. */
	static double GetRouteSegmentLength(const USplineComponent& Route, int32 Index, double Alpha = 1.0);

protected:
	virtual void BeginPlay() override;

private:
	const FHoeRailLine* FindLine(int32 Section, int32 Variant) const;
	int32 CountVariants(int32 Section) const;

	/** Линии маршрута по порядку; пусто, если выбранные линии не возвращаются в стрелку 0. */
	TArray<const FHoeRailLine*> WalkRoute(const TArray<uint8>& Variants) const;

	/** Обход графа от From; OutVia: линия, по которой короче всего прийти в стрелку. */
	void Explore(int32 From, const TSet<int32>& Blocked, TMap<int32, double>& OutCost, TMap<int32, int32>& OutVia) const;
	TArray<int32> Unwind(int32 From, int32 To, const TMap<int32, int32>& Via) const;
	void Measure() const;

	/** Считаются один раз: линии и перроны в игре не меняются. */
	mutable TArray<double> LineLengthsCm;
	mutable TArray<FHoeRailStop> Stops;

	/** Выбранный вариант каждого перегона. */
	UPROPERTY(Replicated)
	TArray<uint8> Switches;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> TrackMeshes;
};
