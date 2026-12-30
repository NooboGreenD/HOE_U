#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HOERailVehiclePrototype.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERailMotionTest,"HOE.Forgebox.RailGraph.Motion",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERailMotionTest::RunTest(const FString& Parameters)
{
    FHOERailGraphData G;
    auto Add=[&](const TCHAR* Id,const TCHAR* A,const TCHAR* B,FVector P,FVector Q)
    {
        auto& S=G.Segments.AddDefaulted_GetRef();S.Id=Id;S.StartNode=A;S.EndNode=B;
        auto& X=S.Samples.AddDefaulted_GetRef();X.Position=P;X.Rotation=(Q-P).Rotation();
        auto& Y=S.Samples.AddDefaulted_GetRef();Y.Position=Q;Y.DistanceCm=FVector::Dist(P,Q);Y.Rotation=(Q-P).Rotation();
    };
    Add(TEXT("Stem"),TEXT("A"),TEXT("J"),FVector(0,0,0),FVector(2000,0,0));
    Add(TEXT("Straight"),TEXT("J"),TEXT("B"),FVector(2000,0,0),FVector(6000,0,0));
    Add(TEXT("Branch"),TEXT("J"),TEXT("C"),FVector(2000,0,0),FVector(6000,500,0));
    auto& J=G.Junctions.AddDefaulted_GetRef();J.Node=TEXT("J");J.Stem=TEXT("Stem");
    J.Branches={FName(TEXT("Straight")),FName(TEXT("Branch"))};J.InitialBranch=TEXT("Straight");
    FString Err;TestTrue(TEXT("Valid motion graph"),G.Validate(Err));
    TArray<FHOERailSwitchState> Switches;G.MakeInitialStates(Switches);
    FHOERailDriveSettings Config;Config.MaxSpeedCmS=300;Config.AccelerationCmS2=100;Config.BrakeCmS2=200;Config.EndpointClearanceCm=0;
    FHOERailMotionState M;M.bReady=true;M.Cursor.SegmentId=TEXT("Stem");M.Cursor.DistanceCm=500;
    auto Run=[&](float Throttle,bool bBrake,int32 Frames)
    {
        for(int32 I=0;I<Frames;++I)M.Step(G,Switches,Config,Throttle,bBrake,.05f);
    };
    Run(1,false,80);
    TestTrue(TEXT("Speed caps at 3m/s"),FMath::IsNearlyEqual(M.SpeedCmS,300.f,.01f));
    TestTrue(TEXT("Power from throttle"),FMath::IsNearlyEqual(M.Power,1.f));
    TestTrue(TEXT("Integrated motion"),FMath::IsNearlyEqual(M.Cursor.DistanceCm,1250.f,.5f));
    Run(0,true,40);TestTrue(TEXT("Brake stops"),M.SpeedCmS<.01f);
    TestEqual(TEXT("Brake power off"),M.Power,0.f);
    const auto Before=M.VehicleTransform(G);
    Run(-1,false,20);const auto After=M.VehicleTransform(G);
    TestTrue(TEXT("Reverse actually reduces route distance"),After.GetLocation().X<Before.GetLocation().X);
    TestTrue(TEXT("Reverse retains locomotive facing"),FVector::DotProduct(Before.GetRotation().GetForwardVector(),After.GetRotation().GetForwardVector())>.999);
    Run(-1,false,400);
    TestTrue(TEXT("Reverse stops at end"),M.LastResult==EHOERailAdvanceResult::EndOfTrack&&M.SpeedCmS==0.f&&M.Cursor.DistanceCm==0.f);
    TestTrue(TEXT("Alternate switch"),G.TrySetSwitch(Switches,TEXT("J"),TEXT("Branch")));
    Run(1,false,220);TestEqual(TEXT("Vehicle takes selected branch"),M.Cursor.SegmentId,FName(TEXT("Branch")));
    Run(1,false,800);TestTrue(TEXT("Stop at far end"),M.LastResult==EHOERailAdvanceResult::EndOfTrack&&M.SpeedCmS==0.f);
    TestTrue(TEXT("Cursor not beyond track"),FMath::IsNearlyEqual(M.Cursor.DistanceCm,G.FindSegment(TEXT("Branch"))->Length(),.01f));
    Config.EndpointClearanceCm=230;
    M=FHOERailMotionState();M.bReady=true;M.Cursor.SegmentId=TEXT("Branch");M.Cursor.DistanceCm=1000;
    Run(1,false,800);
    TestTrue(TEXT("Body stops before route end"),FMath::IsNearlyEqual(M.Cursor.DistanceCm,G.FindSegment(TEXT("Branch"))->Length()-230.f,1.f));
    TestTrue(TEXT("Automatic braking stops"),M.LastResult==EHOERailAdvanceResult::EndOfTrack&&M.SpeedCmS==0.f);
    const double AtStop=M.WheelAngleRadians(47.9f);Run(1,false,100);
    TestTrue(TEXT("Stopped wheels don't spin"),FMath::IsNearlyEqual(M.WheelAngleRadians(47.9f),AtStop));
    M.SignedTravelCm=2.*double(PI)*47.9;
    TestTrue(TEXT("One circumference rotates one full turn"),FMath::IsNearlyZero(FMath::Sin(M.WheelAngleRadians(47.9f)),.0001));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERailDriverNotchTest,"HOE.Forgebox.RailGraph.DriverNotches",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERailDriverNotchTest::RunTest(const FString& Parameters)
{
    const TArray<float> Steps={5,15,30,45};
    TestTrue(TEXT("Four measured speed steps"),AHOERailVehiclePrototype::IsValidDriverSteps(Steps));
    TestFalse(TEXT("Reject unsorted or malformed steps"),AHOERailVehiclePrototype::IsValidDriverSteps({15,5,45}));
    TestTrue(TEXT("45 km/h => 1250 cm/s"),FMath::IsNearlyEqual(Steps.Last()*100000.f/3600.f,1250.f,.01f));
    TestTrue(TEXT("15km/h ratio"),FMath::IsNearlyEqual(AHOERailVehiclePrototype::DriverStepThrottle(2,Steps),1.f/3.f,.001f));
    TestEqual(TEXT("Reverse speed step"),AHOERailVehiclePrototype::DriverStepThrottle(-4,Steps),-1.f);
    TestEqual(TEXT("Neutral"),AHOERailVehiclePrototype::DriverStepThrottle(0,Steps),0.f);
    TestEqual(TEXT("No reverse while rolling forwards"),AHOERailVehiclePrototype::NextDriverNotch(0,-1,4,50.f,false),0);
    TestEqual(TEXT("No forward while reversing"),AHOERailVehiclePrototype::NextDriverNotch(0,1,4,50.f,true),0);
    TestEqual(TEXT("Reverse from stationary"),AHOERailVehiclePrototype::NextDriverNotch(0,-1,4,0.f,false),-1);
    TestEqual(TEXT("Top notch clamps"),AHOERailVehiclePrototype::NextDriverNotch(4,1,4,0.f,false),4);
    return true;
}
#endif

