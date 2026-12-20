#pragma once

#include "UI/SHoeDesk.h"

class AHoeInteractable;

/** Верстак: разделы и образцы, чертёж с пятью штампами качества, ящики с сырьём (docs/42 §7, пример ui-05). */
class SHoeWorkshop : public SHoeDesk
{
public:
	SLATE_BEGIN_ARGS(SHoeWorkshop) {}
		SLATE_EVENT(FSimpleDelegate, OnClose)
		/** Открыть сумку: чинят и разбирают через неё. */
		SLATE_EVENT(FSimpleDelegate, OnBag)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, AHoeInteractable* InBench);

protected:
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) override;

private:
	TSharedRef<SWidget> BuildList();
	TSharedRef<SWidget> BuildSheet(AHoeCharacter& Owner, const FHoeItemDef& Def);
	TSharedRef<SWidget> BuildStamps(AHoeCharacter& Owner, const FHoeItemDef& Def);
	TSharedRef<SWidget> BuildDrawers(AHoeCharacter& Owner, const FHoeItemDef& Def);

	static int32 GetSection(const FHoeItemDef& Def);
	/** Показать чертёж и раздел, в котором он лежит. */
	void Show(FName Id);

	TWeakObjectPtr<AHoeInteractable> Bench;
	FSimpleDelegate OnBag;
	FName Shown;
	int32 Section = 0;
	float ScrollOffset = 0.0f;
};
