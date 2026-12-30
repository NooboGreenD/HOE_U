#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOEBridgeModuleKit.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEBridgeKitPlanTest,"HOE.Forgebox.Bridge.ExactKitPlan",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEBridgeKitPlanTest::RunTest(const FString& Parameters)
{
    int32 N=0;FString E;
    TestTrue(TEXT("Three 6m spans"),FHOEBridgeKitMath::Plan({1800,0,0},600,N,E));TestEqual(TEXT("Count"),N,3);
    const auto Span=FHOEBridgeKitMath::Anchors(EHOEBridgeKitAnchor::SpanCenter,N,600);
    const auto Pier=FHOEBridgeKitMath::Anchors(EHOEBridgeKitAnchor::InteriorBoundary,N,600);
    const auto Boundary=FHOEBridgeKitMath::Anchors(EHOEBridgeKitAnchor::AllBoundaries,N,600);
    TestTrue(TEXT("Span anchors"),Span==TArray<double>({300,900,1500}));
    TestTrue(TEXT("Pier anchors"),Pier==TArray<double>({600,1200}));
    TestTrue(TEXT("All boundaries"),Boundary==TArray<double>({0,600,1200,1800}));
    TestFalse(TEXT("Reject distorted interval"),FHOEBridgeKitMath::Plan({1700,0,0},600,N,E));
    TestFalse(TEXT("Reject sloped kit"),FHOEBridgeKitMath::Plan({1800,0,10},600,N,E));
    TestTrue(TEXT("Single span"),FHOEBridgeKitMath::Plan({600,0,0},600,N,E));
    TestTrue(TEXT("No interior support in single span"),FHOEBridgeKitMath::Anchors(EHOEBridgeKitAnchor::InteriorBoundary,N,600).IsEmpty());
    TestTrue(TEXT("End anchor"),FHOEBridgeKitMath::Anchors(EHOEBridgeKitAnchor::End,N,600)==TArray<double>({600}));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEBridgeKitSplineTest,"HOE.Forgebox.Bridge.ExactKitSplineContract",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEBridgeKitSplineTest::RunTest(const FString& Parameters)
{
    int32 N=0;FString E;
    TestTrue(TEXT("Whole exact straight spline"),FHOEBridgeKitMath::ValidateStraightSamples({{0,0,0},{400,0,0},{800,0,0}},800,400,N,E));
    TestEqual(TEXT("Two spans"),N,2);
    TestFalse(TEXT("Reject curve even if endpoints valid"),FHOEBridgeKitMath::ValidateStraightSamples({{0,0,0},{400,20,0},{800,0,0}},800,400,N,E));
    TestFalse(TEXT("Reject vertical deviation"),FHOEBridgeKitMath::ValidateStraightSamples({{0,0,0},{400,0,3},{800,0,0}},800,400,N,E));
    TestFalse(TEXT("Reject unequal chord length"),FHOEBridgeKitMath::ValidateStraightSamples({{0,0,0},{400,0,0},{800,0,0}},810,400,N,E));
    TestFalse(TEXT("Reject backtrack"),FHOEBridgeKitMath::ValidateStraightSamples({{0,0,0},{500,0,0},{300,0,0},{800,0,0}},800,400,N,E));
    return true;
}
#endif