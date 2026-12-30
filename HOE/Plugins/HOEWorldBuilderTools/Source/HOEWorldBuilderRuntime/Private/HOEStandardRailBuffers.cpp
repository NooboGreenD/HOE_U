#include "HOEStandardRailVehicles.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

namespace
{
struct FRecipe{const TCHAR* Family;const TCHAR* Prefix;double Front,Rear,Y;};
const FRecipe Recipes[]={
    {TEXT("Locomotive_232"),TEXT("SM_StdLoco_232"),762,-807,91},
    {TEXT("Tender"),TEXT("SM_StdTender"),383,-383,91},
    {TEXT("DayCoach"),TEXT("SM_StdDayCoach"),1036,-1036,92.5},
    {TEXT("CompartmentCoach"),TEXT("SM_StdCompartmentCoach"),1036,-1036,92.5},
    {TEXT("MailCoach"),TEXT("SM_StdMailCoach"),886,-886,92.5},
    {TEXT("Boxcar"),TEXT("SM_StdBoxcar"),736,-736,92.5},
    {TEXT("Flatcar"),TEXT("SM_StdFlatcar"),786,-786,92.5},
    {TEXT("Gondola"),TEXT("SM_StdGondola"),636,-636,92.5}
};
const TCHAR* Suffix[]={TEXT("FrontLeft"),TEXT("FrontRight"),TEXT("RearLeft"),TEXT("RearRight")};
const FString Base=TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Meshes/");
UStaticMesh* MeshAt(const FString& Folder,const FString& Name){const FString Path=Base+Folder+TEXT("/")+Name+TEXT(".")+Name;return LoadObject<UStaticMesh>(nullptr,*Path);}
UStaticMeshComponent* CosmeticPart(AActor* Owner,UStaticMesh* Mesh,const FVector& Pivot)
{
    if(!IsValid(Owner)||!Mesh)return nullptr;
    auto* C=NewObject<UStaticMeshComponent>(Owner,NAME_None,RF_Transient);C->SetupAttachment(Owner->GetRootComponent());C->SetMobility(EComponentMobility::Movable);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetStaticMesh(Mesh);C->SetRelativeLocation(Pivot);C->RegisterComponent();return C;
}
void EndState(AActor* Owner,double& Front,double& Rear)
{
    Front=Rear=0.;if(!Owner||!Owner->GetWorld())return;
    for(TActorIterator<AHOEStandardRailVehicle> It(Owner->GetWorld());It;++It)
    {
        if(*It==Owner)
        {
            Rear=It->ConsistWagons.Num()>0?2.:(It->ShuntReadyWagon?8.:0.);return;
        }
        if(It->ShuntReadyWagon.Get()==Owner)Front=8.;
        for(int32 I=0;I<It->ConsistWagons.Num();++I)if(It->ConsistWagons[I].Get()==Owner)
        {
            Front=2.;Rear=I+1<It->ConsistWagons.Num()?2.:(It->ShuntReadyWagon?8.:0.);return;
        }
    }
}
}
void InitStandardBufferRig(AActor* Owner,UStaticMeshComponent* Body,FHOEStandardBufferRuntime& Rig,bool bLocomotive)
{
    if(!Owner||!Body||!Body->GetStaticMesh()||Rig.bReady)return;
    const FString Original=Body->GetStaticMesh()->GetName();const FRecipe* Match=nullptr;
    for(const auto& R:Recipes)if(Original==FString(R.Prefix)+TEXT("_Body")){Match=&R;break;}
    if(bLocomotive&&!Rig.Saddle)Rig.Saddle=CosmeticPart(Owner,MeshAt(TEXT("Locomotive_232_SaddleRefinement"),TEXT("SM_StdLoco_232_BoilerSaddleStructure")),FVector::ZeroVector);
    if(!Match)return;
    const FString Folder=FString(TEXT("StandardBufferRig/"))+Match->Family;
    UStaticMesh* Variant=MeshAt(Folder,FString(Match->Prefix)+TEXT("_Body_BufferRig"));if(!Variant)return;
    UStaticMesh* Heads[4];for(int32 I=0;I<4;++I){Heads[I]=MeshAt(Folder,FString(Match->Prefix)+TEXT("_BufferHead_")+Suffix[I]);if(!Heads[I])return;}
    // All four independent heads must be present before the original shell is replaced.
    Body->SetStaticMesh(Variant);
    for(int32 I=0;I<4;++I)
    {
        const FVector Pivot(I<2?Match->Front:Match->Rear,(I%2==0?1.:-1.)*Match->Y,103.);
        Rig.Pivots.Add(Pivot);Rig.Heads.Add(CosmeticPart(Owner,Heads[I],Pivot));
    }
    Rig.bReady=true;
}
void UpdateStandardBufferRig(AActor* Owner,FHOEStandardBufferRuntime& Rig)
{
    if(!Rig.bReady||Rig.Heads.Num()!=4||Rig.Pivots.Num()!=4)return;
    double Front,Rear;EndState(Owner,Front,Rear);
    for(int32 I=0;I<4;++I)if(auto* C=Rig.Heads[I].Get())C->SetRelativeLocation(Rig.Pivots[I]+FVector(I<2?Front:-Rear,0,0));
}