#pragma once

#include "GameFramework/CharacterMovementComponent.h"
#include "Interaction/HoeInteractable.h"
#include "HoeMount.generated.h"

class AHoeCharacter;
class UBoxComponent;
class UHoeSmokeTrailComponent;
class UStaticMeshComponent;

/** Личный транспорт первой очереди (docs/22 §3-4, docs/43). */
UENUM(BlueprintType)
enum class EHoeMountKind : uint8
{
	Horse,
	Stag,
	Motor,
	/** Лёгкий жилолёт (docs/44): не прокатный, его собирают сами. */
	Flyer,
	Count UMETA(Hidden)
};

/** Всё, чем отличается один транспорт от другого. */
struct FHoeMountSpec
{
	/** Имя в моделях, картинках, сохранении и запросах к прокату. */
	const TCHAR* Code;
	const TCHAR* Title;
	const TCHAR* Ground;
	const TCHAR* Temper;
	/** Канонная скорость, км/ч (docs/22). */
	float Kmh;
	/** Во сколько раз быстрее галоп или жильный дожим. */
	float Boost;
	float Acceleration;
	float Braking;
	/** Градусов в секунду на шагу и на полном ходу. */
	float TurnSlow;
	float TurnFast;
	/** На сколько тело седока выше обычного. */
	float RaiseCm;
	int32 RentWheels;
	int32 DepositWheels;
	int32 PriceWheels;
};

/**
 * Лошадь, лесной латунник, паромотоколяска или жилолёт. Седок остаётся пешкой: транспорт крепится к нему, а ходит
 * UHoeMovement персонажа, поэтому сеть, анти-чит и стриминг мира работают как обычно. Без седока стоит на месте.
 */
UCLASS()
class HOE_API AHoeMount : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeMount();

	/** Столько сантиметров в секунду на каждый канонный км/ч. */
	static constexpr float CmPerKmh = 35.0f;
	static constexpr float RentSeconds = 1800.0f;
	static constexpr float MaxRentSeconds = 7200.0f;
	/** Столько видов держат прокатные дворы: жилолёт стоит в списке последним. */
	static constexpr int32 RentKinds = static_cast<int32>(EHoeMountKind::Flyer);

	/** Жилолёт (docs/22 §3.6): потолок, дальность на одном корме, корм на полную заправку. */
	static constexpr double CeilingCm = 15000.0;
	static constexpr double FeedRangeCm = 2500000.0;
	static constexpr int32 FullFeedOre = 4;
	/** Доля ввода на тягу и на подъём: вместе они не длиннее единицы. */
	static constexpr double AxisShare = 0.7;

	static const FHoeMountSpec& GetSpec(EHoeMountKind InKind);
	/** Count, если кода нет. */
	static EHoeMountKind FindKind(const FString& Code);
	/** Что игрок сейчас арендует; на клиенте тоже. */
	static AHoeMount* FindRented(const AHoeCharacter* InRenter);
	/** Свой жилолёт игрока, если он не на хранении. */
	static AHoeMount* FindFlyer(const AHoeCharacter* InOwner);
	/** Сервер. Место как у SpawnRented. */
	static AHoeMount* SpawnFlyer(AHoeCharacter& InOwner, float InFeed, const FTransform* Place);

	/** Сервер. Без места (Place == nullptr) встаёт рядом с арендатором, когда под ним загрузится земля. */
	static AHoeMount* SpawnRented(AHoeCharacter& InRenter, EHoeMountKind InKind, float Seconds, int32 InDeposit, const FTransform* Place);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	FString GetPromptText() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	EHoeMountKind GetKind() const { return Kind; }

	const FHoeMountSpec& GetSpec() const { return GetSpec(Kind); }
	AHoeCharacter* GetRider() const { return Rider; }
	AHoeCharacter* GetRenter() const { return Renter; }
	int32 GetDeposit() const { return Deposit; }

	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	float GetSecondsLeft() const;

	/** Запас галопа или жильного дожима, 0..1. */
	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	float GetWind() const { return Wind; }

	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	float GetKmh() const;

	/** Почему ход тише или нет рывка; пусто, если всё в порядке. */
	FString GetTroubleText() const;

	/** Предел хода с учётом земли, погоды и рывка. */
	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	float GetMaxSpeedCm() const;

	/** Ввод седока (X вперёд, Y вправо) в направление хода. Только у своего игрока. */
	FVector Steer(const FVector2D& Input, float DeltaSeconds);

	bool IsAnimal() const { return Kind < EHoeMountKind::Motor; }
	bool IsFlyer() const { return Kind == EHoeMountKind::Flyer; }
	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	bool IsFlying() const;
	/** Сытость ячеек, 0..1. */
	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	float GetFeed() const { return Feed; }
	int32 GetOreNeeded() const { return FMath::FloorToInt32((1.0f - Feed) * FullFeedOre + 0.1f); }
	void FeedFull() { Feed = 1.0f; }
	/** Метры над землёй или морем. */
	UFUNCTION(BlueprintPure, Category = "HOE|Transport")
	float GetHeightM() const;
	/** Почему нельзя держаться в воздухе; пусто, если можно. */
	FString GetNoLiftText() const;
	/** Подъём или спуск, см/с, по вводу -1..1 и правилам полёта. */
	double GetClimbCm(double Lift) const;

	/** Сервер. */
	void AddRentSeconds(float Seconds);
	void Release();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void ApplyGreyboxPalette() override {}

