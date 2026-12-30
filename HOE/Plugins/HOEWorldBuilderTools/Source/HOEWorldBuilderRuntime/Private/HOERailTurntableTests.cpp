#if WITH_DEV_AUTOMATION_TESTS
#include "HOERailTurntablePrototype.h"
#include "HOERailVehiclePrototype.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOETurntableStateTest,"HOE.Forgebox.RailGraph.TurntableState",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOETurntableStateTest::RunTest(const FString& Parameters)
{
    FHOETurntableState S;
    TestFalse(TEXT("Same index"),S.Begin(0,0.,1.5f,4.f,1.5f));
    TestFalse(TEXT("Bad index"),S.Begin(4,0.,1.5f,4.f,1.5f));
    TestTrue(TEXT("Begin 90 degree turn"),S.Begin(1,10.,2.f,4.f,2.f));
    TestFalse(TEXT("Second request while active"),S.Begin(2,10.,2.f,4.f,2.f));
    auto P=S.PoseAt(10.5);
    TestTrue(TEXT("Stop raises before pin retracts"),P.BarrierAlpha>0.f && P.UnlockAlpha==0.f && P.AngleDegrees==0.f);
    P=S.PoseAt(11.5);
    TestTrue(TEXT("Pin withdraws once stop raised"),P.BarrierAlpha==1.f&&P.UnlockAlpha>0.f&&P.AngleDegrees==0.f);
    P=S.PoseAt(14.);
    TestTrue(TEXT("Mid rotation both interlocks engaged"),FMath::IsNearlyEqual(P.AngleDegrees,-45.f)&&P.UnlockAlpha==1.f&&P.BarrierAlpha==1.f);
    TestEqual(TEXT("Committed route unchanged"),S.CommittedIndex,0);
    P=S.PoseAt(16.5);
    TestTrue(TEXT("Pin seats before stop lowers"),P.AngleDegrees==-90.f&&P.UnlockAlpha<1.f&&P.BarrierAlpha==1.f);
    TestFalse(TEXT("No early commit"),S.Commit(17.999));
    TestTrue(TEXT("Commit at full mechanical cycle"),S.Commit(18.));
    TestEqual(TEXT("Index 1"),S.CommittedIndex,1);
    P=S.PoseAt(18.);
    TestTrue(TEXT("Locked/stop lowered"),P.AngleDegrees==-90.f&&P.UnlockAlpha==0.f&&P.BarrierAlpha==0.f);
    TestTrue(TEXT("180 turn"),S.Begin(3,20.,1.f,4.f,1.f));
    TestEqual(TEXT("180 duration"),S.TurnSeconds,8.f);
    TestTrue(TEXT("Commit index 3"),S.Commit(30.));
    TestTrue(TEXT("Shortest wrap 3->0"),S.Begin(0,31.,1.f,4.f,1.f));
    TestEqual(TEXT("Shortest wrap duration"),S.TurnSeconds,4.f);
    TestTrue(TEXT("Commit wrapped index"),S.Commit(37.));
    TestEqual(TEXT("Index 0"),S.CommittedIndex,0);
    TestTrue(TEXT("360 angle equivalent"),FMath::IsNearlyZero(FMath::Fmod(S.CommittedAngleDegrees,360.f)));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOETurntableGateTest,"HOE.Forgebox.RailGraph.TurntableGate",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOETurntableGateTest::RunTest(const FString& Parameters)
{
    FHOERailGraphData G;
    auto Segment=[&](FName Id,FName Start,FName End,float X0,float X1)
    {
        auto& S=G.Segments.AddDefaulted_GetRef();S.Id=Id;S.StartNode=Start;S.EndNode=End;
        auto& A=S.Samples.AddDefaulted_GetRef();A.Position=FVector(X0,0,15.5);
        auto& B=S.Samples.AddDefaulted_GetRef();B.Position=FVector(X1,0,15.5);B.DistanceCm=X1-X0;
    };
    Segment(TEXT("Approach"),TEXT("A"),TEXT("Gate"),0.f,2000.f);Segment(TEXT("Deck"),TEXT("Gate"),TEXT("B"),2000.f,2646.f);
    auto& Gate=G.Gates.AddDefaulted_GetRef();Gate.Node=TEXT("Gate");Gate.ProtectionDistanceCm=100.f;
    FString Error;TestTrue(TEXT("Two connected ends gate"),G.Validate(Error));
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    G.MakeInitialGateStates(Gates);
    FHOERailCursor C;C.SegmentId=TEXT("Approach");float Consumed=0.f;
    TestTrue(TEXT("Absent gate state fails closed"),G.Advance(Switches,C,2200.f,Consumed)==EHOERailAdvanceResult::SwitchBlocked);
    TestEqual(TEXT("Guard stop"),C.DistanceCm,1900.f);
    C.DistanceCm=0.f;
    TestTrue(TEXT("Initial gate closed"),G.Advance(Switches,C,2200.f,Consumed,Gates)==EHOERailAdvanceResult::SwitchBlocked);
    Gates[0].bBlocked=false;
    TestTrue(TEXT("Aligned gate allows approach"),G.Advance(Switches,C,300.f,Consumed,Gates)==EHOERailAdvanceResult::Advanced);
    TestTrue(TEXT("Reached deck"),C.SegmentId==FName(TEXT("Deck")));
    Gates[0].bBlocked=true;C.bForward=false;
    TestTrue(TEXT("Gate blocks deck exit"),G.Advance(Switches,C,350.f,Consumed,Gates)==EHOERailAdvanceResult::SwitchBlocked);
    TestEqual(TEXT("Deck guard"),C.DistanceCm,100.f);
    FHOERailMotionState M;M.bReady=true;M.Cursor.SegmentId=TEXT("Approach");
    FHOERailDriveSettings Config;
    for(int32 I=0;I<800;++I)M.Step(G,Switches,Config,1.f,false,1.f/30.f,Gates);
    TestTrue(TEXT("Drive anticipates closed gate"),M.SpeedCmS<KINDA_SMALL_NUMBER&&FMath::IsNearlyEqual(M.Cursor.DistanceCm,1670.f,.1f));
    M.bTurntableHeld=true;M.HeldTransform=FTransform(FRotator(0,90,0),FVector(123,456,15.5));
    const auto Before=M.Cursor;const double Phase=M.SignedTravelCm;
    M.Step(G,Switches,Config,1.f,false,.1f,Gates);
    TestTrue(TEXT("Held vehicle does not advance"),Before.DistanceCm==M.Cursor.DistanceCm&&Phase==M.SignedTravelCm);
    TestTrue(TEXT("Held transform overrides path"),M.VehicleTransform(G).Equals(M.HeldTransform));
    return true;
}
#endif