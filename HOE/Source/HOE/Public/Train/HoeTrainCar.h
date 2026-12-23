#pragma once

#include "GameFramework/Actor.h"
#include "HoeTrainCar.generated.h"

class AHoeTrainSegment;
class UHoeSmokeTrailComponent;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;

/**
 * Единица «Вечного Состава», передвижного города (docs/assets/concepts/concept-07-eternal-train.png).
 * Роли 0..3: рабочие вагоны (касса, таверна+летописец, лазарет+цех, купе VWS), открыты два этажа с лестницей.
 * Роли 4..NumCars-1: жилые вагоны, внизу сквозная улица с лавками и комнатами, наверху коридор семейных кают.
 * TenderRole и LocomotiveRole: тендер и паровоз перед вагоном 0. В кабину входят по ступеням с обоих бортов или из вагона 0 по мостику тендера.
 * Коллизию даёт набор кубов Parts (его заполняет ApplyCarRoleConfig), он же служит грейбоксом без моделей.
 * Включён PrimaryActorTick + зависимость от AHoeTrainSegment, чтобы CMC гарантированно тикал после вагона.
 */
UCLASS()
class HOE_API AHoeTrainCar : public AActor
{
	GENERATED_BODY()

public:
	AHoeTrainCar();

	static constexpr int32 NumServiceCars = 4;
	static constexpr int32 NumCars = 12;
	static constexpr int32 TenderRole = 100;
	static constexpr int32 LocomotiveRole = 101;
	static constexpr int32 LocalCoachRole = 102;
	static constexpr int32 LocalFreightRole = 103;
	static constexpr int32 PassengerEconomyRole = 104;
	static constexpr int32 PassengerRestaurantRole = 105;
	static constexpr int32 PassengerCoupeRole = 106;
	static constexpr int32 PassengerSVRole = 107;
	static constexpr int32 FreightMailRole = 108;
	static constexpr int32 FreightBoxRole = 109;
	static constexpr int32 FreightGondolaRole = 110;
	static constexpr int32 FreightPlatformRole = 111;
	static bool IsContinentalPassenger(int32 Role) { return Role >= PassengerEconomyRole && Role <= PassengerSVRole; }
	static bool IsContinentalFreight(int32 Role) { return Role >= FreightMailRole && Role <= FreightPlatformRole; }

	/** Габарит вагона, см. Верх пола совпадает с верхом перрона AHoeStationHub. */
	static constexpr float CarHalfLengthCm = 800.0f;
	static constexpr float CarHalfWidthCm = 260.0f;
	static constexpr float DeckHeightCm = 110.0f;
	static constexpr float UpperDeckHeightCm = 430.0f;
	static constexpr float CarGapCm = 150.0f;
	/** Пол кабины паровоза и мостика тендера: из вагона 1 в кабину ведут две невысокие ступени. */
	static constexpr float CabFloorCm = 165.0f;
	static constexpr float TenderFloorCm = 138.0f;

	/** Этажность вагона: 2 или 3. */
	static int32 GetStoreys(int32 RoleIndex);
	static float GetHalfLengthCm(int32 RoleIndex);
	float GetHalfLengthCm() const;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaTime) override;

	void InitCarRole(int32 InRoleIndex);
	/** Update the wide 4R running gear and the floor between two moving cars. */
	void PoseWideGear(const TArray<FTransform>& Axles);
	void AlignGangway(const AHoeTrainCar* Behind);
	void SetLocalFreightLoaded(bool bLoaded);
	int32 GetCarRoleIndex() const { return CarRoleIndex; }

	void SetOwningSegment(AHoeTrainSegment* InSegment);
	AHoeTrainSegment* GetTrainSegment() const { return OwningSegment; }

	/** Переместить вагон по сплайну и выставить ComponentVelocity для бесшовной физики пешки. */
	void MoveCarAlongTrack(const FVector& WorldLoc, const FRotator& WorldRot, const FVector& WorldVelocity);

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_CarRoleIndex();

	UFUNCTION()
	void OnRep_OwningSegment();

	void ApplyCarRoleConfig();
	void ConfigureWideDeck();
	void AnimateWideDeck();
	void RefreshKitVisual();
	void BuildRunningGear();
	void UpdateRunningGear();
	void RefreshTickDependency();
	UFUNCTION()
	void OnRep_LocalFreightLoaded();
	UPROPERTY(ReplicatedUsing = OnRep_LocalFreightLoaded)
	bool bLocalFreightLoaded = false;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> LocalFreightVisual;

	UPROPERTY(ReplicatedUsing = OnRep_CarRoleIndex)
	int32 CarRoleIndex = 0;

	UPROPERTY(ReplicatedUsing = OnRep_OwningSegment)
	TObjectPtr<AHoeTrainSegment> OwningSegment;

#if WITH_EDITOR
	friend class AHoeTrainSegment;
#endif
	static constexpr int32 MaxParts = 34;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> KitVisual;

	/** Колёсные пары одного радиуса: оси X в осях вагона. Крутятся по пройденному пути, только рисуются. */
	struct FWheelGroup
	{
		TArray<float> AxlesX;
		float RadiusCm = 36.0f;
	};
	TArray<FWheelGroup> WheelGroups;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> WheelMeshes;

	/** Дышла паровоза: спарник и шатун, левые и правые. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Rods;

	UPROPERTY(Transient)
	TObjectPtr<UHoeSmokeTrailComponent> Smoke;

	UPROPERTY(Transient)
	TObjectPtr<USpotLightComponent> Headlight;

	double RolledCm = 0.0;
	double DrawnRolledCm = -1.0;
	float TrackSpeedCmPerSec = 0.0f;

	/** Кубы корпуса. Имена стабильны: по ним сеть находит базу движения пешки. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	/** Обстановка двух этажей с коллизией: SM_Kit_TrainIn_XX (tools/ue-editor/train_interiors.py). */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> Interior;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UPointLightComponent> CabinLantern;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UPointLightComponent> UpperLantern;
};
