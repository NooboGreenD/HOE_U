#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoeLevelBootstrapSubsystem.generated.h"

/**
 * Процедурный «прототип уровня» «Бор-Пассаж» (Спринт 25 / Фаза F4, docs/07 §9.1).
 *
 * Поскольку в репозитории нет ручного .umap, эта подсистема воспроизводит раскладку
 * полигона F3 (хоткей «,» в AHoeCharacter) в фиксированных мировых координатах, чтобы
 * станция «Бор-Пассаж» + «Вечный Состав» (4 вагона, купе VWS) + биомы + ветки Сезона 1
 * грузились «из коробки» при старте игрового мира, без хоткеев.
 *
 * Включение (опционально, по умолчанию выключено, чтобы не ломать текущие тесты):
 *   - консоль: hoe.AutoBuildBorPassazh 1   (авто-развёртывание на BeginPlay мира)
 *   - консоль: hoe.BuildBorPassazhLevel     (разово в текущем PIE/Game мире)
 * Раскладка идентична docs/LEVEL_BORPASSAZH_PROTOTYPE.md и editor-Python сборщику.
 */
UCLASS()
class HOE_API UHoeLevelBootstrapSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Хук движка: строит уровень на BeginPlay игрового мира, если включён CVar hoe.AutoBuildBorPassazh. */
	virtual void OnWorldBeginPlay(UWorld& World) override;

	/**
	 * Построить прототип уровня «Бор-Пассаж» в указанном мире (фиксированная раскладка).
	 * @param InOrigin трансформ-якорь уровня (позиция + поворот «входа»). По умолчанию Identity -> +X вперёд, +Y вправо.
	 */
	static void BuildBorPassazhLevel(UWorld* World, const FTransform& InOrigin = FTransform::Identity);

	/** Развернуть уровень в текущем игровом мире (используется консольной командой hoe.BuildBorPassazhLevel). */
	static void BuildBorPassazhLevelInCurrentWorld();

	/** Карта, где игровые акторы уже расставлены: BorPassazh или провинция открытого мира Province_*. */
	static bool IsAuthoredMap(const UWorld* World);

	/** Поднять директоров мира (экономика, биомы, погода, кампания), если их ещё нет. Только на сервере. */
	static void EnsureWorldDirectors(UWorld* World);

private:
	/** Спавн актора с привязкой к земле (line-trace сверху), высотной поправкой и (опционально) масштабом. */
	static void SpawnGroundedAt(UWorld* World, TSubclassOf<AActor> Class, const FVector& DesiredXY, const FRotator& Rot, float HeightOffsetCm, const FVector& Scale = FVector::OneVector);
};
