#include "UI/SHoeWorkshop.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Economy/HoeEconomyTypes.h"
#include "Interaction/HoeInteractable.h"
#include "UI/HoeItemText.h"
#include "UI/HoeUiArt.h"

#include "Styling/SlateTypes.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	const TCHAR* const WorkshopSections[] = {
		TEXT("Мечи"), TEXT("Клинки"), TEXT("Двуручное"), TEXT("Посохи"), TEXT("Щиты"), TEXT("Винтовки"),
		TEXT("Лёгкие"), TEXT("Средние"), TEXT("Тяжёлые"), TEXT("Уникальное"), TEXT("Импланты"), TEXT("Детали"), TEXT("Припасы"), TEXT("Станция") };

	bool IsGradedPattern(const FHoeItemDef& Def)
	{
		return !Def.Pattern.IsNone() && !Def.bUnique;
	}

	EHoeProfessionId GetCraftOf(const FHoeItemDef& Def)
	{
		return Def.bImplant ? EHoeProfessionId::TinkerSurgeon : EHoeProfessionId::Blacksmith;
	}
}

void SHoeWorkshop::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeInteractable* InBench)
{
	Bench = InBench;
	OnBag = InArgs._OnBag;
	Init(InCharacter, InArgs._OnClose, TEXT("Верстак"), TEXT("E: сделать    I: закрыть"));
	Show(InCharacter->Inventory->GetSelectedRecipeId());
}

int32 SHoeWorkshop::GetSection(const FHoeItemDef& Def)
{
	if (Def.bUnique)
	{
		return 9;
	}
	switch (Def.WeaponKind)
	{
		case EHoeWeaponKind::Sword:      return 0;
		case EHoeWeaponKind::Blade:      return 1;
		case EHoeWeaponKind::TwoHanded:
		case EHoeWeaponKind::Polearm:    return 2;
		case EHoeWeaponKind::Staff:      return 3;
		case EHoeWeaponKind::Shield:     return 4;
		case EHoeWeaponKind::SteamRifle: return 5;
		default: break;
	}
	if (Def.IsArmour())
	{
		return Def.ArmourClass == EHoeArmourClass::Light ? 6 : Def.ArmourClass == EHoeArmourClass::Medium ? 7 : 8;
	}
	return Def.bImplant ? 10 : Def.Category == EHoeCraftCategory::Consumables ? 12 : Def.Category == EHoeCraftCategory::StationKit ? 13 : 11;
}

void SHoeWorkshop::Show(FName Id)
{
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
	if (!Def)
	{
		return;
	}
	Shown = Id;
	if (Section != GetSection(*Def))
	{
		Section = GetSection(*Def);
		ScrollOffset = 0.0f;
	}
	Rebuild();
}

TSharedRef<SWidget> SHoeWorkshop::BuildContent(AHoeCharacter& Owner)
{
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Shown);
	if (!Def)
	{
		Def = &FHoeCraftLibrary::GetAll()[0];
		Shown = Def->Id;
		Section = GetSection(*Def);
	}

	FHoeBookAction Make;
	Make.Label = TEXT("Сделать");
	if (!Bench.IsValid())
	{
		Make.Blocked = TEXT("Верстак остался позади");
	}
	else
	{
		Owner.Inventory->CanCraftRecipe(Def->Id, Make.Blocked);
	}
	Make.Run = [this, Id = Def->Id]()
	{
		if (Character.IsValid() && Bench.IsValid())
		{
			Character->ServerUseStand(Bench.Get(), EHoeEconomyOpMode::Acquire, Id, 0);
		}
	};
	Actions.Add(MoveTemp(Make));

	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		[
			SNew(SBox)
			.WidthOverride(380.0f)
			[
				BuildList()
			]
		]
		+ SHorizontalBox::Slot()
		.FillWidth(1.0f)
		.Padding(14.0f, 0.0f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot()
			.FillHeight(1.0f)
			[
				HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(44.0f, 34.0f), BuildSheet(Owner, *Def))
			]
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(0.0f, 8.0f, 0.0f, 0.0f)
			[
				BuildStamps(Owner, *Def)
			]
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		[
			SNew(SBox)
			.WidthOverride(340.0f)
			[
				BuildDrawers(Owner, *Def)
			]
		];
}

