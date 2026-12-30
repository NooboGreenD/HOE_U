#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOERailRouteNetwork.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERailGraphTest,"HOE.Forgebox.RailGraph.Turnout",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERailGraphTest::RunTest(const FString& Parameters)
{
    FHOERailGraphData G;
    auto Add=[&](const TCHAR* Id,const TCHAR* A,const TCHAR* B,FVector P,FVector Q)
    {
        auto& S=G.Segments.AddDefaulted_GetRef();S.Id=Id;S.StartNode=A;S.EndNode=B;
        auto& X=S.Samples.AddDefaulted_GetRef();X.Position=P;X.Rotation=(Q-P).Rotation();
        auto& Y=S.Samples.AddDefaulted_GetRef();Y.Position=Q;Y.DistanceCm=FVector::Dist(P,Q);Y.Rotation=(Q-P).Rotation();
    };
    Add(TEXT("Stem"),TEXT("A"),TEXT("J"),FVector(0,0,0),FVector(1000,0,0));
    Add(TEXT("Straight"),TEXT("J"),TEXT("B"),FVector(1000,0,0),FVector(2000,0,0));
    Add(TEXT("Branch"),TEXT("J"),TEXT("C"),FVector(1000,0,0),FVector(2000,250,0));
    auto& J=G.Junctions.AddDefaulted_GetRef();J.Node=TEXT("J");J.Stem=TEXT("Stem");J.Branches={FName(TEXT("Straight")),FName(TEXT("Branch"))};J.InitialBranch=TEXT("Straight");
    FString Err;TestTrue(TEXT("Valid graph"),G.Validate(Err));TArray<FHOERailSwitchState> States;G.MakeInitialStates(States);
    FHOERailCursor C;C.SegmentId=TEXT("Stem");float Done=0;
    TestTrue(TEXT("Advance through straight"),G.Advance(States,C,1200,Done)==EHOERailAdvanceResult::Advanced);
    TestEqual(TEXT("Correct branch"),C.SegmentId,FName(TEXT("Straight")));TestEqual(TEXT("Distance"),C.DistanceCm,200.f);
    TestTrue(TEXT("Set alternate switch"),G.TrySetSwitch(States,TEXT("J"),TEXT("Branch")));
    C.SegmentId=TEXT("Stem");C.DistanceCm=0;C.bForward=true;
    TestTrue(TEXT("Advance through curve"),G.Advance(States,C,1200,Done)==EHOERailAdvanceResult::Advanced);TestEqual(TEXT("Correct alternate"),C.SegmentId,FName(TEXT("Branch")));
    States[0].OccupiedConsists=1;TestFalse(TEXT("Occupied turnout refuses change"),G.TrySetSwitch(States,TEXT("J"),TEXT("Straight")));
    C.SegmentId=TEXT("Straight");C.DistanceCm=200;C.bForward=false;
    TestTrue(TEXT("Unselected trailing route is blocked"),G.Advance(States,C,300,Done)==EHOERailAdvanceResult::SwitchBlocked);TestEqual(TEXT("Stop at node"),C.DistanceCm,0.f);
    C.SegmentId=TEXT("Branch");C.DistanceCm=200;C.bForward=false;
    TestTrue(TEXT("Selected branch can return"),G.Advance(States,C,300,Done)==EHOERailAdvanceResult::Advanced);TestEqual(TEXT("Back to stem"),C.SegmentId,FName(TEXT("Stem")));TestEqual(TEXT("Reverse distance"),C.DistanceCm,900.f);
    // Authored mechanism: commit only after elapsed throw, guard protects both approaches.
    States[0].OccupiedConsists=0;J.bRequiresActuator=true;J.ProtectionDistanceCm=250.f;
    TestFalse(TEXT("Physical switch refuses immediate change"),G.TrySetSwitch(States,TEXT("J"),TEXT("Straight")));
    TestTrue(TEXT("Begin physical throw"),G.TryBeginSwitchTransition(States,TEXT("J"),TEXT("Straight"),10.,2.f));
    TestEqual(TEXT("Old route remains selected"),States[0].SelectedBranch,FName(TEXT("Branch")));
    TestEqual(TEXT("Target is pending"),States[0].PendingBranch,FName(TEXT("Straight")));
    TestFalse(TEXT("No second command while moving"),G.TryBeginSwitchTransition(States,TEXT("J"),TEXT("Straight"),11.,2.f));
    TestFalse(TEXT("Cannot commit early"),G.TryCompleteSwitchTransition(States,TEXT("J"),11.99));
    for(FName Segment:{FName(TEXT("Stem")),FName(TEXT("Straight")),FName(TEXT("Branch"))})
    {
        C.SegmentId=Segment;C.bForward=Segment==FName(TEXT("Stem"));C.DistanceCm=C.bForward?0.f:G.FindSegment(Segment)->Length();
        const float Length=G.FindSegment(Segment)->Length();
        TestTrue(TEXT("Every approach blocked while moving"),G.Advance(States,C,Length+100,Done)==EHOERailAdvanceResult::SwitchBlocked);
        TestTrue(TEXT("Stops at outer guard"),FMath::IsNearlyEqual(Done,Length-250.f,.01f));
    }
    States[0].OccupiedConsists=1;TestFalse(TEXT("Occupied during throw cannot commit"),G.TryCompleteSwitchTransition(States,TEXT("J"),12.));
    States[0].OccupiedConsists=0;TestTrue(TEXT("Commit at full throw"),G.TryCompleteSwitchTransition(States,TEXT("J"),12.));
    TestFalse(TEXT("Transition cleared"),States[0].bSwitchMoving);
    TestEqual(TEXT("Committed straight"),States[0].SelectedBranch,FName(TEXT("Straight")));
    C.SegmentId=TEXT("Branch");C.DistanceCm=600;C.bForward=false;
    TestTrue(TEXT("Unselected return cannot reach physical points"),G.Advance(States,C,700,Done)==EHOERailAdvanceResult::SwitchBlocked);
    TestEqual(TEXT("Blocked reverse guard"),C.DistanceCm,250.f);
    C.SegmentId=TEXT("Stem");C.DistanceCm=0;C.bForward=true;
    TestTrue(TEXT("Committed route traversable"),G.Advance(States,C,1200,Done)==EHOERailAdvanceResult::Advanced);
    TestEqual(TEXT("Committed stem to straight"),C.SegmentId,FName(TEXT("Straight")));
    States[0].OccupiedConsists=1;TestFalse(TEXT("Occupied prevents physical throw"),G.TryBeginSwitchTransition(States,TEXT("J"),TEXT("Branch"),13.,2.f));
    G.Segments[1].Samples[0].Position.Y+=5;TestFalse(TEXT("Reject broken seam"),G.Validate(Err));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERailAppendTest,"HOE.Forgebox.RailGraph.AppendTerminal",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERailAppendTest::RunTest(const FString& Parameters)
{
    auto Segment=[](const TCHAR* Id,const TCHAR* A,const TCHAR* B,FVector P,FVector Q)
    {
        FHOERailSegment S;S.Id=Id;S.StartNode=A;S.EndNode=B;
        auto& X=S.Samples.AddDefaulted_GetRef();X.Position=P;X.Rotation=(Q-P).Rotation();
        auto& Y=S.Samples.AddDefaulted_GetRef();Y.Position=Q;Y.DistanceCm=FVector::Dist(P,Q);Y.Rotation=(Q-P).Rotation();return S;
    };
    FHOERailGraphData G;
    G.Segments.Add(Segment(TEXT("Stem"),TEXT("A"),TEXT("J"),{0,0,0},{1000,0,0}));
    G.Segments.Add(Segment(TEXT("Straight"),TEXT("J"),TEXT("B"),{1000,0,0},{2000,0,0}));
    G.Segments.Add(Segment(TEXT("Branch"),TEXT("J"),TEXT("C"),{1000,0,0},{2000,250,0}));
    auto& J=G.Junctions.AddDefaulted_GetRef();J.Node=TEXT("J");J.Stem=TEXT("Stem");J.Branches={FName(TEXT("Straight")),FName(TEXT("Branch"))};J.InitialBranch=TEXT("Straight");J.bRequiresActuator=true;
    FString Err;
    auto Extend=Segment(TEXT("Extension"),TEXT("ignored"),TEXT("ignored"),{3000,0,0},{2000,0,0});
    TestTrue(TEXT("Reversed oriented terminal extension"),G.TryAppendOpenSegment(Extend,Err));
    if(!G.FindSegment(TEXT("Extension")))return false;
    TestEqual(TEXT("Existing terminal stable"),G.FindSegment(TEXT("Straight"))->EndNode,FName(TEXT("B")));
    TestEqual(TEXT("New reversed endpoint joins existing terminal"),G.FindSegment(TEXT("Extension"))->EndNode,FName(TEXT("B")));
    TestTrue(TEXT("Existing actuator preserved"),G.Junctions[0].bRequiresActuator);
    TArray<FHOERailSwitchState> States;G.MakeInitialStates(States);
    FHOERailCursor C;C.SegmentId=TEXT("Stem");float Done=0;
    TestTrue(TEXT("Forward through existing turnout into reverse-oriented extension"),G.Advance(States,C,2500,Done)==EHOERailAdvanceResult::Advanced);
    TestEqual(TEXT("Connected segment"),C.SegmentId,FName(TEXT("Extension")));TestFalse(TEXT("New direction is reversed"),C.bForward);
    TestEqual(TEXT("Extension coordinate"),C.DistanceCm,500.f);
    C.bForward=true;TestTrue(TEXT("Reverse back through existing turnout"),G.Advance(States,C,2200,Done)==EHOERailAdvanceResult::Advanced);
    TestEqual(TEXT("Returns to stem"),C.SegmentId,FName(TEXT("Stem")));TestEqual(TEXT("Return coordinate"),C.DistanceCm,300.f);
    TestFalse(TEXT("Duplicate ID refused"),G.TryAppendOpenSegment(Extend,Err));
    TestFalse(TEXT("Disconnected path refused"),G.TryAppendOpenSegment(Segment(TEXT("Far"),TEXT("X"),TEXT("Y"),{5000,0,0},{6000,0,0}),Err));
    TestFalse(TEXT("Occupied degree-two terminal refused"),G.TryAppendOpenSegment(Segment(TEXT("Cross"),TEXT("X"),TEXT("Y"),{2000,0,0},{2500,0,0}),Err));
    TestFalse(TEXT("Wrong tangent refused"),G.TryAppendOpenSegment(Segment(TEXT("Sharp"),TEXT("X"),TEXT("Y"),{3000,0,0},{3000,1000,0}),Err));
    TestFalse(TEXT("Backtracking overlap refused"),G.TryAppendOpenSegment(Segment(TEXT("Back"),TEXT("X"),TEXT("Y"),{3000,0,0},{2500,0,0}),Err));
    TestFalse(TEXT("Existing switch cannot be bypassed"),G.TryAppendOpenSegment(Segment(TEXT("Switch"),TEXT("X"),TEXT("Y"),{1000,0,0},{1000,-1000,0}),Err));
    TestEqual(TEXT("No failed mutation"),G.Segments.Num(),4);
    TestTrue(TEXT("Graph remains valid"),G.Validate(Err));
    return true;
}


IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERailAttachTest,"HOE.Forgebox.RailGraph.AttachAssembly",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERailAttachTest::RunTest(const FString& Parameters)
{
    auto Seg=[](const TCHAR* Id,const TCHAR* A,const TCHAR* B,FVector P,FVector Q)
    {
        FHOERailSegment S;S.Id=Id;S.StartNode=A;S.EndNode=B;
        auto& X=S.Samples.AddDefaulted_GetRef();X.Position=P;X.Rotation=(Q-P).Rotation();
        auto& Y=S.Samples.AddDefaulted_GetRef();Y.Position=Q;Y.DistanceCm=FVector::Dist(P,Q);Y.Rotation=(Q-P).Rotation();return S;
    };
    FHOERailGraphData Base,Source;
    Base.Segments.Add(Seg(TEXT("Main"),TEXT("N_0000"),TEXT("N_0001"),{0,0,0},{1000,0,0}));
    // Deliberately duplicate node names between independently baked graphs.
    Source.Segments.Add(Seg(TEXT("Stem"),TEXT("N_0000"),TEXT("N_0001"),{1000,0,0},{2000,0,0}));
    Source.Segments.Add(Seg(TEXT("Straight"),TEXT("N_0001"),TEXT("N_0002"),{2000,0,0},{3000,0,0}));
    Source.Segments.Add(Seg(TEXT("Branch"),TEXT("N_0001"),TEXT("N_0003"),{2000,0,0},{3000,250,0}));
    Source.Segments.Add(Seg(TEXT("Deck"),TEXT("N_0002"),TEXT("N_0004"),{3000,0,0},{3600,0,0}));
    auto& J=Source.Junctions.AddDefaulted_GetRef();J.Node=TEXT("N_0001");J.Stem=TEXT("Stem");J.Branches={FName(TEXT("Straight")),FName(TEXT("Branch"))};J.InitialBranch=TEXT("Straight");J.bRequiresActuator=true;
    auto& Gate=Source.Gates.AddDefaulted_GetRef();Gate.Node=TEXT("N_0002");Gate.ProtectionDistanceCm=100.f;
    FHOERailGraphData Bad=Source;Bad.Segments[0].Samples[0].Rotation=FRotator(0,90,0);
    TMap<FName,FName> Remap;FString Error;
    TestFalse(TEXT("Misaligned assembly cannot attach"),Base.TryAttachGraph(Bad,Remap,Error));
    TestEqual(TEXT("No failed mutation"),Base.Segments.Num(),1);TestEqual(TEXT("No failed mapping"),Remap.Num(),0);
    TestTrue(TEXT("New assembly attaches"),Base.TryAttachGraph(Source,Remap,Error));
    if(Remap.Num()!=5||Base.Segments.Num()!=5)return false;
    TestEqual(TEXT("Old terminal preserved"),Base.FindSegment(TEXT("Main"))->EndNode,FName(TEXT("N_0001")));
    TestEqual(TEXT("Source starting terminal mapped to existing one"),Remap.FindChecked(TEXT("N_0000")),FName(TEXT("N_0001")));
    TestTrue(TEXT("Colliding source junction assigned distinct name"),Remap.FindChecked(TEXT("N_0001"))!=FName(TEXT("N_0001")));
    TestEqual(TEXT("Original source unchanged"),Source.Junctions[0].Node,FName(TEXT("N_0001")));
    TestTrue(TEXT("Remapped actuator intact"),Base.FindJunction(Remap.FindChecked(TEXT("N_0001")))->bRequiresActuator);
    TestTrue(TEXT("Remapped gate present"),Base.FindGate(Remap.FindChecked(TEXT("N_0002")))!=nullptr);
    TArray<FHOERailSwitchState> S;Base.MakeInitialStates(S);TArray<FHOERailGateState> Gates;Base.MakeInitialGateStates(Gates);
    FHOERailCursor C;C.SegmentId=TEXT("Main");float Done=0;
    TestTrue(TEXT("Attached track through turnout and closed gate"),Base.Advance(S,C,3500,Done,Gates)==EHOERailAdvanceResult::SwitchBlocked);
    TestEqual(TEXT("Gate protects deck"),C.SegmentId,FName(TEXT("Straight")));TestEqual(TEXT("Gate margin"),C.DistanceCm,900.f);
    Gates[0].bBlocked=false;TestTrue(TEXT("Aligned gate allows deck entry"),Base.Advance(S,C,300,Done,Gates)==EHOERailAdvanceResult::Advanced);
    TestEqual(TEXT("Deck reached"),C.SegmentId,FName(TEXT("Deck")));TestEqual(TEXT("Position"),C.DistanceCm,200.f);
    TestFalse(TEXT("Duplicate assembly rejected"),Base.TryAttachGraph(Source,Remap,Error));
    TestEqual(TEXT("No extra segments"),Base.Segments.Num(),5);TestTrue(TEXT("Still valid"),Base.Validate(Error));
    return true;
}

#endif


