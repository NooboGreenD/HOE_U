#if WITH_DEV_AUTOMATION_TESTS
#include "HOERailWagonPrototype.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEConsistChordTest,"HOE.Forgebox.RailGraph.ConsistChord",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEConsistChordTest::RunTest(const FString& Parameters)
{
    FHOERailGraphData G;
    auto Add=[&](const TCHAR* Id,const TCHAR* A,const TCHAR* B,FVector P,FVector Q)
    {
        auto& S=G.Segments.AddDefaulted_GetRef();S.Id=Id;S.StartNode=A;S.EndNode=B;
        auto& X=S.Samples.AddDefaulted_GetRef();X.Position=P;X.Rotation=(Q-P).Rotation();
        auto& Y=S.Samples.AddDefaulted_GetRef();Y.Position=Q;Y.DistanceCm=FVector::Dist(P,Q);Y.Rotation=(Q-P).Rotation();
    };
    Add(TEXT("Stem"),TEXT("A"),TEXT("J"),FVector(0,0,15.5),FVector(3000,0,15.5));
    Add(TEXT("Straight"),TEXT("J"),TEXT("B"),FVector(3000,0,15.5),FVector(6000,0,15.5));
    Add(TEXT("Branch"),TEXT("J"),TEXT("C"),FVector(3000,0,15.5),FVector(6000,300,15.5));
    auto& J=G.Junctions.AddDefaulted_GetRef();J.Node=TEXT("J");J.Stem=TEXT("Stem");
    J.Branches={FName(TEXT("Straight")),FName(TEXT("Branch"))};J.InitialBranch=TEXT("Branch");
    FString Error;TestTrue(TEXT("Graph valid"),G.Validate(Error));TArray<FHOERailSwitchState> Switches;G.MakeInitialStates(Switches);
    TArray<FHOERailGateState> Gates;
    FHOERailCursor Lead;Lead.SegmentId=TEXT("Branch");Lead.DistanceCm=250.f;Lead.bForward=true;
    FHOERailWagonPlacement P;
    TestTrue(TEXT("Trailing wagon crosses selected switch"),FHOERailConsistMath::Place(G,Switches,Gates,Lead,false,300.f,80.f,80.f,P));
    TestEqual(TEXT("Center on stem"),P.Center.SegmentId,FName(TEXT("Stem")));
    TestEqual(TEXT("Front axle on selected branch"),P.FrontAxle.SegmentId,FName(TEXT("Branch")));
    TestEqual(TEXT("Rear axle on stem"),P.RearAxle.SegmentId,FName(TEXT("Stem")));
    const FVector F=G.Sample(P.FrontAxle).GetLocation(),R=G.Sample(P.RearAxle).GetLocation();
    TestTrue(TEXT("Chord center"),P.WorldPose.GetLocation().Equals((F+R)*.5,.001));
    TestTrue(TEXT("Chord heading"),P.WorldPose.GetRotation().GetForwardVector().Equals((F-R).GetSafeNormal(),.001));
    FHOERailWagonPlacement Reverse;Lead.bForward=false;
    TestTrue(TEXT("Reverse keeps formation behind locomotive"),FHOERailConsistMath::Place(G,Switches,Gates,Lead,true,300.f,80.f,80.f,Reverse));
    TestTrue(TEXT("Reversal does not flip wagon pose"),Reverse.WorldPose.Equals(P.WorldPose,.001));
    TestTrue(TEXT("Switch other path"),G.TrySetSwitch(Switches,TEXT("J"),TEXT("Straight")));
    TestFalse(TEXT("Unselected branch not reconstructed"),FHOERailConsistMath::Place(G,Switches,Gates,Lead,true,300.f,80.f,80.f,Reverse));
    Lead.SegmentId=TEXT("Stem");Lead.DistanceCm=100.f;Lead.bForward=true;
    TestFalse(TEXT("Insufficient trailing route"),FHOERailConsistMath::Place(G,Switches,Gates,Lead,false,300.f,80.f,80.f,Reverse));
    return true;
}
#endif