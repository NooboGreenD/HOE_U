#pragma once

#include "GameFramework/Actor.h"
#include "HoeTrainSegment.generated.h"

class AHoeRailNetwork;
class AHoeStationHub;
class AHoeTrainCar;
class USplineComponent;

/** Состояние рейса состава «Вечного Состава» (спринт 11). */
UENUM(BlueprintType)
enum class EHoeTrainState : uint8
{
	Docked,    /**< У перрона станции */
	Departing, /**< Разгон от станции */
	Cruising,  /**< Крейсерский ход по ветке Пепельного бора */
	Braking,   /**< Торможение и стыковка к перрону */
	Halted     /**< Стоп-кран в подзоне бора (высадка в рейд) */
};

/** Дорога поезда до станции, выбранной на карте путей. */
struct FHoeTrainPlan
{
	/** Положение стрелок, при котором поезд идёт по этой дороге. */
	TArray<uint8> Switches;
	/** Линии от поезда до станции: их показывает карта. */
	TArray<int32> Lines;
	double LengthCm = 0.0;
	/** false: сначала через узел Бор-Пассажа, там дорога собирается заново. */
	bool bDirect = false;
	/** Хвост и голова по разные стороны стрелки 0: стрелки пока не трогаем. */
	bool bWait = false;
};

/**
 * «Вечный Состав», передвижной город: паровоз, тендер и 12 вагонов в 2–3 этажа, около 240 м (docs/02 §6.7, docs/04 §12).
 * В Cars сначала идут вагоны 0..11, затем тендер и паровоз.
 * Вагон 0: касса контрактов + барометр Резонанса / рычаг хода + скотосбрасыватель.
 * Вагон 1: вагон-таверна (rumor-движок -> процедурные контракты в кассу + сбитень).
 * Вагон 2: вагон-лазарет (Агра и Отец Медь: HP + очистка Тлена) + верстак цеха.
 */
UCLASS()
class HOE_API AHoeTrainSegment : public AActor
{
	GENERATED_BODY()

public:
	AHoeTrainSegment();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaTime) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	void InitStationHub(AHoeStationHub* InHub);

	/** Сервер: отправить от перрона / дёрнуть стоп-кран в поле / продолжить путь к станции. */
	void RequestDepartOrToggleStop();

	EHoeTrainState GetTrainState() const { return TrainState; }

	/** Станция, у которой стоит или к которой идёт поезд. */
	const FString& GetStopTitle() const { return StopTitle; }

	/**
	 * Сервер: вести поезд к станции (docs/41 §4.2), промежуточные он проходит без остановки. У перрона отправится сам через
	 * TrainStationDwellSeconds или сразу по рычагу. Пустая строка или та же станция: снять назначение. Возвращает ответ игроку.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|Train")
	FString SetDestination(const FString& Title);

	/** Станция, выбранная на карте путей; пусто, если поезд ходит по стрелкам. */
	UFUNCTION(BlueprintPure, Category = "HOE|Train")
	const FString& GetDestination() const { return Destination; }

	/** Как поезду проехать к станции с того места, где он сейчас. Считается и у клиента. */
	bool FindPlan(const FString& Title, FHoeTrainPlan& Out) const;
	float GetCruiseSpeedCm() const;

	/** Регулятор паровоза от 0 до RegulatorNotches: доля полного хода. Его двигает машинист (AHoeDriverSeat). */
	static constexpr int32 RegulatorNotches = 4;
	int32 GetRegulator() const { return Regulator; }
	float GetSpeedCm() const { return ReplicatedSpeedCmPerSec; }
	/** Сервер: сдвинуть регулятор. С нуля состав трогается, на нуле останавливается там, где едет. */
	void MoveRegulator(int32 Notches);
	/** Сервер: машинист сел или встал. С машинистом состав сам от перрона не уходит. */
	void SetDriven(bool bInDriven);

	/** Станция, у которой стоит поезд; nullptr в пути (сервер). */
	AHoeStationHub* GetDockedHub() const;

	static const TCHAR* GetTrainStateName(EHoeTrainState State);
