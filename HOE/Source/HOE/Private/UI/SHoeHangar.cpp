#include "UI/SHoeHangar.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Transport/HoeMount.h"
#include "UI/HoeUiArt.h"
#include "World/HoeAirMast.h"

#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	void AddHangarLine(const TSharedRef<SVerticalBox>& Box, const TSharedRef<SWidget>& Widget, float Top)
	{
		Box->AddSlot()
		.AutoHeight()
		.Padding(0.0f, Top, 0.0f, 0.0f)
		[
			Widget
		];
	}
}

void SHoeHangar::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeFlyerDesk* InKeeper)
{
	Keeper = InKeeper;
	Init(InCharacter, InArgs._OnClose, TEXT("Ярус жилолётов"), TEXT("E: первая кнопка    I: закрыть"));
}

FString SHoeHangar::MakeSignature(const AHoeCharacter& Owner) const
{
	const AHoeMount* Flyer = AHoeMount::FindFlyer(&Owner);
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	return FString::Printf(TEXT("%d|%d|%d|%d|%d|%s|%d|%d"), Owner.Economy->GetWheels(), Bag.CountOf(AHoeFlyerDesk::KitId()), Bag.CountOf(AHoeFlyerDesk::LicenceId()), Bag.CountOf(AHoeFlyerDesk::FeedId()),
		Flyer ? FMath::RoundToInt32(Flyer->GetFeed() * 100.0f) : -1, *AHoeFlyerDesk::FindStored(Owner).ToString(), Flyer && Keeper.IsValid() && Keeper->IsNear(*Flyer), Flyer && Flyer->GetRider());
}

TSharedRef<SWidget> SHoeHangar::BuildContent(AHoeCharacter& Owner)
{
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.Padding(0.0f, 0.0f, 16.0f, 0.0f)
		.VAlign(VAlign_Top)
		[
			SNew(SBox)
			.WidthOverride(520.0f)
			[
				HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(30.0f, 26.0f), BuildCard())
			]
		]
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Top)
		[
			SNew(SBox)
			.WidthOverride(470.0f)
			[
				HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(32.0f, 30.0f), BuildTicket(Owner))
			]
		];
}

