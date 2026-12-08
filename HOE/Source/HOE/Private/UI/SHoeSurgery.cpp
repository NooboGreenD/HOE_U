#include "UI/SHoeSurgery.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Economy/HoeEconomyTypes.h"
#include "Interaction/HoeInteractable.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "UI/HoeItemText.h"
#include "UI/HoeUiArt.h"

#include "Brushes/SlateColorBrush.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	/** Гнёзда на листе T_UI_Atlas (560 × 760): выноски к ним рисует make_gear_textures.py. */
	struct FAtlasSlot
	{
		EHoeImplantSlot Slot;
		FVector2D Center;
		double Size;
	};
	const FAtlasSlot AtlasSlots[] = {
		{ EHoeImplantSlot::Eyes, FVector2D(80.0, 76.0), 84.0 }, { EHoeImplantSlot::Eyes, FVector2D(80.0, 182.0), 84.0 },
		{ EHoeImplantSlot::Ears, FVector2D(480.0, 76.0), 84.0 }, { EHoeImplantSlot::Ears, FVector2D(480.0, 182.0), 84.0 },
		{ EHoeImplantSlot::Hands, FVector2D(62.0, 342.0), 84.0 }, { EHoeImplantSlot::Hands, FVector2D(498.0, 342.0), 84.0 },
		{ EHoeImplantSlot::Heart, FVector2D(302.0, 252.0), 78.0 }, { EHoeImplantSlot::Spine, FVector2D(280.0, 352.0), 78.0 } };

	const FVector2D AtlasSize(560.0, 760.0);

	FHoeItemRef MakeImplantRef(EHoeItemStore Store, int32 Index, FName Id)
	{
		FHoeItemRef Ref;
		Ref.Store = Store;
		Ref.Index = Index;
		Ref.Id = Id;
		return Ref;
	}
}

void SHoeSurgery::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeInteractable* InTable)
{
	Table = InTable;
	Init(InCharacter, InArgs._OnClose, TEXT("Лазарет: операционный стол"), TEXT("E: первая кнопка    I: закрыть"));
}

void SHoeSurgery::Pick(const FHoeItemRef& Ref)
{
	Picked = Ref;
	Rebuild();
}

