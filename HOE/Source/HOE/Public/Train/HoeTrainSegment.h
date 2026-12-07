#pragma once

#include "GameFramework/Actor.h"
#include "HoeTrainSegment.generated.h"

class AHoeStationHub;
class AHoeTrainCar;

/** Состояние рейса состава «Вечного Состава» (спринт 11). */
UENUM(BlueprintType)
enum class EHoeTrainState : uint8
{
	Docked,    /**< У перрона станции «Бор-Пассаж» */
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

	/**
	 * Точка пути на расстоянии DistanceCm. Вагоны узнают о пути только отсюда:
	 * сейчас это тестовое кольцо станции, а сеть со стрелками вернёт здесь точку маршрута.
	 */
	FVector GetTrackLocation(float DistanceCm) const;

	void UpdateCarsAlongSpline(float HeadSplineDistanceCm, float SpeedCmPerSec);
	void SweepAndClearTrackObstacles();
	static float WrapSplineDistance(float DistanceCm, float LoopLengthCm);
	static float ShortestLoopDelta(float FromCm, float ToCm, float LoopLengthCm);

	UPROPERTY(ReplicatedUsing = OnRep_StationHub)
	TObjectPtr<AHoeStationHub> StationHub;

	UPROPERTY(ReplicatedUsing = OnRep_Cars)
	TArray<TObjectPtr<AHoeTrainCar>> Cars;

	UPROPERTY(ReplicatedUsing = OnRep_TrainState)
	EHoeTrainState TrainState = EHoeTrainState::Docked;

	UPROPERTY(Replicated)
	float ReplicatedDistanceCm = 0.0f;

	UPROPERTY(Replicated)
	float ReplicatedSpeedCmPerSec = 0.0f;

	UPROPERTY(ReplicatedUsing = OnRep_SubzoneIndex)
	int32 CurrentSubzoneIndex = 0;

	/** Защита от повторного удара скотосбрасывателя в соседнем кадре (сервер). */
	TMap<TWeakObjectPtr<AActor>, double> LastCowcatcherHitTime;

	float LocalDistanceCm = 0.0f;
	float ServerLapTravelledCm = 0.0f;
	float DockDwellElapsed = 0.0f;
	bool bClientDistanceInitialized = false;

	/** Смещение центра единицы состава вдоль пути от центра вагона 0 (паровоз и тендер впереди). */
	static float GetTrackOffsetCm(int32 RoleIndex);
	AHoeTrainCar* FindLocomotive() const;
};
