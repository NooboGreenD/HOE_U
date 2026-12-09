#pragma once

#include "Interaction/HoeInteractable.h"
#include "Weather/HoeWeatherDirector.h"
#include "HoeBellbirdPerch.generated.h"

class UStaticMeshComponent;

/**
 * Насест птиц-Звонарей «Пепельного бора» (спринт 17, docs/12 §2, §4.1: Класс угрозы I).
 * Канон: «птицы-подражатели; кодовые мелодии станций | перо-камертон; молчание = перед Тревогой».
 * В фазе «Покой» стайка сидит на жерди и поёт станционный код ([E] — снять перо-камертон / прогноз);
 * при переходе в «Тревогу» или «Явь» Звонари мгновенно смолкают и прячутся (диегетический индикатор без UI).
 */
UCLASS()
class HOE_API AHoeBellbirdPerch : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeBellbirdPerch();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Interact(APawn* Interactor) override;

	/** Смолкнуть на время, какой бы ни была погода: местная Тревога (сервер). */
	void Hush(float Seconds);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void ApplyGreyboxPalette() override;

private:
	UFUNCTION()
	void OnRep_FlockSinging();

	void SyncWithWeather();
	void RefreshBirdVisuals();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> PostMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> PerchBarMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> BirdMeshA;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> BirdMeshB;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Bestiary")
	TObjectPtr<UStaticMeshComponent> BirdMeshC;

	UPROPERTY(ReplicatedUsing = OnRep_FlockSinging)
	bool bFlockSinging = true;

	double NextFeatherHarvestRealSec = 0.0;
	double HushedUntil = 0.0;
	FTimerHandle WeatherPollTimerHandle;
};
