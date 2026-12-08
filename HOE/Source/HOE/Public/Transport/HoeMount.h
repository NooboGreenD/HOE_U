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
 * Лошадь, лесной латунник или паромотоколяска. Седок остаётся пешкой: транспорт крепится к нему, а ходит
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

	static const FHoeMountSpec& GetSpec(EHoeMountKind InKind);
	/** Count, если кода нет. */
	static EHoeMountKind FindKind(const FString& Code);
	/** Что игрок сейчас арендует; на клиенте тоже. */
	static AHoeMount* FindRented(const AHoeCharacter* InRenter);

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
	bool IsAnimal() const { return Kind != EHoeMountKind::Motor; }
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
};

/** Обычный ход персонажа; верхом тело поворачивается по ходу, а ввод проходит через AHoeMount::Steer. */
UCLASS()
class HOE_API UHoeMovement : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	virtual FVector ConsumeInputVector() override;
	virtual FRotator ComputeOrientToMovementRotation(const FRotator& CurrentRotation, float DeltaTime, FRotator& DeltaRotation) const override;
};
