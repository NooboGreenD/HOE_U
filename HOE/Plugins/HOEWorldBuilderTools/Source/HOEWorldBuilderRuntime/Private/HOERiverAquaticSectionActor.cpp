#include "HOERiverAquaticSectionActor.h"
#include "Components/SceneComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
AHOERiverAquaticSectionActor::AHOERiverAquaticSectionActor()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("AquaticSectionRoot")));GetRootComponent()->SetMobility(EComponentMobility::Static);
    Plants=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("AquaticPlants"));Plants->SetupAttachment(GetRootComponent());
    Plants->SetMobility(EComponentMobility::Static);Plants->SetCollisionProfileName(TEXT("NoCollision"));Plants->SetGenerateOverlapEvents(false);Plants->SetCanEverAffectNavigation(false);Plants->SetNumCustomDataFloats(5);Plants->BoundsScale=1.5f;
    PrimaryActorTick.bCanEverTick=false;SetReplicates(false);bEnableAutoLODGeneration=false;
}
void AHOERiverAquaticSectionActor::Install(UStaticMesh* Mesh,const TArray<FHOERiverAquaticInstance>& Data)
{
    Instances=Data;Plants->ClearInstances();Plants->SetStaticMesh(Mesh);Plants->SetNumCustomDataFloats(5);
    TArray<FTransform> Transforms;for(const auto& P:Data)Transforms.Add(P.Transform);Plants->AddInstances(Transforms,false,false,false);
    for(int32 I=0;I<Data.Num();++I)
    {
        const auto& P=Data[I];const float F[]={float(P.FlowDirection.X),float(P.FlowDirection.Y),P.Speed01,P.Phase,P.Strength};
        for(int32 J=0;J<5;++J)Plants->SetCustomDataValue(I,J,F[J],I==Data.Num()-1&&J==4);
    }
}
bool AHOERiverAquaticSectionActor::ValidateInstalled()const
{
    if(!Plants||!Plants->GetStaticMesh()||Plants->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||Plants->GetInstanceCount()!=Instances.Num()||
       Plants->NumCustomDataFloats!=5||Plants->PerInstanceSMCustomData.Num()!=Instances.Num()*5)return false;
    for(int32 I=0;I<Instances.Num();++I)
    {
        const auto& P=Instances[I];FTransform Actual;if(!Plants->GetInstanceTransform(I,Actual,false)||!Actual.Equals(P.Transform,.001))return false;
        const float F[]={float(P.FlowDirection.X),float(P.FlowDirection.Y),P.Speed01,P.Phase,P.Strength};
        for(int32 J=0;J<5;++J)if(!FMath::IsNearlyEqual(F[J],Plants->PerInstanceSMCustomData[I*5+J],.0001f))return false;
    }
    return true;
}
