#pragma once

#include "CoreMinimal.h"
#include "Visual/HoePaletteHelper.h"

class AActor;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Модели поверх грейбокса: `/Game/HOE/Art/Kit/Meshes/SM_Kit_*` (их строит tools/ue-editor/build_kit_meshes.py).
 * Модель только рисуется, коллизию по-прежнему дают кубы актора. На dedicated-сервере и без ассета кубы остаются как есть.
 */
class HOE_API FHoeArtKit
{
public:
	/** ShortName: имя меша набора или полный путь `/Game/...`. */
	static UStaticMesh* Load(const UWorld* World, const FString& ShortName);

	/** Добавить модель к Parent и спрятать заменённые кубы. Масштаб родителя не наследуется. */
	static UStaticMeshComponent* Dress(
		AActor* Owner,
		USceneComponent* Parent,
		const FString& ShortName,
		const FTransform& Offset,
		TConstArrayView<UStaticMeshComponent*> Hide);

	/** Подменить меш у детали, которую код перекрашивает по состоянию. */
	static bool SwapMesh(UStaticMeshComponent* Component, const FString& ShortName, const FTransform& RelativeTransform);

	/** Перекрасить именованный слот; без значения возвращает материал модели. */
	static void SetSlotSwatch(UStaticMeshComponent* Component, FName Slot, TOptional<EHoePaletteSwatch> Swatch);

	/** Одеть интерактив по его классу. */
	static void DressInteractable(AActor* Interactable);
};
