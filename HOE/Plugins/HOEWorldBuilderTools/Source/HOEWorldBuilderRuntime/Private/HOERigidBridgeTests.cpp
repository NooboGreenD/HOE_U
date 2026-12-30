#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOERigidBridgeActor.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERigidBridgePlanTest,"HOE.Forgebox.Bridge.RigidSpanPlan",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERigidBridgePlanTest::RunTest(const FString& Parameters)
{
    FHOERigidBridgePlan P;FString E;
    TestTrue(TEXT("18m three equal spans"),FHOERigidBridgeMath::Plan({1800,0,0},600,400,400,P,E));
    TestEqual(TEXT("Count"),P.SpanCount,3);TestEqual(TEXT("Exact pitch"),P.SpanHorizontalCm,600.f);TestEqual(TEXT("Foundation datum"),P.FoundationZ,-400.f);
    TestTrue(TEXT("Tiny distance drift no extra span"),FHOERigidBridgeMath::Plan({1800.02,0,0},600,400,400,P,E));
    TestEqual(TEXT("Still three"),P.SpanCount,3);
    TestTrue(TEXT("Graded bridge"),FHOERigidBridgeMath::Plan({2400,0,96},600,400,400,P,E));
    TestEqual(TEXT("Grade 4 percent"),P.GradePercent,4.f);TestEqual(TEXT("Count4"),P.SpanCount,4);
    TestTrue(TEXT("Slope arc length matches"),FMath::IsNearlyEqual(P.SpanSlopedCm,FMath::Sqrt(600.f*600+24.f*24),.001f));
    TestFalse(TEXT("Reject steep grade"),FHOERigidBridgeMath::Plan({900,0,100},600,400,400,P,E));
    TestFalse(TEXT("Reject nonstraight local Y"),FHOERigidBridgeMath::Plan({1800,5,0},600,400,400,P,E));
    TestFalse(TEXT("Reject trivial span"),FHOERigidBridgeMath::Plan({100,0,0},600,400,400,P,E));
    TestFalse(TEXT("Reject oversized bridge"),FHOERigidBridgeMath::Plan({13000,0,0},600,400,400,P,E));
    return true;
}
#endif
