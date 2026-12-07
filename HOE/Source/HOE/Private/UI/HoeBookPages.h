#pragma once

#include "CoreMinimal.h"

class AHoeCharacter;
class AHoeInteractable;

/** Страницы «Дорожной книги» (docs/20). */
enum class EHoeBookPage : uint8
{
	Character,
	Items,
	Recipes,
	Contracts,
	Mastery,
	Auction,
	Guild,
	Mail,
	World,
	Keys,
	Count
};

/** Смысл цвета (docs/03 §9): латунь — обычное, циан — жила и риск, красный — только тревога. */
enum class EHoeUiTone : uint8
{
	Normal,
	Muted,
	Good,
	Vein,
	Alarm
};

struct FHoeBookRow
{
	FName Id;
	FString Title;
	FString Value;
	EHoeUiTone Tone = EHoeUiTone::Normal;
	bool bHeader = false;
};

struct FHoeBookAction
{
	FString Label;
	/** Пусто: действие доступно. Иначе причина, по которой кнопка не нажимается. */
	FString Blocked;
	TFunction<void()> Run;
};

/** Содержимое страницы: список слева, подробности и кнопки справа. Окно рисует все страницы одинаково. */
struct FHoeBookContent
{
	FString Summary;
	TArray<FHoeBookRow> Rows;
	FName Selected;
	FString DetailTitle;
	FString DetailText;
	TArray<FHoeBookAction> Actions;

	/** По этой строке окно понимает, что страницу пора перерисовать. */
	FString MakeSignature() const;
};

namespace HoeBook
{
	const TCHAR* GetPageTitle(EHoeBookPage Page);

	/** Собрать страницу из данных персонажа, которые уже есть у клиента. Selected: выбранная строка или NAME_None. */
	FHoeBookContent Build(EHoeBookPage Page, AHoeCharacter& Character, FName Selected, const FString& District);

	/** Страница, которую открывает E у этой стойки. Count: стойка срабатывает сразу, без окна. */
	EHoeBookPage GetStandPage(const AHoeInteractable& Stand);

	/** Подсказка у предмета: что сделает E. */
	FString GetPrompt(const AHoeInteractable& Target);

	FLinearColor GetToneColor(EHoeUiTone Tone);
}