TSharedRef<SWidget> SHoeSurgery::BuildContent(AHoeCharacter& Owner)
{
	// После операции имплант переходит между сумкой и телом: выбор идёт за ним.
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	const int32 InBody = Bag.GetImplants().IndexOfByKey(Picked.Id);
	if (!Picked.Id.IsNone() && (Picked.Store == EHoeItemStore::Bag ? Bag.CountOf(Picked.Id) <= 0 : InBody != Picked.Index))
	{
		Picked = InBody != INDEX_NONE ? MakeImplantRef(EHoeItemStore::Body, InBody, Picked.Id)
			: Bag.CountOf(Picked.Id) > 0 ? MakeImplantRef(EHoeItemStore::Bag, 0, Picked.Id) : FHoeItemRef();
	}
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.FillWidth(1.0f)
		[
			BuildCards(Owner)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.Padding(14.0f, 0.0f)
		[
			BuildAtlas(Owner)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		[
			BuildGauge(Owner)
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.Padding(10.0f, 0.0f, 0.0f, 0.0f)
		[
			SNew(SBox)
			.WidthOverride(350.0f)
			[
				HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(30.0f, 28.0f), BuildNotes(Owner))
			]
		];
}

TSharedRef<SWidget> SHoeSurgery::BuildCards(AHoeCharacter& Owner)
{
	TSharedRef<SScrollBox> Scroll = SNew(SScrollBox).OnUserScrolled_Lambda([this](float Offset) { ScrollOffset = Offset; });
	int32 Cards = 0;
	for (const FHoeItemStack& Stack : Owner.Inventory->GetItemsSnapshot())
	{
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id);
		if (!Def || !Def->bImplant || Stack.Count <= 0)
		{
			continue;
		}
		++Cards;
		const FHoeItemRef Ref = MakeImplantRef(EHoeItemStore::Bag, 0, Stack.Id);
		const bool bPicked = Picked.Store == EHoeItemStore::Bag && Picked.Id == Stack.Id;
		const bool bSealed = Def->Grade == EHoeItemGrade::SynodStamped;
		const FString Title = Stack.Count > 1 ? FString::Printf(TEXT("%s ×%d"), *Def->DisplayName, Stack.Count) : Def->DisplayName;
		TSharedRef<SWidget> Card = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				HoeDesk::MakeImage(HoeItemText::GetIcon(Stack.Id), FVector2D(72.0, 72.0))
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.0f)
			.Padding(10.0f, 0.0f, 0.0f, 0.0f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					HoeDesk::MakeSign(Title, 14, bPicked ? HoeDesk::Blood : HoeUiArt::Ink, true)
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					HoeDesk::MakeText(FString::Printf(TEXT("%s · вес жилы %d"), FHoeCraftLibrary::GetSlotName(Def->ImplantSlot), Def->VeinWeight), 12, HoeUiArt::Ink)
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					HoeDesk::MakeText(FString::Printf(TEXT("Урон %+.0f%%, стамина %+.0f%%"), Def->DamageBonusPct, Def->RegenBonusPct), 12, HoeUiArt::Ink)
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					HoeDesk::MakeSign(bSealed ? TEXT("Печать Синода") : TEXT("Без печати Синода"), 11, bSealed ? HoeDesk::Blood : HoeUiArt::Ink.CopyWithNewOpacity(0.5f))
				]
			];
		Scroll->AddSlot()
		.Padding(0.0f, 0.0f, 4.0f, 2.0f)
		[
			SNew(SButton)
			.ButtonStyle(&HoeDesk::GetBare())
			.IsFocusable(false)
			.ContentPadding(FMargin(0.0f))
			.OnClicked_Lambda([this, Ref]() { Pick(Ref); return FReply::Handled(); })
			[
				HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(20.0f, 18.0f), Card)
			]
		];
	}
	if (Cards == 0)
	{
		Scroll->AddSlot()
		.Padding(6.0f)
		[
			HoeDesk::MakeText(TEXT("Имплантов в сумке нет. Их делают на верстаке, раздел «Импланты», или покупают на торге."), 14, HoeDesk::Cream, true)
		];
	}
	Scroll->SetScrollOffset(ScrollOffset);
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(4.0f, 2.0f, 0.0f, 8.0f)
		[
			HoeDesk::MakeSign(TEXT("Импланты в сумке"), 15, HoeDesk::Cream)
		]
		+ SVerticalBox::Slot()
		.FillHeight(1.0f)
		[
			Scroll
		];
}

TSharedRef<SWidget> SHoeSurgery::BuildAtlas(AHoeCharacter& Owner)
{
	const TArray<FName>& Implants = Owner.Inventory->GetImplants();
	const FHoeItemDef* Wanted = Picked.Store == EHoeItemStore::Bag ? FHoeCraftLibrary::Find(Picked.Id) : nullptr;
	TSet<int32> Placed;
	TSharedRef<SCanvas> Canvas = SNew(SCanvas);
	for (const FAtlasSlot& Place : AtlasSlots)
	{
		const FHoeItemDef* Def = nullptr;
		FHoeItemRef Ref;
		for (int32 Index = 0; Index < Implants.Num() && !Def; ++Index)
		{
			const FHoeItemDef* Found = FHoeCraftLibrary::Find(Implants[Index]);
			if (Found && Found->ImplantSlot == Place.Slot && !Placed.Contains(Index))
			{
				Def = Found;
				Ref = MakeImplantRef(EHoeItemStore::Body, Index, Implants[Index]);
				Placed.Add(Index);
			}
		}
		const bool bGoal = !Def && Wanted && Wanted->ImplantSlot == Place.Slot;
		const bool bPicked = Def && Picked.Store == EHoeItemStore::Body && Picked.Index == Ref.Index;
		TSharedRef<SOverlay> Ring = SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SImage)
				.Image(HoeDesk::GetImage(Def ? TEXT("SlotLit") : TEXT("Slot")))
				.ColorAndOpacity(bPicked || bGoal ? FLinearColor(1.9f, 1.6f, 1.2f) : FLinearColor::White)
			];
		if (Def)
		{
			Ring->AddSlot()
			.HAlign(HAlign_Center)
			.VAlign(VAlign_Center)
			[
				HoeDesk::MakeImage(HoeItemText::GetIcon(Def->Id), FVector2D(Place.Size * 0.48, Place.Size * 0.48))
			];
		}
		TSharedRef<SButton> Button = SNew(SButton)
			.ButtonStyle(&HoeDesk::GetBare())
			.IsFocusable(false)
			.ContentPadding(FMargin(0.0f))
			.OnClicked_Lambda([this, Ref]()
			{
				if (!Ref.Id.IsNone())
				{
					Pick(Ref);
				}
				return FReply::Handled();
			})
			[
				Ring
			];
		Button->SetToolTipText(FText::FromString(Def ? Def->DisplayName : FString(FHoeCraftLibrary::GetSlotName(Place.Slot)) + TEXT(": свободно")));
		Canvas->AddSlot()
		.Position(Place.Center - FVector2D(Place.Size, Place.Size) * 0.5)
		.Size(FVector2D(Place.Size, Place.Size))
		[
			Button
		];
		// У гнёзд на самом теле подписи нет: закрыла бы рисунок.
		if (Place.Size > 80.0)
		{
			Canvas->AddSlot()
			.Position(Place.Center + FVector2D(-60.0, Place.Size * 0.5 - 6.0))
			.Size(FVector2D(120.0, 20.0))
			[
				SNew(SBox)
				.HAlign(HAlign_Center)
				[
					HoeDesk::MakeText(FHoeCraftLibrary::GetSlotName(Place.Slot), 11, HoeUiArt::Ink)
				]
			];
		}
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(SBox)
			.WidthOverride(static_cast<float>(AtlasSize.X))
			.HeightOverride(static_cast<float>(AtlasSize.Y))
			[
				SNew(SOverlay)
				+ SOverlay::Slot()
				[
					SNew(SImage)
					.Image(HoeDesk::GetImage(TEXT("Atlas")))
				]
				+ SOverlay::Slot()
				[
					Canvas
				]
			]
		];
}

