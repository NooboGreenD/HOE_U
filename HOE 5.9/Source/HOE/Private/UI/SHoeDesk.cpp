#include "UI/SHoeDesk.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "UI/HoeItemText.h"
#include "UI/HoeUiArt.h"

#include "Brushes/SlateBoxBrush.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateImageBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	constexpr double DeskRefreshPeriod = 0.2;

	FMargin GetBoxMargin(const FString& Name)
	{
		return Name == TEXT("Sheet") ? FMargin(0.12f) : Name == TEXT("Velvet") ? FMargin(0.2f) : Name == TEXT("Drawer") ? FMargin(0.06f, 0.2f)
			: Name == TEXT("Panel") ? FMargin(0.08f, 0.24f) : FMargin(0.25f, 0.4f);
	}

	const FSlateColorBrush& GetLineBrush()
	{
		static const FSlateColorBrush Brush(HoeUiArt::Ink.CopyWithNewOpacity(0.65f));
		return Brush;
	}

	const FSlateColorBrush& GetWhiteBrush()
	{
		static const FSlateColorBrush Brush(FLinearColor::White);
		return Brush;
	}

	FButtonStyle MakeDeskButton(const FSlateBrush& Normal, const FSlateBrush& Hovered, const FSlateBrush& Disabled)
	{
		return FButtonStyle()
			.SetNormal(Normal)
			.SetHovered(Hovered)
			.SetPressed(Hovered)
			.SetDisabled(Disabled)
			.SetNormalPadding(FMargin(0.0f))
			.SetPressedPadding(FMargin(0.0f, 1.0f, 0.0f, 0.0f));
	}

	FSlateBoxBrush MakeTinted(const TCHAR* Name, const FLinearColor& Tint)
	{
		return FSlateBoxBrush(HoeUiArt::Get(Name), GetBoxMargin(Name), Tint);
	}

	const FButtonStyle& GetDeskStamp()
	{
		static const FButtonStyle Style = MakeDeskButton(MakeTinted(TEXT("Stamp"), HoeDesk::Blood), MakeTinted(TEXT("Stamp"), FLinearColor(0.55f, 0.03f, 0.02f)),
			MakeTinted(TEXT("Stamp"), HoeUiArt::Ink.CopyWithNewOpacity(0.35f)));
		return Style;
	}
}

const FSlateBrush* HoeDesk::GetImage(const FString& Name)
{
	static TMap<FString, TSharedPtr<FSlateBrush>> Cache;
	TSharedPtr<FSlateBrush>& Brush = Cache.FindOrAdd(Name);
	if (!Brush)
	{
		UTexture2D* Texture = HoeUiArt::Get(*Name);
		Brush = MakeShared<FSlateImageBrush>(Texture, Texture ? FVector2D(Texture->GetSizeX(), Texture->GetSizeY()) : FVector2D(16.0, 16.0));
	}
	return Brush.Get();
}

const FSlateBrush* HoeDesk::GetBox(const FString& Name)
{
	static TMap<FString, TSharedPtr<FSlateBrush>> Cache;
	TSharedPtr<FSlateBrush>& Brush = Cache.FindOrAdd(Name);
	if (!Brush)
	{
		Brush = MakeShared<FSlateBoxBrush>(HoeUiArt::Get(*Name), GetBoxMargin(Name));
	}
	return Brush.Get();
}

const FButtonStyle& HoeDesk::GetPlate(bool bLit)
{
	static const FButtonStyle Dark = MakeDeskButton(MakeTinted(TEXT("Plate"), FLinearColor::White), MakeTinted(TEXT("Plate"), FLinearColor(1.8f, 1.7f, 1.5f)),
		MakeTinted(TEXT("Plate"), FLinearColor(0.5f, 0.5f, 0.5f)));
	static const FButtonStyle Lit = MakeDeskButton(MakeTinted(TEXT("PlateLit"), FLinearColor::White), MakeTinted(TEXT("PlateLit"), FLinearColor::White),
		MakeTinted(TEXT("PlateLit"), FLinearColor(0.5f, 0.5f, 0.5f)));
	return bLit ? Lit : Dark;
}

