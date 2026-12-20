#pragma once

#include "Engine/TextureRenderTarget2D.h"
#include "Styling/SlateBrush.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/SLeafWidget.h"

class AHoeCharacter;
class UPointLightComponent;
class USceneCaptureComponent2D;

/** Живой портрет персонажа в окне сумки: свет свой, мира вокруг не видно. Мышью его можно повернуть. */
class SHoePortrait : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SHoePortrait) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, AHoeCharacter* InCharacter);
	virtual ~SHoePortrait() override;

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
		int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override { return FVector2D(Width, Height); }
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;

private:
	void Aim();

	static constexpr int32 Width = 330;
	static constexpr int32 Height = 560;

	TWeakObjectPtr<AHoeCharacter> Character;
	// Части висят на персонаже, он их и держит: окно не должно пережить мир вместе с ними.
	TWeakObjectPtr<USceneCaptureComponent2D> Camera;
	TArray<TWeakObjectPtr<UPointLightComponent>> Lights;
	TStrongObjectPtr<UTextureRenderTarget2D> Picture;
	FSlateBrush Brush;
	float Yaw = 18.0f;
	double NextShot = 0.0;
};
