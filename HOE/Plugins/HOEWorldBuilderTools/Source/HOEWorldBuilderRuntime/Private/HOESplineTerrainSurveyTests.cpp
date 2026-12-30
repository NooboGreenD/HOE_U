#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOEWorldSplineActor.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOESplineTerrainSurveyTest,"HOE.Forgebox.Spline.TerrainSurvey",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOESplineTerrainSurveyTest::RunTest(const FString& Parameters)
{
    int32 N=0;TestTrue(TEXT("Even bounded sampling"),FHOESplineTerrainMath::CountIntervals(600.03,200,N));TestEqual(TEXT("Three intervals"),N,3);
    TestFalse(TEXT("Reject oversized survey"),FHOESplineTerrainMath::CountIntervals(10000000.,25,N));
    float G=0;TestTrue(TEXT("Grade XY"),FHOESplineTerrainMath::Grade({0,0,0},{300,400,50},G));TestEqual(TEXT("Ten percent"),G,10.f);
    TestFalse(TEXT("Vertical undefined"),FHOESplineTerrainMath::Grade({0,0,0},{0,0,1},G));
    FHOESplineTerrainSurvey S;S.Stations.SetNum(5);
    for(int32 I=0;I<5;++I){auto& A=S.Stations[I];A.DistanceCm=I*100.f;A.RoutePosition=FVector(I*100.f,0,I*10.f);A.bHasLandscape=I!=4;}
    S.Stations[1].ClearanceCm=-150;S.Stations[2].ClearanceCm=200;S.Stations[3].ClearanceCm=250;
    FHOESplineTerrainMath::Summarize(S,8,100);
    TestEqual(TEXT("Missing not flat ground"),S.MissingSamples,1);TestEqual(TEXT("Maximum cut"),S.MaxCutCm,150.f);TestEqual(TEXT("Maximum fill"),S.MaxFillCm,250.f);
    TestEqual(TEXT("Grade abs"),S.MaxAbsGradePercent,10.f);TestEqual(TEXT("Cut + grade"),S.Stations[1].IssueMask,5);
    TestEqual(TEXT("Fill + grade"),S.Stations[2].IssueMask,6);TestEqual(TEXT("Missing + grade"),S.Stations[4].IssueMask,12);
    TestEqual(TEXT("Adjacent flags merge"),S.Issues.Num(),3);TestEqual(TEXT("Merged start"),S.Issues[1].StartCm,100.f);TestEqual(TEXT("Merged end"),S.Issues[1].EndCm,300.f);
    return true;
}
#endif