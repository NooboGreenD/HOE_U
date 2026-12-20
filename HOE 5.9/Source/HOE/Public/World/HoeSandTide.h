#pragma once

#include "GameFramework/Actor.h"
#include "HoeSandTide.generated.h"

class UInstancedStaticMeshComponent;

UENUM(BlueprintType)
enum class EHoeSandTidePhase : uint8
{
	Calm,
	Siren,
	Tide
};

/**
 * Песчаный прилив Каймы ржавых дюн (ref-62, docs/17 §2.4, docs/41 §6.9).
 * Сирена предупреждает за SirenSeconds, затем валы песка проходят через посёлок вдоль оси X. Кто не поднялся на галереи, того сбивает и ранит.
 * Отлив обнажает руду: короткое время её можно собрать. Фаза считается по серверному времени и у всех одинакова.
 */
UCLASS()
class HOE_API AHoeSandTide : public AActor
{
	GENERATED_BODY()

public:
	AHoeSandTide();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintPure, Category = "HOE|Tide")
	EHoeSandTidePhase GetPhase() const;

	/** Секунд до следующего удара волны; 0, пока прилив идёт. */
	UFUNCTION(BlueprintPure, Category = "HOE|Tide")
	float GetSecondsToTide() const;

	/** Для проверки: сдвинуть часы так, чтобы сирена включилась сейчас. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Tide")
	void SoundSirenNow();

	static constexpr double SirenSeconds = 45.0;
	static constexpr double TideSeconds = 60.0;

	/** От прилива до прилива, с: сжатый цикл Мельницы. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Tide")
	float PeriodSeconds = 600.0f;

	/** Полуразмеры места, по которому проходит песок: вдоль и поперёк хода. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Tide")
	FVector2D HalfSizeCm = FVector2D(48000.0, 24000.0);

	/** Выше этого над песком волна не достаёт. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Tide")
	float SafeHeightCm = 300.0f;

protected:
	virtual void BeginPlay() override;

private:
	double Clock() const;
	/** Где сейчас гребень вала с этим номером, по оси X актора. */
	double RidgeAt(int32 Ridge) const;
	bool GroundAt(const FVector& Where, FVector& OutGround) const;
	void TellNearby(const FString& Text, const FColor& Color, float Seconds) const;
	void StrikePlayers();
	void BareOre();
	void ShowRidges();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Tide")
	TObjectPtr<UInstancedStaticMeshComponent> Ridges;

	EHoeSandTidePhase LastPhase = EHoeSandTidePhase::Calm;
	double ClockShift = 0.0;
	/** Когда вал снова может сбить этого игрока. */
	TMap<TWeakObjectPtr<AActor>, double> NextStrike;
	double NextSiren = 0.0;
};
