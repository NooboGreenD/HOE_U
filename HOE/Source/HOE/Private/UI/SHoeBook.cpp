#include "UI/SHoeBook.h"
#include "UI/HoeUiArt.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"

#include "Brushes/SlateBoxBrush.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateImageBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Framework/Application/SlateApplication.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	constexpr double RefreshPeriod = 0.2;

	FLinearColor GetInk(EHoeUiTone Tone)
	{
		switch (Tone)
		{
			case EHoeUiTone::Muted: return FLinearColor(0.165f, 0.105f, 0.060f);
			case EHoeUiTone::Good:  return FLinearColor(0.240f, 0.065f, 0.008f);
			case EHoeUiTone::Vein:  return FLinearColor(0.004f, 0.110f, 0.130f);
			case EHoeUiTone::Alarm: return FLinearColor(0.400f, 0.020f, 0.014f);
			default:                return HoeUiArt::Ink;
		}
	}

	FButtonStyle MakeButtonStyle(const FSlateBrush& Normal, const FSlateBrush& Hovered, const FSlateBrush& Disabled)
	{
		return FButtonStyle()
			.SetNormal(Normal)
			.SetHovered(Hovered)
			.SetPressed(Hovered)
			.SetDisabled(Disabled)
			.SetNormalPadding(FMargin(0.0f))
			.SetPressedPadding(FMargin(0.0f));
	}

	FSlateBoxBrush MakePlate(const TCHAR* Name, const FLinearColor& Tint = FLinearColor::White)
	{
		return FSlateBoxBrush(HoeUiArt::Get(Name), FMargin(0.25f, 0.4f), Tint);
	}

	FButtonStyle MakeRowStyle(float Alpha, float HoverAlpha)
	{
		const FSlateRoundedBoxBrush Normal(HoeUiArt::Ink.CopyWithNewOpacity(Alpha), 3.0f);
		return MakeButtonStyle(Normal, FSlateRoundedBoxBrush(HoeUiArt::Ink.CopyWithNewOpacity(HoverAlpha), 3.0f), Normal);
	}

	struct FBookStyle
	{
		const FSlateImageBrush Book = FSlateImageBrush(HoeUiArt::Get(TEXT("Book")), FVector2D(1440.0, 880.0));
		const FSlateColorBrush Line = FSlateColorBrush(HoeUiArt::Ink.CopyWithNewOpacity(0.65f));
		const FButtonStyle Row = MakeRowStyle(0.0f, 0.10f);
		const FButtonStyle RowSelected = MakeRowStyle(0.20f, 0.24f);
		const FButtonStyle Tab = MakeButtonStyle(MakePlate(TEXT("Plate")), MakePlate(TEXT("Plate"), FLinearColor(1.8f, 1.7f, 1.5f)), MakePlate(TEXT("Plate")));
		const FButtonStyle TabLit = MakeButtonStyle(MakePlate(TEXT("PlateLit")), MakePlate(TEXT("PlateLit")), MakePlate(TEXT("PlateLit")));
		const FButtonStyle Action = MakeButtonStyle(MakePlate(TEXT("Stamp"), FLinearColor(0.26f, 0.018f, 0.012f)),
			MakePlate(TEXT("Stamp"), FLinearColor(0.55f, 0.03f, 0.02f)), MakePlate(TEXT("Stamp"), HoeUiArt::Ink.CopyWithNewOpacity(0.35f)));
	};

	const FBookStyle& Style()
	{
		static const FBookStyle Instance;
		return Instance;
	}

	TSharedRef<STextBlock> MakeText(const FString& Text, int32 Size, const FLinearColor& Color, bool bWrap = false)
	{
		return SNew(STextBlock)
			.Text(FText::FromString(Text))
			.Font(HoeUiArt::GetFont(false, Size))
			.ColorAndOpacity(Color)
			.AutoWrapText(bWrap);
	}

	/** Надпись таблички: узкий жирный шрифт, заглавные буквы. */
	TSharedRef<STextBlock> MakeSign(const FString& Text, int32 Size, const FLinearColor& Color, bool bWrap = false)
	{
		return SNew(STextBlock)
			.Text(FText::FromString(Text).ToUpper())
			.Font(HoeUiArt::GetFont(true, Size))
			.ColorAndOpacity(Color)
			.AutoWrapText(bWrap);
	}

	TSharedRef<SWidget> MakeLine()
	{
		return SNew(SBox)
			.HeightOverride(2.0f)
			[
				SNew(SBorder)
				.BorderImage(&Style().Line)
			];
	}
}

