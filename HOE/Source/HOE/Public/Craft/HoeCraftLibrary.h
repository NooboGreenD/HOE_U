#pragma once

#include "CoreMinimal.h"
#include "Containers/Array.h"
#include "GameFramework/NameTypes.h"

/**
 * Определение предмета прототипа крафта (спринт 8, docs/07 §2: «латунь+жила»,
 * 12 предметов, Тлен влияет на билд). Серая таблица в C++ — DA-конфиги после гейта.
 */
struct FHoeItemDef
{
	FName Id;
	FString DisplayName;
	int32 BrassCost = 0;
	int32 VeinCost = 0;
	/** Ритуальный прирост Тлена за крафт (docs/01 §24: крафт ритуализирован). */
	int32 TaintGain = 0;
	/** Имплант: участвует в билде (суммируется инвентарём). */
	float DamageBonusPct = 0.0f;
	float RegenBonusPct = 0.0f;
	bool bImplant = false;
};

/** Статическая таблица рецептов прототипа. */
class HOE_API FHoeCraftLibrary
{
public:
	static FName BrassId();
	static FName VeinId();

	static const TArray<FHoeItemDef>& GetTable();
	static const FHoeItemDef* Find(FName Id);
};
