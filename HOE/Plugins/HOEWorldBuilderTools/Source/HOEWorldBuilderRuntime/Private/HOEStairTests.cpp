#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOEStairActor.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEStairPlanTest,"HOE.Forgebox.Stair.MultiFlightPlan",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEStairPlanTest::RunTest(const FString& Parameters)
{
    FHOEStairPlan P;FString E;
    TestTrue(TEXT("Two flights and intermediate landing"),FHOEStairMath::Plan({1100,0,340},17,100,12,250,P,E));
    TestEqual(TEXT("20 risers"),P.Steps,20);TestEqual(TEXT("2 flights"),P.Flights,2);
    TestEqual(TEXT("23 tiles"),P.Tiles.Num(),23);TestEqual(TEXT("Exact riser"),P.Riser,17.f);TestEqual(TEXT("Exact tread"),P.Tread,40.f);
    TestEqual(TEXT("Bottom"),FHOEStairMath::HeightAt(P,50),0.f);TestEqual(TEXT("Middle landing"),FHOEStairMath::HeightAt(P,550),170.f);
    TestEqual(TEXT("Upper landing"),FHOEStairMath::HeightAt(P,1050),340.f);
    TestTrue(TEXT("Exact last endpoint"),FMath::IsNearlyEqual(P.Tiles.Last().Start+P.Tiles.Last().Length,1100.f,.001f));
    TestFalse(TEXT("Reject steep inadequate tread"),FHOEStairMath::Plan({500,0,340},17,100,12,250,P,E));
    TestFalse(TEXT("Reject inverted"),FHOEStairMath::Plan({1100,0,-340},17,100,12,250,P,E));
    TestFalse(TEXT("Reject nonstraight local Y"),FHOEStairMath::Plan({1100,10,340},17,100,12,250,P,E));
    TestTrue(TEXT("Single landing flight"),FHOEStairMath::Plan({600,0,170},17,100,12,180,P,E));
    TestEqual(TEXT("One flight"),P.Flights,1);TestEqual(TEXT("10 risers"),P.Steps,10);
    return true;
}
#endif
