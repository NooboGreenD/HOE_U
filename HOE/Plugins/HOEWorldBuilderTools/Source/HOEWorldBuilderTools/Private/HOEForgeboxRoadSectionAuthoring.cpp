#include "HOEForgeboxRoadSectionAuthoring.h"
#include "HOERoadProfileActor.h"
#include "HOERoadSectionActor.h"
#include "Components/PointLightComponent.h"
#include "ProceduralMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionHelpers.h"
#include "WorldPartition/WorldPartitionActorDescInstance.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxRoadSectionAuthoring"
namespace
{
UWorld* SafeWorld(AHOERoadProfileActor* S,FString& Status)
{
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(S)||S->GetWorld()!=W||!S->GetActorGuid().IsValid())
    {Status=TEXT("Select a road profile source in the editor outside Play.");return nullptr;}
    if(UWorldPartition* WP=W->GetWorldPartition())
    {
        bool bAllLoaded=true;
        FWorldPartitionHelpers::ForEachActorDescInstance<AHOERoadSectionActor>(WP,[&](const FWorldPartitionActorDescInstance* Desc)
        {
            if(!Desc->IsLoaded()||!IsValid(Desc->GetActor()))bAllLoaded=false;
            return bAllLoaded;
        });
        if(!bAllLoaded){Status=TEXT("Load all generated road sections in this partitioned world before rebuilding, validating or restoring; no changes made.");return nullptr;}
    }
    return W;
}
bool FindSections(UWorld* W,const FGuid& Guid,TArray<AHOERoadSectionActor*>& Found,FString& Status)
{
    Found.Reset();TSet<int32> Indices;
    for(TActorIterator<AHOERoadSectionActor> It(W);It;++It)
    {
        auto* A=*It;if(A->SourceGuid!=Guid)continue;
        if(A->SectionIndex<0||Indices.Contains(A->SectionIndex)){Status=TEXT("Duplicate/invalid road section identity; refusing mutation.");return false;}
        Indices.Add(A->SectionIndex);Found.Add(A);
    }
    Found.Sort([](const AHOERoadSectionActor& A,const AHOERoadSectionActor& B){return A.SectionIndex<B.SectionIndex;});
    for(int32 I=0;I<Found.Num();++I)if(Found[I]->SectionIndex!=I){Status=TEXT("Road section indices incomplete; repair/Undo before regeneration.");return false;}
    return true;
}
void CaptureSource(AHOERoadSectionActor* First,AHOERoadProfileActor* S)
{
    if(First->bSourceStateCaptured)return;
    First->bSourceStateCaptured=true;First->bSourceEditorOnly=S->bIsEditorOnlyActor;First->bSourceHidden=S->IsHidden();First->bSourceCollision=S->GetActorEnableCollision();
    First->bSourceRoadVisible=S->RoadMesh->IsVisible();First->bSourcePostsVisible=S->FencePosts->IsVisible();First->bSourcePanelsVisible=S->FencePanels->IsVisible();First->bSourceLampsVisible=S->LampPosts->IsVisible();First->SourceLightVisibility.Reset();for(UPointLightComponent* L:S->LampLightComponents)First->SourceLightVisibility.Add(IsValid(L)&&L->IsVisible());
}
void ModifySource(AHOERoadProfileActor* S){S->Modify();S->RoadMesh->Modify();S->FencePosts->Modify();S->FencePanels->Modify();S->LampPosts->Modify();for(UPointLightComponent* L:S->LampLightComponents)if(L)L->Modify();}
void DisableSource(AHOERoadProfileActor* S)
{
    ModifySource(S);S->bIsEditorOnlyActor=true;S->SetActorHiddenInGame(true);S->SetActorEnableCollision(false);
    S->RoadMesh->SetVisibility(false);S->FencePosts->SetVisibility(false);S->FencePanels->SetVisibility(false);S->LampPosts->SetVisibility(false);for(UPointLightComponent* L:S->LampLightComponents)if(L)L->SetVisibility(false);S->MarkPackageDirty();
}
void RestoreSourceFlags(AHOERoadProfileActor* S,AHOERoadSectionActor* First)
{
    ModifySource(S);S->bIsEditorOnlyActor=First->bSourceEditorOnly;S->SetActorHiddenInGame(First->bSourceHidden);S->SetActorEnableCollision(First->bSourceCollision);
    S->RoadMesh->SetVisibility(First->bSourceRoadVisible);S->FencePosts->SetVisibility(First->bSourcePostsVisible);S->FencePanels->SetVisibility(First->bSourcePanelsVisible);S->LampPosts->SetVisibility(First->bSourceLampsVisible);for(int32 I=0;I<S->LampLightComponents.Num();++I)if(auto* L=S->LampLightComponents[I].Get())L->SetVisibility(First->SourceLightVisibility.IsValidIndex(I)?First->SourceLightVisibility[I]:true);S->MarkPackageDirty();
}
TArray<UMaterialInterface*> Materials(AHOERoadProfileActor* S)
{
    UMaterialInterface* Road=IsValid(S->CarriagewayMaterial)?S->CarriagewayMaterial.Get():UMaterial::GetDefaultMaterial(MD_Surface);
    return {Road,IsValid(S->LeftShoulderMaterial)?S->LeftShoulderMaterial.Get():Road,IsValid(S->RightShoulderMaterial)?S->RightShoulderMaterial.Get():Road};
}
FTransform SectionTransform(AHOERoadProfileActor* Source,const FHOERoadSectionPlan& P)
{
    FTransform T=Source->GetActorTransform();T.SetLocation(T.TransformPosition(P.SourceLocalOrigin));return T;
}
const FProcMeshSection* GetStrip(UProceduralMeshComponent* C,int32 I){return I<C->GetNumSections()?C->GetProcMeshSection(I):nullptr;}
bool MatchActualRoad(AHOERoadSectionActor* A,const FHOERoadSectionPlan& Expected,const TArray<UMaterialInterface*>& M,bool bCollision,double& PosError,double& UVError)
{
    auto* C=A->RoadMesh.Get();if(!C||C->GetNumSections()>3||(C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)!=bCollision)return false;
    for(int32 I=0;I<3;++I)
    {
        const auto& S=Expected.Strips[I];const FProcMeshSection* P=GetStrip(C,I);
        if(S.Vertices.IsEmpty()){if(P&&!P->ProcVertexBuffer.IsEmpty())return false;continue;}
        if(!P||P->ProcVertexBuffer.Num()!=S.Vertices.Num()||P->ProcIndexBuffer.Num()!=S.Triangles.Num()||C->GetMaterial(I)!=M[I]||P->bEnableCollision!=bCollision)return false;
        for(int32 J=0;J<S.Vertices.Num();++J)
        {
            const auto& V=P->ProcVertexBuffer[J];PosError=FMath::Max(PosError,FVector::Dist(V.Position,S.Vertices[J]));
            UVError=FMath::Max(UVError,FVector2D::Distance(V.UV0,S.UV0[J]));UVError=FMath::Max(UVError,FVector2D::Distance(V.UV1,S.UV1[J]));
            if(!V.Normal.Equals(S.Normals[J],1.e-6)||!V.Tangent.TangentX.Equals(S.Tangents[J],1.e-6)||V.Tangent.bFlipTangentY||V.Color!=S.Colors[J].ToFColor(false))return false;
        }
        for(int32 J=0;J<S.Triangles.Num();++J)if(P->ProcIndexBuffer[J]!=uint32(S.Triangles[J]))return false;
    }
    return PosError<.01&&UVError==0.;
}
bool MatchFence(UHierarchicalInstancedStaticMeshComponent* C,const TArray<FHOERoadFenceInstance>& Expected,UStaticMesh* Mesh,bool bCollision,const FTransform& World,double& Error)
{
    if(!C||C->GetInstanceCount()!=Expected.Num()||(C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)!=bCollision||C->GetStaticMesh()!=Mesh)return false;
    for(int32 I=0;I<Expected.Num();++I)
    {
        FTransform Actual;if(!C->GetInstanceTransform(I,Actual,true))return false;
        const FTransform& Local=Expected[I].Transform;
        Error=FMath::Max(Error,FVector::Dist(Actual.GetLocation(),World.TransformPosition(Local.GetLocation())));
        if(!Actual.GetRotation().Equals(World.TransformRotation(Local.GetRotation()),1.e-5)||!Actual.GetScale3D().Equals(World.GetScale3D()*Local.GetScale3D(),1.e-4))return false;
    }
    return Error<.05;
}
bool MatchSeam(AHOERoadSectionActor* A,AHOERoadSectionActor* B,double& PosError,double& UVError)
{
    if(A->SourceEndCm!=B->SourceStartCm||A->StationCount<2||B->StationCount<2)return false;
    for(int32 I=0;I<3;++I)
    {
        const FProcMeshSection* X=GetStrip(A->RoadMesh,I),*Y=GetStrip(B->RoadMesh,I);
        const int32 Xn=X?X->ProcVertexBuffer.Num():0,Yn=Y?Y->ProcVertexBuffer.Num():0;if(!Xn&&!Yn)continue;
        if(!Xn||!Yn||Xn%A->StationCount||Yn%B->StationCount)return false;
        const int32 Cols=Xn/A->StationCount;if(Cols!=Yn/B->StationCount||Cols<2)return false;
        for(int32 C=0;C<Cols;++C)
        {
            const auto& P=X->ProcVertexBuffer[(A->StationCount-1)*Cols+C];const auto& Q=Y->ProcVertexBuffer[C];
            PosError=FMath::Max(PosError,FVector::Dist(A->RoadMesh->GetComponentTransform().TransformPosition(P.Position),B->RoadMesh->GetComponentTransform().TransformPosition(Q.Position)));
            UVError=FMath::Max(UVError,FVector2D::Distance(P.UV0,Q.UV0));UVError=FMath::Max(UVError,FVector2D::Distance(P.UV1,Q.UV1));
            if(!P.Normal.Equals(Q.Normal,1.e-6)||!P.Tangent.TangentX.Equals(Q.Tangent.TangentX,1.e-6)||P.Tangent.bFlipTangentY!=Q.Tangent.bFlipTangentY||P.Color!=Q.Color)return false;
        }
    }
    return PosError<.01&&UVError==0.;
}
}