TSharedRef<SWidget> SHoeWorkshop::BuildList()
{
	// Первый чертёж каждого раздела: его открывает табличка.
	TMap<int32, FName> First;
	TArray<const FHoeItemDef*> Here;
	const FHoeItemDef* Current = FHoeCraftLibrary::Find(Shown);
	for (const FHoeItemDef& Def : FHoeCraftLibrary::GetAll())
	{
		if (Def.Fit > 0)
		{
			continue;
		}
		const int32 Place = GetSection(Def);
		// Образец стоит одной строкой, качество выбирают штампом. Образцы фракций идут раньше именных вещей.
		if (!First.Contains(Place) || (IsGradedPattern(Def) && !IsGradedPattern(*FHoeCraftLibrary::Find(First[Place]))))
		{
			First.Add(Place, Def.Id);
		}
		if (Place == Section && (!IsGradedPattern(Def) || Def.Grade == EHoeItemGrade::Samovar))
		{
			Here.Add(&Def);
		}
	}
	Here.StableSort([](const FHoeItemDef& A, const FHoeItemDef& B) { return IsGradedPattern(A) && !IsGradedPattern(B); });

	TSharedRef<SUniformGridPanel> Plates = SNew(SUniformGridPanel).SlotPadding(FMargin(2.0f, 1.5f));
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(WorkshopSections)); ++Index)
	{
		Plates->AddSlot(Index % 2, Index / 2)
		[
			HoeDesk::MakePlateButton(WorkshopSections[Index], 13, Index == Section, [this, Id = First.FindRef(Index)]() { Show(Id); })
		];
	}

	TSharedRef<SScrollBox> Scroll = SNew(SScrollBox).OnUserScrolled_Lambda([this](float Offset) { ScrollOffset = Offset; });
	for (const FHoeItemDef* Def : Here)
	{
		const bool bCurrent = Current && (Current == Def || (IsGradedPattern(*Def) && Current->Pattern == Def->Pattern));
		const FString Under = !Def->RequiredFactionId.IsNone() ? UHoeFactionComponent::GetFactionDisplayName(Def->RequiredFactionId).ToString()
			: Def->IsGear() || Def->bImplant ? FString(FHoeCraftLibrary::GetQualityName(*Def)) : HoeItemText::FormatCost(*Def);
		Scroll->AddSlot()
		[
			SNew(SButton)
			.ButtonStyle(&HoeDesk::GetBare())
			.IsFocusable(false)
			.ContentPadding(FMargin(4.0f, 2.0f))
			.OnClicked_Lambda([this, Id = Def->Id]() { Show(Id); return FReply::Handled(); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot()
				.AutoWidth()
				[
					HoeDesk::MakeImage(HoeItemText::GetIcon(Def->Id), FVector2D(46.0, 46.0))
				]
				+ SHorizontalBox::Slot()
				.FillWidth(1.0f)
				.VAlign(VAlign_Center)
				.Padding(8.0f, 0.0f, 0.0f, 0.0f)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						HoeDesk::MakeText(Def->DisplayName, 14, bCurrent ? FLinearColor(1.0f, 0.80f, 0.40f) : HoeDesk::Cream, true)
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						HoeDesk::MakeText(Under, 11, FLinearColor(0.42f, 0.42f, 0.30f), true)
					]
				]
			]
		];
	}
	Scroll->SetScrollOffset(ScrollOffset);

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 8.0f)
		[
			Plates
		]
		+ SVerticalBox::Slot()
		.FillHeight(1.0f)
		[
			HoeDesk::MakeBoxed(TEXT("Velvet"), FMargin(16.0f, 14.0f), Scroll)
		];
}

