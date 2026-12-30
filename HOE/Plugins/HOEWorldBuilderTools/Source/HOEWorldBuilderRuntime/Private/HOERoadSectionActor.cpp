#include "HOERoadSectionActor.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

namespace
{
void InstallFence(UHierarchicalInstancedStaticMeshComponent* C,UStaticMesh* Mesh,const TArray<FHOERoadFenceInstance>& Plan,bool bCollision)
{
    C->ClearInstances();C->SetStaticMesh(Mesh);C->SetCollisionProfileName(bCollision?TEXT("BlockAll"):TEXT("NoCollision"));C->SetCanEverAffectNavigation(bCollision);
    if(!Mesh||!Plan.Num())return;
    TArray<FTransform> Transforms;Transforms.Reserve(Plan.Num());for(const auto& P:Plan)Transforms.Add(P.Transform);
    C->AddInstances(Transforms,false,false,bCollision);
}
}

AHOERoadSectionActor::AHOERoadSectionActor()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RoadSectionRoot")));GetRootComponent()->SetMobility(EComponentMobility::Static);
    RoadMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("SectionRoadSurface"));RoadMesh->SetupAttachment(GetRootComponent());RoadMesh->SetMobility(EComponentMobility::Static);
    RoadMesh->SetCollisionProfileName(TEXT("BlockAll"));RoadMesh->SetGenerateOverlapEvents(false);RoadMesh->bUseComplexAsSimpleCollision=true;RoadMesh->bUseAsyncCooking=false;
    FencePosts=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("SectionFencePosts"));FencePosts->SetupAttachment(GetRootComponent());FencePosts->SetMobility(EComponentMobility::Static);FencePosts->SetGenerateOverlapEvents(false);FencePosts->SetCollisionProfileName(TEXT("NoCollision"));FencePosts->SetCanEverAffectNavigation(false);
    FencePanels=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("SectionFencePanels"));FencePanels->SetupAttachment(GetRootComponent());FencePanels->SetMobility(EComponentMobility::Static);FencePanels->SetGenerateOverlapEvents(false);FencePanels->SetCollisionProfileName(TEXT("NoCollision"));FencePanels->SetCanEverAffectNavigation(false);
    LampPosts=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("SectionLampPosts"));LampPosts->SetupAttachment(GetRootComponent());LampPosts->SetMobility(EComponentMobility::Static);LampPosts->SetGenerateOverlapEvents(false);LampPosts->SetCollisionProfileName(TEXT("NoCollision"));LampPosts->SetCanEverAffectNavigation(false);
    PrimaryActorTick.bCanEverTick=false;SetReplicates(false);bEnableAutoLODGeneration=false;
}
void AHOERoadSectionActor::Install(const FHOERoadSectionPlan& P,const TArray<UMaterialInterface*>& Mats,UStaticMesh* PostMesh,UStaticMesh* PanelMesh,bool bRoadCollision,bool bFenceCollision,UStaticMesh* LampMesh,const FHOERoadProfile& Profile)
{
    check(P.Strips.Num()==3&&Mats.Num()==3);SourceStartCm=P.StartCm;SourceEndCm=P.EndCm;StationCount=P.LastRow-P.FirstRow+1;
    RoadMesh->ClearAllMeshSections();RoadMesh->SetCollisionProfileName(bRoadCollision?TEXT("BlockAll"):TEXT("NoCollision"));
    for(int32 I=0;I<P.Strips.Num();++I)
    {
        const auto& S=P.Strips[I];if(!S.Vertices.Num())continue;
        TArray<FProcMeshTangent> T;T.Reserve(S.Tangents.Num());for(const FVector& V:S.Tangents)T.Emplace(V,false);
        TArray<FVector2D> Empty;RoadMesh->CreateMeshSection_LinearColor(I,S.Vertices,S.Triangles,S.Normals,S.UV0,S.UV1,Empty,Empty,S.Colors,T,bRoadCollision,false);RoadMesh->SetMaterial(I,Mats[I]);
    }
    InstallFence(FencePosts,PostMesh,P.Posts,bFenceCollision);InstallFence(FencePanels,PanelMesh,P.Panels,bFenceCollision);
    InstallFence(LampPosts,LampMesh,P.Lamps,false);AHOERoadProfileActor::InstallRoadsideLights(this,GetRootComponent(),LampLightComponents,P.Lamps,Profile);
}
