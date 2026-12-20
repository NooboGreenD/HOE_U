#pragma once

#include "UI/SHoeDesk.h"

class SHoePortrait;

/** Сумка и снаряжение (клавиша I): семь мест на теле, портрет, сумка с разделами, бирка с действиями (docs/42 §7, пример ui-18). */
class SHoeOutfit : public SHoeDesk
{
public:
	SLATE_BEGIN_ARGS(SHoeOutfit) {}
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter);

protected:
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) override;

private:
	enum class EFilter : uint8 { All, Weapons, Armour, Implants, Supplies, Materials, Count };

	TSharedRef<SWidget> BuildBody(AHoeCharacter& Owner);
	TSharedRef<SWidget> BuildBag(AHoeCharacter& Owner);
	TSharedRef<SWidget> BuildTag(AHoeCharacter& Owner);
	TSharedRef<SWidget> MakePlace(AHoeCharacter& Owner, EHoeGearPlace Place, const TCHAR* Empty);
	TSharedRef<SWidget> MakeCell(const FHoeItemRef& Ref, int32 Count, float Left);

	static EFilter GetSection(FName Id);
	void Pick(const FHoeItemRef& Ref);
	/** Главное действие вещи: надеть, снять или применить. */
	void Use(const FHoeItemRef& Ref);
	void AddAction(const UHoeInventoryComponent& Bag, const TCHAR* Label, EHoeItemAction Action, EHoeGearPlace Place = EHoeGearPlace::Count, bool bHideBlocked = false);
	bool IsPicked(const FHoeItemRef& Ref) const { return Ref.Store == Picked.Store && Ref.Index == Picked.Index && Ref.Id == Picked.Id; }
	void FollowPicked(const UHoeInventoryComponent& Bag);

	TSharedPtr<SHoePortrait> Portrait;
	FHoeItemRef Picked;
	EFilter Filter = EFilter::All;
	float ScrollOffset = 0.0f;
};
