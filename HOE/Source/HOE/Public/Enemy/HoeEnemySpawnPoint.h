#pragma once

#include "GameFramework/Actor.h"
#include "HoeEnemySpawnPoint.generated.h"

class AHoeDummyEnemy;
class AHoeWeatherDirector;
class UArrowComponent;
class USphereComponent;

/** Что появляется на точке. */
UENUM(BlueprintType)
enum class EHoeSpawnPointKind : uint8
{
	Enemies        UMETA(DisplayName = "Враги"),
	Manifestation  UMETA(DisplayName = "Очаг Явления")
};

/**
 * Точка появления врагов или очага «Явления», расставляется на карте вручную.
 * Заменяет спавн вокруг игрока: точка держит до MaxAlive живых врагов в своих фазах Резонанса
 * и молчит, пока рядом (MinPlayerDistanceCm) есть живой игрок. Вся логика — на сервере.
 */
UCLASS()
class HOE_API AHoeEnemySpawnPoint : public AActor
{
	GENERATED_BODY()

public:
	AHoeEnemySpawnPoint();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn")
	EHoeSpawnPointKind Kind = EHoeSpawnPointKind::Enemies;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn")
	bool bSpawnEnabled = true;

	/** Название места для оповещения игроков об очаге, напр. «у лесопилки». */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn")
	FString PlaceName;

	/** Пока живой игрок ближе этого расстояния, на точке никто не появляется. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn", meta = (ClampMin = "0", Units = "cm"))
	float MinPlayerDistanceCm = 1500.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	TSubclassOf<AHoeDummyEnemy> EnemyClass;

	/** Сколько врагов этой точки может быть живо одновременно. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (ClampMin = "1", ClampMax = "12", EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	int32 MaxAlive = 1;

	/** Враги появляются в случайном месте этого круга. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (ClampMin = "0", Units = "cm", EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	float SpawnRadiusCm = 300.0f;

	/** Через сколько секунд после гибели враг появится снова. 0 = не возрождается. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (ClampMin = "0", Units = "s", EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	float RespawnSeconds = 60.0f;

	/** Фазы Резонанса, в которых точка выпускает врагов. Уже вышедшие при смене фазы остаются. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (DisplayName = "Покой", EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	bool bActiveInCalm = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (DisplayName = "Тревога", EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	bool bActiveInAlarm = true;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Spawn|Enemies", meta = (DisplayName = "Явь", EditCondition = "Kind == EHoeSpawnPointKind::Enemies"))
	bool bActiveInManifest = true;

	/** Сколько врагов этой точки сейчас живо (сервер). */
	UFUNCTION(BlueprintPure, Category = "HOE|Spawn")
	int32 GetAliveCount() const;

	/** Ближе MinPlayerDistanceCm есть живой игрок. */
	bool IsPlayerTooClose() const;

	/** Позиция на земле под точкой (Offset — смещение по XY). */
	FVector GetGroundLocation(const FVector& Offset = FVector::ZeroVector) const;

	/** Есть ли на карте хоть одна включённая точка этого вида. */
	static bool HasAny(const UWorld* World, EHoeSpawnPointKind InKind);

	/** Случайная включённая точка вида, рядом с которой нет игроков. nullptr, если все заняты. */
	static AHoeEnemySpawnPoint* PickFree(const UWorld* World, EHoeSpawnPointKind InKind);

	/** Ближайшая к From включённая точка вида, рядом с которой нет игроков. */
	static AHoeEnemySpawnPoint* FindNearestFree(const UWorld* World, EHoeSpawnPointKind InKind, const FVector& From);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
#if WITH_EDITOR
	virtual void OnConstruction(const FTransform& Transform) override;
#endif

private:
	struct FSlot
	{
		TWeakObjectPtr<AHoeDummyEnemy> Enemy;
		double ReadyTime = 0.0;
		bool bOccupied = false;
	};

	void TickSpawn();
	bool IsActiveInCurrentPhase();
	AHoeDummyEnemy* SpawnOne();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Spawn")
	TObjectPtr<UArrowComponent> Arrow;

	/** Видно только в редакторе: круг появления. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Spawn")
	TObjectPtr<USphereComponent> RadiusPreview;

	TArray<FSlot> Slots;
	TWeakObjectPtr<AHoeWeatherDirector> Director;
	FTimerHandle SpawnTimerHandle;
};
