#pragma once

#include "Craft/HoeCraftLibrary.h"

class UHoeInventoryComponent;

/** Одно число вещи для бирки и сравнения. */
struct FHoeItemStat
{
	const TCHAR* Name;
	float Value;
	const TCHAR* Unit;
	/** -1, если меньше значит лучше. */
	int32 Better;
};

/** Имена, описания, значки и цвета вещей: одни на книгу, сумку, верстак и операционную. */
namespace HoeItemText
{
	FString GetName(FName Id);
	FString Describe(FName Id);
	FString FormatCost(const FHoeItemDef& Def);

	/** Вид и качество: «Меч · редкое (цеховой)». */
	FString GetKind(const FHoeItemDef& Def);
	TArray<FHoeItemStat> GetStats(const FHoeItemDef& Def);
	FString FormatStat(const FHoeItemStat& Stat);
	FString GetWeaponInHands(const UHoeInventoryComponent& Inventory);

	/** Имя картинки для HoeUiArt::Get. */
	FString GetIcon(FName Id);
	FLinearColor GetGradeColor(EHoeItemGrade Grade, bool bUnique = false);
	/** Тот же цвет чернилами по бумаге. */
	FLinearColor GetGradeInk(const FHoeItemDef& Def);
}
