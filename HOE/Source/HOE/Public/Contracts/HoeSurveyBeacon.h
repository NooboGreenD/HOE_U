#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeSurveyBeacon.generated.h"

class UStaticMeshComponent;

/**
 * Межевая веха / столб памяти металла «Пепельного бора» (спринт 14, эпик E3, docs/11 §4.1, §4.4).
 * Стоит на карте (tools/ue-editor/place_station_surroundings.py), задания ищут её по коду места:
 * - ShardWoods («Лес Осколков»),
 * - PitchKiln («Смолокуренная вырубка»),
 * - ShrineLake («Капище-озеро»),
 * Полевая веха доступна для быстрого полевого прогона по клавише L.
 */
UCLASS()
class HOE_API AHoeSurveyBeacon : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeSurveyBeacon();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	void ConfigureLandmark(FName InLandmarkTag, const FString& InTitle, const FString& InMemoryNote, bool bInUniversalFieldBeacon = false);

	virtual void Interact(APawn* Interactor) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Contracts")
	TObjectPtr<UStaticMeshComponent> BaseMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Contracts")
	TObjectPtr<UStaticMeshComponent> SpireMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Contracts")
	TObjectPtr<UStaticMeshComponent> TuningRingMesh;

	UPROPERTY(Replicated, EditAnywhere, Category = "HOE|Contracts")
	FName LandmarkTag = TEXT("ShardWoods");

	UPROPERTY(Replicated, EditAnywhere, Category = "HOE|Contracts")
	FString LandmarkTitle = TEXT("Полевая межевая веха");

	UPROPERTY(Replicated, EditAnywhere, Category = "HOE|Contracts")
	FString MemoryNote = TEXT("Старая латунь хранит гул прошедшего состава и тёплый след жилы");

	/** Полевая веха (спавн клавишей L) подходит под любой тег подзоны для быстрого стендового теста. */
	UPROPERTY(Replicated, EditAnywhere, Category = "HOE|Contracts")
	bool bUniversalFieldBeacon = true;

	/** Защита от мгновенного повторного снятия одной и той же стационарной вехи (ключ — позывной/ID игрока). */
	TMap<FString, double> LastSurveyTimeByPlayer;
};