void SHoeBook::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, EHoeBookPage InPage)
{
	Character = InCharacter;
	District = InArgs._District;
	OnClose = InArgs._OnClose;
	LastHealth = InCharacter->Health->GetCurrent();

	// Слева латунные закладки, справа раскрытая книга: список на левом листе, подробности на правом.
	ChildSlot
	.HAlign(HAlign_Center)
	.VAlign(VAlign_Center)
	[
		SNew(SScaleBox)
		.Stretch(EStretch::ScaleToFit)
		.StretchDirection(EStretchDirection::DownOnly)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.Padding(0.0f, 60.0f, 4.0f, 0.0f)
			[
				SNew(SBox)
				.WidthOverride(186.0f)
				[
					SAssignNew(Tabs, SVerticalBox)
				]
			]
			+ SHorizontalBox::Slot()
			.AutoWidth()
			[
				SNew(SBox)
				.WidthOverride(1440.0f)
				.HeightOverride(880.0f)
				[
					SNew(SBorder)
					.BorderImage(&Style().Book)
					.Padding(FMargin(66.0f, 56.0f, 66.0f, 48.0f))
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						.Padding(0.0f, 0.0f, 42.0f, 0.0f)
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot()
							.AutoHeight()
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot()
								.FillWidth(1.0f)
								[
									SAssignNew(Title, STextBlock)
									.Font(HoeUiArt::GetFont(true, 28))
									.ColorAndOpacity(HoeUiArt::Ink)
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.VAlign(VAlign_Bottom)
								.Padding(0.0f, 0.0f, 0.0f, 5.0f)
								[
									SAssignNew(Summary, STextBlock)
									.Font(HoeUiArt::GetFont(true, 15))
									.ColorAndOpacity(GetInk(EHoeUiTone::Good))
								]
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(0.0f, 4.0f, 0.0f, 8.0f)
							[
								MakeLine()
							]
							+ SVerticalBox::Slot()
							.FillHeight(1.0f)
							[
								SAssignNew(List, SScrollBox)
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(0.0f, 10.0f, 0.0f, 0.0f)
							[
								SAssignNew(Message, STextBlock)
								.Font(HoeUiArt::GetFont(false, 13))
								.ColorAndOpacity(GetInk(EHoeUiTone::Good))
								.AutoWrapText(true)
							]
						]
						+ SHorizontalBox::Slot()
						.FillWidth(1.0f)
						.Padding(42.0f, 0.0f, 0.0f, 0.0f)
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot()
							.FillHeight(1.0f)
							[
								SAssignNew(Details, SVerticalBox)
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							.HAlign(HAlign_Right)
							[
								MakeText(TEXT("Tab: страница    E: действие    F1: закрыть"), 12, GetInk(EHoeUiTone::Muted))
							]
						]
					]
				]
			]
		]
	];
	ShowPage(InPage);
}