TSharedRef<SWidget> SHoeHangar::BuildCard()
{
	const FHoeMountSpec& Spec = AHoeMount::GetSpec(EHoeMountKind::Flyer);
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	Box->AddSlot()
	.AutoHeight()
	.HAlign(HAlign_Center)
	[
		HoeDesk::MakeImage(FString(TEXT("Mount_")) + Spec.Code, FVector2D(330.0, 330.0))
	];
	AddHangarLine(Box, HoeDesk::MakeSign(Spec.Title, 20, HoeUiArt::Ink, true), 4.0f);
	AddHangarLine(Box, HoeDesk::MakeLine(), 4.0f);
	AddHangarLine(Box, HoeDesk::MakeText(FString::Printf(TEXT("Ход %d км/ч, один пилот, не выше 150 м. Накормленные ячейки несут 25 км."), FMath::RoundToInt32(Spec.Kmh)), 14, HoeUiArt::Ink, true), 8.0f);
	AddHangarLine(Box, HoeDesk::MakeText(Spec.Temper, 14, HoeUiArt::Ink, true), 4.0f);
	AddHangarLine(Box, HoeDesk::MakeText(TEXT("В городах садятся только на площадку мачты, иначе штраф. Пролив за один перелёт не одолеть. У Осколков болтает."), 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 6.0f);
	return Box;
}

void SHoeHangar::AddService(AHoeCharacter& Owner, const FString& Label, FName Op)
{
	FHoeBookAction Button;
	Button.Label = Label;
	Button.Blocked = Keeper.IsValid() ? Keeper->GetBlocked(Owner, Op) : FString(TEXT("Стойка осталась позади"));
	Button.Run = [this, Op]()
	{
		if (Character.IsValid() && Keeper.IsValid())
		{
			Character->ServerUseStand(Keeper.Get(), EHoeEconomyOpMode::Acquire, Op, 0);
		}
	};
	Actions.Add(MoveTemp(Button));
}

TSharedRef<SWidget> SHoeHangar::BuildTicket(AHoeCharacter& Owner)
{
	const AHoeMount* Flyer = AHoeMount::FindFlyer(&Owner);
	const FName Stored = AHoeFlyerDesk::FindStored(Owner);
	const UHoeInventoryComponent& Bag = *Owner.Inventory;
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	if (Flyer)
	{
		const bool bNear = Keeper.IsValid() && Keeper->IsNear(*Flyer);
		AddHangarLine(Box, HoeDesk::MakeSign(bNear ? TEXT("Ваш жилолёт на ярусе") : TEXT("Ваш жилолёт далеко"), 18, HoeUiArt::Ink, true), 0.0f);
		AddHangarLine(Box, HoeDesk::MakeLine(), 5.0f);
		AddHangarLine(Box, HoeDesk::MakeText(FString::Printf(TEXT("Корм: %d%%. До полного живой руды: %d"), FMath::RoundToInt32(Flyer->GetFeed() * 100.0f), Flyer->GetOreNeeded()), 15, HoeUiArt::Ink, true), 8.0f);
		AddHangarLine(Box, HoeDesk::MakeText(bNear ? TEXT("На хранении ячейки кормит теплица мачты. Без корма они пустеют за двое суток.") : TEXT("Его место отмечено на карте. Артель может привезти его сюда на хранение."),
			13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 8.0f);
		if (bNear)
		{
			AddService(Owner, TEXT("Накормить ячейки"), AHoeFlyerDesk::FeedOp);
			AddService(Owner, TEXT("Оставить на хранение"), AHoeFlyerDesk::StoreOp);
		}
		else
		{
			AddService(Owner, FString::Printf(TEXT("Привезти сюда: %d колёс"), AHoeFlyerDesk::HaulWheels), AHoeFlyerDesk::HaulOp);
		}
	}
	else if (!Stored.IsNone())
	{
		AddHangarLine(Box, HoeDesk::MakeSign(TEXT("Квитанция"), 18, HoeUiArt::Ink), 0.0f);
		AddHangarLine(Box, HoeDesk::MakeLine(), 5.0f);
		AddHangarLine(Box, HoeDesk::MakeText(FString::Printf(TEXT("Жилолёт стоит у мачты: %s"), *AHoeAirMast::GetTitleOf(Owner.GetWorld(), Stored)), 15, HoeUiArt::Ink, true), 8.0f);
		AddHangarLine(Box, HoeDesk::MakeText(FString::Printf(TEXT("Выдадут накормленным: %d колёс и живая руда, %d. Руды у вас: %d"), AHoeFlyerDesk::TakeWheels, AHoeMount::FullFeedOre, Bag.CountOf(AHoeFlyerDesk::FeedId())), 14, HoeUiArt::Ink, true), 8.0f);
		AddService(Owner, TEXT("Выкатить на площадку"), AHoeFlyerDesk::TakeOp);
	}
	else
	{
		const bool bKit = Bag.HasAtLeast(AHoeFlyerDesk::KitId(), 1);
		const bool bLicence = Bag.HasAtLeast(AHoeFlyerDesk::LicenceId(), 1);
		AddHangarLine(Box, HoeDesk::MakeSign(TEXT("Собрать свой"), 18, HoeUiArt::Ink), 0.0f);
		AddHangarLine(Box, HoeDesk::MakeLine(), 5.0f);
		AddHangarLine(Box, HoeDesk::MakeText(bKit ? TEXT("Набор жилолёта: есть") : TEXT("Набор жилолёта: нет. Чертёж Жестянщиков, делают на верстаке"), 15, bKit ? HoeDesk::Leaf : HoeDesk::Blood, true), 8.0f);
		AddHangarLine(Box, HoeDesk::MakeText(bLicence ? TEXT("Лицензия Синода: есть") : TEXT("Лицензия Синода на ячейки: нет"), 15, bLicence ? HoeDesk::Leaf : HoeDesk::Blood, true), 4.0f);
		AddHangarLine(Box, HoeDesk::MakeText(TEXT("Прокатных жилолётов не бывает: живые ячейки привыкают к одному хозяину."), 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 8.0f);
		if (!bLicence)
		{
			AddService(Owner, FString::Printf(TEXT("Купить лицензию: %d колёс"), AHoeFlyerDesk::LicenceWheels), AHoeFlyerDesk::LicenceOp);
		}
		AddService(Owner, TEXT("Собрать и выкатить"), AHoeFlyerDesk::BuildOp);
	}
	AddHangarLine(Box, HoeDesk::MakeLine(), 10.0f);
	AddHangarLine(Box, HoeDesk::MakeText(FString::Printf(TEXT("У вас колёс: %d"), Owner.Economy->GetWheels()), 15, HoeUiArt::Ink), 8.0f);
	AddHangarLine(Box, MakeActions(), 10.0f);
	return Box;
}
