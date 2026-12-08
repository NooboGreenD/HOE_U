#include "UI/SHoeOutfit.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "UI/HoeItemText.h"
#include "UI/HoePortrait.h"
#include "UI/HoeUiArt.h"

#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	constexpr int32 BagColumns = 6;
	constexpr int32 BagMinRows = 7;

	FHoeItemRef MakeRef(EHoeItemStore Store, int32 Index, FName Id)
	{
		FHoeItemRef Ref;
		Ref.Store = Store;
		Ref.Index = Index;
		Ref.Id = Id;
		return Ref;
	}

	float GetLeft(const FHoeGear& Gear)
	{
		const FHoeItemDef* Def = Gear.GetDef();
		return Def && Def->Durability > 0 ? 1.0f - FMath::Min(1.0f, static_cast<float>(Gear.Wear) / Def->Durability) : -1.0f;
	}
}

void SHoeOutfit::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter)
{
	SAssignNew(Portrait, SHoePortrait, InCharacter);
	Init(InCharacter, InArgs._OnClose, TEXT("Сумка и снаряжение"), TEXT("Двойной или правый щелчок: надеть, снять, применить    E: первая кнопка    I: закрыть"));
}

SHoeOutfit::EFilter SHoeOutfit::GetSection(FName Id)
{
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
	if (!Def)
	{
		const bool bRaw = Id == FHoeCraftLibrary::BrassId() || Id == FHoeCraftLibrary::VeinId() || FHoeRawMaterials::Find(Id);
		return bRaw ? EFilter::Materials : EFilter::Supplies;
	}
	return Def->IsWeapon() ? EFilter::Weapons : Def->IsArmour() ? EFilter::Armour : Def->bImplant ? EFilter::Implants
		: Def->Category == EHoeCraftCategory::Consumables ? EFilter::Supplies : EFilter::Materials;
}

void SHoeOutfit::Pick(const FHoeItemRef& Ref)
{
	Picked = Ref;
	Rebuild();
}

void SHoeOutfit::Use(const FHoeItemRef& Ref)
{
	AHoeCharacter* Owner = Character.Get();
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Ref.Id);
	if (Owner && Def && (Def->IsGear() || Def->IsUsable()))
	{
		Owner->Inventory->RequestAction(Ref.Store == EHoeItemStore::Worn ? EHoeItemAction::Unequip : Def->IsGear() ? EHoeItemAction::Equip : EHoeItemAction::Use, Ref);
		Rebuild();
	}
}

void SHoeOutfit::FollowPicked(const UHoeInventoryComponent& Bag)
{
	// Вещь могла перейти из сумки на тело и обратно: выбор идёт за ней.
	const FName Id = Picked.Id;
	const auto IsHere = [&Bag, Id](const FHoeItemRef& Ref)
	{
		switch (Ref.Store)
		{
			case EHoeItemStore::Bag:  return Bag.CountOf(Id) > 0;
			case EHoeItemStore::Used: return Bag.GetUsedGear().IsValidIndex(Ref.Index) && Bag.GetUsedGear()[Ref.Index].Id == Id;
			case EHoeItemStore::Worn: return Bag.GetGear(static_cast<EHoeGearPlace>(Ref.Index)).Id == Id;
			default:                  return Bag.GetImplants().IsValidIndex(Ref.Index) && Bag.GetImplants()[Ref.Index] == Id;
		}
	};
	if (Id.IsNone() || IsHere(Picked))
	{
		return;
	}
	for (int32 Index = 0; Index < FHoeCraftLibrary::PlaceCount; ++Index)
	{
		if (const FHoeItemRef Ref = MakeRef(EHoeItemStore::Worn, Index, Id); IsHere(Ref))
		{
			Picked = Ref;
			return;
		}
	}
	const int32 Used = Bag.GetUsedGear().IndexOfByPredicate([Id](const FHoeGear& Gear) { return Gear.Id == Id; });
	Picked = Used != INDEX_NONE ? MakeRef(EHoeItemStore::Used, Used, Id) : Bag.CountOf(Id) > 0 ? MakeRef(EHoeItemStore::Bag, 0, Id) : FHoeItemRef();
}