void SHoeBook::ShowPage(EHoeBookPage NewPage)
{
	Page = NewPage;
	Title->SetText(FText::FromString(HoeBook::GetPageTitle(Page)).ToUpper());
	Tabs->ClearChildren();
	for (uint8 Index = 0; Index < static_cast<uint8>(EHoeBookPage::Count); ++Index)
	{
		const EHoeBookPage Target = static_cast<EHoeBookPage>(Index);
		Tabs->AddSlot()
		.AutoHeight()
		.Padding(Target == Page ? 0.0f : 14.0f, 2.0f, 0.0f, 2.0f)
		[
			SNew(SButton)
			.ButtonStyle(Target == Page ? &Style().TabLit : &Style().Tab)
			.IsFocusable(false)
			.HAlign(HAlign_Center)
			.ContentPadding(FMargin(22.0f, 13.0f))
			.OnClicked_Lambda([this, Target]() { ShowPage(Target); return FReply::Handled(); })
			[
				MakeSign(HoeBook::GetPageTitle(Target), 15, Target == Page ? HoeUiArt::Ink : HoeBook::GetToneColor(EHoeUiTone::Normal))
			]
		];
	}
	List->ScrollToStart();
	Refresh(true);
}

void SHoeBook::Refresh(bool bForce)
{
	AHoeCharacter* Owner = Character.Get();
	if (!Owner)
	{
		return;
	}
	Content = HoeBook::Build(Page, *Owner, SelectedByPage.FindRef(Page), District.Get());
	const FString NewSignature = Content.MakeSignature();
	if (!bForce && NewSignature == Signature)
	{
		return;
	}
	Signature = NewSignature;
	Summary->SetText(FText::FromString(Content.Summary));

	const float Offset = List->GetScrollOffset();
	List->ClearChildren();
	for (const FHoeBookRow& Row : Content.Rows)
	{
		if (Row.bHeader)
		{
			List->AddSlot()
			.Padding(10.0f, 12.0f, 0.0f, 4.0f)
			[
				MakeSign(Row.Title, 13, GetInk(EHoeUiTone::Muted))
			];
			continue;
		}
		const FLinearColor Color = GetInk(Row.Tone);
		List->AddSlot()
		[
			SNew(SButton)
			.ButtonStyle(Row.Id == Content.Selected ? &Style().RowSelected : &Style().Row)
			.IsFocusable(false)
			.ContentPadding(FMargin(10.0f, 5.0f))
			.OnClicked_Lambda([this, Id = Row.Id]() { Select(Id); return FReply::Handled(); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot()
				.FillWidth(1.0f)
				.VAlign(VAlign_Center)
				[
					MakeText(Row.Title, 14, Color, true)
				]
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.VAlign(VAlign_Center)
				.Padding(16.0f, 0.0f, 6.0f, 0.0f)
				[
					MakeText(Row.Value, 13, Color)
				]
			]
		];
	}
	List->SetScrollOffset(Offset);

	Details->ClearChildren();
	Details->AddSlot()
	.AutoHeight()
	[
		MakeSign(Content.DetailTitle, 22, HoeUiArt::Ink, true)
	];
	Details->AddSlot()
	.AutoHeight()
	.Padding(0.0f, 8.0f, 0.0f, 2.0f)
	[
		MakeLine()
	];
	Details->AddSlot()
	.AutoHeight()
	.Padding(0.0f, 12.0f)
	[
		MakeText(Content.DetailText, 14, HoeUiArt::Ink, true)
	];
	for (int32 Index = 0; Index < Content.Actions.Num(); ++Index)
	{
		const FHoeBookAction& Action = Content.Actions[Index];
		const bool bEnabled = Action.Blocked.IsEmpty();
		Details->AddSlot()
		.AutoHeight()
		.HAlign(HAlign_Left)
		.Padding(0.0f, 10.0f, 0.0f, 0.0f)
		[
			SNew(SButton)
			.ButtonStyle(&Style().Action)
			.IsFocusable(false)
			.IsEnabled(bEnabled)
			.HAlign(HAlign_Center)
			.ContentPadding(FMargin(26.0f, 13.0f))
			.OnClicked_Lambda([this, Index]() { return RunAction(Index); })
			[
				MakeSign(Action.Label, 17, bEnabled ? FLinearColor(0.26f, 0.018f, 0.012f) : GetInk(EHoeUiTone::Muted))
			]
		];
		if (!bEnabled)
		{
			Details->AddSlot()
			.AutoHeight()
			.Padding(2.0f, 3.0f, 0.0f, 0.0f)
			[
				MakeText(Action.Blocked, 12, GetInk(EHoeUiTone::Muted), true)
			];
		}
	}
}

void SHoeBook::Select(FName Id)
{
	SelectedByPage.Add(Page, Id);
	Refresh(true);
}

void SHoeBook::SelectNext(int32 Step)
{
	int32 Index = Content.Rows.IndexOfByPredicate([this](const FHoeBookRow& Row) { return !Row.bHeader && Row.Id == Content.Selected; });
	if (Index == INDEX_NONE)
	{
		return;
	}
	do
	{
		Index += Step;
	}
	while (Content.Rows.IsValidIndex(Index) && Content.Rows[Index].bHeader);
	if (Content.Rows.IsValidIndex(Index))
	{
		Select(Content.Rows[Index].Id);
		// Строки примерно одной высоты: доля списка совпадает с долей прокрутки, и выбранная остаётся на виду.
		// Первые и последние восемь строк видны без прокрутки.
		const float Part = FMath::Clamp((Index - 8) / static_cast<float>(FMath::Max(1, Content.Rows.Num() - 17)), 0.0f, 1.0f);
		List->SetScrollOffset(List->GetScrollOffsetOfEnd() * Part);
	}
}

FReply SHoeBook::RunAction(int32 Index)
{
	if (Content.Actions.IsValidIndex(Index) && Content.Actions[Index].Blocked.IsEmpty() && Content.Actions[Index].Run)
	{
		// Копия: действие может перестроить страницу.
		const TFunction<void()> Run = Content.Actions[Index].Run;
		Run();
		NextRefresh = 0.0;
	}
	return FReply::Handled();
}

FReply SHoeBook::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& KeyEvent)
{
	const FKey Key = KeyEvent.GetKey();
	if (Key == EKeys::F1 || Key == EKeys::Escape)
	{
		OnClose.ExecuteIfBound();
	}
	else if (Key == EKeys::Tab)
	{
		const int32 Count = static_cast<int32>(EHoeBookPage::Count);
		ShowPage(static_cast<EHoeBookPage>((static_cast<int32>(Page) + (KeyEvent.IsShiftDown() ? Count - 1 : 1)) % Count));
	}
	else if (Key == EKeys::Up || Key == EKeys::Down)
	{
		SelectNext(Key == EKeys::Up ? -1 : 1);
	}
	else if ((Key == EKeys::E || Key == EKeys::Enter) && !KeyEvent.IsRepeat())
	{
		RunAction(Content.Actions.IndexOfByPredicate([](const FHoeBookAction& Action) { return Action.Blocked.IsEmpty(); }));
	}
	// Остальные клавиши до игры не доходят: иначе буквы ставили бы тестовые предметы.
	return FReply::Handled();
}

FReply SHoeBook::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse);
}

void SHoeBook::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);

	AHoeCharacter* Owner = Character.Get();
	// Удар закрывает книгу: отвечать на него нужно сразу.
	if (!Owner || !Owner->Health->IsAlive() || Owner->Health->GetCurrent() < LastHealth - 0.5f)
	{
		OnClose.ExecuteIfBound();
		return;
	}
	LastHealth = Owner->Health->GetCurrent();

	// Пока кнопка мыши нажата, строки не перестраиваем: щелчок потерялся бы.
	if (InCurrentTime < NextRefresh || FSlateApplication::Get().GetPressedMouseButtons().Num() > 0)
	{
		return;
	}
	NextRefresh = InCurrentTime + RefreshPeriod;
	Refresh(false);

	TArray<FHoeHudToast> Toasts;
	Owner->GatherActiveHudToasts(Toasts);
	const FHoeHudToast* Newest = nullptr;
	for (const FHoeHudToast& Toast : Toasts)
	{
		Newest = !Newest || Toast.ExpireRealTime > Newest->ExpireRealTime ? &Toast : Newest;
	}
	Message->SetText(Newest ? FText::FromString(Newest->Text) : FText::GetEmpty());
}