AHOERoadProfileActor* UHOEForgeboxRoadSectionAuthoring::CreateRoadProfile(EHOERoadProfileKind Kind,FVector Location,FString& Status)
{
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!W->GetCurrentLevel()||Location.ContainsNaN()){Status=TEXT("Create a road in an editable world outside Play at a finite location.");return nullptr;}
    const TCHAR* Key=nullptr;const TCHAR* Label=nullptr;
    switch(Kind)
    {
    case EHOERoadProfileKind::CobbledIntercity:Key=TEXT("Cobble");Label=TEXT("HOE Road Cobbled Intercity");break;
    case EHOERoadProfileKind::RuralGravel:Key=TEXT("Gravel");Label=TEXT("HOE Road Rural Gravel");break;
    case EHOERoadProfileKind::DirtCartRoad:Key=TEXT("Dirt");Label=TEXT("HOE Road Dirt Cart");break;
    case EHOERoadProfileKind::Footpath:Key=TEXT("Footpath");Label=TEXT("HOE Road Footpath");break;
    default:Status=TEXT("Unknown independent road profile.");return nullptr;
    }
    const FString Root=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfiles/");
    auto Mat=[&](const TCHAR* Part){const FString Name=FString(TEXT("M_RoadProfile_"))+Part;return LoadObject<UMaterialInterface>(nullptr,*(Root+TEXT("Materials/")+Name+TEXT(".")+Name));};
    auto Mesh=[&](const TCHAR* Part){const FString Name=FString(TEXT("SM_RoadProfile_Fence_"))+Part;return LoadObject<UStaticMesh>(nullptr,*(Root+TEXT("Meshes/")+Name+TEXT(".")+Name));};
    UMaterialInterface* Surface=Mat(Key);UMaterialInterface* Shoulder=Mat(TEXT("Shoulder"));UStaticMesh* Post=Mesh(TEXT("PostA"));UStaticMesh* Panel=Mesh(TEXT("Rail"));
    if(!Surface||!Shoulder||!Post||!Panel){Status=TEXT("Independent road art is missing; nothing created.");return nullptr;}
    FScopedTransaction Tx(LOCTEXT("CreateRoadProfile","HOE: Create independent road profile"));
    FActorSpawnParameters P;P.OverrideLevel=W->GetCurrentLevel();P.ObjectFlags|=RF_Transactional;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* A=W->SpawnActor<AHOERoadProfileActor>(AHOERoadProfileActor::StaticClass(),FTransform(FRotator::ZeroRotator,Location),P);
    if(!A){Tx.Cancel();Status=TEXT("Unable to create independent road actor.");return nullptr;}
    A->Modify();A->SetActorLabel(Label);A->CarriagewayMaterial=Surface;A->LeftShoulderMaterial=Shoulder;A->RightShoulderMaterial=Shoulder;
    A->FencePostMesh=Post;A->FencePanelMesh=Panel;A->TerrainFit=EHOERoadTerrainFit::AuthoredDatum;
    if(!A->ApplyProfile(Kind)){Status=A->GenerationStatus;W->EditorDestroyActor(A,true);Tx.Cancel();return nullptr;}
    // Art manifest uses 2m repeat and actual 200cm X panel. Keep fences disabled until user opts in in Profile.
    A->Profile.UVAlongTileCm=200.f;A->Profile.UVAcrossTileCm=200.f;A->Profile.FencePanelNativeLengthCm=200.f;A->RebuildRoad();
    if(!A->bLastBuildValid){Status=A->GenerationStatus;W->EditorDestroyActor(A,true);Tx.Cancel();return nullptr;}
    A->MarkPackageDirty();Status=TEXT("Independent road created at authored crown datum. Edit PathSpline/Profile; optional fences and Landscape fit are explicit settings. No terrain changed.");return A;
}
TArray<AHOERoadSectionActor*> UHOEForgeboxRoadSectionAuthoring::BuildRoadSections(AHOERoadProfileActor* Source,float MaxCm,bool bDisableSourceOutput,FString& Status)
{
    if(!bDisableSourceOutput){Status=TEXT("Explicitly opt in to hiding source road/fence meshes and disabling source collision before section output.");return {};}
    UWorld* W=SafeWorld(Source,Status);if(!W)return {};
    if(!Source->bLastBuildValid||!Source->RoadMesh||!Source->FencePosts||!Source->FencePanels||!Source->LampPosts){Status=TEXT("First build a valid road source with assigned art.");return {};}
    FHOERoadPlan Full;TArray<FHOERoadStation> Rows;TArray<FHOERoadSectionPlan> Plans;
    if(!Source->BuildPlan(Full,Rows,Status)||!FHOERoadProfileMath::Slice(Full,MaxCm,Plans,Status))return {};
    if((Full.Posts.Num()&&!IsValid(Source->FencePostMesh))||(Full.Panels.Num()&&!IsValid(Source->FencePanelMesh)))
    {Status=TEXT("Enabled fences require valid post/panel meshes.");return {};}
    if(Full.Lamps.Num()&&!IsValid(Source->RoadLampMesh)){Status=TEXT("Enabled lamps need a measured profile lamp mesh.");return {};}
    TArray<AHOERoadSectionActor*> Previous;if(!FindSections(W,Source->GetActorGuid(),Previous,Status))return {};
    if(Previous.Num()&&!Previous[0]->bSourceStateCaptured){Status=TEXT("Missing road source visibility snapshot; no changes made.");return {};}
    const auto M=Materials(Source);FScopedTransaction Tx(LOCTEXT("SplitRoad","HOE: Generate independent road sections"));
    TArray<AHOERoadSectionActor*> Result=Previous;
    // Allocate all missing actors before changing existing outputs or source.
    for(int32 I=Result.Num();I<Plans.Num();++I)
    {
        FActorSpawnParameters P;P.OverrideLevel=Source->GetLevel();P.ObjectFlags|=RF_Transactional;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* A=W->SpawnActor<AHOERoadSectionActor>(AHOERoadSectionActor::StaticClass(),SectionTransform(Source,Plans[I]),P);
        if(!A){for(int32 J=Previous.Num();J<Result.Num();++J)W->EditorDestroyActor(Result[J],true);Tx.Cancel();Status=TEXT("Cannot allocate road section actor; prior source/output preserved.");return {};}
        Result.Add(A);
    }
    for(int32 I=0;I<Plans.Num();++I)
    {
        auto* A=Result[I];A->Modify();A->RoadMesh->Modify();A->FencePosts->Modify();A->FencePanels->Modify();A->LampPosts->Modify();for(UPointLightComponent* L:A->LampLightComponents)if(L)L->Modify();
        A->SetActorTransform(SectionTransform(Source,Plans[I]),false,nullptr,ETeleportType::TeleportPhysics);A->SourceGuid=Source->GetActorGuid();A->SectionIndex=I;A->MaxSectionLengthCm=MaxCm;
        A->SetActorLabel(FString::Printf(TEXT("%s_Section_%03d"),*Source->GetActorLabel(),I));A->SetFolderPath(Source->GetFolderPath());if(A->CanChangeIsSpatiallyLoadedFlag())A->SetIsSpatiallyLoaded(true);
        A->Install(Plans[I],M,Source->FencePostMesh,Source->FencePanelMesh,Source->bRoadCollision,Source->bFenceCollision,Source->RoadLampMesh,Source->Profile);A->MarkPackageDirty();
    }
    CaptureSource(Result[0],Source);DisableSource(Source);
    for(int32 I=Result.Num()-1;I>=Plans.Num();--I)if(!W->EditorDestroyActor(Result[I],true))
    {Status=TEXT("Cannot remove stale road output. Undo before retrying.");return {};}
    Result.SetNum(Plans.Num());Status=FString::Printf(TEXT("Generated %d independently serialized road actors, %d unique posts/%d panels, %d lamps; original path/profile intact, source mesh/fence/lamp display/collision disabled."),Result.Num(),Full.Posts.Num(),Full.Panels.Num(),Full.Lamps.Num());return Result;
}
bool UHOEForgeboxRoadSectionAuthoring::ValidateRoadSections(AHOERoadProfileActor* Source,FString& Status)
{
    UWorld* W=SafeWorld(Source,Status);if(!W)return false;
    TArray<AHOERoadSectionActor*> Found;if(!FindSections(W,Source->GetActorGuid(),Found,Status))return false;
    if(!Found.Num()||!Found[0]->bSourceStateCaptured||!Source->bIsEditorOnlyActor||Source->GetActorEnableCollision()||Source->RoadMesh->IsVisible()||Source->FencePosts->IsVisible()||Source->FencePanels->IsVisible()||(Source->Profile.bRoadLamps&&Source->LampPosts->IsVisible()))
    {Status=TEXT("Missing road output or visible/colliding authoring source.");return false;}
    FHOERoadPlan Full;TArray<FHOERoadStation> Rows;TArray<FHOERoadSectionPlan> Expected;
    if(!Source->BuildPlan(Full,Rows,Status)||!FHOERoadProfileMath::Slice(Full,Found[0]->MaxSectionLengthCm,Expected,Status))return false;
    if(Expected.Num()!=Found.Num()){Status=TEXT("Source has changed; rebuild road sections before use.");return false;}
    const auto M=Materials(Source);double DataPos=0.,SeamPos=0.,UVError=0.,FenceError=0.;int32 Posts=0,Panels=0,Lamps=0;
    for(int32 I=0;I<Found.Num();++I)
    {
        auto* A=Found[I];const auto& P=Expected[I];const FTransform Want=SectionTransform(Source,P);
        if(A->SourceStartCm!=P.StartCm||A->SourceEndCm!=P.EndCm||A->MaxSectionLengthCm!=Found[0]->MaxSectionLengthCm||A->StationCount!=P.LastRow-P.FirstRow+1||!A->GetActorTransform().Equals(Want,.0001)||!A->GetIsSpatiallyLoaded()||A->IsEditorOnly())
        {Status=FString::Printf(TEXT("Stale or invalid road section datum/identity %d; rebuild."),I);return false;}
        if(!MatchActualRoad(A,P,M,Source->bRoadCollision,DataPos,UVError)||!MatchFence(A->FencePosts,P.Posts,Source->FencePostMesh,Source->bFenceCollision,Want,FenceError)||!MatchFence(A->FencePanels,P.Panels,Source->FencePanelMesh,Source->bFenceCollision,Want,FenceError)||!MatchFence(A->LampPosts,P.Lamps,Source->RoadLampMesh,false,Want,FenceError))
        {Status=FString::Printf(TEXT("Road section %d diverges from exact source data or fence transforms (mesh %.8fcm, UV %.8f, fence %.8fcm)."),I,DataPos,UVError,FenceError);return false;}
        Posts+=A->FencePosts->GetInstanceCount();Panels+=A->FencePanels->GetInstanceCount();Lamps+=A->LampPosts->GetInstanceCount();
        if(A->LampLightComponents.Num()!=(Source->Profile.bLampLights?P.Lamps.Num():0)){Status=TEXT("Road section lamp light count mismatch.");return false;}
        for(int32 J=0;J<A->LampLightComponents.Num();++J){const auto* L=A->LampLightComponents[J].Get();if(!IsValid(L)||!L->GetRelativeLocation().Equals(P.Lamps[J].Transform.TransformPosition(Source->Profile.LampEmitterLocalCm),.001)){Status=TEXT("Road section lamp emitter mismatch.");return false;}}
        if(I>0&&!MatchSeam(Found[I-1],A,SeamPos,UVError))
        {Status=FString::Printf(TEXT("Nonidentical actual installed road seam %d/%d (%.8fcm, UV %.8f)."),I-1,I,SeamPos,UVError);return false;}
    }
    if(Posts!=Full.Posts.Num()||Panels!=Full.Panels.Num()||Lamps!=Full.Lamps.Num()){Status=TEXT("Fence count/ownership mismatch.");return false;}
    Status=FString::Printf(TEXT("%d road actors, %d exact seams; mesh data %.8fcm, seam %.8fcm, UV0+UV1 exact %.8f; normals/tangents/colors/index data match; %d unique posts/%d panels, fence transform %.8fcm."),Found.Num(),Found.Num()-1,DataPos,SeamPos,UVError,Posts,Panels,FenceError);return true;
}
bool UHOEForgeboxRoadSectionAuthoring::RestoreRoadSource(AHOERoadProfileActor* Source,FString& Status)
{
    UWorld* W=SafeWorld(Source,Status);if(!W)return false;
    TArray<AHOERoadSectionActor*> Found;if(!FindSections(W,Source->GetActorGuid(),Found,Status))return false;
    if(!Found.Num()||!Found[0]->bSourceStateCaptured){Status=TEXT("No road section output/source snapshot found.");return false;}
    const FScopedTransaction Tx(LOCTEXT("RestoreRoad","HOE: Restore unsplit road source"));
    for(int32 I=Found.Num()-1;I>0;--I)if(!W->EditorDestroyActor(Found[I],true)){Status=TEXT("Cannot remove all road sections. Source remains disabled; Undo before retrying.");return false;}
    RestoreSourceFlags(Source,Found[0]);
    if(!W->EditorDestroyActor(Found[0],true)){DisableSource(Source);Status=TEXT("Cannot remove last road section; source remains disabled. Undo before retrying.");return false;}
    Status=TEXT("Removed only this source's generated road sections and restored original source road/fence visibility and collision.");return true;
}
#undef LOCTEXT_NAMESPACE


