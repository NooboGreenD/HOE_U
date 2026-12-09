#pragma once

#include "Components/HoeInventoryComponent.h"
#include "UI/HoeBookPages.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class STextBlock;
struct FButtonStyle;
struct FSlateBrush;

/** Общие детали окон на столе мастера: сумка, верстак, операционная (docs/42 §7). */
namespace HoeDesk
{
	/** Картинка целиком. */
	const FSlateBrush* GetImage(const FString& Name);
	/** Картинка с нетянущимися краями. */
	const FSlateBrush* GetBox(const FString& Name);

	const FButtonStyle& GetPlate(bool bLit);
	/** Кнопка без рисунка: рисунок внутри неё. */
	const FButtonStyle& GetBare();

	inline const FLinearColor Cream(0.80f, 0.70f, 0.50f);
	inline const FLinearColor Pale(0.36f, 0.30f, 0.21f);
	inline const FLinearColor Blood(0.26f, 0.018f, 0.012f);
	inline const FLinearColor Leaf(0.03f, 0.13f, 0.03f);

	TSharedRef<STextBlock> MakeText(const FString& Text, int32 Size, const FLinearColor& Color, bool bWrap = false);
	TSharedRef<STextBlock> MakeSign(const FString& Text, int32 Size, const FLinearColor& Color, bool bWrap = false);
	TSharedRef<SWidget> MakeLine();
	TSharedRef<SWidget> MakeImage(const FString& Name, const FVector2D& Size, const FLinearColor& Tint = FLinearColor::White);
	TSharedRef<SWidget> MakeBoxed(const FString& Name, const FMargin& Padding, const TSharedRef<SWidget>& Content);
	TSharedRef<SWidget> MakePlateButton(const FString& Label, int32 Size, bool bLit, TFunction<void()> Run);

	/** Числа вещи. Against: с чем сравнить, разница пишется рядом. */
	TSharedRef<SWidget> MakeStats(const FHoeItemDef& Def, const FHoeItemDef* Against);
}

/** Ячейка с вещью. Щелчок выбирает, двойной или правый щелчок сразу делает главное действие. */
class SHoeCell : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SHoeCell)
		: _Size(88.0f)
		, _Count(0)
		, _Left(-1.0f)
		, _Selected(false)
	{}
		SLATE_ARGUMENT(FName, Id)
		/** Силуэт пустого места. */
		SLATE_ARGUMENT(FString, Empty)
		SLATE_ARGUMENT(FString, Hint)
		SLATE_ARGUMENT(float, Size)
		SLATE_ARGUMENT(int32, Count)
		/** Доля прочности. Меньше нуля: полоски нет. */
		SLATE_ARGUMENT(float, Left)
		SLATE_ARGUMENT(bool, Selected)
		SLATE_EVENT(FSimpleDelegate, OnPick)
		SLATE_EVENT(FSimpleDelegate, OnUse)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;

private:
	FSimpleDelegate OnPick;
	FSimpleDelegate OnUse;
};

/** Основа окна: стол, название, строка сообщений, закрытие. Наследник собирает содержимое. */
class SHoeDesk : public SCompoundWidget
{
public:
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& KeyEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

protected:
	void Init(AHoeCharacter* InCharacter, const FSimpleDelegate& InOnClose, const FString& Title, const FString& Keys);
	/** Без стола: наследник сам раскладывает окно и создаёт Holder. */
	void InitBare(AHoeCharacter* InCharacter, const FSimpleDelegate& InOnClose);
	void Close() { OnClose.ExecuteIfBound(); }

	/** Собрать содержимое заново. Вызывается, когда меняется отпечаток данных. */
	virtual TSharedRef<SWidget> BuildContent(AHoeCharacter& Owner) = 0;
	virtual FString MakeSignature(const AHoeCharacter& Owner) const;
	/** Выбор игрока изменился: перестроить сразу. */
	void Rebuild();

	/** Кнопки штампами. Первую доступную нажимает E. */
	TSharedRef<SWidget> MakeActions();
	void RunFirst();

	TWeakObjectPtr<AHoeCharacter> Character;
	TArray<FHoeBookAction> Actions;
	TSharedPtr<SBox> Holder;

	FReply RunAction(int32 Index);

private:
	FSimpleDelegate OnClose;
	TSharedPtr<STextBlock> Message;
	FString Signature;
	double NextRefresh = 0.0;
	float LastHealth = 0.0f;
	bool bRebuild = false;
};
