#if WITH_DEV_AUTOMATION_TESTS
#include "HOERoadJunctionActor.h"
#include "Misc/AutomationTest.h"

namespace
{
bool MakeArm(double Degrees,EHOERoadProfileKind Kind,bool bStart,FHOERoadJunctionArmInput& Out,FString& Error,double Z=0.)
{
    auto P=FHOERoadProfile::ForKind(Kind);P.bNaturalSurface=true;P.bLeftFence=P.bRightFence=true;P.bInterruptedFenceRuns=true;P.bRoadLamps=Kind!=EHOERoadProfileKind::Footpath;
    const double Angle=FMath::DegreesToRadians(Degrees);const FVector Dir(FMath::Cos(Angle),FMath::Sin(Angle),0.);
    TArray<FHOERoadStation> S;
    for(int32 I=0;I<=60;++I)
    {
        auto& A=S.AddDefaulted_GetRef();const double D=bStart?100.*I:6000.-100.*I;
        A.Center=Dir*D+FVector(0,0,Z);A.Forward=bStart?Dir:-Dir;A.DistanceCm=100.*I;
    }
    Out.bTrimStart=bStart;Out.RequestedTrimCm=1000.;Out.RoadsideClearanceCm=200.;
    return FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::AuthoredDatum,0.,Out.Source,Error);
}
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadJunctionPlanTest,"HOE.Forgebox.Road.JunctionExactTrim",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadJunctionPlanTest::RunTest(const FString& Parameters)
{
    FString Error;FHOERoadJunctionPlan Plan;
    const TArray<TArray<double>> Cases={{0.,90.,180.},{0.,90.,180.,270.},{0.,120.,240.},{0.,180.}};
    for(const auto& Angles:Cases)
    {
        TArray<FHOERoadJunctionArmInput> Inputs;
        for(int32 I=0;I<Angles.Num();++I)
        {
            const auto Kind=I==0?EHOERoadProfileKind::CobbledIntercity:I==1?EHOERoadProfileKind::RuralGravel:I==2?EHOERoadProfileKind::DirtCartRoad:EHOERoadProfileKind::Footpath;
            if(!TestTrue(TEXT("Independent arm"),MakeArm(Angles[I],Kind,I%2==0,Inputs.AddDefaulted_GetRef(),Error))){AddError(Error);return false;}
        }
        if(!TestTrue(TEXT("Explicit T/X/Y or mixed transition builds"),FHOERoadJunctionMath::Build(Inputs,FVector::ZeroVector,12.f,Plan,Error))){AddError(Error);return false;}
        int32 Boundary=0;bool Exact=true,NoRoadside=true;
        for(int32 I=0;I<Plan.Arms.Num();++I)
        {
            const auto& A=Plan.Arms[I];Boundary+=A.ExactTerminalWorld.Num();const auto& Src=Inputs[I].Source;const auto& D=A.Trimmed;
            Exact&=A.SourceRow==(A.bTrimStart?10:50)&&D.SampleCount==51;
            for(const auto& Vertex:A.ExactTerminalWorld)Exact&=Plan.Patch.Vertices.Contains(Vertex);
            for(const auto& L:D.Lamps)NoRoadside&=A.bTrimStart?L.DistanceCm>=D.DistancesCm[0]+200.:L.DistanceCm<=D.DistancesCm.Last()-200.;
            for(const auto& R:D.Panels)NoRoadside&=A.bTrimStart?R.StartDistanceCm>=D.DistancesCm[0]+200.:R.EndDistanceCm<=D.DistancesCm.Last()-200.;
            Exact&=D.Strips[0].Vertices.Num()==51*7&&Src.Strips[0].Vertices.Num()==61*7;
        }
        TestTrue(TEXT("Exact unchanged source rows and duplicate patch seam"),Exact);
        TestTrue(TEXT("Posts/panels/lamps excluded near node"),NoRoadside);
        TestEqual(TEXT("One patch fan triangle per perimeter segment"),Plan.Patch.Triangles.Num(),Boundary*3);
        bool Wind=true;for(int32 I=0;I<Plan.Patch.Triangles.Num();I+=3)
        {
            const auto& V=Plan.Patch.Vertices;const FVector A=V[Plan.Patch.Triangles[I]],B=V[Plan.Patch.Triangles[I+1]],C=V[Plan.Patch.Triangles[I+2]];
            Wind&=FVector::CrossProduct(B-A,C-A).Z<0.;
        }
        TestTrue(TEXT("UE clockwise nondegenerate patch"),Wind);
    }
    TArray<FHOERoadJunctionArmInput> Bad;
    MakeArm(0.,EHOERoadProfileKind::CobbledIntercity,true,Bad.AddDefaulted_GetRef(),Error,500.);
    MakeArm(180.,EHOERoadProfileKind::RuralGravel,true,Bad.AddDefaulted_GetRef(),Error);
    TestFalse(TEXT("Grade-separated crossing not automatically joined"),FHOERoadJunctionMath::Build(Bad,FVector::ZeroVector,12.f,Plan,Error));
    Bad.Reset();MakeArm(0.,EHOERoadProfileKind::CobbledIntercity,true,Bad.AddDefaulted_GetRef(),Error);
    MakeArm(5.,EHOERoadProfileKind::RuralGravel,true,Bad.AddDefaulted_GetRef(),Error);
    TestFalse(TEXT("Nearly parallel overlapping roads rejected"),FHOERoadJunctionMath::Build(Bad,FVector::ZeroVector,12.f,Plan,Error));
    return true;
}
#endif
