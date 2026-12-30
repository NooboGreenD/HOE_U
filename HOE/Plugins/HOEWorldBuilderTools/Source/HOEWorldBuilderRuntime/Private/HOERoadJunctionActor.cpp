#include "HOERoadJunctionActor.h"
#include "Algo/Reverse.h"
#include "Components/SceneComponent.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInterface.h"

namespace
{
double CrossXY(const FVector& A,const FVector& B,const FVector& C)
{return (B.X-A.X)*(C.Y-A.Y)-(B.Y-A.Y)*(C.X-A.X);}
double DistXY(const FVector& A,const FVector& B){return FVector2D(A-B).Size();}
struct FTerminalVertex
{
    FVector P,N,T;FVector2D UV0,UV1;FLinearColor Color;
};
bool TrimStrip(const FHOERoadMeshSection& Src,int32 Rows,int32 A,int32 B,FHOERoadMeshSection& Dst)
{
    if(Src.Vertices.IsEmpty())return Src.Triangles.IsEmpty();
    const int32 Count=Src.Vertices.Num(),Cols=Count/Rows;
    if(Cols<2||Cols*Rows!=Count||Src.Normals.Num()!=Count||Src.Tangents.Num()!=Count||Src.UV0.Num()!=Count||
       Src.UV1.Num()!=Count||Src.Colors.Num()!=Count||Src.Triangles.Num()!=(Rows-1)*(Cols-1)*6)return false;
    for(int32 I=A*Cols;I<(B+1)*Cols;++I)
    {Dst.Vertices.Add(Src.Vertices[I]);Dst.Normals.Add(Src.Normals[I]);Dst.Tangents.Add(Src.Tangents[I]);Dst.UV0.Add(Src.UV0[I]);Dst.UV1.Add(Src.UV1[I]);Dst.Colors.Add(Src.Colors[I]);}
    const int32 First=A*Cols,Limit=(B+1)*Cols,Stride=(Cols-1)*6;
    for(int32 I=A*Stride;I<B*Stride;++I){const int32 V=Src.Triangles[I];if(V<First||V>=Limit)return false;Dst.Triangles.Add(V-First);}
    return true;
}
bool AppendTerminal(const FHOERoadMeshSection& Src,int32 Rows,int32 Row,const FTransform& T,TArray<FTerminalVertex>& Out)
{
    if(Src.Vertices.IsEmpty())return true;
    const int32 Cols=Src.Vertices.Num()/Rows;
    if(Cols<2||Cols*Rows!=Src.Vertices.Num())return false;
    for(int32 C=0;C<Cols;++C)
    {
        const int32 I=Row*Cols+C;const FVector P=T.TransformPosition(Src.Vertices[I]);
        if(!Out.IsEmpty()&&Out.Last().P.Equals(P,.000001))continue;
        Out.Add({P,T.TransformVectorNoScale(Src.Normals[I]),T.TransformVectorNoScale(Src.Tangents[I]),Src.UV0[I],Src.UV1[I],Src.Colors[I]});
    }
    return true;
}
struct FOrderedArm{double Angle=0.;int32 Index=0;TArray<FTerminalVertex> Row;};
bool ValidPiece(const FHOERoadFenceInstance& P,double Start,double End,double Buffer,bool bTrimStart,bool bPanel)
{
    const double L=bPanel?P.StartDistanceCm:P.DistanceCm,R=bPanel?P.EndDistanceCm:P.DistanceCm;
    return L>=Start-.0001&&R<=End+.0001&&(bTrimStart?L>=Start+Buffer:R<=End-Buffer);
}
// Polygon boundary overlap of distinct trimmed ribbons is rejected conservatively. Height-separated crossings
// elsewhere are out of scope of this explicit junction; author them as separate roads, not same node.
bool SegmentsCross(const FVector& A,const FVector& B,const FVector& C,const FVector& D)
{
    if(FMath::Max(A.X,B.X)<FMath::Min(C.X,D.X)||FMath::Max(C.X,D.X)<FMath::Min(A.X,B.X)||
       FMath::Max(A.Y,B.Y)<FMath::Min(C.Y,D.Y)||FMath::Max(C.Y,D.Y)<FMath::Min(A.Y,B.Y))return false;
    const double W=CrossXY(A,B,C),X=CrossXY(A,B,D),Y=CrossXY(C,D,A),Z=CrossXY(C,D,B);
    return W*X<-.00001&&Y*Z<-.00001;
}
TArray<FVector> Outline(const FHOERoadPlan& P,const FTransform& T)
{
    TArray<FVector> V;for(const FVector& X:P.LeftOuterEdges)V.Add(T.TransformPosition(X));
    for(int32 I=P.RightOuterEdges.Num()-1;I>=0;--I)V.Add(T.TransformPosition(P.RightOuterEdges[I]));
    return V;
}
bool ContainsXY(const TArray<FVector>& Loop,const FVector& P)
{
    bool Inside=false;for(int32 I=0,J=Loop.Num()-1;I<Loop.Num();J=I++)
    {
        const FVector& A=Loop[I],&B=Loop[J];
        if((A.Y>P.Y)!=(B.Y>P.Y)&&P.X<(B.X-A.X)*(P.Y-A.Y)/(B.Y-A.Y)+A.X)Inside=!Inside;
    }
    return Inside;
}
}
bool FHOERoadJunctionMath::Build(const TArray<FHOERoadJunctionArmInput>& Inputs,const FVector& Center,float MaxGrade,FHOERoadJunctionPlan& Out,FString& Error)
{
    Error.Reset();
    if(Inputs.Num()<2||Inputs.Num()>4||Center.ContainsNaN()||!FMath::IsFinite(MaxGrade)||MaxGrade<1.f||MaxGrade>25.f)
    {Error=TEXT("Explicit junction requires 2-4 arms, finite center and bounded grade.");return false;}
    FHOERoadJunctionPlan P;P.WorldCenter=Center;TArray<FOrderedArm> Ordered;
    for(int32 I=0;I<Inputs.Num();++I)
    {
        const auto& A=Inputs[I];const auto& S=A.Source;const int32 N=S.SampleCount;
        if(N<3||N>FHOERoadProfileMath::MaxStations||S.DistancesCm.Num()!=N||S.CrownCenters.Num()!=N||S.LeftOuterEdges.Num()!=N||
           S.RightOuterEdges.Num()!=N||S.Strips.Num()!=3||!A.SourceToWorld.GetScale3D().Equals(FVector::OneVector,.001)||
           !FMath::IsFinite(A.RequestedTrimCm)||A.RequestedTrimCm<100.||A.RequestedTrimCm>10000.||
           !FMath::IsFinite(A.RoadsideClearanceCm)||A.RoadsideClearanceCm<0.||A.RoadsideClearanceCm>2000.)
        {Error=TEXT("Arm requires valid sampled road and bounded explicit trim/clearance.");return false;}
        const int32 Endpoint=A.bTrimStart?0:N-1;
        if(DistXY(A.SourceToWorld.TransformPosition(S.CrownCenters[Endpoint]),Center)>100.)
        {Error=TEXT("Arm endpoint is not at selected junction center; no automatic crossing.");return false;}
        int32 Row=INDEX_NONE;
        if(A.bTrimStart){for(int32 J=1;J<N-1;++J)if(S.DistancesCm[J]-S.DistancesCm[0]>=A.RequestedTrimCm){Row=J;break;}}
        else{for(int32 J=N-2;J>0;--J)if(S.DistancesCm.Last()-S.DistancesCm[J]>=A.RequestedTrimCm){Row=J;break;}}
        if(Row==INDEX_NONE){Error=TEXT("Arm too short to trim exact sampled terminal row.");return false;}
        const int32 First=A.bTrimStart?Row:0,Last=A.bTrimStart?N-1:Row;
        auto& Arm=P.Arms.AddDefaulted_GetRef();Arm.SourceRow=Row;Arm.bTrimStart=A.bTrimStart;
        auto& D=Arm.Trimmed;D.SampleCount=Last-First+1;D.LengthCm=S.DistancesCm[Last]-S.DistancesCm[First];
        D.MinWidthCm=S.MinWidthCm;D.MaxWidthCm=S.MaxWidthCm;D.MaxAbsGradePct=S.MaxAbsGradePct;D.WorstBendRadiusCm=S.WorstBendRadiusCm;
        for(int32 J=First;J<=Last;++J){D.DistancesCm.Add(S.DistancesCm[J]);D.CrownCenters.Add(S.CrownCenters[J]);D.LeftOuterEdges.Add(S.LeftOuterEdges[J]);D.RightOuterEdges.Add(S.RightOuterEdges[J]);}
        for(const auto& M:S.Strips)if(!TrimStrip(M,N,First,Last,D.Strips.AddDefaulted_GetRef())){Error=TEXT("Invalid arm strip topology.");return false;}
        const double Start=S.DistancesCm[First],End=S.DistancesCm[Last];
        auto Filter=[&](const TArray<FHOERoadFenceInstance>& Src,TArray<FHOERoadFenceInstance>& Dst,bool bPanel)
        {for(const auto& X:Src)if(ValidPiece(X,Start,End,A.RoadsideClearanceCm,A.bTrimStart,bPanel))Dst.Add(X);};
        Filter(S.Posts,D.Posts,false);Filter(S.Panels,D.Panels,true);Filter(S.Lamps,D.Lamps,false);
        auto& O=Ordered.AddDefaulted_GetRef();O.Index=I;
        // LH shoulder, lane, RH shoulder are actual shared vertex rows.
        for(int32 Strip:{1,0,2})if(!AppendTerminal(S.Strips[Strip],N,Row,A.SourceToWorld,O.Row)){Error=TEXT("Invalid terminal data.");return false;}
        if(!A.bTrimStart)Algo::Reverse(O.Row);
        if(O.Row.Num()<3){Error=TEXT("Terminal row too short.");return false;}
        for(const auto& X:O.Row)Arm.ExactTerminalWorld.Add(X.P);
        const FVector Mid=A.SourceToWorld.TransformPosition(S.CrownCenters[Row]);
        const FVector W=Mid-Center;O.Angle=FMath::Atan2(W.Y,W.X);if(O.Angle<0.)O.Angle+=2.*PI;
        if(DistXY(Mid,Center)<100.){Error=TEXT("Trim row too close to node.");return false;}
        for(int32 J=0;J<O.Row.Num();++J)
        {
            const FVector X=O.Row[J].P;const double Run=DistXY(X,Center);
            if(Run<1.||FMath::Abs(X.Z-Center.Z)*100.>MaxGrade*Run+.001||
                (J>0&&CrossXY(Center,O.Row[J-1].P,X)<=.00001))
            {Error=TEXT("Grade-separated, acute, or folded terminal row.");return false;}
        }
    }
    // Trimmed arms must not overlap outside the patch. Full outline check bounded by source row budget.
    for(int32 I=0;I<Inputs.Num();++I)for(int32 J=I+1;J<Inputs.Num();++J)
    {
        const auto A=Outline(P.Arms[I].Trimmed,Inputs[I].SourceToWorld),B=Outline(P.Arms[J].Trimmed,Inputs[J].SourceToWorld);
        for(int32 X=0;X<A.Num();++X)for(int32 Y=0;Y<B.Num();++Y)
            if(SegmentsCross(A[X],A[(X+1)%A.Num()],B[Y],B[(Y+1)%B.Num()])){Error=TEXT("Trimmed arm outlines overlap outside junction; increase trim or straighten approaches.");return false;}
        if(ContainsXY(A,B[0])||ContainsXY(B,A[0])){Error=TEXT("Trimmed arm lies within another arm.");return false;}
    }
    Ordered.Sort([](const FOrderedArm& A,const FOrderedArm& B){return A.Angle<B.Angle;});
    TArray<FTerminalVertex> Perimeter;
    for(int32 I=0;I<Ordered.Num();++I)
    {
        const double Delta=Ordered[(I+1)%Ordered.Num()].Angle-Ordered[I].Angle+(I==Ordered.Num()-1?2.*PI:0.);
        if(Delta<FMath::DegreesToRadians(25.)){Error=TEXT("Junction arms nearly parallel; choose larger angle/trim.");return false;}
        Perimeter.Append(Ordered[I].Row);
    }
    for(int32 I=0;I<Perimeter.Num();++I)
        if(CrossXY(Center,Perimeter[I].P,Perimeter[(I+1)%Perimeter.Num()].P)<=.00001)
        {Error=TEXT("Junction polygon is not star-shaped; larger trim or explicit custom node required.");return false;}
    auto& M=P.Patch;M.Vertices.Add(FVector::ZeroVector);M.Normals.Add(FVector::UpVector);M.Tangents.Add(FVector::ForwardVector);
    M.UV0.Emplace(Center.X/200.,Center.Y/200.);M.UV1.Emplace(0.,0.);M.Colors.Add(FLinearColor::White);
    for(const auto& X:Perimeter){M.Vertices.Add(X.P-Center);M.Normals.Add(X.N);M.Tangents.Add(X.T);M.UV0.Add(X.UV0);M.UV1.Add(X.UV1);M.Colors.Add(X.Color);}
    for(int32 I=0;I<Perimeter.Num();++I)M.Triangles.Append({0,1+(I+1)%Perimeter.Num(),1+I}); // clockwise UE
    Out=MoveTemp(P);Error=TEXT("Explicit junction patch and exact trimmed arm rows validated; no landscape changes.");return true;
}
AHOERoadJunctionActor::AHOERoadJunctionActor()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("JunctionRoot")));GetRootComponent()->SetMobility(EComponentMobility::Static);
    JunctionMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("JunctionSurface"));JunctionMesh->SetupAttachment(GetRootComponent());
    JunctionMesh->SetMobility(EComponentMobility::Static);JunctionMesh->SetCollisionProfileName(TEXT("BlockAll"));JunctionMesh->SetGenerateOverlapEvents(false);
    JunctionMesh->bUseComplexAsSimpleCollision=true;JunctionMesh->bUseAsyncCooking=false;PrimaryActorTick.bCanEverTick=false;SetReplicates(false);
}
void AHOERoadJunctionActor::Install(const FHOERoadJunctionPlan& Plan,UMaterialInterface* Material)
{
    const auto& M=Plan.Patch;TArray<FProcMeshTangent> T;for(const auto& X:M.Tangents)T.Emplace(X,false);TArray<FVector2D> Empty;
    JunctionMesh->ClearAllMeshSections();JunctionMesh->CreateMeshSection_LinearColor(0,M.Vertices,M.Triangles,M.Normals,M.UV0,M.UV1,Empty,Empty,M.Colors,T,true,false);JunctionMesh->SetMaterial(0,Material);
    ArmCount=Plan.Arms.Num();
}
