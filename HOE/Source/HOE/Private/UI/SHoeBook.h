#pragma once

#include "UI/HoeBookPages.h"
#include "Widgets/SCompoundWidget.h"

class SScrollBox;
class STextBlock;
class SVerticalBox;

/** Окно «Дорожной книги»: страницы слева, список, подробности с кнопками. Само следит за данными персонажа (docs/40). */
class SHoeBook : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SHoeBook) {}
		SLATE_ATTRIBUTE(FString, District)
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter, EHoeBookPage InPage);

	EHoeBookPage GetPage() const { return Page; }
	void ShowPage(EHoeBookPage NewPage);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& KeyEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

private:
	void Refresh(bool bForce);
	void Select(FName Id);
	void SelectNext(int32 Step);
	FReply RunAction(int32 Index);

	TWeakObjectPtr<AHoeCharacter> Character;
	TAttribute<FString> District;
	FSimpleDelegate OnClose;

	EHoeBookPage Page = EHoeBookPage::Character;
	TMap<EHoeBookPage, FName> SelectedByPage;
	FHoeBookContent Content;
	FString Signature;
	double NextRefresh = 0.0;
	float LastHealth = 0.0f;

	TSharedPtr<SVerticalBox> Tabs;
	TSharedPtr<SScrollBox> List;
	TSharedPtr<SVerticalBox> Details;
	TSharedPtr<STextBlock> Title;
	TSharedPtr<STextBlock> Summary;
	TSharedPtr<STextBlock> Message;
};