TSharedRef<SWidget> SHoeOutfit::BuildContent(AHoeCharacter& Owner)
{
	FollowPicked(*Owner.Inventory);
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		[
			BuildBody(Owner)
		]
		+ SHorizontalBox::Slot()
		.FillWidth(1.0f)
		.Padding(16.0f, 0.0f)
		[
			BuildBag(Owner)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		[
			SNew(SBox)
			.WidthOverride(360.0f)
			[
				HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(30.0f, 28.0f), BuildTag(Owner))
			]
		];
}

TSharedRef<SWidget> SHoeOutfit::MakeCell(const FHoeItemRef& Ref, int32 Count, float Left)
{
	return SNew(SHoeCell)
		.Id(Ref.Id)
		.Count(Count)
		.Left(Left)
		.Selected(IsPicked(Ref))
		.OnPick(FSimpleDelegate::CreateLambda([this, Ref]() { Pick(Ref); }))
		.OnUse(FSimpleDelegate::CreateLambda([this, Ref]() { Use(Ref); }));
}

TSharedRef<SWidget> SHoeOutfit::MakePlace(AHoeCharacter& Owner, EHoeGearPlace Place, const TCHAR* Empty)
{
	const FHoeGear& Gear = Owner.Inventory->GetGear(Place);
	const bool bInHands = !Gear.IsEmpty() && ((Place == EHoeGearPlace::Weapon && !Owner.Inventory->IsSpareInHands()) || (Place == EHoeGearPlace::SpareWeapon && Owner.Inventory->IsSpareInHands())
		|| (Place == EHoeGearPlace::Shield && Owner.Inventory->GetShieldInHands()));
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Center)
		[
			Gear.IsEmpty()
				? StaticCastSharedRef<SWidget>(SNew(SHoeCell).Empty(Empty).Hint(FString(FHoeCraftLibrary::GetPlaceName(Place)) + TEXT(": пусто")))
				: MakeCell(MakeRef(EHoeItemStore::Worn, static_cast<int32>(Place), Gear.Id), 0, GetLeft(Gear))
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Center)
		.Padding(0.0f, 1.0f, 0.0f, 8.0f)
		[
			HoeDesk::MakeText(Place == EHoeGearPlace::SpareWeapon ? TEXT("Запасное") : FHoeCraftLibrary::GetPlaceName(Place), 11, bInHands ? HoeDesk::Cream : HoeDesk::Pale)
		];
}

