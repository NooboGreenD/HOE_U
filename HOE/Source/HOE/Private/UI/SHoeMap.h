#pragma once

#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateImageBrush.h"
#include "Widgets/SLeafWidget.h"

class AHoeDistrictMap;
class AHoeTrainMap;
class AHoeTicketOffice;
class APawn;
enum class EHoeMapMarkKind : uint8;

/** Одна метка: то, что показывают и большая, и малая карта. */
struct FHoeMapItem
{
	FString Title;
	EHoeMapMarkKind Kind;
	FVector2D Location;
};

namespace HoeMap
{
	/** Метки карты вместе со станциями и поездом, которые стоят в мире. */
	TArray<FHoeMapItem> Gather(const UWorld& World, const AHoeDistrictMap& Map);

	/** Имя картинки для HoeUiArt. */
	const TCHAR* GetArt(EHoeMapMarkKind Kind);
	const TCHAR* GetKindTitle(EHoeMapMarkKind Kind);

	/** «850 м» или «12,4 км». */
	FString FormatDistance(double Cm);
}

/** Карта материка на весь экран (docs/40 §5): колесо меняет масштаб, левая кнопка двигает, правая ставит свою метку.
 * У карты путей в вагоне (docs/41 §4.2) щелчок по станции выбирает, куда вести состав. */
class SHoeMap : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SHoeMap) : _WallMap(nullptr), _TicketOffice(nullptr), _FixedSheet(false) {}
		SLATE_ARGUMENT(const AHoeTrainMap*, WallMap)
		SLATE_ARGUMENT(const AHoeTicketOffice*, TicketOffice)
		/** Лист выбран заранее и не меняется по месту игрока: карта у кассы парома. */
		SLATE_ARGUMENT(bool, FixedSheet)
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()

	/** InGoal: своя метка игрока, живёт в AHoeHUD и видна на малой карте. */
	void Construct(const FArguments& InArgs, APawn* InPawn, const AHoeDistrictMap* InMap, TSharedRef<TOptional<FVector2D>> InGoal);

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920.0, 1080.0); }
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Culling, FSlateWindowElementList& Out, int32 Layer,
		const FWidgetStyle& WidgetStyle, bool bParentEnabled) const override;
	virtual void Tick(const FGeometry& Geometry, const double Now, const float Delta) override;
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseMove(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geometry, const FPointerEvent& Event) override;

private:
	/** Лист карты внутри окна и перевод сантиметров мира в точки окна. */
	struct FView
	{
		FVector2D Min;
		FVector2D Size;
		FVector2D Center;
		double Scale = 1.0;

		FVector2D ToLocal(const FVector2D& World) const { return Min + Size * 0.5 + (World - Center) * Scale; }
		FVector2D ToWorld(const FVector2D& Local) const { return Center + (Local - Min - Size * 0.5) / Scale; }
		bool Contains(const FVector2D& Local) const { return Local.X >= Min.X && Local.Y >= Min.Y && Local.X <= Min.X + Size.X && Local.Y <= Min.Y + Size.Y; }
	};

	FView GetView(const FGeometry& Geometry) const;
	void ShowPlayer();
	void ClampCenter(const FGeometry& Geometry);
	const FSlateBrush* GetBrush(EHoeMapMarkKind Kind) const;

	/** Станция под указателем, когда выбирают назначение поезда. */
	FString FindStation(const FGeometry& Geometry) const;
	void RefreshPlan();

	TWeakObjectPtr<const AHoeTrainMap> WallMap;
	TWeakObjectPtr<const AHoeTicketOffice> TicketOffice;
	bool bChoosing = false;
	bool bFixedSheet = false;
	FString Pointed;
	/** Поезд уже стоит у Pointed. */
	bool bPointedHere = false;
	/** Дорога до Pointed, а без неё до назначения: линии путей, длина и время. */
	TArray<int32> PlanLines;
	double PlanCm = 0.0;
	double PlanMinutes = 0.0;

	TWeakObjectPtr<APawn> Pawn;
	TWeakObjectPtr<const AHoeDistrictMap> Map;
	TSharedPtr<TOptional<FVector2D>> Goal;
	FSimpleDelegate OnClose;

	TArray<FHoeMapItem> Items;
	TArray<TArray<FVector2D>> Rails;
	double NextGather = 0.0;
	float LastHealth = 0.0f;

	FVector2D Center = FVector2D::ZeroVector;
	double Zoom = 1.0;
	FVector2D Mouse = FVector2D(-1.0, -1.0);
	bool bDragging = false;

	TSharedPtr<FSlateImageBrush> Sheet;
	TSharedPtr<FSlateImageBrush> Player;
	TSharedPtr<FSlateImageBrush> Banner;
	TSharedPtr<FSlateImageBrush> Paper;
	TMap<EHoeMapMarkKind, TSharedPtr<FSlateImageBrush>> Icons;
	FSlateColorBrush Fill = FSlateColorBrush(FLinearColor::White);
};