const FButtonStyle& HoeDesk::GetBare()
{
	static const FButtonStyle Style = MakeDeskButton(FSlateNoResource(), FSlateColorBrush(FLinearColor(1.0f, 0.85f, 0.5f, 0.08f)), FSlateNoResource());
	return Style;
}

TSharedRef<STextBlock> HoeDesk::MakeText(const FString& Text, int32 Size, const FLinearColor& Color, bool bWrap)
{
	return SNew(STextBlock)
		.Text(FText::FromString(Text))
		.Font(HoeUiArt::GetFont(false, Size))
		.ColorAndOpacity(Color)
		.AutoWrapText(bWrap);
}

TSharedRef<STextBlock> HoeDesk::MakeSign(const FString& Text, int32 Size, const FLinearColor& Color, bool bWrap)
{
	return SNew(STextBlock)
		.Text(FText::FromString(Text).ToUpper())
		.Font(HoeUiArt::GetFont(true, Size))
		.ColorAndOpacity(Color)
		.AutoWrapText(bWrap);
}

TSharedRef<SWidget> HoeDesk::MakeLine()
{
	return SNew(SBox)
		.HeightOverride(2.0f)
		[
			SNew(SBorder)
			.BorderImage(&GetLineBrush())
		];
}

TSharedRef<SWidget> HoeDesk::MakeImage(const FString& Name, const FVector2D& Size, const FLinearColor& Tint)
{
	return SNew(SBox)
		.WidthOverride(static_cast<float>(Size.X))
		.HeightOverride(static_cast<float>(Size.Y))
		[
			SNew(SImage)
			.Image(GetImage(Name))
			.ColorAndOpacity(Tint)
		];
}

TSharedRef<SWidget> HoeDesk::MakeBoxed(const FString& Name, const FMargin& Padding, const TSharedRef<SWidget>& Content)
{
	return SNew(SBorder)
		.BorderImage(GetBox(Name))
		.Padding(Padding)
		[
			Content
		];
}

TSharedRef<SWidget> HoeDesk::MakePlateButton(const FString& Label, int32 Size, bool bLit, TFunction<void()> Run)
{
	return SNew(SButton)
		.ButtonStyle(&GetPlate(bLit))
		.IsFocusable(false)
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		.ContentPadding(FMargin(16.0f, 9.0f))
		.OnClicked_Lambda([Run = MoveTemp(Run)]() { Run(); return FReply::Handled(); })
		[
			MakeSign(Label, Size, bLit ? HoeUiArt::Ink : Cream)
		];
}

TSharedRef<SWidget> HoeDesk::MakeStats(const FHoeItemDef& Def, const FHoeItemDef* Against)
{
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	const TArray<FHoeItemStat> Stats = HoeItemText::GetStats(Def);
	TArray<FHoeItemStat> Other = Against ? HoeItemText::GetStats(*Against) : TArray<FHoeItemStat>();
	const auto AddStat = [&Box, Against](const TCHAR* Name, const FString& Value, float Delta, int32 Better)
	{
		Box->AddSlot()
		.AutoHeight()
		.Padding(0.0f, 2.0f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.FillWidth(1.0f)
			[
				MakeText(Name, 13, HoeUiArt::Ink)
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				MakeText(Value, 13, HoeUiArt::Ink)
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				SNew(SBox)
				.WidthOverride(Against ? 62.0f : 0.0f)
				.HAlign(HAlign_Right)
				[
					MakeText(FMath::Abs(Delta) < 0.05f ? FString() : FString::Printf(TEXT("%+.*f"), FMath::IsNearlyEqual(Delta, FMath::RoundToFloat(Delta), 0.05f) ? 0 : 1, Delta), 13, Delta * Better > 0.0f ? Leaf : Blood)
				]
			]
		];
	};
	for (const FHoeItemStat& Stat : Stats)
	{
		const int32 Match = Other.IndexOfByPredicate([&Stat](const FHoeItemStat& Item) { return FCString::Strcmp(Item.Name, Stat.Name) == 0; });
		const float Before = Match != INDEX_NONE ? Other[Match].Value : 0.0f;
		if (Match != INDEX_NONE)
		{
			Other.RemoveAt(Match);
		}
		AddStat(Stat.Name, HoeItemText::FormatStat(Stat), Against ? Stat.Value - Before : 0.0f, Stat.Better);
	}
	// То, что было у надетой вещи и чего нет у этой.
	for (const FHoeItemStat& Stat : Other)
	{
		AddStat(Stat.Name, TEXT("0"), -Stat.Value, Stat.Better);
	}
	return Box;
}

