#include "HoeHUD.h"
#include "Character/HoeCharacter.h"
#include "HOERailVehiclePrototype.h"
#include "HOEStandardRailVehicles.h"
#include "HOERailTurnoutVisual.h"
#include "HOERailTurntablePrototype.h"
#include "UI/SHoeNarrowRailConsole.h"
#include "Engine/Canvas.h"
#include "UI/HoeUiArt.h"

bool AHoeHUD::OpenRailConsole(AHOERailTurntablePrototype* Table)
{
    AHoeCharacter* Character=GetWindowOwner();
    if(!Character||!Table||!Table->CanUseConsole(Character))return false;
    OpenDesk(SNew(SHoeNarrowRailConsole,Character,Table).OnClose(FSimpleDelegate::CreateUObject(this,&AHoeHUD::CloseDesk)));
    return true;
}
void AHoeHUD::DrawNarrowRailHud(AHoeCharacter& Character,const AHOERailVehiclePrototype& Rail)
{
    const FLinearColor Ink(.93f,.89f,.72f),Gold(.93f,.68f,.27f),Teal(.24f,.84f,.79f),Dim(.48f,.55f,.52f);
    const float Km=Rail.Motion.SpeedCmS*.036f;
    const int32 Steps=Rail.DriverSpeedStepsKmh.Num();
    const float Max=Steps>0?FMath::Max(1.f,Rail.DriverSpeedStepsKmh.Last()):(Rail.bStandardGaugeVehicle?65.f:45.f);
    // Keep the approved gauge on the left on ultrawide screens, rather than centering it.
    auto CenterLeft=[&](const FString& Text,int32 Size,float X,float Y,const FLinearColor& Color)
    {
        const float Shift=960.f-Canvas->SizeX/(2.f*GetUiScale());
        DrawLabel(Text,Size,X+Shift,Y,Color,.5f);
    };
    DrawArt(TEXT("Rail_power_plate"),228,832,313,157,0);
    DrawLabel(TEXT("\u0422\u042f\u0413\u0410"),17,304,853,Dim);
    DrawLabel(FString::Printf(TEXT("%d / %d"),FMath::Abs(Rail.DriverNotch),Steps),22,442,853,Gold);
    const int32 Powered=Rail.Motion.Power>.001f?FMath::Abs(Rail.DriverNotch):0;
    for(int32 I=0;I<Steps&&I<4;++I)
        DrawArt(I<Powered?TEXT("Rail_power_on"):TEXT("Rail_power_off"),302.f+46.f*I,889,42,16,0);
    DrawLabel(FString::Printf(TEXT("%s +   %s -   %s \u0432\u044b\u0445\u043e\u0434"),*Character.NarrowRailKeyLabel(0),*Character.NarrowRailKeyLabel(1),*Character.NarrowRailKeyLabel(3)),16,294,924,Ink);
    DrawArt(TEXT("Rail_speed_dial"),45,774,256,256,0);
    for(int32 I=0;I<=9;++I)
    {
        const double A=FMath::DegreesToRadians(-135.+30.*I);
        CenterLeft(FString::FromInt(FMath::RoundToInt(Max*I/9.f)),16,173.f+74.f*FMath::Sin(A),902.f-74.f*FMath::Cos(A)-8.f,Ink);
    }
    DrawArt(TEXT("Rail_needle"),73,802,200,200,0,1,-135.f+270.f*FMath::Clamp(Km/Max,0.f,1.f));
    CenterLeft(FString::FromInt(FMath::RoundToInt(Km)),38,173,913,Ink);
    CenterLeft(TEXT("\u043a\u043c/\u0447"),15,173,957,Dim);
    const bool bMoving=Rail.Motion.SpeedCmS>1.f;
    const FString Direction=bMoving||Rail.DriverNotch!=0?(bMoving?Rail.Motion.bReverse:Rail.DriverNotch<0)?
        TEXT("\u25bc \u041d\u0410\u0417\u0410\u0414"):TEXT("\u25b2 \u0412\u041f\u0415\u0420\u0401\u0414"):TEXT("\u2014 \u0421\u0422\u041e\u041f");
    CenterLeft(Direction,13,173,986,Teal);
    if(Rail.ShuntReadyWagon&&!bMoving)CenterLeft(TEXT("\u0421\u0446\u0435\u043f\u043a\u0430 \u0433\u043e\u0442\u043e\u0432\u0430: \u0432\u044b\u0439\u0434\u0438\u0442\u0435"),17,385,800,Teal);
    DrawArt(TEXT("Rail_controls"),1477,917,394,112,1);
    if(const auto* Standard=Cast<AHOEStandardRailVehicle>(&Rail))
    {
        const TCHAR* Mode=Standard->HeadlampMode==EHOEStandardHeadlampMode::Auto?TEXT("\u0410\u0412\u0422\u041e"):Standard->HeadlampMode==EHOEStandardHeadlampMode::ForceOn?TEXT("\u0412\u041a\u041b"):TEXT("\u0412\u042b\u041a\u041b");
        DrawLabel(FString::Printf(TEXT("\u0424\u0430\u0440\u0430: %s"),Mode),16,1838,1008,Rail.bDriverLantern?Teal:Dim,1);
    }
    const bool bBrake=Rail.DriverNotch==0||(Rail.Motion.Power<.001f&&bMoving);
    DrawLabel(FString::Printf(TEXT("%s  \u0422\u043e\u0440\u043c\u043e\u0437    %s  \u041a\u0430\u043c\u0435\u0440\u0430"),*Character.NarrowRailKeyLabel(2),*Character.NarrowRailKeyLabel(5)),18,1838,938,bBrake?Gold:Ink,1);
    DrawLabel(FString::Printf(TEXT("%s  \u0421\u0432\u0438\u0441\u0442\u043e\u043a    %s  \u0424\u043e\u043d\u0430\u0440\u044c"),*Character.NarrowRailKeyLabel(4),*Character.NarrowRailKeyLabel(6)),18,1838,981,Rail.bDriverLantern?Teal:Ink,1);
}
void AHoeHUD::DrawRailContext(AHoeCharacter& Character)
{
    const double Now=GetWorld()->GetTimeSeconds();
    if(Now>=NextRailContextRefresh)
    {
        NextRailContextRefresh=Now+.25;RailContextHint.Reset();
        if(auto* Sitting=AHOERailWagonPrototype::FindPassengerVehicle(&Character))
        {
            uint8 A=0;FVector P;RailContextHint=Sitting->FindAccessAction(&Character,A,P)?Sitting->AccessActionLabel(A):TEXT("\u0414\u043e\u0436\u0434\u0438\u0442\u0435\u0441\u044c \u043e\u0441\u0442\u0430\u043d\u043e\u0432\u043a\u0438");
        }
        else if(AHOERailVehiclePrototype::FindBoardingVehicle(&Character))
        {
            // Warm actual gauge art as soon as the boarding prompt becomes available.
            for(const TCHAR* Name:{TEXT("Rail_speed_dial"),TEXT("Rail_needle"),TEXT("Rail_power_plate"),TEXT("Rail_power_on"),TEXT("Rail_power_off"),TEXT("Rail_controls")})HoeUiArt::Get(Name);
            RailContextHint=TEXT("\u0421\u0435\u0441\u0442\u044c \u0432 \u043f\u0430\u0440\u043e\u0432\u043e\u0437");
        }
        else
        {
            AHOERailVehiclePrototype* Lead=nullptr;AHOERailWagonPrototype* Wagon=nullptr;bool bDetach=false;uint8 PassengerAction=0;
            if(AHOERailVehiclePrototype::FindCouplingTarget(&Character,Lead,Wagon,bDetach))
            {
                if(Lead&&Lead->bStandardGaugeVehicle)
                    RailContextHint=bDetach?TEXT("\u0420\u0430\u0441\u0446\u0435\u043f\u0438\u0442\u044c \u0432\u0430\u0433\u043e\u043d"):TEXT("\u0421\u0446\u0435\u043f\u0438\u0442\u044c \u0432\u0430\u0433\u043e\u043d");
                else
                    RailContextHint=bDetach?TEXT("\u0420\u0430\u0441\u0446\u0435\u043f\u0438\u0442\u044c \u0432\u0430\u0433\u043e\u043d\u0435\u0442\u043a\u0443"):TEXT("\u0421\u0446\u0435\u043f\u0438\u0442\u044c \u0432\u0430\u0433\u043e\u043d\u0435\u0442\u043a\u0443");
            }
            else if(AHOERailWagonPrototype::FindAccessTarget(&Character,Wagon,PassengerAction))RailContextHint=Wagon->AccessActionLabel(PassengerAction);
            else if(auto* Lever=AHOERailTurnoutVisual::FindNearbyLever(&Character))
            {
                const FName Status=Lever->GetLeverStatus();
                RailContextHint=Status==TEXT("Occupied")?TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u0437\u0430\u043d\u044f\u0442\u0430"):Status==TEXT("Moving")?TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u043f\u0435\u0440\u0435\u0432\u043e\u0434\u0438\u0442\u0441\u044f"):Status==TEXT("Ready")?TEXT("\u041f\u0435\u0440\u0435\u0432\u0435\u0441\u0442\u0438 \u0441\u0442\u0440\u0435\u043b\u043a\u0443"):TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u0430");
            }
            else if(AHOERailTurntablePrototype::FindNearbyConsole(&Character))RailContextHint=TEXT("\u041f\u0443\u043b\u044c\u0442 \u043f\u043e\u0432\u043e\u0440\u043e\u0442\u043d\u043e\u0433\u043e \u043a\u0440\u0443\u0433\u0430");
        }
    }
    if(!RailContextHint.IsEmpty())
    {
        const bool bBlocked=RailContextHint==TEXT("\u0414\u043e\u0436\u0434\u0438\u0442\u0435\u0441\u044c \u043e\u0441\u0442\u0430\u043d\u043e\u0432\u043a\u0438")||RailContextHint==TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u0437\u0430\u043d\u044f\u0442\u0430")||RailContextHint==TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u043f\u0435\u0440\u0435\u0432\u043e\u0434\u0438\u0442\u0441\u044f")||RailContextHint==TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u0430");
        const FString Text=(bBlocked?FString():Character.NarrowRailKeyLabel(3)+TEXT("  "))+RailContextHint;
        DrawPlate(TEXT("Plate"),785.f,846.f,350.f,.5f);
        DrawLabel(Text,18,960.f,858.f,FLinearColor(.93f,.89f,.72f),.5f);
    }
}
