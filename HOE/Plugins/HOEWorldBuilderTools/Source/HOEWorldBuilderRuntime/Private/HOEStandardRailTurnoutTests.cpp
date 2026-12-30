#include "HOEStandardRailTurnout.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOEStandardMeasuredTurnoutTest,"HOE.Forgebox.StandardRail.MeasuredTurnout",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOEStandardMeasuredTurnoutTest::RunTest(const FString& Parameters)
{
    using G=FHOEStandardTurnoutGeometry;
    FHOERailGraphData Graph;FString E;
    const FTransform Frame(FRotator::ZeroRotator,FVector(0,0,28));
    FHOERailSegment Stem;Stem.Id=TEXT("Stem");Stem.StartNode=TEXT("West");Stem.EndNode=TEXT("Switch");
    for(int32 I=0;I<2;++I){auto& P=Stem.Samples.AddDefaulted_GetRef();P.DistanceCm=I*10000.;P.Position=FVector(-10000.+I*10000.,0,28);}
    Graph.Segments.Add(Stem);
    for(int32 B=0;B<2;++B)
    {
        FHOERailSegment Edge;Edge.Id=B?TEXT("Siding"):TEXT("Main");Edge.StartNode=TEXT("Switch");Edge.EndNode=B?TEXT("SidingEnd"):TEXT("MainEnd");
        G::AddMeasuredPrefix(Edge,Frame,B!=0);const auto Last=Edge.Samples.Last();auto& P=Edge.Samples.AddDefaulted_GetRef();P.DistanceCm=Last.DistanceCm+10000.;P.Position=Last.Position+Last.Rotation.Vector()*10000.;P.Rotation=Last.Rotation;Graph.Segments.Add(Edge);
    }
    auto& J=Graph.Junctions.AddDefaulted_GetRef();J.Node=TEXT("Switch");J.Stem=TEXT("Stem");J.Branches={FName(TEXT("Main")),FName(TEXT("Siding"))};J.InitialBranch=TEXT("Main");J.bRequiresActuator=true;J.bStandardMeasuredTurnout=true;J.ProtectionDistanceCm=G::ProtectionCm;
    TestTrue(TEXT("Measured three-edge topology"),Graph.Validate(E));TestTrue(TEXT("Exact 150m/10-degree turnout prefix"),G::ValidateJunction(Graph,J,E));
    const FVector Exit=G::LocalPose(true,G::Length(true)).GetLocation();
    TestTrue(TEXT("Art terminal coordinates"),Exit.Equals(FVector(2604.722665,227.8837048,0),.005));
    J.bStandardMeasuredTurnout=false;TestFalse(TEXT("Implicit standard junction refused"),G::ValidateJunction(Graph,J,E));J.bStandardMeasuredTurnout=true;
    auto& Bad=Graph.Segments[2].Samples[20];Bad.Position.Y+=20.;TestFalse(TEXT("Forged branch deformation rejected"),G::ValidateJunction(Graph,J,E));Bad.Position.Y-=20.;
    TArray<FHOERailSwitchState> States;Graph.MakeInitialStates(States);
    States[0].bActuatorUnavailable=true;FHOERailCursor Missing;Missing.SegmentId=Stem.Id;Missing.DistanceCm=6000.;float MissTravel=0;
    TestTrue(TEXT("Missing measured actuator locks routes"),Graph.Advance(States,Missing,2000.,MissTravel)==EHOERailAdvanceResult::SwitchBlocked);
    TestFalse(TEXT("Missing actuator cannot start throw"),Graph.TryBeginSwitchTransition(States,J.Node,J.Branches[1],1.,2.));States[0].bActuatorUnavailable=false;
    TestFalse(TEXT("Direct software switch refused"),Graph.TrySetSwitch(States,J.Node,J.Branches[1]));
    FHOERailCursor C;C.SegmentId=Stem.Id;C.DistanceCm=6000.;C.bForward=true;float Travel=0;
    TestTrue(TEXT("Begin animated throw"),Graph.TryBeginSwitchTransition(States,J.Node,J.Branches[1],5.,2.));
    TestTrue(TEXT("Approach is blocked before moving switch"),Graph.Advance(States,C,2000.,Travel)==EHOERailAdvanceResult::SwitchBlocked&&FMath::IsNearlyEqual(Travel,500.f,.1f));
    TestFalse(TEXT("Incomplete throw cannot lock"),Graph.TryCompleteSwitchTransition(States,J.Node,6.));
    TestTrue(TEXT("Complete animated throw"),Graph.TryCompleteSwitchTransition(States,J.Node,7.));
    TestTrue(TEXT("Train follows selected standard diverging edge"),Graph.Advance(States,C,6000.,Travel)==EHOERailAdvanceResult::Advanced&&C.SegmentId==FName(TEXT("Siding")));
    States[0].OccupiedConsists=1;TestFalse(TEXT("Cannot move beneath occupied consist"),Graph.TryBeginSwitchTransition(States,J.Node,J.Branches[0],8.,2.));States[0].OccupiedConsists=0;
    C.bForward=false;TestTrue(TEXT("Reverse through selected diverging edge"),Graph.Advance(States,C,4000.,Travel)==EHOERailAdvanceResult::Advanced&&C.SegmentId==Stem.Id);
    TestTrue(TEXT("Return to main when clear"),Graph.TryBeginSwitchTransition(States,J.Node,J.Branches[0],9.,2.)&&Graph.TryCompleteSwitchTransition(States,J.Node,11.));
    C.bForward=true;TestTrue(TEXT("Train follows main after throw back"),Graph.Advance(States,C,6000.,Travel)==EHOERailAdvanceResult::Advanced&&C.SegmentId==FName(TEXT("Main")));
    return true;
}
#endif