void SHoeCell::Construct(const FArguments& InArgs)
{
	OnPick = InArgs._OnPick;
	OnUse = InArgs._OnUse;
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(InArgs._Id);
	const bool bFull = !InArgs._Id.IsNone();
	const bool bGraded = Def && (Def->IsGear() || Def->bImplant);
	const FLinearColor Rim = InArgs._Selected ? FLinearColor(1.0f, 0.82f, 0.45f) : bGraded ? HoeItemText::GetGradeColor(Def->Grade, Def->bUnique) : FLinearColor::Transparent;
	const float Inner = InArgs._Size - 16.0f;

	TSharedRef<SOverlay> Stack = SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SImage)
			.Image(HoeDesk::GetImage(TEXT("Cell")))
			.ColorAndOpacity_Lambda([this]() { return IsHovered() ? FLinearColor(2.0f, 2.0f, 1.8f) : FLinearColor::White; })
		]
		+ SOverlay::Slot()
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			bFull ? HoeDesk::MakeImage(HoeItemText::GetIcon(InArgs._Id), FVector2D(Inner, Inner), InArgs._Left == 0.0f ? FLinearColor(0.45f, 0.16f, 0.12f) : FLinearColor::White)
				: InArgs._Empty.IsEmpty() ? SNullWidget::NullWidget
				: HoeDesk::MakeImage(InArgs._Empty, FVector2D(Inner * 0.7, Inner * 0.7), FLinearColor(0.0f, 0.0f, 0.0f, 0.35f))
		]
		+ SOverlay::Slot()
		[
			SNew(SImage)
			.Image(HoeDesk::GetImage(TEXT("CellRim")))
			.ColorAndOpacity(Rim)
		];
	if (InArgs._Count > 1)
	{
		Stack->AddSlot()
		.HAlign(HAlign_Right)
		.VAlign(VAlign_Bottom)
		.Padding(0.0f, 0.0f, 9.0f, 5.0f)
		[
			SNew(STextBlock)
			.Text(FText::AsNumber(InArgs._Count))
			.Font(HoeUiArt::GetFont(true, 15))
			.ColorAndOpacity(FLinearColor(0.95f, 0.88f, 0.70f))
			.ShadowOffset(FVector2D(1.0, 1.0))
			.ShadowColorAndOpacity(FLinearColor::Black)
		];
	}
	if (InArgs._Left >= 0.0f)
	{
		Stack->AddSlot()
		.HAlign(HAlign_Left)
		.VAlign(VAlign_Bottom)
		.Padding(9.0f, 0.0f, 0.0f, 8.0f)
		[
			SNew(SBox)
			.WidthOverride(FMath::Max(2.0f, (InArgs._Size - 18.0f) * InArgs._Left))
			.HeightOverride(3.0f)
			[
				SNew(SImage)
				.Image(&GetWhiteBrush())
				.ColorAndOpacity(InArgs._Left < 0.2f ? FLinearColor(0.75f, 0.05f, 0.03f) : FLinearColor(0.70f, 0.48f, 0.16f))
			]
		];
	}
	ChildSlot
	[
		SNew(SBox)
		.WidthOverride(InArgs._Size)
		.HeightOverride(InArgs._Size)
		[
			Stack
		]
	];
	const FString Hint = Def ? FHoeCraftLibrary::GetFullName(*Def) : bFull ? HoeItemText::GetName(InArgs._Id) : InArgs._Hint;
	if (!Hint.IsEmpty())
	{
		SetToolTipText(FText::FromString(Hint));
	}
}