#if WITH_EDITOR
	/** Sweep a directed loop in an isolated docked PIE session. Leaves the switch network unchanged. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Tests")
	TArray<double> AuditWesternLoop(const TArray<int32>& LineIndices);
#endif

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_StationHub();

	UFUNCTION()
	void OnRep_Cars();

	UFUNCTION()
	void OnRep_TrainState();


	/** Замкнутый путь поезда: маршрут по сети путей, а на карте без сети тестовое кольцо станции. */
	const USplineComponent* GetTrack() const;
	double GetTrackLengthCm() const;
	FVector GetTrackLocation(double DistanceCm) const;

	/** Собрать маршрут заново, если сменились стрелки. */
	void RefreshRoute();
	/** Сервер: принять положение стрелок для перегонов, на которых сейчас нет ни одного вагона. */
	void ApplySwitches();
	/** Сервер: перестроить маршрут; дистанция поезда пересчитывается, на месте он не сдвигается. */
	void ApplyRoute(const TArray<uint8>& NewSwitches);
	/** Сервер: начать рейс до ближайшей остановки по маршруту. */
	void StartTrip();
	/** Сервер: повести поезд к выбранной станции, если она уже не на маршруте. */
	void UpdateDestination();
	/** Перегон под этой дистанцией маршрута. */
	int32 SectionAt(double DistanceCm) const;
	double GetHeadOffsetCm() const;
	double GetTailOffsetCm() const;
	/** Ближе этого поезд на ходу остановиться не успеет. */
	double GetMinAheadCm() const;
	/** Дистанция перрона на текущем маршруте. */
	double GetDockCm(const AHoeStationHub& Hub) const;
	/** Расстояние до следующей остановки по ходу; без остановок полный круг и пустой OutHub. */
	double FindNextStop(AHoeStationHub*& OutHub) const;
	void ArriveAtStop();
	FString GetPlaceName() const;

	void UpdateCarsAlongSpline(double HeadSplineDistanceCm, float SpeedCmPerSec);
	/** Reserve the occupied extent and enough blocks ahead for a safe stop. */
	double ReserveRouteBlocks();
	void SweepAndClearTrackObstacles();
	static double WrapSplineDistance(double DistanceCm, double LoopLengthCm);
	static double ShortestLoopDelta(double FromCm, double ToCm, double LoopLengthCm);

	UPROPERTY(ReplicatedUsing = OnRep_StationHub)
	TObjectPtr<AHoeStationHub> StationHub;

	/** Сеть путей карты; пусто на карте с тестовым кольцом. */
	UPROPERTY(Replicated)
	TObjectPtr<AHoeRailNetwork> Network;

	/** Стрелки, по которым едет этот поезд. Реплицируются вместе с дистанцией: она отсчитана по этому маршруту. */
	UPROPERTY(Replicated)
	TArray<uint8> RouteSwitches;

	/** У какой станции стоит или к какой идёт поезд. */
	UPROPERTY(Replicated)
	FString StopTitle;

	/** Выбор игроков на карте путей. */
	UPROPERTY(Replicated)
	FString Destination;

	/** Сервер: маршрут уже ведёт к Destination или пока только к узлу Бор-Пассажа. */
	bool bDriven = false;
	bool bOnWay = false;
	bool bViaHome = false;
	float PlanElapsed = 0.0f;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<USplineComponent> RouteSpline;

	TArray<uint8> BuiltSwitches;
	TArray<double> SectionStartsCm;
	TArray<double> PointStartsCm;
	TSet<int32> ReservedLines;

	UPROPERTY(ReplicatedUsing = OnRep_Cars)
	TArray<TObjectPtr<AHoeTrainCar>> Cars;

	UPROPERTY(ReplicatedUsing = OnRep_TrainState)
	EHoeTrainState TrainState = EHoeTrainState::Docked;

	UPROPERTY(Replicated)
	double ReplicatedDistanceCm = 0.0;

	UPROPERTY(Replicated)
	float ReplicatedSpeedCmPerSec = 0.0f;

	UPROPERTY(Replicated)
	int32 Regulator = 0;


	/** Защита от повторного удара скотосбрасывателя в соседнем кадре (сервер). */
	TMap<TWeakObjectPtr<AActor>, double> LastCowcatcherHitTime;

	double LocalDistanceCm = 0.0;
	/** Рейс от остановки до остановки (сервер). */
	double TripStartCm = 0.0;
	double TripLengthCm = 0.0;
	double TripTravelledCm = 0.0;
	TWeakObjectPtr<AHoeStationHub> TargetHub;
	float DockDwellElapsed = 0.0f;
	bool bClientDistanceInitialized = false;

	/** Смещение центра единицы состава вдоль пути от центра вагона 0 (паровоз и тендер впереди). */
	float GetTrackOffsetCm(int32 RoleIndex) const;
	AHoeTrainCar* FindLocomotive() const;
};
