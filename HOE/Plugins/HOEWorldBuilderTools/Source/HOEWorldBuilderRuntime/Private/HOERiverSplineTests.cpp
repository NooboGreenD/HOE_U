#if WITH_DEV_AUTOMATION_TESTS
#include "HOERiverSplineActor.h"
#include "HOERiverSectionActor.h"
#include "Misc/AutomationTest.h"

namespace
{
TArray<FHOERiverStation> Straight(double Grade=1.)
{
    TArray<FHOERiverStation> S;
    for(int32 I=0;I<=8;++I)
    {
        auto& A=S.AddDefaulted_GetRef();A.Center=FVector(200.*I,0.,-2.*Grade*I);
        A.Forward=FVector(1.,0.,-.01*Grade);A.DistanceCm=A.Center.Length();
    }
    return S;
}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERiverProfileAndFlowTest,"HOE.Forgebox.River.ProfileAndFlow",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERiverProfileAndFlowTest::RunTest(const FString& Parameters)
{
    const FHOERiverProfile P=FHOERiverProfile::ForPreset(EHOERiverPreset::Stream);
    const auto M=FHOERiverProfile::ForPreset(EHOERiverPreset::MountainTorrent);
    const auto W=FHOERiverProfile::ForPreset(EHOERiverPreset::WideRiver);
    FHOERiverPlan Plan;FString Error;
    auto Points=Straight(1.);
    Points[4].WidthScale=1.5f;Points[4].DepthScale=1.2f;
    if(!TestTrue(TEXT("Variable stream profile builds"),FHOERiverSplineMath::Build(Points,P,false,250.f,Plan,Error)))return false;
    TestEqual(TEXT("Nine stations"),Plan.SampleCount,9);
    TestEqual(TEXT("Three separate water sections"),Plan.WaterSections.Num(),3);
    TestEqual(TEXT("Five separate solid sections"),Plan.ChannelSections.Num(),5);
    TestEqual(TEXT("Base water width"),Plan.MinWaterWidthCm,240.f);
    TestEqual(TEXT("Mid width scales by 1.5"),Plan.MaxWaterWidthCm,360.f);
    TestTrue(TEXT("Mid bed depth scales by 1.2"),FMath::IsNearlyEqual(Plan.BedCenters[4].Z,Points[4].Center.Z-54.,.001));
    TestTrue(TEXT("UV cumulative origin"),FMath::IsNearlyEqual(Plan.WaterSections[0].UV0[0].X,1.,.001));
    TestTrue(TEXT("Flow UV increases downstream"),Plan.WaterSections[0].UV0.Last().X>Plan.WaterSections[0].UV0[0].X);
    TestTrue(TEXT("Flow UV1 speed tile/s"),FMath::IsNearlyEqual(Plan.WaterSections[0].UV1[0].X,double(P.FlowSpeedCmPerSecond/P.UVTileCm),.001));
    TestTrue(TEXT("Actual depth carried at center"),FMath::IsNearlyEqual(Plan.WaterSections[0].UV1[1].Y,45.,.001));
    TestEqual(TEXT("Slow stream no rapids"),Plan.RapidIntervals,0);
    const auto SavedCenter=Plan.BedCenters[4];
    TestFalse(TEXT("Reverse flow against slope rejected"),FHOERiverSplineMath::Build(Points,P,true,0.f,Plan,Error));
    TestEqual(TEXT("Prior valid plan retained on failure"),Plan.BedCenters[4],SavedCenter);
    if(!TestTrue(TEXT("Reverse authored uphill valid"),FHOERiverSplineMath::Build(Straight(-1.),P,true,0.f,Plan,Error)))return false;
    TestTrue(TEXT("Reverse flow UV increases along actual downstream"),Plan.WaterSections[0].UV0.Last().X<Plan.WaterSections[0].UV0[0].X);
    TestTrue(TEXT("Reverse tangent follows UV"),Plan.WaterSections[0].Tangents[0].X<0.);
    TestTrue(TEXT("Mountain torrent positive grade"),FHOERiverSplineMath::Build(Straight(15.),M,false,0.f,Plan,Error));
    TestEqual(TEXT("All torrent intervals flagged rapid"),Plan.RapidIntervals,8);
    TestFalse(TEXT("Same steep route rejected by wide profile"),FHOERiverSplineMath::Build(Straight(15.),W,false,0.f,Plan,Error));
    TestTrue(TEXT("Wide river on gentle decline"),FHOERiverSplineMath::Build(Straight(1.),W,false,0.f,Plan,Error));
    TestEqual(TEXT("Wide preset 14m"),Plan.MinWaterWidthCm,1400.f);
    TestFalse(TEXT("Impossible torrent waterfall slope rejected"),FHOERiverSplineMath::Build(Straight(65.),M,false,0.f,Plan,Error));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERiverContinuousGeometryTest,"HOE.Forgebox.River.ContinuousGeometry",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERiverContinuousGeometryTest::RunTest(const FString& Parameters)
{
    FHOERiverPlan Plan;FString Error;
    const auto P=FHOERiverProfile::ForPreset(EHOERiverPreset::Stream);
    TArray<FHOERiverStation> Arc;
    constexpr double Radius=1800.;
    for(int32 I=0;I<=32;++I)
    {
        const double Angle=.03*I;
        auto& A=Arc.AddDefaulted_GetRef();
        A.Center=FVector(Radius*FMath::Sin(Angle),Radius*(1.-FMath::Cos(Angle)),-Radius*Angle*.01);
        A.Forward=FVector(FMath::Cos(Angle),FMath::Sin(Angle),-.01);
        A.DistanceCm=Radius*Angle*FMath::Sqrt(1.0001);
        A.WidthScale=1.f+.25f*float(I)/32.f;
    }
    if(!TestTrue(TEXT("Smooth broad river curve builds"),FHOERiverSplineMath::Build(Arc,P,false,0.f,Plan,Error)))return false;
    auto Seam=[&](const FHOERiverMeshSection& A,int32 ACols,int32 AI,const FHOERiverMeshSection& B,int32 BCols,int32 BI)
    {
        bool bSeam=true;
        for(int32 Row=0;Row<Plan.SampleCount;++Row)
        {
            const int32 L=Row*ACols+AI,R=Row*BCols+BI;
            bSeam&=A.Vertices[L].Equals(B.Vertices[R],.0001)&&A.Normals[L].Equals(B.Normals[R],.0001)&&
                A.Tangents[L].Equals(B.Tangents[R],.0001)&&A.UV0[L].Equals(B.UV0[R],.0001)&&A.UV1[L].Equals(B.UV1[R],.0001);
        }
        return bSeam;
    };
    const auto& W=Plan.WaterSections;const auto& C=Plan.ChannelSections;
    TestTrue(TEXT("Left shallow/deep shared seam"),Seam(W[1],2,1,W[0],3,0));
    TestTrue(TEXT("Right deep/shallow shared seam"),Seam(W[0],3,2,W[2],2,0));
    TestTrue(TEXT("Wet left and bed shared seam"),Seam(C[1],2,1,C[0],5,0));
    TestTrue(TEXT("Bed and wet right shared seam"),Seam(C[0],5,4,C[2],2,0));
    TestTrue(TEXT("Dry left and wet left shared seam"),Seam(C[3],3,2,C[1],2,0));
    TestTrue(TEXT("Wet right and dry right shared seam"),Seam(C[2],2,1,C[4],3,0));
    bool bUp=true,bFront=true;
    for(const auto& Section:C)
    {
        for(const auto& N:Section.Normals)bUp&=N.Z>0.&&FMath::IsNearlyEqual(N.Length(),1.,.001);
        for(int32 I=0;I<Section.Triangles.Num();I+=3)
        {
            const FVector A=Section.Vertices[Section.Triangles[I]],B=Section.Vertices[Section.Triangles[I+1]],D=Section.Vertices[Section.Triangles[I+2]];
            bFront&=FVector::CrossProduct(B-A,D-A).Z<0.;
        }
    }
    TestTrue(TEXT("Upward normalized mesh frames"),bUp);
    TestTrue(TEXT("UE clockwise front faces"),bFront);
    const int32 Saved=Plan.SampleCount;
    auto Bad=Arc;
    for(int32 I=0;I<Bad.Num();++I){Bad[I].Center*=.05;Bad[I].DistanceCm*=.05;}
    // Keep length above 1m while forcing inside edge folds.
    for(int32 I=0;I<Bad.Num();++I){Bad[I].Center*=2.0;Bad[I].DistanceCm*=2.0;}
    TestFalse(TEXT("Tighter than outer bank width fold rejected"),FHOERiverSplineMath::Build(Bad,P,false,0.f,Plan,Error));
    TestTrue(TEXT("Fold explains rejection"),Error.Contains(TEXT("Folded"))||Error.Contains(TEXT("overlap")));
    TestEqual(TEXT("Failed generation keeps previous plan"),Plan.SampleCount,Saved);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERiverRejectionTest,"HOE.Forgebox.River.Rejection",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERiverRejectionTest::RunTest(const FString& Parameters)
{
    FHOERiverPlan Plan;FString Error;
    auto P=FHOERiverProfile::ForPreset(EHOERiverPreset::Stream);
    auto S=Straight();
    S[3].WidthScale=0.f;
    TestFalse(TEXT("Collapsed section rejected"),FHOERiverSplineMath::Build(S,P,false,0.f,Plan,Error));
    S=Straight();S[3].Center=S[2].Center;
    TestFalse(TEXT("Coincident sampled points rejected"),FHOERiverSplineMath::Build(S,P,false,0.f,Plan,Error));
    S=Straight();S[3].Forward=FVector::UpVector;
    TestFalse(TEXT("Vertical free-surface tangent rejected"),FHOERiverSplineMath::Build(S,P,false,0.f,Plan,Error));
    S=Straight();P.ShallowFraction=.49f;
    TestFalse(TEXT("Overlapping shallow region rejected"),FHOERiverSplineMath::Build(S,P,false,0.f,Plan,Error));
    P=FHOERiverProfile::ForPreset(EHOERiverPreset::Stream);
    // Circle almost closes back into its start; polygon boundary necessarily overlaps.
    TArray<FHOERiverStation> Loop;
    constexpr double R=1200.;
    for(int32 I=0;I<=130;++I)
    {
        const double Angle=.05*I;
        auto& A=Loop.AddDefaulted_GetRef();A.Center=FVector(R*FMath::Sin(Angle),R*(1.-FMath::Cos(Angle)),0.);
        A.Forward=FVector(FMath::Cos(Angle),FMath::Sin(Angle),0.);A.DistanceCm=R*Angle;
    }
    TestFalse(TEXT("Self-overlapping open water ribbon rejected"),FHOERiverSplineMath::Build(Loop,P,false,0.f,Plan,Error));
    TestTrue(TEXT("Self-overlap has diagnostic"),Error.Contains(TEXT("self-overlap")));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERiverNaturalTransitionTest,"HOE.Forgebox.River.NaturalTransition",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERiverNaturalTransitionTest::RunTest(const FString& Parameters)
{
    auto P=FHOERiverProfile::ForPreset(EHOERiverPreset::MountainTorrent);
    P.WaterWidthCm=500.f;P.DepthCm=100.f;P.bNaturalBed=true;P.NaturalSeed=1947;
    TArray<FHOERiverStation> Rows;
    double Dist=0.;
    for(int32 I=0;I<=216;++I)
    {
        const double X=50.*I;
        const double T=FMath::Clamp((X-3600.)/2400.,0.,1.);
        const double Drop=.09*(FMath::Min(X,3600.)+2400.*(T-T*T*T+.5*T*T*T*T));
        const double Grade=.09*(1.-T*T*(3.-2.*T));
        auto& A=Rows.AddDefaulted_GetRef();A.Center=FVector(X,0.,700.-Drop);A.Forward=FVector(1.,0.,-Grade);
        if(I>0)Dist+=FVector::Dist(A.Center,Rows[I-1].Center);A.DistanceCm=Dist;
    }
    FHOERiverPlan Full,Repeat,Legacy,Different,Fitted;FString Error;
    if(!TestTrue(TEXT("Natural slope to flat builds"),FHOERiverSplineMath::Build(Rows,P,false,0.f,Full,Error))){AddError(Error);return false;}
    TestEqual(TEXT("Stable dense bed columns"),Full.ChannelSections[0].Vertices.Num()/Rows.Num(),17);
    TestEqual(TEXT("Water still has three strips"),Full.WaterSections.Num(),3);
    TestTrue(TEXT("Natural actual width varies"),Full.MaxWaterWidthCm-Full.MinWaterWidthCm>10.f);
    const auto& W=Full.WaterSections[0];const auto& Bed=Full.ChannelSections[0];
    TestTrue(TEXT("Fast upstream slope influence"),W.Colors[1].G>.95f);
    TestTrue(TEXT("Still water after transition"),W.Colors.Last().G<.001f&&W.UV1.Last().X<W.UV1[1].X);
    bool bActualDepth=true,bAllBelow=true;int32 Peaks=0,Troughs=0;
    for(int32 I=0;I<Rows.Num();++I)
    {
        bActualDepth&=FMath::IsNearlyEqual(W.UV1[I*3+1].Y,Rows[I].Center.Z-Bed.Vertices[I*17+8].Z,.001);
        for(int32 C=0;C<17;++C)bAllBelow&=Bed.Vertices[I*17+C].Z<Rows[I].Center.Z;
        if(I>0&&I+1<Rows.Num())
        {
            const double A=Rows[I-1].Center.Z-Full.BedCenters[I-1].Z,B=Rows[I].Center.Z-Full.BedCenters[I].Z,C=Rows[I+1].Center.Z-Full.BedCenters[I+1].Z;
            Peaks+=B>A&&B>C;Troughs+=B<A&&B<C;
        }
    }
    TestTrue(TEXT("Actual optical depth matches center bed"),bActualDepth);
    TestTrue(TEXT("No underwater bed breaches"),bAllBelow);
    TestTrue(TEXT("Multiple longitudinal pools and riffles"),Peaks>=3&&Troughs>=3);
    TestTrue(TEXT("Repeat natural seed"),FHOERiverSplineMath::Build(Rows,P,false,0.f,Repeat,Error));
    TestTrue(TEXT("Exact deterministic geometry"),Repeat.ChannelSections[0].Vertices==Bed.Vertices);
    auto Other=P;Other.NaturalSeed+=17;TestTrue(TEXT("Alternate seed valid"),FHOERiverSplineMath::Build(Rows,Other,false,0.f,Different,Error));
    TestTrue(TEXT("Seed changes profile"),Different.ChannelSections[0].Vertices!=Bed.Vertices);
    auto Old=P;Old.bNaturalBed=false;TestTrue(TEXT("Legacy exact topology remains"),FHOERiverSplineMath::Build(Rows,Old,false,0.f,Legacy,Error));
    TestEqual(TEXT("Legacy bed columns unchanged"),Legacy.ChannelSections[0].Vertices.Num()/Rows.Num(),5);
    TArray<FHOERiverSectionPlan> Parts;
    if(!TestTrue(TEXT("Natural transition can be split"),FHOERiverSectionMath::Slice(Full,Rows,2500.,Parts,Error)))return false;
    bool bExact=true;
    for(int32 I=1;I<Parts.Num();++I)
        for(int32 C=0;C<17;++C)
        {
            const auto& A=Parts[I-1];const auto& B=Parts[I];const auto& X=A.Channel[0];const auto& Y=B.Channel[0];
            const int32 J=X.Vertices.Num()-17+C;
            bExact&=(X.Vertices[J]+A.SourceLocalOrigin).Equals(Y.Vertices[C]+B.SourceLocalOrigin,.000001)&&X.UV0[J]==Y.UV0[C]&&X.UV1[J]==Y.UV1[C]&&X.Normals[J]==Y.Normals[C]&&X.Colors[J]==Y.Colors[C];
        }
    TestTrue(TEXT("Natural section seams preserve real data"),bExact);
    for(int32 I=0;I<Rows.Num();++I)
    {
        Rows[I].bHasNaturalCrestFit=true;Rows[I].LeftCrestZ=Full.LeftBankEdges[I].Z+2.;Rows[I].RightCrestZ=Full.RightBankEdges[I].Z-2.;
    }
    TestTrue(TEXT("Bounded crest-only fit"),FHOERiverSplineMath::Build(Rows,P,false,0.f,Fitted,Error));
    TestTrue(TEXT("Fitted crest changed but bed identical"),Fitted.ChannelSections[0].Vertices==Bed.Vertices&&Fitted.LeftBankEdges[0].Z>Full.LeftBankEdges[0].Z);
    Rows[4].LeftCrestZ+=200.;
    TestFalse(TEXT("Reject large crest fit"),FHOERiverSplineMath::Build(Rows,P,false,0.f,Fitted,Error));
    return true;
}
#endif
