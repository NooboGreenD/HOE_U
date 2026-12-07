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

	void InitStationHub(AHoeStationHub* InHub);

	/** Сервер: отправить от перрона / дёрнуть стоп-кран в поле / продолжить путь к станции. */
	void RequestDepartOrToggleStop();

	EHoeTrainState GetTrainState() const { return TrainState; }
	int32 GetCurrentSubzoneIndex() const { return CurrentSubzoneIndex; }

	/** Станция, у которой стоит или к которой идёт поезд. */
	const FString& GetStopTitle() const { return StopTitle; }

	/** Станция, у которой стоит поезд; nullptr в пути (сервер). */
	AHoeStationHub* GetDockedHub() const;

	static const TCHAR* GetTrainStateName(EHoeTrainState State);
	static const TCHAR* GetSubzoneName(int32 SubzoneIndex);

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_StationHub();

	UFUNCTION()
	void OnRep_Cars();

	UFUNCTION()
	void OnRep_TrainState();

	UFUNCTION()
	void OnRep_SubzoneIndex();

	/** Замкнутый путь поезда: маршрут по сети путей, а на карте без сети тестовое кольцо станции. */
	const USplineComponent* GetTrack() const;
	double GetTrackLengthCm() const;
	FVector GetTrackLocation(double DistanceCm) const;

	/** Собрать маршрут заново, если сменились стрелки. */
	void RefreshRoute();
	/** Сервер: принять положение стрелок для перегонов, на которых сейчас нет ни одного вагона. */
	void ApplySwitches();
	/** Сервер: расстояние до следующей остановки по ходу; для кольца полный круг. */
	/** Дистанция перрона на текущем маршруте. */
	double GetDockCm(const AHoeStationHub& Hub) const;
	double FindNextStop(AHoeStationHub*& OutHub) const;
	void ArriveAtStop();
	FString GetPlaceName() const;

	void UpdateCarsAlongSpline(double HeadSplineDistanceCm, float SpeedCmPerSec);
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

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<USplineComponent> RouteSpline;

	TArray<uint8> BuiltSwitches;
	TArray<double> SectionStartsCm;
	TArray<double> PointStartsCm;

	UPROPERTY(ReplicatedUsing = OnRep_Cars)
	TArray<TObjectPtr<AHoeTrainCar>> Cars;

	UPROPERTY(ReplicatedUsing = OnRep_TrainState)
	EHoeTrainState TrainState = EHoeTrainState::Docked;

	UPROPERTY(Replicated)
	double ReplicatedDistanceCm = 0.0;

	UPROPERTY(Replicated)
	float ReplicatedSpeedCmPerSec = 0.0f;

	UPROPERTY(ReplicatedUsing = OnRep_SubzoneIndex)
	int32 CurrentSubzoneIndex = 0;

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
	static float GetTrackOffsetCm(int32 RoleIndex);
	AHoeTrainCar* FindLocomotive() const;
};