TSharedRef<SWidget> SHoeOutfit::BuildBody(AHoeCharacter& Owner)
{
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	TSharedRef<SVerticalBox> Left = SNew(SVerticalBox);
	TSharedRef<SVerticalBox> Right = SNew(SVerticalBox);
	const auto Add = [this, &Owner](const TSharedRef<SVerticalBox>& Column, EHoeGearPlace Place, const TCHAR* Empty)
	{
		Column->AddSlot()
		.AutoHeight()
		[
			MakePlace(Owner, Place, Empty)
		];
	};
	Add(Left, EHoeGearPlace::Head, TEXT("Place_Head"));
	Add(Left, EHoeGearPlace::Chest, TEXT("Place_Chest"));
	Add(Left, EHoeGearPlace::Hands, TEXT("Place_Hands"));
	Add(Left, EHoeGearPlace::Legs, TEXT("Place_Legs"));
	Add(Right, EHoeGearPlace::Weapon, TEXT("Place_Weapon"));
	Add(Right, EHoeGearPlace::SpareWeapon, TEXT("Place_Weapon"));
	Add(Right, EHoeGearPlace::Shield, TEXT("Place_Shield"));
	Right->AddSlot()
	.AutoHeight()
	.Padding(0.0f, 6.0f, 0.0f, 0.0f)
	[
		SNew(SBox)
		.WidthOverride(88.0f)
		[
			HoeDesk::MakePlateButton(TEXT("В руки"), 12, false, [this]()
			{
				if (AHoeCharacter* Pawn = Character.Get())
				{
					Pawn->Inventory->SwapWeapons();
				}
			})
		]
	];

	// Импланты здесь только видны: вживляют и вынимают их в лазарете.
	TSharedRef<SHorizontalBox> Implants = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < FHoeCraftLibrary::TotalBodySlots; ++Index)
	{
		const bool bFull = Bag.GetImplants().IsValidIndex(Index);
		Implants->AddSlot()
		.AutoWidth()
		.Padding(1.0f, 0.0f)
		[
			bFull ? StaticCastSharedRef<SWidget>(SNew(SHoeCell)
				.Id(Bag.GetImplants()[Index])
				.Size(62.0f)
				.Selected(IsPicked(MakeRef(EHoeItemStore::Body, Index, Bag.GetImplants()[Index])))
				.OnPick(FSimpleDelegate::CreateLambda([this, Ref = MakeRef(EHoeItemStore::Body, Index, Bag.GetImplants()[Index])]() { Pick(Ref); })))
				: StaticCastSharedRef<SWidget>(SNew(SHoeCell).Size(62.0f).Hint(TEXT("Свободный слот импланта. Вживляют в лазарете.")))
		];
	}

	const FString Food = Bag.GetFoodSecondsLeft() > 0.0f ? TEXT(", сыт") : TEXT("");
	const FString Line1 = FString::Printf(TEXT("Здоровье %.0f / %.0f     Тлен %d     Доспехи −%.0f%% урона"), Owner.Health->GetCurrent(), Owner.Health->GetMax(), Owner.Taint->GetTaint(), Bag.GetArmourPct());
	const FString Line2 = FString::Printf(TEXT("Урон %+.0f%%     Стамина %+.0f%%%s     Вес %.1f кг, скорость %.0f%%"),
		Bag.GetTotalDamageBonusPct(), Bag.GetTotalRegenBonusPct(), *Food, Bag.GetGearLoad(), Bag.GetMoveSpeedMultiplier() * 100.0f);
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				Left
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.Padding(6.0f, 0.0f)
			[
				HoeDesk::MakeBoxed(TEXT("Velvet"), FMargin(10.0f), Portrait.ToSharedRef())
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				Right
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 8.0f, 0.0f, 2.0f)
		[
			HoeDesk::MakeText(Line1, 13, HoeDesk::Cream)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 8.0f)
		[
			HoeDesk::MakeText(Line2, 13, HoeDesk::Cream)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			HoeDesk::MakeSign(FString::Printf(TEXT("Импланты · вес жилы %d из %d"), Bag.GetTotalVeinWeight(), Bag.GetMaxVeinWeight()), 12, HoeDesk::Pale)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 4.0f, 0.0f, 0.0f)
		[
			Implants
		];
}

