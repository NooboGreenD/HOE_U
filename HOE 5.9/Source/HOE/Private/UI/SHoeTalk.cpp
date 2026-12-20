#include "UI/SHoeTalk.h"

#include "Character/HoeCharacter.h"
#include "Story/HoeStoryComponent.h"
#include "Story/HoeStoryPerson.h"
#include "UI/HoeUiArt.h"

#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

void SHoeTalk::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeStoryPerson* InPerson)
{
	Person = InPerson;
	Node = HoeStory::GetOpening(InPerson->GetWho(), InCharacter->Story->GetStep());
	InitBare(InCharacter, InArgs._OnClose);

	ChildSlot
	.HAlign(HAlign_Center)
	.VAlign(VAlign_Bottom)
	.Padding(0.0f, 0.0f, 0.0f, 40.0f)
	[
		SNew(SBox)
		.WidthOverride(980.0f)
		[
			HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(44.0f, 30.0f), SAssignNew(Holder, SBox))
		]
	];
}

TSharedRef<SWidget> SHoeTalk::BuildContent(AHoeCharacter& Owner)
{
	const FHoeTalkNode* Data = HoeStory::FindNode(Node);
	if (!Data || !Person.IsValid())
	{
		bOver = true;
		return SNew(SBox);
	}
	for (int32 Index = 0; Index < Data->Replies.Num(); ++Index)
	{
		const FHoeTalkReply& Reply = Data->Replies[Index];
		FHoeBookAction Button;
		Button.Label = FString::Printf(TEXT("%d. %s"), Index + 1, *Reply.Text);
		Button.Run = [this, Reply]()
		{
			if (!Reply.Op.IsNone() && Character.IsValid() && Person.IsValid())
			{
				Character->ServerUseStand(Person.Get(), EHoeEconomyOpMode::Acquire, Reply.Op, 0);
			}
			// Окно закроет Tick: кнопка, которую сейчас нажимают, живёт внутри него.
			Node = Reply.Next;
			bOver = Reply.Next.IsNone();
			Rebuild();
		};
		Actions.Add(MoveTemp(Button));
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			HoeDesk::MakeSign(Person->GetTitle(), 20, HoeDesk::Blood)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 5.0f, 0.0f, 10.0f)
		[
			HoeDesk::MakeLine()
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 0.0f, 0.0f, 8.0f)
		[
			HoeDesk::MakeText(Data->Text, 18, HoeUiArt::Ink, true)
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			MakeActions()
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(0.0f, 8.0f, 0.0f, 0.0f)
		[
			HoeDesk::MakeText(TEXT("E: первый ответ    1, 2, 3: ответ по номеру    Esc: уйти"), 12, HoeUiArt::Ink.CopyWithNewOpacity(0.7f))
		];
}

FReply SHoeTalk::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& KeyEvent)
{
	const FKey Digits[] = { EKeys::One, EKeys::Two, EKeys::Three };
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Digits); ++Index)
	{
		if (KeyEvent.GetKey() == Digits[Index] && !KeyEvent.IsRepeat())
		{
			return RunAction(Index);
		}
	}
	return SHoeDesk::OnKeyDown(MyGeometry, KeyEvent);
}

void SHoeTalk::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	const bool bNear = Person.IsValid() && Character.IsValid() && FVector::Dist(Person->GetActorLocation(), Character->GetActorLocation()) < AHoeStoryPerson::TalkReachCm;
	if (bOver || !bNear)
	{
		Close();
		return;
	}
	SHoeDesk::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
}
