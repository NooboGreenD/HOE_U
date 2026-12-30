#include "UI/HoeItemText.h"

#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "World/HoeEmberPillar.h"
#include "World/HoeAirMast.h"
#include "World/HoeAirship.h"
#include "World/HoeFerry.h"
#include "World/HoeVeinCut.h"

FString HoeItemText::GetName(FName Id)
{
	if (Id == AHoeEmberPillar::CandleId())
	{
		return TEXT("Свеча Синода");
	}
	if (Id == AHoeFerry::TicketId())
	{
		return TEXT("Палубный билет на паром");
	}
	if (Id == AHoeFerry::TransferId())
	{
		return TEXT("Талон на пересадку");
	}
	if (Id == AHoeAirship::TicketId())
	{
		return TEXT("Билет на лайнер");
	}
	if (Id == AHoeFlyerDesk::LicenceId())
	{
		return TEXT("Лицензия на жильные ячейки");
	}
	if (!AHoeFlyerDesk::GetStubMast(Id).IsNone())
	{
		return TEXT("Квитанция: жилолёт на хранении");
	}
	if (Id == AHoeVeinCut::LicenceId())
	{
		return TEXT("Лицензия на срез: отметки");
	}
	if (Id == AHoeVeinCut::ForgedLicenceId())
	{
		return TEXT("Поддельная лицензия: отметки");
	}
	return FHoeCraftLibrary::GetItemName(Id);
}

FString HoeItemText::FormatCost(const FHoeItemDef& Def)
{
	TArray<FString> Parts;
	if (Def.BrassCost > 0)
	{
		Parts.Add(FString::Printf(TEXT("латунь %d"), Def.BrassCost));
	}
	if (Def.VeinCost > 0)
	{
		Parts.Add(FString::Printf(TEXT("жила %d"), Def.VeinCost));
	}
	for (const TPair<FName, int32>& Cost : Def.RawCost)
	{
		Parts.Add(FString::Printf(TEXT("%s %d"), *FHoeCraftLibrary::GetItemName(Cost.Key).ToLower(), Cost.Value));
	}
	return FString::Join(Parts, TEXT(" · "));
}

FString HoeItemText::GetKind(const FHoeItemDef& Def)
{
	FString Kind = Def.IsWeapon() ? FString(FHoeCraftLibrary::GetWeaponKindName(Def.WeaponKind))
		: Def.IsArmour() ? FString::Printf(TEXT("%s, %s"), FHoeCraftLibrary::GetArmourClassName(Def.ArmourClass), *FString(FHoeCraftLibrary::GetPlaceName(Def.ArmourPlace)).ToLower())
		: Def.bImplant ? FString::Printf(TEXT("Имплант, %s"), *FString(FHoeCraftLibrary::GetSlotName(Def.ImplantSlot)).ToLower())
		: FString(FHoeCraftLibrary::GetCategoryName(Def.Category));
	return FString::Printf(TEXT("%s · %s (%s)"), *Kind, FHoeCraftLibrary::GetQualityName(Def), FHoeCraftLibrary::GetGradeName(Def.Grade));
}

TArray<FHoeItemStat> HoeItemText::GetStats(const FHoeItemDef& Def)
{
	TArray<FHoeItemStat> Stats;
	const bool bShield = Def.WeaponKind == EHoeWeaponKind::Shield;
	if ((Def.IsWeapon() && !bShield) || !FMath::IsNearlyZero(Def.DamageBonusPct))
	{
		Stats.Add({ TEXT("Урон"), Def.DamageBonusPct, TEXT("%"), 1 });
	}
	if (Def.Armour > 0.0f)
	{
		Stats.Add({ bShield ? TEXT("Блок дешевле на") : TEXT("Снимает урона"), Def.Armour, TEXT("%"), 1 });
	}
	if (!FMath::IsNearlyZero(Def.RegenBonusPct))
	{
		Stats.Add({ TEXT("Восстановление стамины"), Def.RegenBonusPct, TEXT("%"), 1 });
	}
	if (Def.MoveBonusPct > 0.0f)
	{
		Stats.Add({ TEXT("Скорость"), Def.MoveBonusPct, TEXT("%"), 1 });
	}
	if (Def.JumpBonusPct > 0.0f)
	{
		Stats.Add({ TEXT("Высота прыжка"), Def.JumpBonusPct, TEXT("%"), 1 });
	}
	if (Def.CarryBonus > 0.0f)
	{
		Stats.Add({ TEXT("Несёт снаряжения"), Def.CarryBonus, TEXT(" кг"), 1 });
	}
	if (Def.HealAmount > 0.0f)
	{
		Stats.Add({ TEXT("Здоровье"), Def.HealAmount, TEXT(""), 1 });
	}
	if (Def.TaintCleanse > 0)
	{
		Stats.Add({ TEXT("Снимает Тлена"), static_cast<float>(Def.TaintCleanse), TEXT(""), 1 });
	}
	if (Def.IsGear())
	{
		Stats.Add({ TEXT("Вес"), Def.Load, TEXT(" кг"), -1 });
		Stats.Add({ TEXT("Прочность"), static_cast<float>(Def.Durability), TEXT(""), 1 });
	}
	if (Def.bImplant)
	{
		Stats.Add({ TEXT("Вес жилы"), static_cast<float>(Def.VeinWeight), TEXT(""), -1 });
		Stats.Add({ TEXT("Тлен при вживлении"), static_cast<float>(Def.TaintGain), TEXT(""), -1 });
	}
	else if (Def.TaintGain > 0)
	{
		Stats.Add({ TEXT("Тлен мастеру"), static_cast<float>(Def.TaintGain), TEXT(""), -1 });
	}
	return Stats;
}

