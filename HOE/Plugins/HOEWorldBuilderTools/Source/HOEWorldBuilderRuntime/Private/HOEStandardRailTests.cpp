#include "HOEWorldSplineActor.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOEStandardRailVehicles.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEStandardRailGeometryTest,"HOE.Forgebox.StandardRail.Geometry",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEStandardRailGeometryTest::RunTest(const FString& Parameters)
{
    auto* S=NewObject<USplineComponent>();
    FString E;float R,G;
    auto Linear=[&](const TArray<FVector>& P)
    {
        S->SetSplinePoints(P,ESplineCoordinateSpace::Local,false);
        for(int32 I=0;I<P.Num();++I)S->SetSplinePointType(I,ESplinePointType::Linear,false);
        S->UpdateSpline();
    };
    Linear({FVector(0,0,0),FVector(40000,0,900)});
    TestTrue(TEXT("Standard accepts 2.25 percent grade"),AHOEWorldSplineActor::ValidateRailSpline(*S,15000.f,2.5f,2.f,E,R,G));
    Linear({FVector(0,0,0),FVector(40000,0,1200)});
    TestFalse(TEXT("Standard rejects 3 percent grade"),AHOEWorldSplineActor::ValidateRailSpline(*S,15000.f,2.5f,2.f,E,R,G));
    auto Arc=[&](double Radius)
    {
        const double Step=PI/8.,Mag=4.*Radius*FMath::Tan(Step/4.);
        TArray<FVector> P;for(int32 I=0;I<3;++I){const double T=Step*I;P.Add(FVector(Radius*FMath::Sin(T),Radius*(1.-FMath::Cos(T)),0));}
        S->SetSplinePoints(P,ESplineCoordinateSpace::Local,false);
        for(int32 I=0;I<3;++I){const double T=Step*I;const FVector V(Mag*FMath::Cos(T),Mag*FMath::Sin(T),0);
            S->SetSplinePointType(I,ESplinePointType::CurveCustomTangent,false);S->SetTangentsAtSplinePoint(I,V,V,ESplineCoordinateSpace::Local,false);}
        S->UpdateSpline();
    };
    Arc(18000.);TestTrue(TEXT("180m bend valid"),AHOEWorldSplineActor::ValidateRailSpline(*S,15000.f,2.5f,2.f,E,R,G));
    Arc(1600.);TestFalse(TEXT("R479 16m bend rejected for full-size"),AHOEWorldSplineActor::ValidateRailSpline(*S,15000.f,2.5f,2.f,E,R,G));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEStandardHeadlampTest,"HOE.Forgebox.StandardRail.HeadlampHysteresis",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEStandardHeadlampTest::RunTest(const FString& Parameters)
{
    auto At=[](double H,bool On,bool Known=true){return AHOEStandardRailVehicle::AutoHeadlampAtHour(H,On,Known);};
    TestTrue(TEXT("night initial"),At(23,false,false));TestFalse(TEXT("day initial"),At(12,true,false));
    TestFalse(TEXT("dusk lower threshold holds off"),At(18.8,false));TestTrue(TEXT("dusk on"),At(19,false));
    TestTrue(TEXT("dusk hysteresis holds on"),At(18.8,true));TestTrue(TEXT("midnight wraps"),At(0,true));
    TestTrue(TEXT("dawn hysteresis holds on"),At(6.7,true));TestFalse(TEXT("dawn off"),At(7,true));
    TestFalse(TEXT("dawn hysteresis holds off"),At(6.7,false));TestTrue(TEXT("invalid hour retains prior"),At(99,true));return true;
}
#endif