TSharedRef<SWidget> SHoeSurgery::BuildGauge(AHoeCharacter& Owner)
{
	// Окно трубки на картинке 150 × 560: x 66..84, y 40..440, двадцать делений.
	constexpr float ScaleTop = 20.0f;
	constexpr float TubeTop = 40.0f;
	constexpr float TubeLow = 440.0f;
	static const FSlateColorBrush Fill(FLinearColor::White);
	const int32 Weight = Owner.Inventory->GetTotalVeinWeight();
	const int32 Max = Owner.Inventory->GetMaxVeinWeight();
	const FHoeItemDef* Wanted = Picked.Store == EHoeItemStore::Bag ? FHoeCraftLibrary::Find(Picked.Id) : nullptr;
	const int32 After = Weight + (Wanted ? Wanted->VeinWeight : 0);

	TSharedRef<SCanvas> Canvas = SNew(SCanvas);
	const auto AddBar = [&Canvas](float Value, const FLinearColor& Color)
	{
		const double Height = (TubeLow - TubeTop) * FMath::Clamp(Value / ScaleTop, 0.0f, 1.0f);
		Canvas->AddSlot()
		.Position(FVector2D(64.0, TubeLow - Height))
		.Size(FVector2D(22.0, Height + 4.0))
		[
			SNew(SImage)
			.Image(&Fill)
			.ColorAndOpacity(Color)
		];
	};
	AddBar(ScaleTop, FLinearColor(0.015f, 0.018f, 0.018f));
	if (Wanted)
	{
		AddBar(After, After > Max ? FLinearColor(0.55f, 0.04f, 0.03f) : FLinearColor(0.45f, 0.30f, 0.08f));
	}
	AddBar(Weight, FLinearColor(0.02f, 0.30f, 0.33f));
	Canvas->AddSlot()
	.Position(FVector2D::ZeroVector)
	.Size(FVector2D(150.0, 560.0))
	[
		SNew(SImage)
		.Image(HoeDesk::GetImage(TEXT("VeinScale")))
	];
	for (int32 Mark = 0; Mark <= 20; Mark += 5)
	{
		Canvas->AddSlot()
		.Position(FVector2D(116.0, TubeLow - (TubeLow - TubeTop) * Mark / ScaleTop - 9.0))
		.Size(FVector2D(24.0, 20.0))
		[
			HoeDesk::MakeText(FString::FromInt(Mark), 11, Mark >= 15 ? HoeDesk::Blood : HoeUiArt::Ink)
		];
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Center)
		.Padding(0.0f, 2.0f, 0.0f, 8.0f)
		[
			HoeDesk::MakeSign(TEXT("Вес жилы"), 15, HoeDesk::Cream)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(SBox)
			.WidthOverride(150.0f)
			.HeightOverride(560.0f)
			[
				Canvas
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Center)
		.Padding(0.0f, 8.0f)
		[
			HoeDesk::MakeSign(Wanted ? FString::Printf(TEXT("будет %d из %d"), After, Max) : FString::Printf(TEXT("%d из %d"), Weight, Max), 17,
				After > Max ? FLinearColor(0.90f, 0.14f, 0.09f) : HoeDesk::Cream)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(SBox)
			.WidthOverride(150.0f)
			[
				HoeDesk::MakeText(TEXT("Сверх предела вживлять запрещает Синод."), 11, HoeDesk::Pale, true)
			]
		];
}

TSharedRef<SWidget> SHoeSurgery::BuildNotes(AHoeCharacter& Owner)
{
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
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
	if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Picked.Id))
	{
		Add(HoeDesk::MakeSign(Def->DisplayName, 18, HoeUiArt::Ink, true), 0.0f);
		Add(HoeDesk::MakeLine(), 5.0f);
		Add(HoeDesk::MakeText(HoeItemText::GetKind(*Def), 13, HoeItemText::GetGradeInk(*Def), true), 6.0f);
		Add(HoeDesk::MakeStats(*Def, nullptr), 8.0f);
		Add(HoeDesk::MakeText(Def->MasterNote, 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 8.0f);

		const EHoeItemAction Action = Picked.Store == EHoeItemStore::Body ? EHoeItemAction::Extract : EHoeItemAction::Install;
		FHoeBookAction Button;
		Button.Label = FString::Printf(TEXT("%s: латунь %d"), Action == EHoeItemAction::Extract ? TEXT("Вынуть") : TEXT("Вживить"), S.InfirmaryBrassCost);
		Bag.CanDo(Action, Picked, EHoeGearPlace::Count, Button.Blocked);
		Button.Run = [this, Action, Ref = Picked]()
		{
			if (AHoeCharacter* Pawn = Character.Get())
			{
				Pawn->Inventory->RequestAction(Action, Ref);
				Rebuild();
			}
		};
		Actions.Add(MoveTemp(Button));
	}
	else
	{
		Add(HoeDesk::MakeSign(TEXT("Лист больного"), 18, HoeUiArt::Ink), 0.0f);
		Add(HoeDesk::MakeLine(), 5.0f);
		Add(HoeDesk::MakeText(TEXT("Чтобы вживить имплант, выберите его карточку. Чтобы вынуть, выберите гнездо на листе.\n\nВживление прибавляет Тлен. Вынутый имплант вернётся в сумку, Тлен останется."), 14, HoeUiArt::Ink, true), 10.0f);
	}

	Add(HoeDesk::MakeLine(), 16.0f);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("Здоровье: %.0f из %.0f"), Owner.Health->GetCurrent(), Owner.Health->GetMax()), 14, HoeUiArt::Ink), 8.0f);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("Тлен: %d"), Owner.Taint->GetTaint()), 14, HoeUiArt::Ink), 2.0f);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("Латуни в сумке: %d"), Bag.CountOf(FHoeCraftLibrary::BrassId())), 14, HoeUiArt::Ink), 2.0f);

	FHoeBookAction Heal;
	const int32 HealBrass = FMath::Max(1, S.InfirmaryBrassCost);
	Heal.Label = FString::Printf(TEXT("Лечиться: латунь %d"), HealBrass);
	if (!Table.IsValid())
	{
		Heal.Blocked = TEXT("Стол остался позади");
	}
	else if (Owner.Health->GetCurrent() >= Owner.Health->GetMax() && Owner.Taint->GetTaint() <= 0 && !Owner.PvpTerritory->HasDefeatTremor())
	{
		Heal.Blocked = TEXT("Вы здоровы");
	}
	else if (Bag.CountOf(FHoeCraftLibrary::BrassId()) < HealBrass)
	{
		Heal.Blocked = TEXT("Не хватает латуни на скобы");
	}
	Heal.Run = [this]()
	{
		if (Character.IsValid() && Table.IsValid())
		{
			Character->ServerUseStand(Table.Get(), EHoeEconomyOpMode::Acquire, NAME_None, 0);
		}
	};
	Actions.Add(MoveTemp(Heal));
	Add(MakeActions(), 10.0f);
	return Box;
}