FString HoeItemText::FormatStat(const FHoeItemStat& Stat)
{
	const bool bWhole = FMath::IsNearlyEqual(Stat.Value, FMath::RoundToFloat(Stat.Value), 0.05f);
	const bool bSigned = Stat.Unit[0] == TEXT('%') && (Stat.Value < 0.0f || (FCString::Strncmp(Stat.Name, TEXT("Блок"), 4) != 0 && FCString::Strncmp(Stat.Name, TEXT("Снимает"), 7) != 0));
	return (bSigned && Stat.Value > 0.0f ? TEXT("+") : TEXT("")) + (bWhole ? FString::Printf(TEXT("%.0f"), Stat.Value) : FString::Printf(TEXT("%.1f"), Stat.Value)) + Stat.Unit;
}

FString HoeItemText::Describe(FName Id)
{
	if (Id == AHoeAirship::TicketId())
	{
		return TEXT("Воздушное бюро. Годен от любой мачты и до любой мачты линии, пока вы не сошли. Погасят при отходе.");
	}
	if (Id == AHoeFlyerDesk::LicenceId())
	{
		return TEXT("Печать Синода: владельцу разрешено держать живые ячейки в жилолёте. Бессрочная, при себе.");
	}
	if (!AHoeFlyerDesk::GetStubMast(Id).IsNone())
	{
		return TEXT("Смотритель мачты выдаст по ней ваш жилолёт. У какой мачты он стоит, скажет любой смотритель.");
	}
	if (Id == AHoeFlyerDesk::KitId())
	{
		return TEXT("Разобранный жилолёт. Собирают на ярусе причальной мачты, нужна лицензия Синода на ячейки.");
	}
	if (Id == AHoeFerry::TicketId())
	{
		return TEXT("Поморская пароходная компания, дорога через Пролив Пепла с пересадкой на Таможенном острове. Погасят при отходе.");
	}
	if (Id == AHoeFerry::TransferId())
	{
		return TEXT("Выдан на Таможенном острове вместо погашенного билета. Годен на любой паром с острова, в том числе на следующий рейс.");
	}
	if (Id == AHoeEmberPillar::CandleId())
	{
		return TEXT("Ставится в огонь-молельню на берегу озера Углей. Горящий огонь держит вокруг Покой. Продаётся на Свечном торге.");
	}
	if (Id == AHoeVeinCut::LicenceId())
	{
		return TEXT("Синод разрешает резать живую жилу. Один срез тратит одну отметку, чистый срез радует Синод. Режьте, пока жила тёмная.");
	}
	if (Id == AHoeVeinCut::ForgedLicenceId())
	{
		return TEXT("Отметки работы Резчиков. Каждый четвёртый раз подделку узнают: остаток отберут, выпишут штраф.");
	}
	if (const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Id))
	{
		return Raw->Text;
	}
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
	if (!Def)
	{
		return Id == FHoeCraftLibrary::BrassId() || Id == FHoeCraftLibrary::VeinId()
			? TEXT("Сырьё для верстака. Добывается ударом по залежи или клавишей E рядом с ней.") : TEXT("");
	}
	FString Text = GetKind(*Def);
	for (const FHoeItemStat& Stat : GetStats(*Def))
	{
		Text += FString::Printf(TEXT("\n%s: %s"), Stat.Name, *FormatStat(Stat));
	}
	if (Def->Trait != EHoeGearTrait::None)
	{
		Text += FString(TEXT("\n")) + FHoeCraftLibrary::GetTraitText(Def->Trait);
	}
	if (!Def->MasterNote.IsEmpty())
	{
		Text += TEXT("\n\n") + Def->MasterNote;
	}
	return Text;
}

