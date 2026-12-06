#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/HoeBiomeProfile.h"
#include "HoeBiomeManager.generated.h"

class APawn;

/**
 * Региональный контроллер активной провинции из 9 биомов релиза (docs/06 §2–7, docs/13 §5, спринты 22–23 — F3.4/F3.5).
 * Реплицирует выбранный биом на все клиенты, переключает скин станции («один кит — девять кож»),
 * профиль тумана/света AHoeAshwoodAtmosphere, базовую ступень Резонанса и территориальные модификаторы.
 */
UCLASS()
class HOE_API AHoeBiomeManager : public AActor
{
	GENERATED_BODY()

public:
	AHoeBiomeManager();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(BlueprintPure, Category = "HOE|Biome")
	EHoeBiomeId GetActiveBiome() const { return ActiveBiome; }

	const FHoeBiomeProfile& GetActiveProfile() const;

	/** Переключить мир на следующую из 9 релизных провинций [Insert] (сервер). */
	void CycleToNextBiome(APawn* InstigatorPawn = nullptr);

	/** Установить конкретный биом (сервер; используется также при загрузке Persistence). */
	void SetActiveBiome(EHoeBiomeId NewBiome, bool bNotifyPlayers = true);

	/** Найти активный биом мира (безопасный фолбэк — Ashwood). */
	static EHoeBiomeId FindActiveBiome(const UWorld* World);
	static const FHoeBiomeProfile& FindActiveProfile(const UWorld* World);

	/** Найти существующий менеджер биомов или создать его на сервере. */
	static AHoeBiomeManager* GetOrSpawn(UWorld* World);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnRep_ActiveBiome();

	void ApplyBiomeVisualsLocal();
	void EnforceBiomeResonanceRulesServer();
	void BiomeAmbientPulseTick();

	UPROPERTY(ReplicatedUsing = OnRep_ActiveBiome)
	EHoeBiomeId ActiveBiome = EHoeBiomeId::Ashwood;

	FTimerHandle AmbientPulseTimerHandle;
};
