#pragma once
#include "HoeET20.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeRailSwitch.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"

namespace HoeWestRail
{
    inline void Place(AHoeRailNetwork* Net, const TCHAR* Name, const FTransform& Pose)
    {
        if (UStaticMesh* Asset=HoeET20::Mesh(Name))
        {
            auto* C=NewObject<UStaticMeshComponent>(Net,NAME_None,RF_Transient);
            C->SetupAttachment(Net->GetRootComponent());
            C->SetRelativeTransform(Pose);
            C->SetStaticMesh(Asset);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetCullDistance(200000.f);
            C->RegisterComponent();
        }
    }

    inline int32 Selected(const AHoeRailNetwork* Net,int32 Section)
    {
        const auto& Switches=Net->GetSwitches();
        return Net->GetLineIndex(Section,Switches.IsValidIndex(Section)? Switches[Section] : 0);
    }

    inline FString Arrow(const AHoeRailNetwork* Net,int32 Section)
    {
        const int32 Current=Selected(Net,Section);
        const int32 Other=Net->GetLineIndex(Section,Current==Net->GetLineIndex(Section,0)?1:0);
        if (Current==INDEX_NONE || Other==INDEX_NONE) return TEXT("|");
        const auto& A=Net->Lines[Current].Points;
        const auto& B=Net->Lines[Other].Points;
        for (int32 I=1;I<FMath::Min(A.Num(),B.Num());++I)
        {
            const double Side=FVector::CrossProduct(B[I]-B[0],A[I]-A[0]).Z;
            if (FMath::Abs(Side)>100.) return Side>0 ? TEXT(">>") : TEXT("<<");
        }
        return TEXT("|");
    }

    inline FString Board(AHoeRailNetwork* Net,int32 Line,double Along)
    {
        double Base=-Along;
        FString Message;
        int32 Names=0;
        for (int32 N=0;N<=Net->Lines.Num() && Net->Lines.IsValidIndex(Line);++N)
        {
            if (Net->Lines[Line].Section>=200) break;
            for (const FHoeRailStop& Stop:Net->GetStops())
            {
                if (Stop.Line!=Line || Base+Stop.AlongCm<=0.) continue;
                if (Names++) Message+=TEXT("\n");
                Message+=FString::Printf(TEXT("%s   %.1f KM"),*Stop.Title,(Base+Stop.AlongCm)/100000.);
                if (Names==2) return Message;
            }
            Base+=Net->GetLineLengthCm(Line);
            Line=Selected(Net,Net->GetNextSection(Line));
        }
        return Message;
    }

    inline void Display(AHoeRailNetwork* Net,const FTransform& Pose,int32 Section,int32 Line=INDEX_NONE,double Along=0.)
    {
        auto* Text=NewObject<UTextRenderComponent>(Net,NAME_None,RF_Transient);
        Text->SetupAttachment(Net->GetRootComponent());
        Text->SetRelativeTransform(Pose);
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetWorldSize(Line==INDEX_NONE ? 38.f : 103.f);
        Text->SetTextRenderColor(FColor(255,215,132));
        Text->SetCullDistance(65000.f);
        Text->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Text->RegisterComponent();
        auto Refresh=[=]()
        {
            if (!IsValid(Text)) return;
            FString Sign=Arrow(Net,Section)+TEXT("  ")+Net->GetSelectedTitle(Section);
            if (Line!=INDEX_NONE) Sign+=TEXT("\n")+Board(Net,Line,Along);
            if (Text->Text.ToString()!=Sign) Text->SetText(FText::FromString(Sign));
        };
        Refresh();
        FTimerHandle Handle;
        Net->GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(Net,Refresh),1.f,true);
    }

    inline void Dress(AHoeRailNetwork* Net,USplineComponent* Spline,int32 Line)
    {
        const float Length=Spline->GetSplineLength();
        const double Measured=Net->GetLineLengthCm(Line);
        for (float D=FMath::Min(65000.f,Length*.78f);D<Length-7000.f;D+=155000.f)
        {
            const double Along=D*Measured/Length;
            if (Net->GetStops().ContainsByPredicate([=](const FHoeRailStop& S){return S.Line==Line && FMath::Abs(S.AlongCm-Along)<13500.;})) continue;
            const auto Pose=Spline->GetTransformAtDistanceAlongSpline(D,ESplineCoordinateSpace::Local,false);
            Place(Net,TEXT("Gantry"),Pose);
            const int32 Next=Net->GetNextSection(Line);
            Display(Net,FTransform(FRotator(0,180,0),FVector(-117,0,3345))*Pose,Next,Line,Along);
            if (D+13000.f<Length)
            {
                const auto Bank=Spline->GetTransformAtDistanceAlongSpline(D+5700.f,ESplineCoordinateSpace::Local,false);
                Place(Net,TEXT("Worksite"),FTransform(FVector(0,Line%2?1960:-1960,-35))*Bank);
            }
        }
    }
    inline void Posts(AHoeRailNetwork* Net)
    {
        for (TActorIterator<AHoeRailSwitch> It(Net->GetWorld());It;++It)
        {
            const int32 S=It->Section;
            if (S<0 || S>=200 || Net->GetLineIndex(S,1)==INDEX_NONE) continue;
            const auto Base=It->GetActorTransform().GetRelativeTransform(Net->GetActorTransform());
            Place(Net,TEXT("SwitchCabin"),FTransform(FRotator(0,90,0),FVector(1020,760,-164))*Base);
            Place(Net,TEXT("Semaphore"),FTransform(FRotator(0,-90,0),FVector(321,138,-54))*Base);
            Display(Net,FTransform(FRotator(0,-90,0),FVector(321,95,516))*Base,S);
        }
    }
}
