#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoePulseSled.generated.h"

class ACharacter;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Стоянка пульс-саней у устья туннеля-Жилы (ref-68, docs/22 §3.4, docs/41 §6.8).
 * Пульс Жилы меняет сторону раз в TurnSeconds: сани уходят только по ходу пульса. Резчики берут плату, своих возят даром.
 * В Явь стенки сжимаются и устье закрыто.
 */
UCLASS()
class HOE_API AHoePulseSledStop : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoePulseSledStop();

	virtual void Interact(APawn* Interactor) override;

	/** Пульс сейчас уходит от этого устья. */
	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	bool IsPulseLeaving() const;

	/** Сколько секунд до смены пульса. */
	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	float GetSecondsToTurn() const;

	/** Явь: туннель закрыт. */
	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	bool IsSqueezed() const;

	static constexpr double TurnSeconds = 60.0;
	static constexpr int32 TollWheels = 5;
	static constexpr int32 FriendRep = 20;

	/** Ось туннеля от этого устья до другого, мировые сантиметры, по полу. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Vein")
	TArray<FVector> Route;

	/** Куда гонит чётный пульс: у двух устьев одного туннеля значения разные. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Vein")
	bool bEvenPulse = true;

	/** Паровая канатка (ref-59, docs/41 §6.9): те же правила проезда, но без пульса. Ходит в обе стороны ровным ходом, в Явь стоит. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Vein")
	bool bCableway = false;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Vein")
	TObjectPtr<UStaticMeshComponent> StopBody;
};

/**
 * Сани в пути. Жила гонит по стенкам волны: зацеп (E) на светлой волне разгоняет, в темноте крюк срывается.
 * Пропущенная волна тормозит. В Тревогу пульс сбивается и пропуск останавливает сани рывком, в Явь стенки жмут Тленом.
 */
UCLASS()
class HOE_API AHoePulseSled : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoePulseSled();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Сервер: посадить игрока и поехать. */
	void Launch(ACharacter* InRider, const TArray<FVector>& InRoute, bool bInCableway);

	bool IsCableway() const { return bCableway; }

	/** Яркость волны у саней, 0..1. */
	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	float GetWave() const { return WaveAt(0.0); }

	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	bool IsWaveBright() const { return GetWave() > BrightAbove; }

	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	bool IsHooked() const { return bHooked; }

	UFUNCTION(BlueprintPure, Category = "HOE|Vein")
	float GetSpeedCm() const { return SpeedCm; }

	static constexpr float BrightAbove = 0.6f;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnRep_Rider(ACharacter* Old);

	double ServerNow() const;
	float WaveAt(double SecondsAgo) const;
	void NextWave(double Now);
	void PlaceOnRoute();
	void Seat(ACharacter* Char);
	void Unseat(ACharacter* Char);
	void Finish();

	UPROPERTY(ReplicatedUsing = OnRep_Rider)
	TObjectPtr<ACharacter> Rider;

	UPROPERTY(Replicated)
	TArray<FVector> Route;

	/** Пройдено по оси, см: сервер ведёт, клиент досчитывает между посылками. */
	UPROPERTY(Replicated)
	float Distance = 0.0f;

	UPROPERTY(Replicated)
	float SpeedCm = 0.0f;

	UPROPERTY(Replicated)
	double WaveStart = 0.0;

	UPROPERTY(Replicated)
	float WaveSeconds = 3.0f;

	/** На этой волне крюк уже зацеплен или сорван. */
	UPROPERTY(Replicated)
	bool bHooked = false;

	UPROPERTY(Replicated)
	bool bCableway = false;

	float ShownDistance = -1.0f;
	float StallSeconds = 0.0f;
	float SqueezeSeconds = 0.0f;
	float GraceSeconds = 0.0f;
	int32 Caught = 0;
	int32 Waves = 0;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Vein")
	TObjectPtr<UStaticMeshComponent> SledBody;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Vein")
	TObjectPtr<UPointLightComponent> WaveLight;

	/** Светлое кольцо волны: догоняет сани сзади и уходит вперёд. У канатки здесь кабина. */
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Ring;
};
