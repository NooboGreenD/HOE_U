#include "UI/SHoeRental.h"

#include "Character/HoeCharacter.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Transport/HoeRentYard.h"
#include "UI/HoeUiArt.h"

#include "Styling/SlateTypes.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

void SHoeRental::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeRentYard* InYard)
{
	Yard = InYard;
	const AHoeMount* Mount = AHoeMount::FindRented(InCharacter);
	Picked = Mount ? Mount->GetKind() : InYard->Offers.Num() > 0 ? InYard->Offers[0] : EHoeMountKind::Horse;
	Init(InCharacter, InArgs._OnClose, TEXT("Прокатный двор"), TEXT("E: первая кнопка    I: закрыть"));
}

FString SHoeRental::MakeSignature(const AHoeCharacter& Owner) const
{
	const AHoeMount* Mount = AHoeMount::FindRented(&Owner);
	const bool bNear = Mount && Yard.IsValid() && Yard->GetBlocked(Owner, AHoeRentYard::ReturnId).IsEmpty();
	return FString::Printf(TEXT("%d|%d|%d|%d"), Owner.Economy->GetWheels(), Mount ? static_cast<int32>(Mount->GetKind()) : -1, Mount ? FMath::CeilToInt(Mount->GetSecondsLeft() / 60.0f) : 0, bNear);
}

TSharedRef<SWidget> SHoeRental::BuildContent(AHoeCharacter& Owner)
{
	TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (int32 Index = 0; Index < static_cast<int32>(EHoeMountKind::Count); ++Index)
	{
		Row->AddSlot()
		.FillWidth(1.0f)
		.Padding(0.0f, 0.0f, 12.0f, 0.0f)
		.VAlign(VAlign_Top)
		[
			BuildCard(static_cast<EHoeMountKind>(Index))
		];
	}
	Row->AddSlot()
	.AutoWidth()
	[
		SNew(SBox)
		.WidthOverride(380.0f)
		[
			HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(32.0f, 30.0f), BuildTicket(Owner))
		]
	];
	return Row;
}

TSharedRef<SWidget> SHoeRental::BuildCard(EHoeMountKind Kind)
{
	const FHoeMountSpec& Spec = AHoeMount::GetSpec(Kind);
	const bool bHere = Yard.IsValid() && Yard->Offers.Contains(Kind);
	const bool bPicked = Kind == Picked;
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
	Box->AddSlot()
	.AutoHeight()
	.HAlign(HAlign_Center)
	[
		HoeDesk::MakeImage(FString(TEXT("Mount_")) + Spec.Code, FVector2D(250.0, 250.0), bHere ? FLinearColor::White : FLinearColor(1.0f, 1.0f, 1.0f, 0.35f))
	];
	Add(HoeDesk::MakeSign(Spec.Title, 18, bPicked ? HoeDesk::Blood : HoeUiArt::Ink, true), 6.0f);
	Add(HoeDesk::MakeLine(), 4.0f);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("Ход %d км/ч, на рывке %d"), FMath::RoundToInt32(Spec.Kmh), FMath::RoundToInt32(Spec.Kmh * Spec.Boost)), 14, HoeUiArt::Ink, true), 8.0f);
	Add(HoeDesk::MakeText(Spec.Ground, 14, HoeUiArt::Ink, true), 3.0f);
	Add(HoeDesk::MakeText(Spec.Temper, 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 6.0f);
	Add(HoeDesk::MakeSign(FString::Printf(TEXT("Полчаса: %d колёс"), Spec.RentWheels), 15, HoeUiArt::Ink, true), 10.0f);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("Залог: %d, вернут вместе с транспортом"), Spec.DepositWheels), 13, HoeUiArt::Ink, true), 2.0f);
	Add(HoeDesk::MakeText(bHere ? TEXT("Стоит в стойле") : TEXT("На этой станции не держат"), 13, bHere ? HoeDesk::Leaf : HoeDesk::Blood, true), 8.0f);
	return SNew(SButton)
		.ButtonStyle(&HoeDesk::GetBare())
		.IsFocusable(false)
		.ContentPadding(FMargin(0.0f))
		.OnClicked_Lambda([this, Kind]()
		{
			Picked = Kind;
			Rebuild();
			return FReply::Handled();
		})
		[
			HoeDesk::MakeBoxed(TEXT("Sheet"), FMargin(26.0f, 24.0f), Box)
		];
}

