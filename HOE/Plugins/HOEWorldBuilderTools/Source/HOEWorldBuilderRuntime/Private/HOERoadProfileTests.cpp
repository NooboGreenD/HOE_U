#if WITH_DEV_AUTOMATION_TESTS
#include "HOERoadProfileActor.h"
#include "Misc/AutomationTest.h"

namespace
{
TArray<FHOERoadStation> Straight(int32 Count=13,double Step=100.,double Grade=2.)
{
    TArray<FHOERoadStation> S;
    for(int32 I=0;I<Count;++I){auto& A=S.AddDefaulted_GetRef();const double X=I*Step;A.Center=FVector(X,0.,-.01*Grade*X);A.Forward=FVector(1.,0.,-.01*Grade).GetSafeNormal();A.DistanceCm=X;}
    return S;
}
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadCrossSectionTest,"HOE.Forgebox.Road.CrossSectionAndTerrain",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadCrossSectionTest::RunTest(const FString& Parameters)
{
    auto P=FHOERoadProfile::ForKind(EHOERoadProfileKind::CobbledIntercity);
    TestEqual(TEXT("Cobbled width"),P.CarriagewayWidthCm,600.f);
    TestEqual(TEXT("Gravel width"),FHOERoadProfile::ForKind(EHOERoadProfileKind::RuralGravel).CarriagewayWidthCm,450.f);
    TestEqual(TEXT("Dirt width"),FHOERoadProfile::ForKind(EHOERoadProfileKind::DirtCartRoad).CarriagewayWidthCm,320.f);
    TestEqual(TEXT("Footpath width"),FHOERoadProfile::ForKind(EHOERoadProfileKind::Footpath).CarriagewayWidthCm,120.f);
    auto S=Straight();S[6].WidthScale=1.2f;P.RightShoulderCm=0.f;P.bLeftFence=true;P.bRightFence=true;
    FHOERoadPlan Plan;FString Error;
    if(!TestTrue(TEXT("Valid independent road builds"),FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::AuthoredDatum,90.,Plan,Error)))return false;
    TestEqual(TEXT("Three logical material slots"),Plan.Strips.Num(),3);
    TestEqual(TEXT("13 rows with three lane columns"),Plan.Strips[0].Vertices.Num(),39);
    TestEqual(TEXT("Left shoulder two columns"),Plan.Strips[1].Vertices.Num(),26);
    TestTrue(TEXT("Right shoulder disabled independently"),Plan.Strips[2].Vertices.IsEmpty());
    TestEqual(TEXT("Minimum width"),Plan.MinWidthCm,600.f);
    TestTrue(TEXT("Point width variation"),FMath::IsNearlyEqual(Plan.MaxWidthCm,720.f,.001f));
    TestTrue(TEXT("First lane edge at -300 and crown drop 7.5cm"),Plan.Strips[0].Vertices[0].Equals(FVector(0.,-300.,-7.5),.001));
    TestTrue(TEXT("Crown datum untouched"),Plan.Strips[0].Vertices[1].Equals(FVector::ZeroVector,.001));
    TestTrue(TEXT("Left shoulder edge at -375 and 3cm lower than lane edge"),Plan.Strips[1].Vertices[0].Equals(FVector(0.,-375.,-10.5),.001));
    TestEqual(TEXT("Cumulative UV phase"),Plan.Strips[0].UV0[0].X,.45);
    TestEqual(TEXT("Lane edge lateral mask"),Plan.Strips[0].UV1[0].X,-1.);
    TestEqual(TEXT("Lane centre lateral mask"),Plan.Strips[0].UV1[1].X,0.);
    TestEqual(TEXT("Road/shoulder exact shared position"),Plan.Strips[0].Vertices[0],Plan.Strips[1].Vertices[1]);
    TestEqual(TEXT("Road/shoulder exact shared normal"),Plan.Strips[0].Normals[0],Plan.Strips[1].Normals[1]);
    TestEqual(TEXT("Road/shoulder exact shared UV"),Plan.Strips[0].UV0[0],Plan.Strips[1].UV0[1]);
    TestEqual(TEXT("Global fence phase creates twelve posts"),Plan.Posts.Num(),12);TestEqual(TEXT("Ten panels"),Plan.Panels.Num(),10);
    TestTrue(TEXT("First lattice post at 110cm"),FMath::IsNearlyEqual(Plan.Posts[0].DistanceCm,110.,.001));
    for(auto& Row:S){const double Half=.5*P.CarriagewayWidthCm*Row.WidthScale,L=P.LeftShoulderCm*Row.WidthScale;Row.bHasLeftShoulderDatum=true;Row.LeftShoulderDatumZ=Row.Center.Z-Half*P.CrownCrossfallPct*.01-L*.09;}
    if(!TestTrue(TEXT("Bounded asymmetric Landscape shoulder fit"),FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges,90.,Plan,Error)))return false;
    TestTrue(TEXT("Left edge follows provided terrain datum"),FMath::IsNearlyEqual(Plan.LeftOuterEdges[0].Z,S[0].LeftShoulderDatumZ,.001));
    const FVector Prev=Plan.LeftOuterEdges[0];S[0].bHasLeftShoulderDatum=false;
    TestFalse(TEXT("Missing required Landscape shoulder rejects, no fallback"),FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges,90.,Plan,Error));
    TestEqual(TEXT("Old plan remains"),Plan.LeftOuterEdges[0],Prev);S[0].bHasLeftShoulderDatum=true;S[0].LeftShoulderDatumZ+=1000.;
    TestFalse(TEXT("Excess shoulder cross slope rejects"),FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges,90.,Plan,Error));
    auto Bad=Straight();Bad[1].Center.Z=1000.;TestFalse(TEXT("Over-grade interval rejected"),FHOERoadProfileMath::Build(Bad,P,EHOERoadTerrainFit::AuthoredDatum,0.,Plan,Error));
    Bad.Reset();for(int32 I=0;I<=8;++I)
    {
        double A=.15*I;auto& B=Bad.AddDefaulted_GetRef();B.Center=FVector(500.*FMath::Sin(A),500.*(1.-FMath::Cos(A)),0.);B.Forward=FVector(FMath::Cos(A),FMath::Sin(A),0.);B.DistanceCm=500.*A;
    }
    TestFalse(TEXT("Tighter than configured bend radius rejected"),FHOERoadProfileMath::Build(Bad,P,EHOERoadTerrainFit::AuthoredDatum,0.,Plan,Error));
    P.LeftShoulderCm=0.;P.bLeftFence=P.bRightFence=false;
    TestTrue(TEXT("Both shoulders and fences disabled independently"),FHOERoadProfileMath::Build(Straight(),P,EHOERoadTerrainFit::AuthoredDatum,0.,Plan,Error));
    TestTrue(TEXT("No shoulder/fence geometry"),Plan.Strips[1].Vertices.IsEmpty()&&Plan.Strips[2].Vertices.IsEmpty()&&Plan.Posts.IsEmpty()&&Plan.Panels.IsEmpty());
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadSectionContinuityTest,"HOE.Forgebox.Road.SectionContinuity",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadSectionContinuityTest::RunTest(const FString& Parameters)
{
    auto P=FHOERoadProfile::ForKind(EHOERoadProfileKind::RuralGravel);P.bLeftFence=P.bRightFence=true;
    TArray<FHOERoadStation> Rows;double Distance=0.;
    for(int32 I=0;I<=360;++I)
    {
        const double X=150.*I;auto& R=Rows.AddDefaulted_GetRef();R.Center=FVector(1000000.+X,400000.+900.*FMath::Sin(X/6500.),1250.-X*.012);
        R.Forward=FVector(1.,900./6500.*FMath::Cos(X/6500.),-.012).GetSafeNormal();R.WidthScale=1.f+.25f*FMath::Sin(X/11000.);
        if(I>0)Distance+=FVector::Dist(R.Center,Rows[I-1].Center);R.DistanceCm=Distance;
    }
    FHOERoadPlan Full;FString Status;TArray<FHOERoadSectionPlan> Parts;
    if(!TestTrue(TEXT("Curved variable-width source builds"),FHOERoadProfileMath::Build(Rows,P,EHOERoadTerrainFit::AuthoredDatum,123456.,Full,Status)))return false;
    if(!TestTrue(TEXT("Exact 200m max slice"),FHOERoadProfileMath::Slice(Full,20000.,Parts,Status)))return false;
    TestEqual(TEXT("540m produces three sections"),Parts.Num(),3);
    int32 PostCount=0,PanelCount=0;TArray<int32> Tri;Tri.Init(0,3);
    for(int32 I=0;I<Parts.Num();++I)
    {
        const auto& Part=Parts[I];TestTrue(TEXT("Bounded section"),Part.EndCm-Part.StartCm<=20000.);
        if(I>0){TestEqual(TEXT("Shared exact source station row"),Part.FirstRow,Parts[I-1].LastRow);TestEqual(TEXT("Shared exact cumulative distance"),Part.StartCm,Parts[I-1].EndCm);}
        for(int32 J=0;J<Part.Strips.Num();++J)
        {
            const auto& A=Part.Strips[J];const auto& O=Full.Strips[J];const int32 Cols=O.Vertices.Num()/Rows.Num(),Offset=Part.FirstRow*Cols;
            TestEqual(TEXT("Correct row/column count"),A.Vertices.Num(),(Part.LastRow-Part.FirstRow+1)*Cols);
            for(int32 K=0;K<A.Vertices.Num();++K)
            {
                int32 Q=K+Offset;if(!A.Vertices[K].Equals(O.Vertices[Q]-Part.SourceLocalOrigin,1.e-10)||A.UV0[K]!=O.UV0[Q]||A.UV1[K]!=O.UV1[Q]||A.Normals[K]!=O.Normals[Q]||A.Tangents[K]!=O.Tangents[Q]||A.Colors[K]!=O.Colors[Q])
                {AddError(TEXT("Sliced vertex/UV/normal/tangent/color diverged from source."));break;}
            }
            const int32 TriStart=Part.FirstRow*(Cols-1)*6;
            for(int32 K=0;K<A.Triangles.Num();++K)if(A.Triangles[K]+Offset!=O.Triangles[TriStart+K]){AddError(TEXT("Triangle ownership mismatch."));break;}
            Tri[J]+=A.Triangles.Num();
        }
        auto VerifyFence=[&](const TArray<FHOERoadFenceInstance>& Src,const TArray<FHOERoadFenceInstance>& Output)
        {
            for(const auto& Local:Output)
            {
                const auto* Original=Src.FindByPredicate([&](const FHOERoadFenceInstance& A){return A.Side==Local.Side&&A.DistanceCm==Local.DistanceCm;});
                if(!Original){AddError(TEXT("Missing original fence piece."));continue;}
                TestTrue(TEXT("Fence transform/datum unchanged"),(Local.Transform.GetLocation()+Part.SourceLocalOrigin).Equals(Original->Transform.GetLocation(),.00001)&&Local.Transform.GetRotation().Equals(Original->Transform.GetRotation(),1.e-7)&&Local.Transform.GetScale3D().Equals(Original->Transform.GetScale3D(),1.e-7));
                TestTrue(TEXT("Unique half-open ownership"),Local.DistanceCm>=Part.StartCm&&(Local.DistanceCm<Part.EndCm||(I==Parts.Num()-1&&Local.DistanceCm<=Part.EndCm)));
            }
        };
        VerifyFence(Full.Posts,Part.Posts);VerifyFence(Full.Panels,Part.Panels);PostCount+=Part.Posts.Num();PanelCount+=Part.Panels.Num();
    }
    for(int32 I=0;I<3;++I)TestEqual(TEXT("No dropped or duplicate road triangles"),Tri[I],Full.Strips[I].Triangles.Num());
    TestEqual(TEXT("All posts once"),PostCount,Full.Posts.Num());TestEqual(TEXT("All panels once"),PanelCount,Full.Panels.Num());
    TestFalse(TEXT("Invalid max length preserves old plan"),FHOERoadProfileMath::Slice(Full,5.,Parts,Status));TestEqual(TEXT("Old section plan retained"),Parts.Num(),3);
    P.LeftShoulderCm=0.;P.bRightFence=false;
    if(!TestTrue(TEXT("Exact straight fence lattice across seam"),FHOERoadProfileMath::Build(Straight(401,100.,0.),P,EHOERoadTerrainFit::AuthoredDatum,0.,Full,Status))||!TestTrue(TEXT("Two 200m parts"),FHOERoadProfileMath::Slice(Full,20000.,Parts,Status)))return false;
    TestEqual(TEXT("Two sections"),Parts.Num(),2);TestTrue(TEXT("Absent shoulder remains absent"),Parts[0].Strips[1].Vertices.IsEmpty());
    TestFalse(TEXT("Boundary post not owned by first part"),Parts[0].Posts.ContainsByPredicate([](const FHOERoadFenceInstance& A){return A.DistanceCm==20000.;}));
    TestTrue(TEXT("Boundary post owned exactly by next part"),Parts[1].Posts.ContainsByPredicate([](const FHOERoadFenceInstance& A){return A.DistanceCm==20000.;}));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadNaturalFitTest,"HOE.Forgebox.Road.NaturalCrossFit",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadNaturalFitTest::RunTest(const FString& Parameters)
{
    auto P=FHOERoadProfile::ForKind(EHOERoadProfileKind::DirtCartRoad);
    P.bNaturalSurface=true;P.NaturalRutDepthCm=1.5f;
    FHOERoadPlan Plan;FString Error;
    for(double Angle:{30.,60.})
    {
        TArray<FHOERoadStation> S;const double R=4000.;const int32 N=60;
        for(int32 I=0;I<=N;++I)
        {
            const double A=FMath::DegreesToRadians(Angle)*I/N;
            auto& Row=S.AddDefaulted_GetRef();const double Z=.035*R*A;
            Row.Center=FVector(R*FMath::Sin(A),R*(1.-FMath::Cos(A)),Z+P.NaturalClearanceCm);
            Row.Forward=FVector(FMath::Cos(A),FMath::Sin(A),.035);
            Row.DistanceCm=R*A;
            TArray<double> Offsets;FHOERoadProfileMath::NaturalOffsets(P,1.f,Offsets);
            for(double Across:Offsets)Row.NaturalGroundZ.Add(Z+.018*Across);
            Row.Center.Z+=FHOERoadProfileMath::NaturalRelief(P,0.,160.);
        }
        if(!TestTrue(TEXT("Natural fitted curve and grade"),FHOERoadProfileMath::Build(S,P,EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges,400.,Plan,Error))){AddError(Error);return false;}
        TestEqual(TEXT("Seven dense lane columns"),Plan.Strips[0].Vertices.Num()/S.Num(),7);
        TestEqual(TEXT("Three shoulder columns"),Plan.Strips[1].Vertices.Num()/S.Num(),3);
        TestTrue(TEXT("Crest over datum reduced"),Plan.CrownCenters[0].Z<4.);
        TestTrue(TEXT("Left and right toe clearance"),FMath::IsNearlyEqual(Plan.LeftOuterEdges[0].Z-S[0].NaturalGroundZ[0],.75,.0001)&&FMath::IsNearlyEqual(Plan.RightOuterEdges[0].Z-S[0].NaturalGroundZ.Last(),.75,.0001));
        TestTrue(TEXT("All lane samples above ground"),[&](){for(int32 I=0;I<S.Num();++I)for(int32 C=0;C<7;++C)if(Plan.Strips[0].Vertices[I*7+C].Z<S[I].NaturalGroundZ[C+2]+.749)return false;return true;}());
        TestTrue(TEXT("Ruts not mere textures"),FHOERoadProfileMath::NaturalRelief(P,160.*2./3.,160.)<.1&&FHOERoadProfileMath::NaturalRelief(P,160./3.,160.)>1.);
        TArray<FHOERoadSectionPlan> Parts;
        if(!TestTrue(TEXT("Natural fitted curve section slice"),FHOERoadProfileMath::Slice(Plan,1000.,Parts,Error)))return false;
        bool Exact=true;
        for(int32 I=1;I<Parts.Num();++I)
        {
            const auto& A=Parts[I-1];const auto& B=Parts[I];const auto& L=A.Strips[0];const auto& Rr=B.Strips[0];
            for(int32 C=0;C<7;++C){const int32 J=L.Vertices.Num()-7+C;Exact&=(L.Vertices[J]+A.SourceLocalOrigin).Equals(Rr.Vertices[C]+B.SourceLocalOrigin,.000001)&&L.UV0[J]==Rr.UV0[C]&&L.UV1[J]==Rr.UV1[C]&&L.Normals[J]==Rr.Normals[C]&&L.Colors[J]==Rr.Colors[C];}
        }
        TestTrue(TEXT("Natural curves retain exact seam"),Exact);
        auto Bad=S;Bad[2].NaturalGroundZ[1]+=500.;
        TestFalse(TEXT("Steep natural cross section rejected"),FHOERoadProfileMath::Build(Bad,P,EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges,400.,Plan,Error));
        Bad=S;Bad[1].NaturalGroundZ.Reset();
        TestFalse(TEXT("Missing full cross trace rejected"),FHOERoadProfileMath::Build(Bad,P,EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges,400.,Plan,Error));
    }
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERoadRoadsideTest,"HOE.Forgebox.Road.InterruptedRoadside",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERoadRoadsideTest::RunTest(const FString& Parameters)
{
    auto P=FHOERoadProfile::ForKind(EHOERoadProfileKind::CobbledIntercity);
    P.bLeftFence=P.bRightFence=true;P.bInterruptedFenceRuns=true;P.bRoadLamps=true;P.bLampLights=true;P.LampSideMode=0;
    FHOERoadsideExclusion X;X.StartCm=15000.;X.EndCm=15500.;X.Side=0;P.RoadsideExclusions.Add(X);
    X.StartCm=15300.;X.EndCm=15800.;P.RoadsideExclusions.Add(X);
    auto Rows=Straight(321,100.,0.);FHOERoadPlan Full;FString Error;
    if(!TestTrue(TEXT("320m two-sided interrupted fence and alternating lamps"),FHOERoadProfileMath::Build(Rows,P,EHOERoadTerrainFit::AuthoredDatum,0.,Full,Error))){AddError(Error);return false;}
    TestTrue(TEXT("Fence posts both sides"),Full.Posts.ContainsByPredicate([](const FHOERoadFenceInstance& A){return A.Side==-1;})&&Full.Posts.ContainsByPredicate([](const FHOERoadFenceInstance& A){return A.Side==1;}));
    TArray<FVector2D> Gaps={FVector2D(10000.,10400.),FVector2D(15000.,15800.),FVector2D(20400.,20800.),FVector2D(30800.,31200.)};
    bool Clear=true,Terminals=true,Arms=true;
    for(const auto& Pn:Full.Panels)for(const auto& G:Gaps)Clear&=!(Pn.StartDistanceCm<G.Y-.001&&Pn.EndDistanceCm>G.X+.001);
    for(const auto& G:Gaps)for(int32 Side:{-1,1})
    {
        Terminals&=Full.Posts.ContainsByPredicate([&](const FHOERoadFenceInstance& A){return A.Side==Side&&FMath::IsNearlyEqual(A.DistanceCm,G.X,.001);});
        Terminals&=Full.Posts.ContainsByPredicate([&](const FHOERoadFenceInstance& A){return A.Side==Side&&FMath::IsNearlyEqual(A.DistanceCm,G.Y,.001);});
    }
    for(const auto& L:Full.Lamps)
    {
        for(const auto& G:Gaps)Clear&=L.DistanceCm<G.X-.001||L.DistanceCm>G.Y+.001;
        Arms&=L.Transform.TransformVectorNoScale(FVector(0,1,0)).Y*L.Side<-.99;
    }
    TestTrue(TEXT("No panels or lamps crossing regular/merged explicit gaps"),Clear);
    TestTrue(TEXT("Exact terminal posts on both sides of every opening"),Terminals);
    TestTrue(TEXT("Lamp arms face roadway"),Arms&&Full.Lamps.Num()>5);
    TArray<FHOERoadSectionPlan> Parts;
    if(!TestTrue(TEXT("Unique roadside section slicing"),FHOERoadProfileMath::Slice(Full,10000.,Parts,Error)))return false;
    int32 Posts=0,Panels=0,Lamps=0;bool Own=true;
    for(int32 I=0;I<Parts.Num();++I)
    {
        auto& A=Parts[I];Posts+=A.Posts.Num();Panels+=A.Panels.Num();Lamps+=A.Lamps.Num();
        for(const auto& L:A.Lamps)Own&=L.DistanceCm>=A.StartCm&&(L.DistanceCm<A.EndCm||(I==Parts.Num()-1&&L.DistanceCm<=A.EndCm));
    }
    TestTrue(TEXT("Every roadside piece uniquely owned"),Own&&Posts==Full.Posts.Num()&&Panels==Full.Panels.Num()&&Lamps==Full.Lamps.Num());
    auto Bad=P;Bad.RoadsideExclusions[0].EndCm=Bad.RoadsideExclusions[0].StartCm;
    TestFalse(TEXT("Invalid exclusion rejected"),FHOERoadProfileMath::Build(Rows,Bad,EHOERoadTerrainFit::AuthoredDatum,0.,Full,Error));
    return true;
}
#endif
