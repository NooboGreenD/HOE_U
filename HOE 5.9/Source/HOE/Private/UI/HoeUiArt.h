#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"

class UTexture2D;

/** Картинки и шрифты интерфейса (docs/40 §3). Картинки лежат в /Game/HOE/Art/UI, их делает tools/ui/make_ui_textures.py. */
namespace HoeUiArt
{
	/** Name без приставки T_UI_. Картинка остаётся в памяти до конца работы: её держат кисти окна. */
	UTexture2D* Get(const TCHAR* Name);

	/** Узкий жирный шрифт табличек или обычный для текста. */
	FSlateFontInfo GetFont(bool bSign, int32 Size);

	/** Чернила по бумаге, линейный цвет. */
	inline const FLinearColor Ink(0.034f, 0.019f, 0.012f);
}
