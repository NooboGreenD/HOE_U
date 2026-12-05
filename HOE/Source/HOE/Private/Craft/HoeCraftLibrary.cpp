#include "Craft/HoeCraftLibrary.h"

namespace
{
	// 12 предметов гейта F1 (docs/07 §2: «вертикаль крафта латунь+жила, 12 предметов»).
	const TArray<FHoeItemDef>& BuildTable()
	{
		static TArray<FHoeItemDef> Table = {
			{ TEXT("BrassRivets"),  TEXT("Заклёпка латунная"),          2, 0, 0, 0.f,  0.f,  false },
			{ TEXT("SynodWard"),    TEXT("Оберег-лицензия Синода"),     3, 0, 0, 0.f,  0.f,  false },
			{ TEXT("CleanVein"),    TEXT("Жило-ткань очищенная"),       0, 2, 1, 0.f,  0.f,  false },
			{ TEXT("ResonRod"),     TEXT("Резонанс-стержень"),          1, 1, 1, 0.f,  0.f,  false },
			{ TEXT("ImplGrip"),     TEXT("Имплант: Стальная хватка"),   2, 1, 2, 5.f,  0.f,  true  },
			{ TEXT("ImplLungs"),    TEXT("Имплант: Мельничные лёгкие"), 1, 2, 2, 0.f,  10.f, true  },
			{ TEXT("ImplScar"),     TEXT("Имплант: Шовный шрам"),       0, 2, 3, 8.f,  -5.f, true  },
			{ TEXT("VeinLantern"),  TEXT("Жило-фонарь"),                1, 2, 1, 0.f,  5.f,  false },
			{ TEXT("BrassPlate"),   TEXT("Латунный лист"),              4, 0, 0, 0.f,  0.f,  false },
			{ TEXT("OkovyeSeal"),   TEXT("Печать Оковья"),              2, 2, 1, 0.f,  0.f,  false },
			{ TEXT("ImplEar"),      TEXT("Имплант: Слух жил"),          0, 3, 4, 4.f,  6.f,  true  },
			{ TEXT("CoreFrame"),    TEXT("Оправа Сердцевины"),          6, 3, 2, 10.f, 0.f,  true  }
		};
		return Table;
	}
}

FName FHoeCraftLibrary::BrassId()
{
	static const FName Id(TEXT("BrassScrap"));
	return Id;
}

FName FHoeCraftLibrary::VeinId()
{
	static const FName Id(TEXT("VeinLiving"));
	return Id;
}

const TArray<FHoeItemDef>& FHoeCraftLibrary::GetTable()
{
	return BuildTable();
}

const FHoeItemDef* FHoeCraftLibrary::Find(FName Id)
{
	for (const FHoeItemDef& Def : GetTable())
	{
		if (Def.Id == Id)
		{
			return &Def;
		}
	}
	return nullptr;
}