FReply SHoeCell::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	OnPick.ExecuteIfBound();
	if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton)
	{
		OnUse.ExecuteIfBound();
	}
	return FReply::Handled();
}

FReply SHoeCell::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		OnUse.ExecuteIfBound();
	}
	return FReply::Handled();
}

void SHoeDesk::InitBare(AHoeCharacter* InCharacter, const FSimpleDelegate& InOnClose)
{
	Character = InCharacter;
	OnClose = InOnClose;
	LastHealth = InCharacter->Health->GetCurrent();
	Rebuild();
}

void SHoeDesk::Init(AHoeCharacter* InCharacter, const FSimpleDelegate& InOnClose, const FString& Title, const FString& Keys)
{
	InitBare(InCharacter, InOnClose);

	ChildSlot
	.HAlign(HAlign_Center)
	.VAlign(VAlign_Center)
	[
		SNew(SScaleBox)
		.Stretch(EStretch::ScaleToFit)
		.StretchDirection(EStretchDirection::DownOnly)
		[
			SNew(SBox)
			.WidthOverride(1600.0f)
			.HeightOverride(900.0f)
			[
				SNew(SBorder)
				.BorderImage(HoeDesk::GetImage(TEXT("Desk")))
				.Padding(FMargin(38.0f, 26.0f, 38.0f, 24.0f))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						[
							HoeDesk::MakeSign(Title, 26, HoeDesk::Cream)
						]
						+ SHorizontalBox::Slot()
						.AutoWidth()
						.VAlign(VAlign_Center)
						[
							HoeDesk::MakeText(Keys, 13, HoeDesk::Pale)
						]
					]
					+ SVerticalBox::Slot()
					.FillHeight(1.0f)
					.Padding(0.0f, 8.0f, 0.0f, 6.0f)
					[
						SAssignNew(Holder, SBox)
					]
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SBox)
						.HeightOverride(22.0f)
						[
							SAssignNew(Message, STextBlock)
							.Font(HoeUiArt::GetFont(false, 14))
							.ColorAndOpacity(FLinearColor(0.95f, 0.62f, 0.20f))
						]
					]
				]
			]
		]
	];
}

FString SHoeDesk::MakeSignature(const AHoeCharacter& Owner) const
{
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	FString Out = FString::Printf(TEXT("%d|%d|%d|%.0f|%d|%d"), Bag.IsSpareInHands(), Owner.Taint->GetTaint(), FMath::RoundToInt32(Owner.Health->GetCurrent()), Owner.Health->GetMax(),
		Owner.Mastery->GetProfessionTier(EHoeProfessionId::Blacksmith), Owner.Mastery->GetProfessionTier(EHoeProfessionId::TinkerSurgeon));
	for (const FHoeItemStack& Stack : Bag.GetItemsSnapshot())
	{
		Out += FString::Printf(TEXT("|%s:%d"), *Stack.Id.ToString(), Stack.Count);
	}
	const auto AddGear = [&Out](const FHoeGear& Gear) { Out += FString::Printf(TEXT("|%s-%d"), *Gear.Id.ToString(), Gear.Wear); };
	for (const FHoeGear& Gear : Bag.GetUsedGear())
	{
		AddGear(Gear);
	}
	for (int32 Index = 0; Index < FHoeCraftLibrary::PlaceCount; ++Index)
	{
		AddGear(Bag.GetGear(static_cast<EHoeGearPlace>(Index)));
	}
	for (const FName Id : Bag.GetImplants())
	{
		Out += TEXT("|") + Id.ToString();
	}
	for (const FFactionRep& Entry : Owner.Factions->GetFactionsSnapshot())
	{
		Out += FString::Printf(TEXT("|%d"), Entry.Rep);
	}
	for (const FHoeBookAction& Action : Actions)
	{
		Out += TEXT("|") + Action.Label + Action.Blocked;
	}
	return Out;
}