void SHoeRental::AddService(AHoeCharacter& Owner, const FString& Label, FName Id)
{
	FHoeBookAction Button;
	Button.Label = Label;
	Button.Blocked = Yard.IsValid() ? Yard->GetBlocked(Owner, Id) : FString(TEXT("Двор остался позади"));
	Button.Run = [this, Id]()
	{
		if (Character.IsValid() && Yard.IsValid())
		{
			Character->ServerUseStand(Yard.Get(), EHoeEconomyOpMode::Acquire, Id, 0);
		}
	};
	Actions.Add(MoveTemp(Button));
}

TSharedRef<SWidget> SHoeRental::BuildTicket(AHoeCharacter& Owner)
{
	const FHoeMountSpec& Spec = AHoeMount::GetSpec(Picked);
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
	if (const AHoeMount* Mount = AHoeMount::FindRented(&Owner))
	{
		Add(HoeDesk::MakeSign(TEXT("Квитанция"), 18, HoeUiArt::Ink), 0.0f);
		Add(HoeDesk::MakeLine(), 5.0f);
		Add(HoeDesk::MakeText(FString::Printf(TEXT("%s\nОсталось минут: %d\nЗалог: %d колёс"), Mount->GetSpec().Title, FMath::CeilToInt(Mount->GetSecondsLeft() / 60.0f), Mount->GetDeposit()), 15, HoeUiArt::Ink, true), 8.0f);
		Add(HoeDesk::MakeText(TEXT("Вернуть можно на любом дворе: поставьте транспорт у стойки. Если срок выйдет, двор заберёт его сам, а залог пропадёт."), 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 8.0f);
		AddService(Owner, TEXT("Вернуть и забрать залог"), AHoeRentYard::ReturnId);
		AddService(Owner, FString::Printf(TEXT("Ещё полчаса: %d колёс"), Mount->GetSpec().RentWheels), AHoeRentYard::ExtendId);
		AddService(Owner, TEXT("Бросить, залог отдать"), AHoeRentYard::AbandonId);
	}
	else
	{
		Add(HoeDesk::MakeSign(Spec.Title, 18, HoeUiArt::Ink, true), 0.0f);
		Add(HoeDesk::MakeLine(), 5.0f);
		Add(HoeDesk::MakeText(FString::Printf(TEXT("Прокат на полчаса: %d\nЗалог: %d\nВсего сейчас: %d колёс"), Spec.RentWheels, Spec.DepositWheels, Spec.RentWheels + Spec.DepositWheels), 15, HoeUiArt::Ink, true), 8.0f);
		Add(HoeDesk::MakeText(TEXT("Транспорт выведут к навесу. Вернуть его можно на любой станции, тогда отдадут залог. В поезд и на паром с ним пока не пускают."), 13, HoeUiArt::Ink.CopyWithNewOpacity(0.8f), true), 8.0f);
		AddService(Owner, FString::Printf(TEXT("Взять: %d колёс"), Spec.RentWheels + Spec.DepositWheels), FName(Spec.Code));
	}
	FHoeBookAction Buy;
	Buy.Label = FString::Printf(TEXT("Купить: %d колёс"), Spec.PriceWheels);
	Buy.Blocked = TEXT("Нужно своё жильё, чтобы держать транспорт");
	Actions.Add(MoveTemp(Buy));

	Add(HoeDesk::MakeLine(), 10.0f);
	Add(HoeDesk::MakeText(FString::Printf(TEXT("У вас колёс: %d"), Owner.Economy->GetWheels()), 15, HoeUiArt::Ink), 8.0f);
	Add(MakeActions(), 10.0f);
	return Box;
}
