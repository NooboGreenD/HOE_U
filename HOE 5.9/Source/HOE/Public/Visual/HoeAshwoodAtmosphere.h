#pragma once

#include "GameFramework/Actor.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeProfile.h"
#include "HoeAshwoodAtmosphere.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInstanceDynamic;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMeshComponent;

/** Туман и обработка кадра одной фазы Резонанса. */
struct FHoeResonanceLook
{
	FLinearColor FogColor = FLinearColor::Black;
	FLinearColor Tint = FLinearColor::White;
	float FogDensity = 0.0f;
	float FogFalloff = 0.0f;
	float Fringe = 0.0f;
	float Vignette = 0.0f;
};

/**
 * Небо, туман и обработка кадра по фазам Резонанса и часам мира (спринт 16, F2.2):
 * 1) Реактивная атмосфера фаз Резонанса (Покой -> Тревога -> Явь) по канону docs/03 §5, §8, §10:
 *    - Покой: тёплый ржаво-янтарный «вечер Синода» (ref-01), мягкий туман, хроматика 0;
 *    - Тревога: сгущающаяся сизо-охристая дымка, усиление виньетки;
 *    - Явь: плотный холодный циан-туман («Звенящий туман») и хроматическая аберрация (строго в Яви).
 * 2) Смена дня и ночи по часам AHoeWorldClock: солнце карты идёт по небу, ночью светит Мельница с Венцом (ref-33, ref-34, ref-44).
 *    Мельница видна и днём, бледная; в прилив она ближе и янтарная.
 */
UCLASS()
class HOE_API AHoeAshwoodAtmosphere : public AActor
{
	GENERATED_BODY()

public:
	AHoeAshwoodAtmosphere();

	/** Применить визуальный профиль текущей фазы Резонанса (вызывается на сервере и клиентах). */
	void ApplyResonancePhase(EHoeResonanceState State);

	/** Обновить все контроллеры атмосферы в мире под текущее состояние AHoeWeatherDirector. */
	static void RefreshWorldAtmosphere(UWorld* World);

	/** Найти или создать контроллер атмосферы в мире (на сервере). */
	static AHoeAshwoodAtmosphere* GetOrSpawn(UWorld* World);

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	// --- Небо ---
	/** Свет и небо карты, модели Мельницы, Венца и звёзд. */
	void FindSky();
	void UpdateSky();
	void ApplyLook();

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> SkyMeshes;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> SkyMaterials;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Lighting")
	TObjectPtr<UDirectionalLightComponent> MoonLight;

	TWeakObjectPtr<UDirectionalLightComponent> Sun;
	TWeakObjectPtr<USkyLightComponent> SkyLight;
	TWeakObjectPtr<USkyAtmosphereComponent> SkyAir;
	TArray<TWeakObjectPtr<UExponentialHeightFogComponent>> MapFogs;
	float MapSkyLightIntensity = 1.0f;
	FLinearColor MapSkyLightColor = FLinearColor::White;

	FHoeResonanceLook Look;
	FHoeResonanceLook WantedLook;
	bool bLookKnown = false;
	/** Край, в котором стоит камера: у него может быть свой туман. */
	TWeakObjectPtr<const class AHoeDistrictMap> Region;

	/** Климат там, где камера: у района свой или листа. Меняется — атмосфера пересчитывается. */
	TOptional<EHoeBiomeId> RegionClimate;
	float ClimateCheck = 0.0f;
	/** 1 днём, 0 ночью. */
	float Daylight = 1.0f;
	double ShownSunAngle = -1.0;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Atmosphere")
	TObjectPtr<UExponentialHeightFogComponent> FallbackFogComp;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Atmosphere")
	TObjectPtr<UPostProcessComponent> PostProcessComp;
};