void SHoeDesk::Rebuild()
{
	// Не сразу: просят об этом чаще всего из щелчка по детали, которую перестройка уничтожит.
	bRebuild = true;
}

TSharedRef<SWidget> SHoeDesk::MakeActions()
{
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	for (int32 Index = 0; Index < Actions.Num(); ++Index)
	{
		const FHoeBookAction& Action = Actions[Index];
		const bool bEnabled = Action.Blocked.IsEmpty();
		Box->AddSlot()
		.AutoHeight()
		.Padding(0.0f, 7.0f, 0.0f, 0.0f)
		[
			SNew(SButton)
			.ButtonStyle(&GetDeskStamp())
			.IsFocusable(false)
			.IsEnabled(bEnabled)
			.HAlign(HAlign_Center)
			.ContentPadding(FMargin(18.0f, 9.0f))
			.OnClicked_Lambda([this, Index]() { return RunAction(Index); })
			[
				HoeDesk::MakeSign(Action.Label, 15, bEnabled ? HoeDesk::Blood : HoeUiArt::Ink.CopyWithNewOpacity(0.5f))
			]
		];
		if (!bEnabled)
		{
			Box->AddSlot()
			.AutoHeight()
			.Padding(2.0f, 2.0f, 0.0f, 0.0f)
			[
				HoeDesk::MakeText(Action.Blocked, 11, HoeUiArt::Ink, true)
			];
		}
	}
	return Box;
}

FReply SHoeDesk::RunAction(int32 Index)
{
	if (Actions.IsValidIndex(Index) && Actions[Index].Blocked.IsEmpty() && Actions[Index].Run)
	{
		const TFunction<void()> Run = Actions[Index].Run;
		Run();
		NextRefresh = 0.0;
	}
	return FReply::Handled();
}

void SHoeDesk::RunFirst()
{
	RunAction(Actions.IndexOfByPredicate([](const FHoeBookAction& Action) { return Action.Blocked.IsEmpty(); }));
}

FReply SHoeDesk::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& KeyEvent)
{
	const FKey Key = KeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::I || Key == EKeys::F1)
	{
		OnClose.ExecuteIfBound();
	}
	else if ((Key == EKeys::E || Key == EKeys::Enter) && !KeyEvent.IsRepeat())
	{
		RunFirst();
	}
	// Остальные клавиши до игры не доходят: иначе буквы ставили бы тестовые предметы.
	return FReply::Handled();
}

FReply SHoeDesk::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
}

void SHoeDesk::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);

	AHoeCharacter* Owner = Character.Get();
	// Удар закрывает окно: отвечать на него нужно сразу.
	if (!Owner || !Owner->Health->IsAlive() || Owner->Health->GetCurrent() < LastHealth - 0.5f)
	{
		OnClose.ExecuteIfBound();
		return;
	}
	LastHealth = Owner->Health->GetCurrent();

	const bool bMouseDown = FSlateApplication::Get().GetPressedMouseButtons().Num() > 0;
	if (!bRebuild && (InCurrentTime < NextRefresh || bMouseDown))
	{
		return;
	}
	NextRefresh = InCurrentTime + DeskRefreshPeriod;
	if (bRebuild || MakeSignature(*Owner) != Signature)
	{
		bRebuild = false;
		Actions.Reset();
		Holder->SetContent(BuildContent(*Owner));
		Signature = MakeSignature(*Owner);
	}

	if (!Message)
	{
		return;
	}
	TArray<FHoeHudToast> Toasts;
	Owner->GatherActiveHudToasts(Toasts);
	const FHoeHudToast* Newest = nullptr;
	for (const FHoeHudToast& Toast : Toasts)
	{
		Newest = !Newest || Toast.ExpireRealTime > Newest->ExpireRealTime ? &Toast : Newest;
	}
	Message->SetText(Newest ? FText::FromString(Newest->Text) : FText::GetEmpty());
}
