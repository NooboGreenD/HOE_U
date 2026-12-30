#if WITH_DEV_AUTOMATION_TESTS
#include "HOERiverSectionActor.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHOERiverSectionSliceTest,"HOE.Forgebox.River.IndependentSections",
    EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FHOERiverSectionSliceTest::RunTest(const FString& Parameters)
{
    const auto Profile=FHOERiverProfile::ForPreset(EHOERiverPreset::WideRiver);
    for(bool Reverse:{false,true})
    {
        TArray<FHOERiverStation> Rows;double Distance=0.;const double Sign=Reverse?1.:-1.;
        for(int32 I=0;I<=360;++I)
        {
            double X=150.*I;auto& R=Rows.AddDefaulted_GetRef();
            R.Center=FVector(1000000.+X,400000.+900.*FMath::Sin(X/6500.),1250.+Sign*X*.012);
            R.Forward=FVector(1.,900./6500.*FMath::Cos(X/6500.),Sign*.012).GetSafeNormal();
            R.WidthScale=1.f+.25f*FMath::Sin(X/11000.);R.DepthScale=1.f+.10f*FMath::Cos(X/4500.);
            if(I>0)Distance+=FVector::Dist(R.Center,Rows[I-1].Center);R.DistanceCm=Distance;
        }
        FHOERiverPlan Full;FString Status;
        if(!TestTrue(TEXT("Validated varied-width curved full river"),FHOERiverSplineMath::Build(Rows,Profile,Reverse,123456.f,Full,Status)))return false;
        TArray<FHOERiverSectionPlan> Parts;
        if(!TestTrue(TEXT("Split with 200m maximum"),FHOERiverSectionMath::Slice(Full,Rows,20000.,Parts,Status)))return false;
        TestEqual(TEXT("540m produces three independent sections"),Parts.Num(),3);
        TArray<int32> WaterTriangles;WaterTriangles.Init(0,3);TArray<int32> ChannelTriangles;ChannelTriangles.Init(0,5);
        const auto Verify=[&](const TArray<FHOERiverMeshSection>& Group,const TArray<FHOERiverMeshSection>& Whole,TArray<int32>& Triangles,const FHOERiverSectionPlan& P)
        {
            for(int32 J=0;J<Group.Num();++J)
            {
                const auto& A=Group[J];const auto& O=Whole[J];const int32 Cols=O.Vertices.Num()/Rows.Num();int32 Offset=P.FirstRow*Cols;
                TestEqual(TEXT("Station count and columns"),A.Vertices.Num(),(P.LastRow-P.FirstRow+1)*Cols);
                for(int32 K=0;K<A.Vertices.Num();++K)
                {
                    const int32 Q=K+Offset;
                    if(!A.Vertices[K].Equals(O.Vertices[Q]-P.SourceLocalOrigin,1.e-10)||A.UV0[K]!=O.UV0[Q]||A.UV1[K]!=O.UV1[Q]||A.Normals[K]!=O.Normals[Q]||A.Tangents[K]!=O.Tangents[Q]||A.Colors[K]!=O.Colors[Q])
                    {AddError(TEXT("Sliced vertex/UV/normal/tangent/color diverged from source plan."));break;}
                }
                const int32 TriStart=P.FirstRow*(Cols-1)*6;
                for(int32 K=0;K<A.Triangles.Num();++K)if(A.Triangles[K]+Offset!=O.Triangles[TriStart+K]){AddError(TEXT("Triangle coverage is not original source interval."));break;}
                Triangles[J]+=A.Triangles.Num();
            }
        };
        for(int32 I=0;I<Parts.Num();++I)
        {
            const auto& P=Parts[I];TestTrue(TEXT("Hard length limit"),P.EndCm-P.StartCm<=20000.);
            if(I>0){TestEqual(TEXT("Shared exact seam row"),P.FirstRow,Parts[I-1].LastRow);TestEqual(TEXT("Shared absolute seam mileage"),P.StartCm,Parts[I-1].EndCm);}
            Verify(P.Water,Full.WaterSections,WaterTriangles,P);Verify(P.Channel,Full.ChannelSections,ChannelTriangles,P);
        }
        for(int32 I=0;I<3;++I)TestEqual(TEXT("No added/dropped water triangles"),WaterTriangles[I],Full.WaterSections[I].Triangles.Num());
        for(int32 I=0;I<5;++I)TestEqual(TEXT("No added/dropped channel triangles"),ChannelTriangles[I],Full.ChannelSections[I].Triangles.Num());
        TestFalse(TEXT("Bad section length rejected without replacing output"),FHOERiverSectionMath::Slice(Full,Rows,1.,Parts,Status));TestEqual(TEXT("Old plan retained"),Parts.Num(),3);
        TestTrue(TEXT("Different bound can rebuild"),FHOERiverSectionMath::Slice(Full,Rows,10000.,Parts,Status));TestEqual(TEXT("100m gives 6 sections"),Parts.Num(),6);
    }
    return true;
}
#endif
