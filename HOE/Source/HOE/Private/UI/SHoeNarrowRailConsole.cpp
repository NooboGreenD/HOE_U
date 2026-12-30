#include "UI/SHoeNarrowRailConsole.h"
#include "Character/HoeCharacter.h"
#include "HOERailTurntablePrototype.h"
#include "UI/HoeUiArt.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Text/STextBlock.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Fonts/FontMeasure.h"

namespace
{
    const FLinearColor Ink(.93f,.89f,.72f),Gold(.93f,.68f,.27f),Teal(.24f,.84f,.79f),Dim(.48f,.55f,.52f);
    FString Status(FName Reason)
    {
        if(Reason.IsNone())return TEXT("\u0413\u043e\u0442\u043e\u0432 \u043a \u043f\u043e\u0432\u043e\u0440\u043e\u0442\u0443");
        if(Reason==TEXT("SameIndex"))return TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u0441\u043e\u0432\u043c\u0435\u0449\u0435\u043d\u0430");
        if(Reason==TEXT("Rotating"))return TEXT("\u0412\u044b\u043f\u043e\u043b\u043d\u044f\u0435\u0442\u0441\u044f \u043f\u043e\u0432\u043e\u0440\u043e\u0442");
        if(Reason==TEXT("People"))return TEXT("\u041b\u044e\u0434\u0438 \u0432 \u043e\u043f\u0430\u0441\u043d\u043e\u0439 \u0437\u043e\u043d\u0435");
        if(Reason==TEXT("DriverInside"))return TEXT("\u041c\u0430\u0448\u0438\u043d\u0438\u0441\u0442 \u0434\u043e\u043b\u0436\u0435\u043d \u0432\u044b\u0439\u0442\u0438");
        if(Reason==TEXT("WagonNear"))return TEXT("\u0412\u0430\u0433\u043e\u043d\u0435\u0442\u043a\u0430 \u043d\u0430 \u0433\u0440\u0430\u043d\u0438\u0446\u0435 \u043a\u0440\u0443\u0433\u0430");
        if(Reason==TEXT("NotCentered"))return TEXT("\u041f\u0430\u0440\u043e\u0432\u043e\u0437 \u043d\u0435 \u043f\u043e \u0446\u0435\u043d\u0442\u0440\u0443 / \u043d\u0435 \u043e\u0441\u0442\u0430\u043d\u043e\u0432\u043b\u0435\u043d");
        if(Reason==TEXT("Approach"))return TEXT("\u0417\u0430\u043d\u044f\u0442 \u043f\u043e\u0434\u044a\u0435\u0437\u0434\u043d\u043e\u0439 \u043f\u0443\u0442\u044c");
        return TEXT("\u041d\u0435\u0442 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d\u043d\u043e\u0433\u043e \u0441\u043e\u0441\u0442\u043e\u044f\u043d\u0438\u044f");
    }
    TSharedRef<SWidget> Label(const FString& Text,int32 Size,const FLinearColor& Color)
    {
        return SNew(SOverlay)+SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(STextBlock).Text(FText::FromString(Text)).Font(HoeUiArt::GetFont(false,Size)).ColorAndOpacity(Color).Justification(ETextJustify::Center)];
    }
}
void SHoeNarrowRailConsole::Construct(const FArguments& Args,AHoeCharacter* Owner,AHOERailTurntablePrototype* InTable)
{
    Table=InTable;Selected=InTable?InTable->State.CommittedIndex:0;
    InitBare(Owner,Args._OnClose);
    ChildSlot.HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0,12,24,12))
    [
        SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
        [SNew(SBox).WidthOverride(639.f).HeightOverride(972.f)[SAssignNew(Holder,SBox)]]
    ];
}
void SHoeNarrowRailConsole::Tick(const FGeometry& Geometry,double Time,float Dt)
{
    if(!Table.IsValid()||!Character.IsValid()||!Table->CanUseConsole(Character.Get())){Close();return;}
    SHoeDesk::Tick(Geometry,Time,Dt);
}
FReply SHoeNarrowRailConsole::OnKeyDown(const FGeometry& Geometry,const FKeyEvent& Key)
{
    const FKey K=Key.GetKey();
    if(K==EKeys::Escape){Close();return FReply::Handled();}
    if(K==EKeys::Enter&&!Key.IsRepeat())return Apply();
    if(Table.IsValid())
    {
        const int32 Count=Table->GetPortAngles().Num();
        if(Count>0&&(K==EKeys::Left||K==EKeys::Right))
            return Select((Selected+Count+(K==EKeys::Left?-1:1))%Count);
    }
    return FReply::Handled();
}
FReply SHoeNarrowRailConsole::Select(int32 Index)
{
    if(Table.IsValid()&&!Table->State.bMoving&&Table->GetPortAngles().IsValidIndex(Index)){Selected=Index;Rebuild();}
    return FReply::Handled();
}
FReply SHoeNarrowRailConsole::Apply()
{
    if(Table.IsValid()&&Character.IsValid()&&Table->CanUseConsole(Character.Get())&&Table->GetIndexBlockReason(Selected).IsNone())
        Character->NarrowRailTable(Table.Get(),Selected);
    Rebuild();return FReply::Handled();
}
FString SHoeNarrowRailConsole::MakeSignature(const AHoeCharacter&)const
{
    if(!Table.IsValid())return TEXT("invalid");
    return FString::Printf(TEXT("%d/%d/%d/%d/%d/%s"),Table->State.CommittedIndex,Table->State.TargetIndex,Selected,
        FMath::RoundToInt(Table->VisualPose.AngleDegrees),Table->State.bMoving,*Table->GetIndexBlockReason(Selected).ToString());
}
TSharedRef<SWidget> SHoeNarrowRailConsole::BuildContent(AHoeCharacter&)
{
    auto* T=Table.Get();if(!T)return Label(TEXT("No table"),20,Ink);
    const auto Angles=T->GetPortAngles();const FName Reason=T->GetIndexBlockReason(Selected);
    const bool bReady=Reason.IsNone(),bMoving=T->State.bMoving;
    TSharedRef<SCanvas> Canvas=SNew(SCanvas);
    auto Put=[&](FVector2D Pos,FVector2D Size,const TSharedRef<SWidget>& Widget)
    { Canvas->AddSlot().Position(Pos).Size(Size)[Widget]; };
    auto Img=[&](const TCHAR* Name,FVector2D Pos,FVector2D Size){Put(Pos,Size,SNew(SImage).Image(HoeDesk::GetImage(Name)));};
    auto PutText=[&](FVector2D Pos,FVector2D Bounds,const FString& Text,int32 Size,const FLinearColor& Color)
    {
        const auto Font=HoeUiArt::GetFont(false,Size);
        const FVector2D Measured=FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text,Font);
        Put(Pos+(Bounds-Measured)*.5,Measured+FVector2D(2,2),SNew(STextBlock).Text(FText::FromString(Text)).Font(Font).ColorAndOpacity(Color));
    };
    Img(TEXT("Rail_console_B"),{0,0},{639,972});
    PutText({35,32},{569,43},TEXT("\u041f\u041e\u0412\u041e\u0420\u041e\u0422\u041d\u042b\u0419 \u041a\u0420\u0423\u0413"),26,Gold);
    PutText({35,92},{569,40},FString::Printf(TEXT("\u0422\u0435\u043a\u0443\u0449\u0438\u0439 %d   \u00b7   \u0426\u0435\u043b\u044c %d"),T->State.CommittedIndex+1,(bMoving?T->State.TargetIndex:Selected)+1),21,Ink);
    PutText({35,143},{569,36},Status(Reason),19,bReady?Teal:Gold);
    const FVector2D Center(319,438);
    Img(TEXT("Rail_bearing"),Center-FVector2D(160,160),{320,320});
    Put(Center-FVector2D(160,160),{320,320},
        SNew(SImage).Image(HoeDesk::GetImage(TEXT("Rail_platform")))
        .RenderTransform(FSlateRenderTransform(FQuat2D(FMath::DegreesToRadians(-T->VisualPose.AngleDegrees))))
        .RenderTransformPivot(FVector2D(.5,.5)));
    for(int32 I=0;I<Angles.Num();++I)
    {
        const double A=FMath::DegreesToRadians(double(Angles[I]));
        const FVector2D Pos=Center+FVector2D(-FMath::Sin(A),-FMath::Cos(A))*190.;
        const TCHAR* Art=I==Selected?TEXT("Rail_port_target"):I==T->State.CommittedIndex?TEXT("Rail_port_active"):TEXT("Rail_port_idle");
        Put(Pos-FVector2D(31,31),{62,62},
            SNew(SButton).ButtonStyle(&HoeDesk::GetBare()).ContentPadding(0).IsEnabled(!bMoving).OnClicked(this,&SHoeNarrowRailConsole::Select,I)
            [SNew(SOverlay)
             +SOverlay::Slot()[SNew(SImage).Image(HoeDesk::GetImage(Art))]
             +SOverlay::Slot()[Label(FString::FromInt(I+1),22,Ink)]]);
    }
    const FLinearColor LockColor=(bMoving||T->State.bFault||T->VisualPose.UnlockAlpha>.01f||T->VisualPose.BarrierAlpha>.01f)?Gold:Teal;
    PutText({34,674},{571,40},FString::Printf(TEXT("\u0423\u0433\u043e\u043b %d\u00b0"),FMath::RoundToInt(T->VisualPose.AngleDegrees)),20,Ink);
    PutText({34,714},{571,35},bMoving?TEXT("\u0424\u0438\u043a\u0441\u0430\u0442\u043e\u0440 \u0441\u043d\u044f\u0442 / \u0432\u044b\u0435\u0437\u0434 \u0437\u0430\u043a\u0440\u044b\u0442"):
        T->State.bFault?TEXT("\u0412\u044b\u0435\u0437\u0434 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d"):TEXT("\u041c\u0435\u0445\u0430\u043d\u0438\u0437\u043c \u0437\u0430\u0444\u0438\u043a\u0441\u0438\u0440\u043e\u0432\u0430\u043d"),17,LockColor);
    Put({185,766},{268,68},
        SNew(SButton).ButtonStyle(&HoeDesk::GetBare()).ContentPadding(0).IsEnabled(bReady).OnClicked(this,&SHoeNarrowRailConsole::Apply)
        [SNew(SOverlay)
         +SOverlay::Slot()[SNew(SImage).Image(HoeDesk::GetImage(bReady?TEXT("Rail_button_ready"):TEXT("Rail_button_disabled")))]
         +SOverlay::Slot()[Label(TEXT("\u041f\u0440\u0438\u043c\u0435\u043d\u0438\u0442\u044c"),22,Ink)]]);
    Put({185,846},{268,68},SNew(SButton).ButtonStyle(&HoeDesk::GetBare()).ContentPadding(0)
        .OnClicked_Lambda([this]{Close();return FReply::Handled();})
        [SNew(SOverlay)+SOverlay::Slot()[SNew(SImage).Image(HoeDesk::GetImage(TEXT("Rail_button")))]
         +SOverlay::Slot()[Label(TEXT("\u0417\u0430\u043a\u0440\u044b\u0442\u044c"),21,Ink)]]);
    PutText({30,923},{579,30},TEXT("Enter / \u2190 \u2192 / Esc"),16,Dim);
    return Canvas;
}
