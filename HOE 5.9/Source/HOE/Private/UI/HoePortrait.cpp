#include "UI/HoePortrait.h"

#include "Character/HoeBodyComponent.h"
#include "Character/HoeCharacter.h"
#include "UI/SHoeDesk.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/TextureCube.h"
#include "Rendering/DrawElements.h"
#include "UObject/Package.h"

namespace
{
	constexpr double PortraitPeriod = 1.0 / 30.0;

	struct FPortraitLight
	{
		float Yaw;
		float Height;
		float Candelas;
		FLinearColor Color;
	};
	/** Лампа спереди, слабый холодный свет сбоку, контур сзади. */
	const FPortraitLight PortraitLights[] = {
		{ -35.0f, 90.0f, 16.0f, FLinearColor(1.0f, 0.86f, 0.66f) },
		{ 60.0f, 20.0f, 5.0f, FLinearColor(0.62f, 0.80f, 1.0f) },
		{ 165.0f, 110.0f, 14.0f, FLinearColor(1.0f, 0.78f, 0.52f) } };
}

void SHoePortrait::Construct(const FArguments& InArgs, AHoeCharacter* InCharacter)
{
	Character = InCharacter;
	// Вдвое больше места на экране: сглаживание даёт само уменьшение.
	Picture.Reset(NewObject<UTextureRenderTarget2D>(GetTransientPackage()));
	Picture->ClearColor = FLinearColor::Black;
	// Без альфы: иначе пустой фон снимка стал бы дырой в окне.
	Picture->InitCustomFormat(Width * 2, Height * 2, PF_FloatR11G11B10, true);
	Brush.SetResourceObject(Picture.Get());
	Brush.ImageSize = FVector2f(Width, Height);

	USceneCaptureComponent2D* NewCamera = NewObject<USceneCaptureComponent2D>(InCharacter, NAME_None, RF_Transient);
	NewCamera->SetupAttachment(InCharacter->GetRootComponent());
	NewCamera->TextureTarget = Picture.Get();
	NewCamera->CaptureSource = SCS_FinalToneCurveHDR;
	NewCamera->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
	NewCamera->bCaptureEveryFrame = false;
	NewCamera->bCaptureOnMovement = false;
	NewCamera->FOVAngle = 14.5f;
	FEngineShowFlags& Flags = NewCamera->ShowFlags;
	Flags.SetDirectionalLights(false);
	Flags.SetSkyLighting(false);
	Flags.SetAtmosphere(false);
	Flags.SetFog(false);
	Flags.SetVolumetricFog(false);
	Flags.SetCloud(false);
	Flags.SetGlobalIllumination(false);
	Flags.SetLumenGlobalIllumination(false);
	Flags.SetLumenReflections(false);
	Flags.SetMotionBlur(false);
	Flags.SetBloom(false);
	FPostProcessSettings& Look = NewCamera->PostProcessSettings;
	Look.bOverride_AutoExposureMethod = true;
	Look.AutoExposureMethod = AEM_Manual;
	Look.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	Look.AutoExposureApplyPhysicalCameraExposure = false;
	Look.bOverride_AutoExposureBias = true;
	Look.AutoExposureBias = 1.0f;
	// Латуни и стали нужно что-то отражать.
	Look.bOverride_AmbientCubemapIntensity = true;
	Look.AmbientCubemapIntensity = 0.35f;
	Look.AmbientCubemap = LoadObject<UTextureCube>(nullptr, TEXT("/Engine/EngineResources/GrayLightTextureCube.GrayLightTextureCube"));
	NewCamera->RegisterComponent();
	Camera = NewCamera;

	for (const FPortraitLight& Light : PortraitLights)
	{
		UPointLightComponent* Lamp = NewObject<UPointLightComponent>(InCharacter, NAME_None, RF_Transient);
		Lamp->SetupAttachment(InCharacter->GetRootComponent());
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->IntensityUnits = ELightUnits::Candelas;
		Lamp->Intensity = Light.Candelas;
		Lamp->LightColor = Light.Color.ToFColor(true);
		Lamp->AttenuationRadius = 420.0f;
		Lamp->CastShadows = false;
		Lamp->RegisterComponent();
		Lights.Add(Lamp);
	}
	Aim();
}

SHoePortrait::~SHoePortrait()
{
	if (Camera.IsValid())
	{
		Camera->DestroyComponent();
	}
	for (const TWeakObjectPtr<UPointLightComponent>& Lamp : Lights)
	{
		if (Lamp.IsValid())
		{
			Lamp->DestroyComponent();
		}
	}
}

void SHoePortrait::Aim()
{
	if (!Camera.IsValid())
	{
		return;
	}
	const FRotator Turn(0.0, Yaw, 0.0);
	Camera->SetRelativeLocationAndRotation(Turn.RotateVector(FVector(560.0, 0.0, 12.0)) + FVector(0.0, 0.0, -2.0), FRotator(-1.5, Yaw + 180.0, 0.0));
	for (int32 Index = 0; Index < Lights.Num(); ++Index)
	{
		if (Lights[Index].IsValid())
		{
			const FRotator Side(0.0, Yaw + PortraitLights[Index].Yaw, 0.0);
			Lights[Index]->SetRelativeLocation(Side.RotateVector(FVector(230.0, 0.0, PortraitLights[Index].Height)));
		}
	}
}

void SHoePortrait::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	AHoeCharacter* Owner = Character.Get();
	if (!Owner || !Camera.IsValid() || InCurrentTime < NextShot)
	{
		return;
	}
	NextShot = InCurrentTime + PortraitPeriod;
	TArray<UPrimitiveComponent*> Parts;
	Owner->Body->GetParts(Parts);
	Camera->ClearShowOnlyComponents();
	for (UPrimitiveComponent* Part : Parts)
	{
		Camera->ShowOnlyComponent(Part);
	}
	Camera->CaptureScene();
}

int32 SHoePortrait::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	FSlateDrawElement::MakeBox(OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(), &Brush);
	FSlateDrawElement::MakeBox(OutDrawElements, LayerId + 1, AllottedGeometry.ToPaintGeometry(), HoeDesk::GetImage(TEXT("Vignette")));
	return LayerId + 1;
}

FReply SHoePortrait::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return FReply::Handled().CaptureMouse(SharedThis(this));
}

FReply SHoePortrait::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SHoePortrait::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (!HasMouseCapture())
	{
		return FReply::Unhandled();
	}
	Yaw = FRotator::NormalizeAxis(Yaw + static_cast<float>(MouseEvent.GetCursorDelta().X) * 0.6f);
	Aim();
	return FReply::Handled();
}
