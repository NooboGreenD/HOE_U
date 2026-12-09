#pragma once

#include "UI/SHoeDesk.h"

class AHoeStoryPerson;

/** Разговор: лист внизу экрана, собеседник виден над ним (docs/45 §3). */
class SHoeTalk : public SHoeDesk
{
public:
	SLATE_BEGIN_ARGS(SHoeTalk) {}
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeStoryPerson* InPerson);

	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& KeyEvent) override;
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

protected:
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) override;
	virtual FString MakeSignature(const AHoeCharacter& Owner) const override { return Node.ToString(); }

private:
	TWeakObjectPtr<AHoeStoryPerson> Person;
	FName Node;
	bool bOver = false;
};
