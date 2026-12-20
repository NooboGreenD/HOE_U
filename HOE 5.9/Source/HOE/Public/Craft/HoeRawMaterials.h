#pragma once

#include "Components/HoeMasteryComponent.h"
#include "CoreMinimal.h"

/** Когда и как берут сырьё. Явь утраивает любую добычу (docs/04 §8). */
enum class EHoeHarvestRule : uint8
{
	Plain,
	/** Рыба клюёт на заре и в сумерки: вдвое больше. */
	Twilight,
	/** Соль сохнет, пчёлы летают: только днём. */
	Daylight,
	/** Ядра-споры спят в Покой. В Тревогу и Явь их больше, но они пылят Тленом. */
	Spores,
};

/** Сырьё провинций запада (docs/06 §3, docs/41 §6.10): что добывают сверх латуни и живой жилы. */
struct FHoeRawMaterial
{
	FName Id;
	const TCHAR* Name;
	/** «Подсочить лиственницу»: подсказка у точки добычи. */
	const TCHAR* Verb;
	/** «Смола стекает»: подсказка, пока точка пуста. */
	const TCHAR* Waiting;
	const TCHAR* Text;
	EHoeHarvestRule Rule;
	EHoeProfessionId Profession;
	/** Сколько раз берут подряд и за сколько секунд возвращается один раз. */
	int32 Charges;
	float RegrowSeconds;
	int32 PriceWheels;
	/** Скоропорт: почта сразу платит за него, а не пересылает (docs/04 §9). */
	bool bPerishable;
	/** Полуразмеры тела, в которое упирается игрок, см. */
	FVector Body;
};

struct HOE_API FHoeRawMaterials
{
	static TConstArrayView<FHoeRawMaterial> GetAll();
	static const FHoeRawMaterial* Find(FName Id);
};
