#pragma once

#include "UI/SHoeDesk.h"

class AHoeInteractable;

/** Операционная лазарета: карточки имплантов, анатомический лист с восемью гнёздами, шкала «вес жилы», лечение (docs/42 §7, пример ui-03). */
class SHoeSurgery : public SHoeDesk
{
public:
	SLATE_BEGIN_ARGS(SHoeSurgery) {}
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeInteractable* InTable);

protected:
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) override;

private:
	TSharedRef<SWidget> BuildCards(AHoeCharacter& Owner);
	TSharedRef<SWidget> BuildAtlas(AHoeCharacter& Owner);
	TSharedRef<SWidget> BuildGauge(AHoeCharacter& Owner);
	TSharedRef<SWidget> BuildNotes(AHoeCharacter& Owner);

	void Pick(const FHoeItemRef& Ref);

	TWeakObjectPtr<AHoeInteractable> Table;
	FHoeItemRef Picked;
	float ScrollOffset = 0.0f;
};
