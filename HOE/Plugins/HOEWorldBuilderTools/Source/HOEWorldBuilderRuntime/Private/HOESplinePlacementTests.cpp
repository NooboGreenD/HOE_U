#if WITH_DEV_AUTOMATION_TESTS
#include "HOEWorldSplineActor.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOECenteredRepeatedPlacementTest,
    "HOE.Forgebox.Spline.CenteredRepeated",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FHOECenteredRepeatedPlacementTest::RunTest(const FString& Parameters)
{
    FHOESplineLayer L;
    TestEqual(TEXT("Exact 250m section"), FHOESplineLayer::CountIntervals(25000.,2500.),10.);
    TestEqual(TEXT("Reparam slight positive drift"), FHOESplineLayer::CountIntervals(25000.021484375,2500.),10.);
    TestEqual(TEXT("Reparam slight negative drift"), FHOESplineLayer::CountIntervals(24999.974609375,2500.),10.);
    TestEqual(TEXT("Real overshoot still splits"), FHOESplineLayer::CountIntervals(25000.2,2500.),11.);
    TestEqual(TEXT("Small real section"), FHOESplineLayer::CountIntervals(1.,2500.),1.);
    TestFalse(TEXT("Existing layers default to legacy trace"),L.bLandscapeOnly);
    TestEqual(TEXT("Legacy endpoints retained"), L.RepeatedCount(8, false), 9);
    TestEqual(TEXT("Legacy closed no duplicate"), L.RepeatedCount(8, true), 8);
    TestEqual(TEXT("Legacy starts at zero"), L.RepeatedDistance(400.f, 8, 0), 0.f);
    TestEqual(TEXT("Legacy end"), L.RepeatedDistance(400.f, 8, 8), 400.f);
    L.bCenterRepeatedMeshes = true;
    TestEqual(TEXT("Eight rigid sleepers"), L.RepeatedCount(8, false), 8);
    TestEqual(TEXT("Closed path same count"), L.RepeatedCount(8, true), 8);
    TestEqual(TEXT("First center"), L.RepeatedDistance(400.f, 8, 0), 25.f);
    TestEqual(TEXT("Last center"), L.RepeatedDistance(400.f, 8, 7), 375.f);
    const float SeamGap = 400.f + L.RepeatedDistance(377.f, 8, 0) - L.RepeatedDistance(400.f, 8, 7);
    TestTrue(TEXT("No duplicate at unequal section seam"), SeamGap >= 21.8f && SeamGap <= 50.f);
    TestEqual(TEXT("Single interval midpoint"), L.RepeatedDistance(30.f, 1, 0), 15.f);
    L.bIncludeEnd = false;
    TestEqual(TEXT("Centered unaffected by include-end"), L.RepeatedCount(8, false), 8);
    L.bCenterRepeatedMeshes = false;
    TestEqual(TEXT("Legacy starts only"), L.RepeatedCount(8, false), 8);
    return true;
}
#endif