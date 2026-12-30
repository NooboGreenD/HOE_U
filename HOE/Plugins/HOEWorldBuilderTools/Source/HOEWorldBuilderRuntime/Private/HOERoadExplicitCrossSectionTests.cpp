#if WITH_DEV_AUTOMATION_TESTS
#include "HOERoadProfileActor.h"
#include "Misc/AutomationTest.h"
#include <limits>

static_assert(uint8(EHOERoadTerrainFit::AuthoredDatum)==0);
static_assert(uint8(EHOERoadTerrainFit::LandscapeCenter)==1);
static_assert(uint8(EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges)==2);
static_assert(uint8(EHOERoadTerrainFit::ExplicitAuthoredCrossSections)==3);

namespace
{
FHOERoadProfile ExplicitProfile()
{
    auto P=FHOERoadProfile::ForKind(EHOERoadProfileKind::CobbledIntercity);
    P.bNaturalSurface=true;P.CarriagewayWidthCm=480.f;P.LeftShoulderCm=P.RightShoulderCm=138.f;
    P.NaturalMaxCrossfallPct=12.f;P.MaxGradePct=12.f;P.MaxShoulderFitPct=35.f;
    P.bLeftFence=P.bRightFence=P.bRoadLamps=false;
    return P;
}
TArray<FHOERoadStation> ExplicitStraight(const FHOERoadProfile& P,int32 Count=25)
{
    TArray<FHOERoadStation> S;TArray<double> Off;FHOERoadProfileMath::NaturalOffsets(P,1.f,Off);
    for(int32 I=0;I<Count;++I)
    {
        auto& A=S.AddDefaulted_GetRef();const double X=100.*I;
        A.Center=FVector(X,0.,20.+.025*X);A.Forward=FVector(1.,0.,.025).GetSafeNormal();A.DistanceCm=X;
        // Real asymmetric crossfall: transitions from +6% to level, no synthetic relief/clearance added.
        const double Tilt=.06-.0025*I;
        for(double O:Off)A.AuthoredTopZ.Add(A.Center.Z+Tilt*O);
    }
    return S;
}
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadExplicitInterpolationTest,"HOE.Forgebox.Road.ExplicitCrossSections.Interpolation",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadExplicitInterpolationTest::RunTest(const FString& Parameters)
{
    FString Error;TArray<double> Out;
    for(int32 Columns:{7,9,11})
    {
        FHOERoadAuthoredCrossSection A,B;
        for(int32 I=0;I<Columns;++I){A.TopZCm.Add(2.*I-10.);B.TopZCm.Add(3.*I+15.);}
        if(!TestTrue(TEXT("Exact first row"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,0.,Out,Error)))return false;
        TestTrue(TEXT("No endpoint drift"),Out==A.TopZCm);
        if(!TestTrue(TEXT("Exact last row"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,1.,Out,Error)))return false;
        TestTrue(TEXT("No endpoint drift"),Out==B.TopZCm);
        if(!TestTrue(TEXT("Linear between actual sampled rows"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,.25,Out,Error)))return false;
        for(int32 I=0;I<Columns;++I)TestTrue(TEXT("Independent column interpolation"),FMath::IsNearlyEqual(Out[I],.75*A.TopZCm[I]+.25*B.TopZCm[I],1.e-10));
        const auto Prior=Out;B.TopZCm.Pop();
        TestFalse(TEXT("Reject invalid column count"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,.5,Out,Error));
        TestTrue(TEXT("Previous successful row retained"),Out==Prior);
        B.TopZCm=A.TopZCm;B.TopZCm[0]=std::numeric_limits<double>::quiet_NaN();
        TestFalse(TEXT("Reject NaN including endpoint interpolation"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,0.,Out,Error));
        TestTrue(TEXT("Previous successful row retained"),Out==Prior);B.TopZCm=A.TopZCm;
        TestFalse(TEXT("Reject extrapolation"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,1.001,Out,Error));
        TestFalse(TEXT("Reject undefined interpolation"),FHOERoadProfileMath::InterpolateExplicitCrossSection(A,B,Columns,std::numeric_limits<double>::quiet_NaN(),Out,Error));
        TestTrue(TEXT("Previous successful row retained"),Out==Prior);
    }
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadExplicitGeometryTest,"HOE.Forgebox.Road.ExplicitCrossSections.GeometryAndValidation",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadExplicitGeometryTest::RunTest(const FString& Parameters)
{
    auto P=ExplicitProfile();auto S=ExplicitStraight(P);FString Error;FHOERoadPlan Plan;
    constexpr auto Fit=EHOERoadTerrainFit::ExplicitAuthoredCrossSections;
    if(!TestTrue(TEXT("Asymmetric explicit rows succeed without Landscape datums"),FHOERoadProfileMath::Build(S,P,Fit,1234.,Plan,Error))){AddError(Error);return false;}
    TArray<double> Off;FHOERoadProfileMath::NaturalOffsets(P,1.f,Off);
    TestEqual(TEXT("11 exact natural offsets"),Off.Num(),11);
    TestEqual(TEXT("Three mesh strips"),Plan.Strips.Num(),3);
    TestEqual(TEXT("7 carriage columns"),Plan.Strips[0].Vertices.Num(),S.Num()*7);
    TestEqual(TEXT("3 left shoulder columns"),Plan.Strips[1].Vertices.Num(),S.Num()*3);
    TestEqual(TEXT("3 right shoulder columns"),Plan.Strips[2].Vertices.Num(),S.Num()*3);
    for(int32 I=0;I<S.Num();++I)
    {
        const auto& A=S[I];
        for(int32 K=0;K<7;++K)
            TestTrue(TEXT("Road explicit top shape preserved, not re-crowned"),Plan.Strips[0].Vertices[7*I+K].Equals(FVector(A.Center.X,Off[K+2],A.AuthoredTopZ[K+2]),.001));
        for(int32 K=0;K<3;++K)
        {
            TestTrue(TEXT("Left authored shoulder retained"),Plan.Strips[1].Vertices[3*I+K].Equals(FVector(A.Center.X,Off[K],A.AuthoredTopZ[K]),.001));
            TestTrue(TEXT("Right authored shoulder retained"),Plan.Strips[2].Vertices[3*I+K].Equals(FVector(A.Center.X,Off[K+8],A.AuthoredTopZ[K+8]),.001));
        }
        TestEqual(TEXT("Exact shared left row"),Plan.Strips[0].Vertices[7*I],Plan.Strips[1].Vertices[3*I+2]);
        TestEqual(TEXT("Exact shared right row"),Plan.Strips[0].Vertices[7*I+6],Plan.Strips[2].Vertices[3*I]);
        TestEqual(TEXT("Exact shared left normal"),Plan.Strips[0].Normals[7*I],Plan.Strips[1].Normals[3*I+2]);
        TestEqual(TEXT("Exact shared right UV"),Plan.Strips[0].UV0[7*I+6],Plan.Strips[2].UV0[3*I]);
    }
    TestTrue(TEXT("Worst grade includes outer column, not only centre"),Plan.MaxAbsGradePct>2.5f&&Plan.MaxAbsGradePct<=P.MaxGradePct);
    TArray<FHOERoadSectionPlan> Sections;
    if(!TestTrue(TEXT("Explicit road can slice into streaming sections"),FHOERoadProfileMath::Slice(Plan,1000.,Sections,Error))){AddError(Error);return false;}
    TestEqual(TEXT("24m splits into 3 sections"),Sections.Num(),3);
    for(int32 I=1;I<Sections.Num();++I)
    {
        const auto& L=Sections[I-1];const auto& R=Sections[I];
        TestEqual(TEXT("One common terminal row"),L.LastRow,R.FirstRow);
        for(int32 J=0;J<3;++J)
        {
            const int32 Cols=J==0?7:3;
            for(int32 K=0;K<Cols;++K)
                TestTrue(TEXT("Slice seam top exact"),(L.Strips[J].Vertices[L.Strips[J].Vertices.Num()-Cols+K]+L.SourceLocalOrigin).Equals(R.Strips[J].Vertices[K]+R.SourceLocalOrigin,1.e-9));
        }
    }
    const auto Old=Plan.Strips[0].Vertices;auto Bad=S;
    Bad[1].AuthoredTopZ.Pop();TestFalse(TEXT("Missing explicit column rejects"),FHOERoadProfileMath::Build(Bad,P,Fit,0.,Plan,Error));
    TestTrue(TEXT("Prior valid geometry retained"),Plan.Strips[0].Vertices==Old);Bad=S;
    Bad[1].AuthoredTopZ[5]+=.5;TestFalse(TEXT("Centre mismatch rejects"),FHOERoadProfileMath::Build(Bad,P,Fit,0.,Plan,Error));Bad=S;
    Bad[1].AuthoredTopZ[0]=std::numeric_limits<double>::infinity();TestFalse(TEXT("Nonfinite outside column rejects"),FHOERoadProfileMath::Build(Bad,P,Fit,0.,Plan,Error));Bad=S;
    // 20cm rise between 100cm rows while centre only rises 2.5cm.
    Bad[1].AuthoredTopZ[0]+=20.;TestFalse(TEXT("Outside column over-grade rejects even with valid centre"),FHOERoadProfileMath::Build(Bad,P,Fit,0.,Plan,Error));Bad=S;
    Bad[0].AuthoredTopZ[4]+=100.;TestFalse(TEXT("Excess crossfall inside road rejects"),FHOERoadProfileMath::Build(Bad,P,Fit,0.,Plan,Error));
    auto NonNatural=P;NonNatural.bNaturalSurface=false;TestFalse(TEXT("Explicit mode cannot silently reinterpret non-natural profile"),FHOERoadProfileMath::Build(S,NonNatural,Fit,0.,Plan,Error));
    TestTrue(TEXT("Prior successful mesh unchanged after all rejects"),Plan.Strips[0].Vertices==Old);
    // Previous modes ignore explicit data; never alter existing authoring behavior.
    FHOERoadPlan AuthoredA,AuthoredB;Bad=S;for(auto& R:Bad)R.AuthoredTopZ.Reset();
    TestTrue(TEXT("Legacy authored natural geometry still builds"),FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::AuthoredDatum,0.,AuthoredA,Error));
    TestTrue(TEXT("Same legacy geometry without explicit data"),FHOERoadProfileMath::Build(Bad,P,EHOERoadTerrainFit::AuthoredDatum,0.,AuthoredB,Error));
    TestTrue(TEXT("Legacy authored geometry ignores explicit rows"),AuthoredA.Strips[0].Vertices==AuthoredB.Strips[0].Vertices);
    TestTrue(TEXT("Legacy symmetric crown distinct from explicit asymmetry"),AuthoredA.Strips[0].Vertices!=Old);
    // No-shoulder and one-shoulder explicit layouts preserve independent strips and the centre index.
    for(int32 Mode=0;Mode<2;++Mode)
    {
        auto Q=P;Q.LeftShoulderCm=0.f;Q.RightShoulderCm=Mode?138.f:0.f;
        auto Rows=ExplicitStraight(Q);FHOERoadPlan Mini;
        if(!TestTrue(TEXT("Explicit 7/9-column layout builds"),FHOERoadProfileMath::Build(Rows,Q,Fit,0.,Mini,Error))){AddError(Error);return false;}
        TestTrue(TEXT("Absent left shoulder empty"),Mini.Strips[1].Vertices.IsEmpty());
        TestEqual(TEXT("Right shoulder follows profile"),Mini.Strips[2].Vertices.Num(),Mode?Rows.Num()*3:0);
    }
    return true;
}
#endif