private:
	UFUNCTION()
	void OnRep_Rider(AHoeCharacter* Old);
	UFUNCTION()
	void OnRep_Kind();

	void BuildModel();
	void Seat(AHoeCharacter& Char);
	void Unseat(AHoeCharacter& Char);
	/** Высадить с объяснением. */
	void Throw(const FString& Why);
	bool FindGround(const FVector& At, double& OutZ) const;
	bool IsFree(const FVector& Feet, const AActor* Ignore) const;
	void StandNearRenter();
	void TickServer();
	/** Погода Резонанса и земля под ногами. */
	void SenseWorld();
	void Animate(float DeltaSeconds);
	/** У стены камера подходит вплотную: свой седок и транспорт не закрывают вид. */
	void ShowToRider(AHoeCharacter& Char, bool bShow);
	void AnimateLegs(float Speed, float DeltaSeconds);
	static AHoeMount* FindOwned(const AHoeCharacter* InOwner, bool bFlyer);
	static AHoeMount* SpawnOwned(AHoeCharacter& InOwner, EHoeMountKind InKind, float Seconds, int32 InDeposit, float InFeed, const FTransform* Place);
	void TickFlyer(float DeltaSeconds);
	/** Сервер: посадка в городе, вода, удар. */
	void WatchFlight();
	bool CanBoost() const;

	UPROPERTY(ReplicatedUsing = OnRep_Kind)
	EHoeMountKind Kind = EHoeMountKind::Horse;

	UPROPERTY(ReplicatedUsing = OnRep_Rider)
	TObjectPtr<AHoeCharacter> Rider;

	UPROPERTY(Replicated)
	TObjectPtr<AHoeCharacter> Renter;

	/** По серверным часам. */
	UPROPERTY(Replicated)
	double ExpireAt = 0.0;

	UPROPERTY(Replicated)
	int32 Deposit = 0;

	UPROPERTY(Replicated)
	float Feed = 1.0f;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Transport")
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Transport")
	TObjectPtr<USceneComponent> Pivot;

	/** Туловище, голова, хвост, потом ноги парами верх и низ; у коляски кузов и три колеса. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	UPROPERTY(Transient)
	TObjectPtr<UHoeSmokeTrailComponent> Smoke;

	/** Где последний раз ехали по земле, а не по палубе. */
	FVector LastGround = FVector::ZeroVector;
	float LastGroundYaw = 0.0f;
	float GroundFactor = 1.0f;
	float WeatherFactor = 1.0f;
	/** EHoeResonanceState. */
	uint8 Weather = 0;
	float Wind = 1.0f;
	bool bWinded = false;
	bool bBoosting = false;
	bool bPlaced = true;
	bool bShown = true;
	int32 Warned = 0;
	float SenseIn = 0.0f;
	/** Секунд с появления или с тех пор, как сошёл седок. */
	float Age = 0.0f;

	float Phase = 0.0f;
	float Idle = 0.0f;
	float Pitch = 0.0f;
	float SteerYaw = 0.0f;
	float LastYaw = 0.0f;
	double Rolled = 0.0;

	/** Земля под жилолётом по карте природы, не ниже моря. */
	double GroundZ = 0.0;
	bool bGroundKnown = false;
	bool bOverWater = false;
	/** Рядом Осколок: всходы крутят воздух. */
	bool bRough = false;
	bool bMillDay = false;
	bool bWasFlying = false;
	double LastSpeedCm = 0.0;
};

/** Обычный ход персонажа; верхом тело поворачивается по ходу, а ввод проходит через AHoeMount::Steer. */
UCLASS()
class HOE_API UHoeMovement : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	virtual FVector ConsumeInputVector() override;
	virtual FRotator ComputeOrientToMovementRotation(const FRotator& CurrentRotation, float DeltaTime, FRotator& DeltaRotation) const override;
	virtual FVector ConstrainInputAcceleration(const FVector& InputAcceleration) const override;
	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override;
	virtual void UpdateCharacterStateBeforeMovement(float DeltaSeconds) override;
	virtual void UpdateCharacterStateAfterMovement(float DeltaSeconds) override;

private:
	/** Жилолёт, на котором сидит персонаж. */
	AHoeMount* GetFlyer() const;
};