TSharedRef<SWidget> SHoeWorkshop::BuildSheet(AHoeCharacter& Owner, const FHoeItemDef& Def)
{
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	TSharedRef<SVerticalBox> Facts = SNew(SVerticalBox);
	const auto Add = [&Facts](const TSharedRef<SWidget>& Widget, float Top)
	{
		Facts->AddSlot()
		.AutoHeight()
		.Padding(0.0f, Top, 0.0f, 0.0f)
		[
			Widget
		];
	};
	Add(HoeDesk::MakeText(HoeItemText::GetKind(Def), 14, HoeItemText::GetGradeInk(Def), true), 0.0f);
	const EHoeGearPlace Place = Def.IsGear() ? Bag.FindPlaceFor(Def) : EHoeGearPlace::Count;
	const FHoeItemDef* Against = Place != EHoeGearPlace::Count ? Bag.GetGear(Place).GetDef() : nullptr;
	Add(HoeDesk::MakeStats(Def, Against), 10.0f);
	if (Against)
	{
		Add(HoeDesk::MakeText(FString::Printf(TEXT("Сравнение с надетым: %s"), *FHoeCraftLibrary::GetFullName(*Against)), 11, HoeUiArt::Ink, true), 4.0f);
	}
	if (Def.Trait != EHoeGearTrait::None)
	{
		Add(HoeDesk::MakeText(FHoeCraftLibrary::GetTraitText(Def.Trait), 14, HoeDesk::Blood, true), 10.0f);
	}

	Add(HoeDesk::MakeSign(TEXT("Кто сделает"), 13, HoeUiArt::Ink), 18.0f);
	const EHoeProfessionId Craft = GetCraftOf(Def);
	const int32 Tier = Owner.Mastery->GetProfessionTier(Craft);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("%s: нужна ступень %d, у вас %d"), UHoeMasteryComponent::GetProfessionDisplayName(Craft), Def.MinCraftTier, Tier),
		14, Tier >= Def.MinCraftTier ? HoeDesk::Leaf : HoeDesk::Blood, true), 4.0f);
	if (!Def.RequiredFactionId.IsNone() && Def.MinFactionStep > 0)
	{
		const int32 Step = Owner.Factions->GetStepIndex(Def.RequiredFactionId);
		Add(HoeDesk::MakeText(FString::Printf(TEXT("%s: нужна ступень %d «%s», у вас %d"), *UHoeFactionComponent::GetFactionDisplayName(Def.RequiredFactionId).ToString(), Def.MinFactionStep,
			*UHoeFactionComponent::GetStepName(Def.MinFactionStep).ToString(), Step), 14, Step >= Def.MinFactionStep ? HoeDesk::Leaf : HoeDesk::Blood, true), 4.0f);
	}
	else
	{
		Add(HoeDesk::MakeText(TEXT("Чертёж открыт всем"), 14, HoeDesk::Leaf), 4.0f);
	}
	Add(HoeDesk::MakeText(FString::Printf(TEXT("В сумке: %d"), Bag.CountOf(Def.Id)), 13, HoeUiArt::Ink), 10.0f);
	if (Def.bImplant)
	{
		Add(HoeDesk::MakeText(TEXT("Готовый имплант ляжет в сумку. Вживляют и улучшают его в лазарете."), 13, HoeUiArt::Ink, true), 6.0f);
	}

	const double Side = Def.IsGear() || Def.bImplant ? 300.0 : 200.0;
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Center)
		[
			HoeDesk::MakeSign(Def.DisplayName, 24, HoeUiArt::Ink)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 6.0f, 0.0f, 12.0f)
		[
			HoeDesk::MakeLine()
		]
		+ SVerticalBox::Slot()
		.FillHeight(1.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				.HAlign(HAlign_Center)
				[
					HoeDesk::MakeImage(HoeItemText::GetIcon(Def.Id), FVector2D(Side, Side))
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(0.0f, 14.0f, 0.0f, 0.0f)
				[
					SNew(SBox)
					.WidthOverride(310.0f)
					[
						HoeDesk::MakeText(Def.MasterNote, 14, HoeUiArt::Ink.CopyWithNewOpacity(0.85f), true)
					]
				]
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.0f)
			.Padding(26.0f, 0.0f, 0.0f, 0.0f)
			[
				Facts
			]
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.HAlign(HAlign_Right)
		[
			SNew(SBox)
			.WidthOverride(340.0f)
			[
				MakeActions()
			]
		];
}

