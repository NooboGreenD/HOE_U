#if WITH_DEV_AUTOMATION_TESTS
#include "HOERopeBridgeActor.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERopeBridgePlanTest,"HOE.Forgebox.Bridge.RopeArcPlan",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERopeBridgePlanTest::RunTest(const FString& Parameters)
{
    FHOERopeBridgePlan P;FString Error;const FVector End(1200,0,100);
    TestTrue(TEXT("Valid sloped bridge"),FHOERopeBridgeMath::Plan(End,80.f,40.f,2.f,P,Error));
    TestTrue(TEXT("Start exact"),FHOERopeBridgeMath::At(End,80.f,0.f).Equals(FVector::ZeroVector,.001));
    TestTrue(TEXT("End exact"),FHOERopeBridgeMath::At(End,80.f,1.f).Equals(End,.001));
    TestTrue(TEXT("Midpoint sag vertical"),FHOERopeBridgeMath::At(End,80.f,.5f).Equals(FVector(600,0,-30),.001));
    TestTrue(TEXT("Arc longer than chord"),P.ArcLength>End.Length());
    TestTrue(TEXT("Bounded pitch"),P.Pitch<=40.f&&P.Pitch>30.f);
    TestTrue(TEXT("Full arc covered"),FMath::Abs(P.Pitch*P.Centers.Num()-P.ArcLength)<.001f);
    TestTrue(TEXT("Arc endpoints"),FMath::IsNearlyZero(FHOERopeBridgeMath::AtDistance(P,0.f),.0001f)&&FMath::IsNearlyEqual(FHOERopeBridgeMath::AtDistance(P,P.ArcLength),1.f,.0001f));
    float Prev=0.f;
    for(float T:P.Centers){TestTrue(TEXT("Strictly increasing plank stations"),T>Prev&&T<1.f);Prev=T;}
    TestFalse(TEXT("Steep sag rejected"),FHOERopeBridgeMath::Plan(End,300.f,40.f,2.f,P,Error));
    TestFalse(TEXT("Excessive span rejected"),FHOERopeBridgeMath::Plan(FVector(8000,0,0),100.f,40.f,2.f,P,Error));
    TestFalse(TEXT("Negative sag rejected"),FHOERopeBridgeMath::Plan(End,-1.f,40.f,2.f,P,Error));
    TestFalse(TEXT("Tiny bridge rejected"),FHOERopeBridgeMath::Plan(FVector(100,0,0),0.f,40.f,2.f,P,Error));
    return true;
}
#endif