FString HoeItemText::GetWeaponInHands(const UHoeInventoryComponent& Inventory)
{
	const FHoeGear& Gear = Inventory.GetWeaponInHands();
	const FHoeItemDef* Def = Gear.GetDef();
	return Def ? Def->DisplayName + (Gear.IsBroken() ? TEXT(": сломано") : TEXT("")) : FString(TEXT("Пустые руки"));
}

FString HoeItemText::GetIcon(FName Id)
{
	static const TMap<FName, const TCHAR*> Known = {
		{ "BrassScrap", TEXT("Brass") }, { "VeinLiving", TEXT("Vein") }, { "LarchResin", TEXT("Jar") }, { "LarchLog", TEXT("Log") }, { "LiveOre", TEXT("LiveOre") },
		{ "Fish", TEXT("Fish") }, { "SeaSalt", TEXT("Salt") }, { "HeatherHoney", TEXT("Jar") }, { "YardOak", TEXT("Log") }, { "SporeCore", TEXT("Spore") },
		{ "Wool", TEXT("Wool") }, { "PitCoal", TEXT("Coal") }, { "AditOre", TEXT("Ore") }, { "ZasevyeLeanOre", TEXT("Ore") }, { "MeadowHay", TEXT("Hay") }, { "DeadOre", TEXT("DeadOre") },
		{ "LarchHaft", TEXT("Log") }, { "OakStock", TEXT("Log") }, { "OakRib", TEXT("Log") }, { "TarredSleeper", TEXT("Log") }, { "Felt", TEXT("Cloth") },
		{ "WaxedCloth", TEXT("Cloth") }, { "FishGlue", TEXT("Jar") }, { "HillSteel", TEXT("Steel") }, { "DeadSteel", TEXT("Steel") }, { "LiveLigature", TEXT("Ligature") },
		{ "BrassPlate", TEXT("Plate") }, { "ResonRod", TEXT("Rod") }, { "AgraBandage", TEXT("Bandage") }, { "PilgrimBedroll", TEXT("Cloth") }, { "CleanVein", TEXT("Vein") },
		{ "CryoVeinPhial", TEXT("Vein") }, { "CopperCandle", TEXT("Candle") }, { "SynodWard", TEXT("Seal") }, { "OkovyeSeal", TEXT("Seal") }, { "VeinLantern", TEXT("Lamp") },
		{ "LiveOreLamp", TEXT("Lamp") }, { "ShardTorch", TEXT("Candle") }, { "SaltedFish", TEXT("Fish") }, { "HeatherMead", TEXT("Bottle") } };
	if (const TCHAR* const* Name = Known.Find(Id))
	{
		return FString(TEXT("Item_")) + *Name;
	}
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
	if (!Def)
	{
		return Id == AHoeEmberPillar::CandleId() ? TEXT("Item_Candle") : TEXT("Item_Paper");
	}
	if (Def->IsGear() || Def->bImplant)
	{
		return TEXT("Gear_") + Def->Look.ToString();
	}
	return Def->Category == EHoeCraftCategory::StationKit ? TEXT("Item_Kit") : Def->Category == EHoeCraftCategory::Consumables ? TEXT("Item_Bottle") : TEXT("Item_Parts");
}

FLinearColor HoeItemText::GetGradeColor(EHoeItemGrade Grade, bool bUnique)
{
	if (bUnique)
	{
		return FLinearColor(0.75f, 0.06f, 0.03f);
	}
	switch (Grade)
	{
		case EHoeItemGrade::Skilled:      return FLinearColor(0.12f, 0.38f, 0.12f);
		case EHoeItemGrade::Guild:        return FLinearColor(0.07f, 0.26f, 0.62f);
		case EHoeItemGrade::Ligature:     return FLinearColor(0.36f, 0.10f, 0.58f);
		case EHoeItemGrade::SynodStamped: return FLinearColor(0.95f, 0.48f, 0.06f);
		default:                          return FLinearColor(0.30f, 0.28f, 0.24f);
	}
}

FLinearColor HoeItemText::GetGradeInk(const FHoeItemDef& Def)
{
	return (GetGradeColor(Def.Grade, Def.bUnique) * 0.4f).CopyWithNewOpacity(1.0f);
}