TSharedRef<SWidget> SHoeWorkshop::BuildStamps(AHoeCharacter& Owner, const FHoeItemDef& Def)
{
	TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < FHoeCraftLibrary::GradeCount; ++Index)
	{
		const EHoeItemGrade Grade = static_cast<EHoeItemGrade>(Index);
		const FHoeItemDef* Target = IsGradedPattern(Def) ? FHoeCraftLibrary::FindGrade(Def.Pattern, Grade) : Def.Grade == Grade && !Def.bUnique ? &Def : nullptr;
		FString Reason;
		const bool bOpen = Target && Owner.Inventory->HasCraftRights(*Target, Reason);
		const bool bLit = Target && Target->Id == Def.Id;
		const FLinearColor Light = HoeItemText::GetGradeColor(Grade) + FLinearColor(0.16f, 0.16f, 0.14f, 0.0f);
		TSharedRef<SButton> Stamp = SNew(SButton)
			.ButtonStyle(&HoeDesk::GetPlate(bLit))
			.IsFocusable(false)
			.IsEnabled(Target != nullptr)
			.HAlign(HAlign_Center)
			.ContentPadding(FMargin(6.0f, 8.0f))
			.OnClicked_Lambda([this, Id = Target ? Target->Id : NAME_None]() { Show(Id); return FReply::Handled(); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				.HAlign(HAlign_Center)
				[
					HoeDesk::MakeSign(FHoeCraftLibrary::GetQualityName(Grade), 13, bLit ? HoeItemText::GetGradeInk(*Target) : Target ? Light : HoeDesk::Pale)
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				.HAlign(HAlign_Center)
				[
					HoeDesk::MakeText(!Target ? FString(TEXT("нет чертежа")) : bOpen ? FString(FHoeCraftLibrary::GetGradeName(Grade)) : FString(TEXT("закрыто")), 11, bLit ? HoeUiArt::Ink : HoeDesk::Pale)
				]
			];
		if (!Reason.IsEmpty())
		{
			Stamp->SetToolTipText(FText::FromString(Reason));
		}
		Row->AddSlot()
		.FillWidth(1.0f)
		.Padding(2.0f, 0.0f)
		[
			Stamp
		];
	}
	return Row;
}

TSharedRef<SWidget> SHoeWorkshop::BuildDrawers(AHoeCharacter& Owner, const FHoeItemDef& Def)
{
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	const auto AddDrawer = [this, &Box, &Owner](FName Id, int32 Need)
	{
		if (Need <= 0)
		{
			return;
		}
		const int32 Have = Owner.Inventory->CountOf(Id);
		const bool bRecipe = FHoeCraftLibrary::Find(Id) != nullptr;
		TSharedRef<SWidget> Label = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				HoeDesk::MakeImage(HoeItemText::GetIcon(Id), FVector2D(48.0, 48.0))
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.0f)
			.VAlign(VAlign_Center)
			.Padding(10.0f, 0.0f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					HoeDesk::MakeText(HoeItemText::GetName(Id), 14, HoeDesk::Cream, true)
				]
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					HoeDesk::MakeText(bRecipe ? TEXT("делают здесь") : TEXT("добывают"), 11, FLinearColor(0.50f, 0.40f, 0.26f))
				]
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			[
				HoeDesk::MakeSign(FString::Printf(TEXT("%d / %d"), Have, Need), 16, Have >= Need ? FLinearColor(0.95f, 0.75f, 0.35f) : FLinearColor(0.90f, 0.14f, 0.09f))
			];
		// Щелчок по детали открывает её чертёж.
		TSharedRef<SButton> Drawer = SNew(SButton)
			.ButtonStyle(&HoeDesk::GetBare())
			.IsFocusable(false)
			.ContentPadding(FMargin(0.0f))
			.OnClicked_Lambda([this, Id]() { Show(Id); return FReply::Handled(); })
			[
				HoeDesk::MakeBoxed(TEXT("Drawer"), FMargin(14.0f, 8.0f), Label)
			];
		Drawer->SetToolTipText(FText::FromString(HoeItemText::Describe(Id)));
		Box->AddSlot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 4.0f)
		[
			Drawer
		];
	};
	Box->AddSlot()
	.AutoHeight()
	.Padding(4.0f, 2.0f, 0.0f, 8.0f)
	[
		HoeDesk::MakeSign(TEXT("Что нужно"), 15, HoeDesk::Cream)
	];
	AddDrawer(FHoeCraftLibrary::BrassId(), Def.BrassCost);
	AddDrawer(FHoeCraftLibrary::VeinId(), Def.VeinCost);
	for (const TPair<FName, int32>& Cost : Def.RawCost)
	{
		AddDrawer(Cost.Key, Cost.Value);
	}

	const EHoeProfessionId Craft = GetCraftOf(Def);
	const int32 Tier = Owner.Mastery->GetProfessionTier(Craft);
	const TCHAR* Teach = Tier < FHoeCraftLibrary::GetGradeTeachCap(Def.Grade) ? TEXT("Эта работа ещё учит.") : TEXT("Эта работа вас почти не учит: беритесь за качество выше.");
	Box->AddSlot()
	.FillHeight(1.0f)
	.VAlign(VAlign_Bottom)
	.Padding(4.0f, 0.0f, 0.0f, 10.0f)
	[
		HoeDesk::MakeText(FString::Printf(TEXT("%s, ступень %d из %d. %s"), UHoeMasteryComponent::GetProfessionDisplayName(Craft), Tier, UHoeMasteryComponent::MaxTier, Teach), 13, HoeDesk::Pale, true)
	];
	Box->AddSlot()
	.AutoHeight()
	[
		HoeDesk::MakePlateButton(TEXT("Сумка: починить, разобрать"), 13, false, [this]() { OnBag.ExecuteIfBound(); })
	];
	return Box;
}
