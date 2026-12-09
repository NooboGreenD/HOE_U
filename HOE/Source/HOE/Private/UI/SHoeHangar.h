#pragma once

#include "UI/SHoeDesk.h"

class AHoeFlyerDesk;

/** Стойка смотрителя яруса: что за жилолёт, где он сейчас и что с ним можно сделать (docs/44 §4). */
class SHoeHangar : public SHoeDesk
{
public:
	SLATE_BEGIN_ARGS(SHoeHangar) {}
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeFlyerDesk* InKeeper);

protected:
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) override;
	virtual FString MakeSignature(const AHoeCharacter& Owner) const override;

private:
	TSharedRef<SWidget> BuildCard();
	TSharedRef<SWidget> BuildTicket(AHoeCharacter& Owner);
	void AddService(AHoeCharacter& Owner, const FString& Label, FName Op);

	TWeakObjectPtr<AHoeFlyerDesk> Keeper;
};