TSharedRef<SWidget> SHoeOutfit::BuildBag(AHoeCharacter& Owner)
{
	static const TCHAR* Names[] = { TEXT("Всё"), TEXT("Оружие"), TEXT("Доспехи"), TEXT("Импланты"), TEXT("Припасы"), TEXT("Сырьё") };
	TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < static_cast<int32>(EFilter::Count); ++Index)
	{
		const EFilter Target = static_cast<EFilter>(Index);
		Tabs->AddSlot()
		.AutoWidth()
		.Padding(0.0f, 0.0f, 3.0f, 0.0f)
		[
			HoeDesk::MakePlateButton(Names[Index], 13, Filter == Target, [this, Target]()
			{
				Filter = Target;
				ScrollOffset = 0.0f;
				Rebuild();
			})
		];
	}

	// Порядок: раздел, затем лучшее качество, затем имя.
	struct FEntry
	{
		FHoeItemRef Ref;
		int32 Count;
		float Left;
		int32 Order;
		FString Name;
	};
	TArray<FEntry> Entries;
	const auto Add = [this, &Entries](const FHoeItemRef& Ref, int32 Count, float Left)
	{
		const EFilter Section = GetSection(Ref.Id);
		if (Count > 0 && (Filter == EFilter::All || Filter == Section))
		{
			const FHoeItemDef* Def = FHoeCraftLibrary::Find(Ref.Id);
			const int32 Rank = Def ? (Def->bUnique ? 9 : static_cast<int32>(Def->Grade)) : 0;
			Entries.Add({ Ref, Count, Left, static_cast<int32>(Section) * 10 - Rank, HoeItemText::GetName(Ref.Id) });
		}
	};
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	for (const FHoeItemStack& Stack : Bag.GetItemsSnapshot())
	{
		Add(MakeRef(EHoeItemStore::Bag, 0, Stack.Id), Stack.Count, -1.0f);
	}
	for (int32 Index = 0; Index < Bag.GetUsedGear().Num(); ++Index)
	{
		const FHoeGear& Gear = Bag.GetUsedGear()[Index];
		Add(MakeRef(EHoeItemStore::Used, Index, Gear.Id), 1, GetLeft(Gear));
	}
	Entries.StableSort([](const FEntry& A, const FEntry& B) { return A.Order != B.Order ? A.Order < B.Order : A.Name < B.Name; });

	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(1.5f));
	const int32 Cells = FMath::Max(BagColumns * BagMinRows, FMath::DivideAndRoundUp(Entries.Num(), BagColumns) * BagColumns);
	for (int32 Index = 0; Index < Cells; ++Index)
	{
		Grid->AddSlot(Index % BagColumns, Index / BagColumns)
		[
			Entries.IsValidIndex(Index) ? MakeCell(Entries[Index].Ref, Entries[Index].Count, Entries[Index].Left) : StaticCastSharedRef<SWidget>(SNew(SHoeCell))
		];
	}
	TSharedRef<SScrollBox> Scroll = SNew(SScrollBox)
		.OnUserScrolled_Lambda([this](float Offset) { ScrollOffset = Offset; })
		+ SScrollBox::Slot()
		[
			Grid
		];
	Scroll->SetScrollOffset(ScrollOffset);

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 6.0f)
		[
			Tabs
		]
		+ SVerticalBox::Slot()
		.FillHeight(1.0f)
		[
			HoeDesk::MakeBoxed(TEXT("Velvet"), FMargin(13.0f), Scroll)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(2.0f, 6.0f, 0.0f, 0.0f)
		[
			HoeDesk::MakeText(FString::Printf(TEXT("Колёсы: %d     Продать или выслать: книга (F1), «Вещи»"), Owner.Economy->GetWheels()), 13, HoeDesk::Pale)
		];
}

void SHoeOutfit::AddAction(const UHoeInventoryComponent& Bag, const TCHAR* Label, EHoeItemAction Action, EHoeGearPlace Place, bool bHideBlocked)
{
	FHoeBookAction Button;
	Button.Label = Label;
	if (!Bag.CanDo(Action, Picked, Place, Button.Blocked))
	{
		if (bHideBlocked || Button.Blocked.IsEmpty())
		{
			return;
		}
	}
	Button.Run = [this, Action, Place, Ref = Picked]()
	{
		if (AHoeCharacter* Owner = Character.Get())
		{
			Owner->Inventory->RequestAction(Action, Ref, Place);
			Rebuild();
		}
	};
	Actions.Add(MoveTemp(Button));
}

