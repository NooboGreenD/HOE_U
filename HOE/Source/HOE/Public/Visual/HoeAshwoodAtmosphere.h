#pragma once

#include "GameFramework/Actor.h"
#include "Weather/HoeWeatherDirector.h"
#include "HoeAshwoodAtmosphere.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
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
 * Визуально-атмосферный контур и диорама ландмарков «Пепельного бора» (спринт 16, F2.2):
 * 1) Реактивная атмосфера фаз Резонанса (Покой -> Тревога -> Явь) по канону docs/03 §5, §8, §10:
 *    - Покой: тёплый ржаво-янтарный «вечер Синода» (ref-01), мягкий туман, хроматика 0;
 *    - Тревога: сгущающаяся сизо-охристая дымка, усиление виньетки;
 *    - Явь: плотный холодный циан-туман («Звенящий туман») и хроматическая аберрация (строго в Яви).
 * 2) Смена дня и ночи по часам AHoeWorldClock: солнце карты идёт по небу, ночью светит Мельница с Венцом (ref-33, ref-34, ref-44).
 *    Мельница видна и днём, бледная; в прилив она ближе и янтарная.
 * 3) Инстансированные 3D-ландмарки 3 подзон кольца «Бор-Пассажа» (docs/13 §6, §13, всего 7 ISM = минимум draw calls):
 *    - Подзона 1 «Лес Осколков»: лиственницы 22–34 м с неопадающей ржаво-оранжевой хвоей и кольцами Жил;
 *    - Подзона 2 «Смолокуренная вырубка»: кирпичные смолокурни, закопчённые трубы, штабеля тёса и тёплый горн;
 *    - Подзона 3 «Капище-озеро»: тёмное водное зеркало, кольцо обетных огней и 46-метровый готический шпиль Осколка.
 */
UCLASS()
class HOE_API AHoeAshwoodAtmosphere : public AActor
{
	GENERATED_BODY()

public:
	AHoeAshwoodAtmosphere();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Включить построение 3D-ландмарков подзон вокруг кольца станции «Бор-Пассаж» (вызывается до FinishSpawning). */
	void SetBuildSubzoneLandmarks(bool bInBuild) { bBuildSubzoneLandmarks = bInBuild; }

	/** Применить визуальный профиль текущей фазы Резонанса (вызывается на сервере и клиентах). */
	void ApplyResonancePhase(EHoeResonanceState State);

	/** Обновить все контроллеры атмосферы в мире под текущее состояние AHoeWeatherDirector. */
	static void RefreshWorldAtmosphere(UWorld* World);

	/** Найти или создать контроллер атмосферы в мире (на сервере). */
	static AHoeAshwoodAtmosphere* GetOrSpawn(UWorld* World, const FTransform& Transform, bool bWithLandmarks);

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	UFUNCTION()
	void OnRep_BuildLandmarks();

	void RebuildBiomeLandmarks();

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
	/** 1 днём, 0 ночью. */
	float Daylight = 1.0f;
	double ShownSunAngle = -1.0;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Atmosphere")
	TObjectPtr<UExponentialHeightFogComponent> FallbackFogComp;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Atmosphere")
	TObjectPtr<UPostProcessComponent> PostProcessComp;

	// --- Инстансированные строительные слои диорамы «Пепельного бора» (NoCollision, 1 draw call на палитру) ---
	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> TimberISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> LarchFoliageISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> FieldstoneISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> KilnBrickISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> ShrineMetalISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> LakeWaterISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> WarmEmberISM;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Landmarks")
	TObjectPtr<UInstancedStaticMeshComponent> ColdVeinISM;

	// --- Контрастные источники света (docs/03 §2: тёплый огонь человека vs холодный пульс Жилы, без теней для FPS) ---
	UPROPERTY(VisibleAnywhere, Category = "HOE|Lighting")
	TObjectPtr<UPointLightComponent> KilnHearthLight;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Lighting")
	TObjectPtr<UPointLightComponent> ShrineVotiveLight;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Lighting")
	TObjectPtr<UPointLightComponent> ShrineShardColdLight;

	UPROPERTY(ReplicatedUsing = OnRep_BuildLandmarks)
	bool bBuildSubzoneLandmarks = false;

	bool bLandmarksBuilt = false;
};
