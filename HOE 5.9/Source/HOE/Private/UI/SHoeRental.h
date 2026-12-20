#pragma once

#include "UI/SHoeDesk.h"

class AHoeMount;
class AHoeRentYard;
enum class EHoeMountKind : uint8;

/** Прокатный двор: три карточки транспорта, квитанция проката, покупка закрыта до своего жилья (docs/43). */
class SHoeRental : public SHoeDesk
{
public:
	SLATE_BEGIN_ARGS(SHoeRental) {}
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeRentYard* InYard);

protected:
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) override;
	virtual FString MakeSignature(const AHoeCharacter& Owner) const override;

private:
	TSharedRef<SWidget> BuildCard(EHoeMountKind Kind);
	TSharedRef<SWidget> BuildTicket(AHoeCharacter& Owner);
	void AddService(AHoeCharacter& Owner, const FString& Label, FName Id);

	TWeakObjectPtr<AHoeRentYard> Yard;
	EHoeMountKind Picked;
};
