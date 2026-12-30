#include "HOEForgeboxRoadJunctionAuthoring.h"
#include "HOERoadProfileActor.h"
#include "HOERoadSectionActor.h"
#include "HOERoadJunctionActor.h"
#include "ProceduralMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionHelpers.h"
#include "WorldPartition/WorldPartitionActorDescInstance.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxRoadJunctionAuthoring"
namespace
{
UWorld* SafeWorld(FString& Status)
{
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W){Status=TEXT("Use junction tools only in the editor outside Play.");return nullptr;}
    if(UWorldPartition* WP=W->GetWorldPartition())
    {
        bool Loaded=true;
        FWorldPartitionHelpers::ForEachActorDescInstance<AHOERoadSectionActor>(WP,[&](const FWorldPartitionActorDescInstance* D){Loaded&=D->IsLoaded()&&IsValid(D->GetActor());return Loaded;});
        if(Loaded)FWorldPartitionHelpers::ForEachActorDescInstance<AHOERoadJunctionActor>(WP,[&](const FWorldPartitionActorDescInstance* D){Loaded&=D->IsLoaded()&&IsValid(D->GetActor());return Loaded;});
        if(!Loaded){Status=TEXT("Load all road sections and junction actors before changing graph.");return nullptr;}
    }
    return W;
}
bool SourceValid(AHOERoadProfileActor* A,UWorld* W){return IsValid(A)&&A->GetWorld()==W&&A->GetActorGuid().IsValid()&&A->RoadMesh&&A->FencePosts&&A->FencePanels&&A->LampPosts&&A->bLastBuildValid;}
void ModSource(AHOERoadProfileActor* A)
{A->Modify();A->RoadMesh->Modify();A->FencePosts->Modify();A->FencePanels->Modify();A->LampPosts->Modify();for(UPointLightComponent* L:A->LampLightComponents)if(L)L->Modify();}
FHOERoadJunctionSourceState Capture(AHOERoadProfileActor* A,bool TrimStart)
{
    FHOERoadJunctionSourceState S;S.SourceGuid=A->GetActorGuid();S.bTrimStart=TrimStart;
    S.bEditorOnly=A->bIsEditorOnlyActor;S.bHidden=A->IsHidden();S.bCollision=A->GetActorEnableCollision();
    S.bRoadVisible=A->RoadMesh->IsVisible();S.bPostsVisible=A->FencePosts->IsVisible();S.bPanelsVisible=A->FencePanels->IsVisible();S.bLampsVisible=A->LampPosts->IsVisible();
    for(UPointLightComponent* L:A->LampLightComponents)S.LightVisibility.Add(IsValid(L)&&L->IsVisible());return S;
}
void Suppress(AHOERoadProfileActor* A)
{
    ModSource(A);A->bIsEditorOnlyActor=true;A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);
    A->RoadMesh->SetVisibility(false);A->FencePosts->SetVisibility(false);A->FencePanels->SetVisibility(false);A->LampPosts->SetVisibility(false);
    for(UPointLightComponent* L:A->LampLightComponents)if(L)L->SetVisibility(false);A->MarkPackageDirty();
}
void Restore(AHOERoadProfileActor* A,const FHOERoadJunctionSourceState& S)
{
    ModSource(A);A->bIsEditorOnlyActor=S.bEditorOnly;A->SetActorHiddenInGame(S.bHidden);A->SetActorEnableCollision(S.bCollision);
    A->RoadMesh->SetVisibility(S.bRoadVisible);A->FencePosts->SetVisibility(S.bPostsVisible);A->FencePanels->SetVisibility(S.bPanelsVisible);A->LampPosts->SetVisibility(S.bLampsVisible);
    for(int32 I=0;I<A->LampLightComponents.Num();++I)if(auto* L=A->LampLightComponents[I].Get())L->SetVisibility(S.LightVisibility.IsValidIndex(I)?S.LightVisibility[I]:true);A->MarkPackageDirty();
}
TArray<UMaterialInterface*> Mats(AHOERoadProfileActor* A)
{
    auto* M=IsValid(A->CarriagewayMaterial)?A->CarriagewayMaterial.Get():UMaterial::GetDefaultMaterial(MD_Surface);
    return {M,IsValid(A->LeftShoulderMaterial)?A->LeftShoulderMaterial.Get():M,IsValid(A->RightShoulderMaterial)?A->RightShoulderMaterial.Get():M};
}
struct FOutputPlan{int32 Arm=0;FHOERoadSectionPlan Plan;};
bool Calculate(UWorld* W,const TArray<AHOERoadProfileActor*>& Sources,const TArray<bool>& TrimStarts,FVector Center,double Trim,double MaxSection,bool RequireLandscape,
    FHOERoadJunctionPlan& Node,TArray<FOutputPlan>& Outputs,FString& Status)
{
    TArray<FHOERoadJunctionArmInput> Input;TSet<FGuid> Ids;
    if(Sources.Num()<2||Sources.Num()>4||Sources.Num()!=TrimStarts.Num()){Status=TEXT("Select 2–4 sources and explicit endpoints.");return false;}
    for(int32 I=0;I<Sources.Num();++I)
    {
        auto* A=Sources[I];if(!SourceValid(A,W)||Ids.Contains(A->GetActorGuid())||!A->bRoadCollision){Status=TEXT("Invalid, duplicate or noncolliding junction source.");return false;}Ids.Add(A->GetActorGuid());
        auto& X=Input.AddDefaulted_GetRef();X.SourceToWorld=A->GetActorTransform();X.bTrimStart=TrimStarts[I];X.RequestedTrimCm=Trim;
        TArray<FHOERoadStation> Rows;if(!A->BuildPlan(X.Source,Rows,Status))return false;
        if((X.Source.Posts.Num()&&!IsValid(A->FencePostMesh))||(X.Source.Panels.Num()&&!IsValid(A->FencePanelMesh))||(X.Source.Lamps.Num()&&!IsValid(A->RoadLampMesh)))
        {Status=TEXT("Assign measured roadside meshes before joining.");return false;}
    }
    if(!FHOERoadJunctionMath::Build(Input,Center,12.f,Node,Status))return false;
    // Actual Landscape-only support: check member vertices and every patch triangle centroid (no props).
    if(RequireLandscape)
    {
        UClass* Landscape=LoadClass<AActor>(nullptr,TEXT("/Script/Landscape.LandscapeProxy"));
        if(!Landscape){Status=TEXT("Landscape support class unavailable.");return false;}
        auto Check=[&](const FVector& Local)
        {
            const FVector P=Local+Center;FCollisionQueryParams Q(SCENE_QUERY_STAT(HOERoadJunctionSupport),false);
            for(int32 J=0;J<64;++J)
            {
                FHitResult H;if(!W->LineTraceSingleByChannel(H,P+FVector(0,0,5000),P-FVector(0,0,5000),ECC_Visibility,Q)||!H.bBlockingHit)break;
                auto* A=H.GetActor();if(!IsValid(A))break;
                if(A->IsA(Landscape))return P.Z-H.ImpactPoint.Z>=-1.&&P.Z-H.ImpactPoint.Z<=15.;
                Q.AddIgnoredActor(A);
            }
            return false;
        };
        for(const auto& P:Node.Patch.Vertices)if(!Check(P)){Status=TEXT("Missing or unsupported junction Landscape vertex; no terrain changed.");return false;}
        for(int32 I=0;I<Node.Patch.Triangles.Num();I+=3)
        {
            const auto& V=Node.Patch.Vertices;const auto& Tri=Node.Patch.Triangles;
            if(!Check((V[Tri[I]]+V[Tri[I+1]]+V[Tri[I+2]])/3.)){Status=TEXT("Unsupported junction triangle interior; no terrain changed.");return false;}
        }
    }
    Outputs.Reset();
    for(int32 I=0;I<Node.Arms.Num();++I)
    {
        TArray<FHOERoadSectionPlan> Parts;if(!FHOERoadProfileMath::Slice(Node.Arms[I].Trimmed,MaxSection,Parts,Status))return false;
        for(auto& P:Parts){auto& O=Outputs.AddDefaulted_GetRef();O.Arm=I;O.Plan=MoveTemp(P);}
    }
    return true;
}
FTransform OutputTransform(AHOERoadProfileActor* S,const FHOERoadSectionPlan& P){FTransform T=S->GetActorTransform();T.SetLocation(T.TransformPosition(P.SourceLocalOrigin));return T;}
bool Resolve(UWorld* W,AHOERoadJunctionActor* Node,TArray<AHOERoadProfileActor*>& Sources,TArray<AHOERoadSectionActor*>& Outputs,FString& Status)
{
    if(!IsValid(Node)||Node->GetWorld()!=W||!Node->JunctionGuid.IsValid()||Node->SourceStates.Num()<2){Status=TEXT("Select valid authored junction node.");return false;}
    for(const auto& S:Node->SourceStates)
    {
        AHOERoadProfileActor* Found=nullptr;
        for(TActorIterator<AHOERoadProfileActor> I(W);I;++I)if(I->GetActorGuid()==S.SourceGuid){if(Found){Status=TEXT("Duplicate source GUID.");return false;}Found=*I;}
        if(!IsValid(Found)||Found->GetWorld()!=W||!Found->RoadMesh||!Found->FencePosts||!Found->FencePanels||!Found->LampPosts){Status=TEXT("Missing/unloaded junction source; refusing mutation.");return false;}Sources.Add(Found);
    }
    for(TActorIterator<AHOERoadSectionActor> I(W);I;++I)if(I->SourceGuid==Node->JunctionGuid)Outputs.Add(*I);
    Outputs.Sort([](const AHOERoadSectionActor& A,const AHOERoadSectionActor& B){return A.SectionIndex<B.SectionIndex;});
    if(Outputs.Num()!=Node->OutputCount){Status=TEXT("Missing/unloaded junction output; refusing mutation.");return false;}
    for(int32 I=0;I<Outputs.Num();++I)if(Outputs[I]->SectionIndex!=I){Status=TEXT("Duplicate/stale junction output.");return false;}
    return true;
}
bool MatchMesh(UProceduralMeshComponent* C,int32 I,const FHOERoadMeshSection& S)
{
    const FProcMeshSection* P=I<C->GetNumSections()?C->GetProcMeshSection(I):nullptr;
    if(S.Vertices.IsEmpty())return !P||P->ProcVertexBuffer.IsEmpty();
    if(!P||!P->bEnableCollision||P->ProcVertexBuffer.Num()!=S.Vertices.Num()||P->ProcIndexBuffer.Num()!=S.Triangles.Num())return false;
    for(int32 J=0;J<S.Vertices.Num();++J)
    {
        const auto& V=P->ProcVertexBuffer[J];
        if(!V.Position.Equals(S.Vertices[J],.001)||!V.UV0.Equals(S.UV0[J],.001)||!V.UV1.Equals(S.UV1[J],.001)||
           !V.Normal.Equals(S.Normals[J],1.e-6)||!V.Tangent.TangentX.Equals(S.Tangents[J],1.e-6)||V.Color!=S.Colors[J].ToFColor(false))return false;
    }
    for(int32 J=0;J<S.Triangles.Num();++J)if(P->ProcIndexBuffer[J]!=uint32(S.Triangles[J]))return false;
    return true;
}
bool MatchProps(UHierarchicalInstancedStaticMeshComponent* C,const TArray<FHOERoadFenceInstance>& Plan)
{
    if(!C||C->GetInstanceCount()!=Plan.Num())return false;
    for(int32 J=0;J<Plan.Num();++J){FTransform Actual;if(!C->GetInstanceTransform(J,Actual,false)||!Actual.Equals(Plan[J].Transform,.001))return false;}
    return true;
}
}
AHOERoadJunctionActor* UHOEForgeboxRoadJunctionAuthoring::BuildRoadJunction(const TArray<AHOERoadProfileActor*>& Sources,const TArray<bool>& TrimStarts,FVector Center,
    float Trim,float MaxSection,UMaterialInterface* Material,bool RequireLandscape,bool DisableOriginals,FString& Status)
{
    UWorld* W=SafeWorld(Status);if(!W)return nullptr;
    if(!DisableOriginals||!Material){Status=TEXT("Explicit opt-in to source suppression and a junction surface material required.");return nullptr;}
    for(auto* S:Sources)
    {
        if(!SourceValid(S,W)||S->bIsEditorOnlyActor||!S->GetActorEnableCollision()){Status=TEXT("Source is already sectioned/suppressed; restore first.");return nullptr;}
        for(TActorIterator<AHOERoadSectionActor> I(W);I;++I)if(I->SourceGuid==S->GetActorGuid()){Status=TEXT("Restore prior road sections before explicit junction authoring.");return nullptr;}
    }
    FHOERoadJunctionPlan Plan;TArray<FOutputPlan> Output;
    if(!Calculate(W,Sources,TrimStarts,Center,Trim,MaxSection,RequireLandscape,Plan,Output,Status))return nullptr;
    FScopedTransaction Tx(LOCTEXT("BuildRoadJunction","HOE: build explicit road junction"));
    FActorSpawnParameters Spawn;Spawn.OverrideLevel=Sources[0]->GetLevel();Spawn.ObjectFlags|=RF_Transactional;
    Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Node=W->SpawnActor<AHOERoadJunctionActor>(AHOERoadJunctionActor::StaticClass(),FTransform(Center),Spawn);
    if(!Node){Tx.Cancel();Status=TEXT("Cannot allocate junction node.");return nullptr;}
    Node->Modify();Node->JunctionGuid=FGuid::NewGuid();Node->SetActorLabel(TEXT("HOE Explicit Road Junction"));
    Node->TrimLengthCm=Trim;Node->MaxSectionLengthCm=MaxSection;Node->bRequireLandscapeSupport=RequireLandscape;
    TArray<AHOERoadSectionActor*> Created;
    for(const auto& O:Output)
    {
        auto* S=Sources[O.Arm];Spawn.OverrideLevel=S->GetLevel();
        auto* A=W->SpawnActor<AHOERoadSectionActor>(AHOERoadSectionActor::StaticClass(),OutputTransform(S,O.Plan),Spawn);
        if(!A){for(auto* X:Created)W->EditorDestroyActor(X,true);W->EditorDestroyActor(Node,true);Tx.Cancel();Status=TEXT("Cannot allocate output; original sources retained.");return nullptr;}
        Created.Add(A);
    }
    for(int32 I=0;I<Output.Num();++I)
    {
        const auto& O=Output[I];auto* S=Sources[O.Arm];auto* A=Created[I];A->Modify();A->SourceGuid=Node->JunctionGuid;A->SectionIndex=I;A->MaxSectionLengthCm=MaxSection;
        A->SetActorLabel(FString::Printf(TEXT("HOE Junction Arm_%d_Piece_%03d"),O.Arm,I));
        if(A->CanChangeIsSpatiallyLoadedFlag())A->SetIsSpatiallyLoaded(true);
        A->Install(O.Plan,Mats(S),S->FencePostMesh,S->FencePanelMesh,S->bRoadCollision,S->bFenceCollision,S->RoadLampMesh,S->Profile);A->MarkPackageDirty();
    }
    Node->Install(Plan,Material);Node->OutputCount=Created.Num();if(Node->CanChangeIsSpatiallyLoadedFlag())Node->SetIsSpatiallyLoaded(true);
    for(int32 I=0;I<Sources.Num();++I){Node->SourceStates.Add(Capture(Sources[I],TrimStarts[I]));Suppress(Sources[I]);}
    Node->MarkPackageDirty();Status=FString::Printf(TEXT("Explicit %d-arm patch, %d independent trimmed pieces; originals intact and suppressed."),Sources.Num(),Created.Num());return Node;
}
bool UHOEForgeboxRoadJunctionAuthoring::ValidateRoadJunction(AHOERoadJunctionActor* Node,FString& Status)
{
    UWorld* W=SafeWorld(Status);if(!W)return false;
    TArray<AHOERoadProfileActor*> Sources;TArray<AHOERoadSectionActor*> Outputs;
    if(!Resolve(W,Node,Sources,Outputs,Status))return false;
    TArray<bool> Trim;for(const auto& X:Node->SourceStates)Trim.Add(X.bTrimStart);
    for(auto* S:Sources)if(!S->bIsEditorOnlyActor||S->GetActorEnableCollision()||S->RoadMesh->IsVisible()){Status=TEXT("Original source is visible/colliding.");return false;}
    FHOERoadJunctionPlan Plan;TArray<FOutputPlan> Output;
    if(!Calculate(W,Sources,Trim,Node->GetActorLocation(),Node->TrimLengthCm,Node->MaxSectionLengthCm,Node->bRequireLandscapeSupport,Plan,Output,Status))return false;
    if(Output.Num()!=Outputs.Num()||!MatchMesh(Node->JunctionMesh,0,Plan.Patch)){Status=TEXT("Stale patch/output data; restore and rebuild.");return false;}
    for(int32 I=0;I<Output.Num();++I)
    {
        const auto& O=Output[I];auto* A=Outputs[I];auto* S=Sources[O.Arm];
        if(!A->GetActorTransform().Equals(OutputTransform(S,O.Plan),.001)){Status=TEXT("Trimmed arm output transform diverged.");return false;}
        for(int32 J=0;J<3;++J)if(!MatchMesh(A->RoadMesh,J,O.Plan.Strips[J])){Status=TEXT("Trimmed arm mesh diverged.");return false;}
        if(!MatchProps(A->FencePosts,O.Plan.Posts)||!MatchProps(A->FencePanels,O.Plan.Panels)||!MatchProps(A->LampPosts,O.Plan.Lamps)){Status=TEXT("Roadside output mismatch or crossing obstruction.");return false;}
    }
    Status=FString::Printf(TEXT("%d arm junction exact patch/trimmed outputs verified, no duplicate sources."),Sources.Num());return true;
}
bool UHOEForgeboxRoadJunctionAuthoring::RestoreRoadJunction(AHOERoadJunctionActor* Node,FString& Status)
{
    UWorld* W=SafeWorld(Status);if(!W)return false;
    TArray<AHOERoadProfileActor*> Sources;TArray<AHOERoadSectionActor*> Outputs;
    if(!Resolve(W,Node,Sources,Outputs,Status))return false;
    FScopedTransaction Tx(LOCTEXT("RestoreRoadJunction","HOE: restore original road junction sources"));
    for(auto* A:Outputs)if(!W->EditorDestroyActor(A,true)){Status=TEXT("Cannot remove all owned outputs; Undo before retrying.");return false;}
    for(int32 I=0;I<Sources.Num();++I)Restore(Sources[I],Node->SourceStates[I]);
    if(!W->EditorDestroyActor(Node,true)){Status=TEXT("Cannot remove junction patch; Undo.");return false;}
    Status=TEXT("Removed only this explicit node and its trimmed output; original roads restored.");return true;
}
#undef LOCTEXT_NAMESPACE