TSharedRef<SWidget> SHoeOutfit::BuildTag(AHoeCharacter& Owner)
{
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	const auto Add = [&Box](const TSharedRef<SWidget>& Widget, float Top)
	{
		Box->AddSlot()
		.AutoHeight()
		.Padding(0.0f, Top, 0.0f, 0.0f)
		[
			Widget
		];
	};
	if (Picked.Id.IsNone())
	{
		Add(HoeDesk::MakeSign(TEXT("Выберите вещь"), 18, HoeUiArt::Ink), 0.0f);
		Add(HoeDesk::MakeLine(), 6.0f);
		Add(HoeDesk::MakeText(TEXT("Экипировку надевают здесь.\n\nЧинят и разбирают у верстака: подойдите к нему и откройте сумку.\n\nИмпланты не экипировка. Их вживляют и вынимают только в лазарете: в поселении или в третьем вагоне Состава."),
			14, HoeUiArt::Ink, true), 10.0f);
		return Box;
	}

	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Picked.Id);
	Add(HoeDesk::MakeSign(HoeItemText::GetName(Picked.Id), 18, HoeUiArt::Ink, true), 0.0f);
	Add(HoeDesk::MakeLine(), 5.0f);
	if (!Def)
	{
		Add(HoeDesk::MakeText(HoeItemText::Describe(Picked.Id), 14, HoeUiArt::Ink, true), 10.0f);
		Add(HoeDesk::MakeText(FString::Printf(TEXT("В сумке: %d"), Bag.CountOf(Picked.Id)), 14, HoeUiArt::Ink), 10.0f);
	}
	else
	{
		Add(HoeDesk::MakeText(HoeItemText::GetKind(*Def), 13, HoeItemText::GetGradeInk(*Def), true), 6.0f);
		const EHoeGearPlace Place = Def->IsGear() ? Bag.FindPlaceFor(*Def) : EHoeGearPlace::Count;
		const FHoeItemDef* Against = Picked.Store != EHoeItemStore::Worn && Place != EHoeGearPlace::Count ? Bag.GetGear(Place).GetDef() : nullptr;
		Add(HoeDesk::MakeStats(*Def, Against), 8.0f);
		if (Against)
		{
			Add(HoeDesk::MakeText(FString::Printf(TEXT("Сравнение с надетым: %s"), *FHoeCraftLibrary::GetFullName(*Against)), 11, HoeUiArt::Ink, true), 4.0f);
		}
		FHoeGear Gear;
		if (Picked.Store == EHoeItemStore::Used)
		{
			Gear = Bag.GetUsedGear()[Picked.Index];
		}
		else if (Picked.Store == EHoeItemStore::Worn)
		{
			Gear = Bag.GetGear(static_cast<EHoeGearPlace>(Picked.Index));
		}
		if (Gear.Wear > 0)
		{
			Add(HoeDesk::MakeText(Gear.IsBroken() ? FString(TEXT("Сломано: не помогает, пока не починят")) : FString::Printf(TEXT("Осталось прочности: %d из %d"), Def->Durability - Gear.Wear, Def->Durability),
				13, HoeDesk::Blood, true), 6.0f);
		}
		if (Def->Trait != EHoeGearTrait::None)
		{
			Add(HoeDesk::MakeText(FHoeCraftLibrary::GetTraitText(Def->Trait), 14, HoeDesk::Blood, true), 8.0f);
		}
		if (!Def->MasterNote.IsEmpty())
		{
			Add(HoeDesk::MakeText(Def->MasterNote, 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 8.0f);
		}

		if (Picked.Store == EHoeItemStore::Worn)
		{
			AddAction(Bag, TEXT("Снять"), EHoeItemAction::Unequip);
		}
		else if (Def->FitsPlace(EHoeGearPlace::Weapon))
		{
			AddAction(Bag, TEXT("Взять основным"), EHoeItemAction::Equip, EHoeGearPlace::Weapon);
			AddAction(Bag, TEXT("Взять запасным"), EHoeItemAction::Equip, EHoeGearPlace::SpareWeapon);
		}
		else if (Def->IsGear())
		{
			AddAction(Bag, TEXT("Надеть"), EHoeItemAction::Equip);
		}
		if (Def->IsUsable())
		{
			AddAction(Bag, TEXT("Применить"), EHoeItemAction::Use);
		}
		if (Gear.Wear > 0)
		{
			AddAction(Bag, *FString::Printf(TEXT("Починить: латунь %d"), UHoeInventoryComponent::GetRepairBrass(Gear)), EHoeItemAction::Repair);
		}
		AddAction(Bag, TEXT("Разобрать"), EHoeItemAction::Salvage, EHoeGearPlace::Count, true);
		if (Def->bImplant)
		{
			Add(HoeDesk::MakeText(TEXT("Вживляют и вынимают в лазарете."), 13, HoeDesk::Blood, true), 8.0f);
		}
	}
	AddAction(Bag, TEXT("Выбросить"), EHoeItemAction::Drop);
	if (Picked.Store == EHoeItemStore::Bag && Bag.CountOf(Picked.Id) > 1)
	{
		AddAction(Bag, TEXT("Выбросить все"), EHoeItemAction::DropAll);
	}
	Add(MakeActions(), 8.0f);
	return Box;
}
