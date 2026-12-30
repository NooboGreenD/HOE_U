#include "HOERiverSectionActor.h"
#include "Components/SceneComponent.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInterface.h"

namespace
{
bool SliceMesh(const FHOERiverMeshSection& Src,int32 Rows,int32 A,int32 B,const FVector& Origin,FHOERiverMeshSection& Dst)
{
    const int32 Count=Src.Vertices.Num(),Cols=Count/Rows;
    if(Cols<2||Count!=Cols*Rows||Src.Normals.Num()!=Count||Src.Tangents.Num()!=Count||
       Src.Colors.Num()!=Count||Src.UV0.Num()!=Count||Src.UV1.Num()!=Count||Src.Triangles.Num()!=(Rows-1)*(Cols-1)*6)return false;
    for(int32 I=A*Cols;I<(B+1)*Cols;++I)
    {
        Dst.Vertices.Add(Src.Vertices[I]-Origin);Dst.Normals.Add(Src.Normals[I]);Dst.Tangents.Add(Src.Tangents[I]);
        Dst.Colors.Add(Src.Colors[I]);Dst.UV0.Add(Src.UV0[I]);Dst.UV1.Add(Src.UV1[I]);
    }
    const int32 First=A*Cols,Limit=(B+1)*Cols,Stride=(Cols-1)*6;
    for(int32 I=A*Stride;I<B*Stride;++I)
    {
        const int32 V=Src.Triangles[I];if(V<First||V>=Limit)return false;Dst.Triangles.Add(V-First);
    }
    return true;
}
void InstallMeshes(UProceduralMeshComponent* C,const TArray<FHOERiverMeshSection>& Sections,
    const TArray<UMaterialInterface*>& Materials,bool Collision,bool Reverse)
{
    C->SetCollisionProfileName(Collision?TEXT("BlockAll"):TEXT("NoCollision"));
    for(int32 I=0;I<Sections.Num();++I)
    {
        const auto& S=Sections[I];TArray<FProcMeshTangent> T;T.Reserve(S.Tangents.Num());
        for(const auto& V:S.Tangents)T.Emplace(V,Reverse);
        const TArray<FVector2D> Empty;
        C->CreateMeshSection_LinearColor(I,S.Vertices,S.Triangles,S.Normals,S.UV0,S.UV1,Empty,Empty,S.Colors,T,Collision,false);
        C->SetMaterial(I,Materials[I]);
    }
}
}

bool FHOERiverSectionMath::Slice(const FHOERiverPlan& Source,const TArray<FHOERiverStation>& Stations,
    double MaxLengthCm,TArray<FHOERiverSectionPlan>& Out,FString& Error)
{
    Error.Reset();const int32 Rows=Stations.Num();
    if(Rows<2||Rows!=Source.SampleCount||Source.WaterSections.Num()!=3||Source.ChannelSections.Num()!=5||
       !FMath::IsFinite(MaxLengthCm)||MaxLengthCm<1000.||MaxLengthCm>100000.)
    {Error=TEXT("Expected validated river rows and section length 10-1000m.");return false;}
    for(int32 I=1;I<Rows;++I)
    {
        const double Span=Stations[I].DistanceCm-Stations[I-1].DistanceCm;
        if(!FMath::IsFinite(Span)||Span<=0.||Span>MaxLengthCm)
        {Error=TEXT("Invalid source station spacing; adjust sampling.");return false;}
    }
    TArray<FHOERiverSectionPlan> Result;
    for(int32 A=0;A<Rows-1;)
    {
        int32 B=A+1;while(B+1<Rows&&Stations[B+1].DistanceCm-Stations[A].DistanceCm<=MaxLengthCm)++B;
        auto& P=Result.AddDefaulted_GetRef();P.SourceLocalOrigin=Stations[A+(B-A)/2].Center;
        P.FirstRow=A;P.LastRow=B;P.StartCm=Stations[A].DistanceCm;P.EndCm=Stations[B].DistanceCm;
        for(const auto& S:Source.WaterSections)
            if(!SliceMesh(S,Rows,A,B,P.SourceLocalOrigin,P.Water.AddDefaulted_GetRef()))
            {Error=TEXT("Unexpected validated water grid topology.");return false;}
        for(const auto& S:Source.ChannelSections)
            if(!SliceMesh(S,Rows,A,B,P.SourceLocalOrigin,P.Channel.AddDefaulted_GetRef()))
            {Error=TEXT("Unexpected validated channel grid topology.");return false;}
        A=B;
    }
    Out=MoveTemp(Result);
    Error=FString::Printf(TEXT("Prepared %d independent sections from %d original rows; no resampling."),Out.Num(),Rows);
    return true;
}

AHOERiverSectionActor::AHOERiverSectionActor()
{
    PrimaryActorTick.bCanEverTick=false;SetReplicates(false);bEnableAutoLODGeneration=false;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("RiverSectionRoot"));RootComponent->SetMobility(EComponentMobility::Static);
    WaterMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("SectionWater"));WaterMesh->SetupAttachment(RootComponent);WaterMesh->SetMobility(EComponentMobility::Static);WaterMesh->SetCollisionProfileName(TEXT("NoCollision"));WaterMesh->SetGenerateOverlapEvents(false);WaterMesh->SetCanEverAffectNavigation(false);WaterMesh->SetCastShadow(false);
    ChannelMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("SectionChannel"));ChannelMesh->SetupAttachment(RootComponent);ChannelMesh->SetMobility(EComponentMobility::Static);ChannelMesh->SetCollisionProfileName(TEXT("BlockAll"));ChannelMesh->SetGenerateOverlapEvents(false);
    ChannelMesh->bUseComplexAsSimpleCollision=true;ChannelMesh->bUseAsyncCooking=false;
}
void AHOERiverSectionActor::Install(const FHOERiverSectionPlan& P,const TArray<UMaterialInterface*>& W,
    const TArray<UMaterialInterface*>& C,bool Collision,bool Reverse)
{
    check(P.Water.Num()==3&&P.Channel.Num()==5&&W.Num()==3&&C.Num()==5);
    SourceStartCm=P.StartCm;SourceEndCm=P.EndCm;StationCount=P.LastRow-P.FirstRow+1;
    InstallMeshes(WaterMesh,P.Water,W,false,Reverse);
    InstallMeshes(ChannelMesh,P.Channel,C,Collision,Reverse);
}

