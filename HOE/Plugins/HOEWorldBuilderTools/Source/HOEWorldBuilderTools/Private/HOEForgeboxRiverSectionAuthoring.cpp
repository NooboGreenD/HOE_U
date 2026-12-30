#include "HOEForgeboxRiverSectionAuthoring.h"
#include "HOERiverSplineActor.h"
#include "HOERiverSectionActor.h"
#include "ProceduralMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionHelpers.h"
#include "WorldPartition/WorldPartitionActorDescInstance.h"
#include "Materials/MaterialInterface.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxRiverSectionAuthoring"
namespace
{
// In WP, refuse editing if any river section descriptor is unloaded. This intentionally conservative guard prevents duplicate output or hiding unloaded stale sections.
UWorld* SafeWorld(AHOERiverSplineActor* S,FString& Status)
{
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(S)||S->GetWorld()!=W||!S->GetActorGuid().IsValid())
    {Status=TEXT("Select a saved-world river source in the editor outside Play.");return nullptr;}
    if(UWorldPartition* WP=W->GetWorldPartition())
    {
        bool bAllLoaded=true;
        FWorldPartitionHelpers::ForEachActorDescInstance<AHOERiverSectionActor>(WP,[&](const FWorldPartitionActorDescInstance* Desc)
        {
            if(!Desc->IsLoaded()||!IsValid(Desc->GetActor()))bAllLoaded=false;
            return bAllLoaded;
        });
        if(!bAllLoaded){Status=TEXT("Load all river section actors before rebuilding/restoring this partitioned world. No changes made.");return nullptr;}
    }
    return W;
}
bool FindSections(UWorld* W,const FGuid& Guid,TArray<AHOERiverSectionActor*>& Found,FString& Status)
{
    Found.Reset();TSet<int32> Indices;
    for(TActorIterator<AHOERiverSectionActor> It(W);It;++It)
    {
        auto* A=*It;if(A->SourceGuid!=Guid)continue;
        if(A->SectionIndex<0||Indices.Contains(A->SectionIndex))
        {Status=TEXT("Duplicate or invalid section identities; refusing to alter existing outputs.");return false;}
        Indices.Add(A->SectionIndex);Found.Add(A);
    }
    Found.Sort([](const AHOERiverSectionActor& A,const AHOERiverSectionActor& B){return A.SectionIndex<B.SectionIndex;});
    for(int32 I=0;I<Found.Num();++I)if(Found[I]->SectionIndex!=I)
    {Status=TEXT("Generated river section indices are incomplete; repair or Undo before rebuilding.");return false;}
    return true;
}
void CaptureSource(AHOERiverSectionActor* First,AHOERiverSplineActor* S)
{
    if(First->bSourceStateCaptured)return;
    First->bSourceStateCaptured=true;First->bSourceEditorOnly=S->bIsEditorOnlyActor;
    First->bSourceHidden=S->IsHidden();First->bSourceCollision=S->GetActorEnableCollision();
    First->bSourceWaterVisible=S->WaterMesh->IsVisible();First->bSourceChannelVisible=S->ChannelMesh->IsVisible();
}
void DisableSource(AHOERiverSplineActor* S)
{
    S->Modify();S->WaterMesh->Modify();S->ChannelMesh->Modify();S->bIsEditorOnlyActor=true;
    S->SetActorHiddenInGame(true);S->SetActorEnableCollision(false);
    S->WaterMesh->SetVisibility(false);S->ChannelMesh->SetVisibility(false);S->MarkPackageDirty();
}
void RestoreSourceFlags(AHOERiverSplineActor* S,AHOERiverSectionActor* First)
{
    S->Modify();S->WaterMesh->Modify();S->ChannelMesh->Modify();S->bIsEditorOnlyActor=First->bSourceEditorOnly;
    S->SetActorHiddenInGame(First->bSourceHidden);S->SetActorEnableCollision(First->bSourceCollision);
    S->WaterMesh->SetVisibility(First->bSourceWaterVisible);S->ChannelMesh->SetVisibility(First->bSourceChannelVisible);S->MarkPackageDirty();
}
bool Materials(AHOERiverSplineActor* S,TArray<UMaterialInterface*>& W,TArray<UMaterialInterface*>& C)
{
    if(!S->WaterMesh||!S->ChannelMesh||S->WaterMesh->GetNumSections()!=3||S->ChannelMesh->GetNumSections()!=5)return false;
    for(int32 I=0;I<3;++I)W.Add(S->WaterMesh->GetMaterial(I));
    for(int32 I=0;I<5;++I)C.Add(S->ChannelMesh->GetMaterial(I));
    if(S->WaterMaterial)W[0]=S->WaterMaterial;if(S->ShallowMaterial)W[1]=W[2]=S->ShallowMaterial;
    if(S->BedMaterial)C[0]=S->BedMaterial;if(S->WetBankMaterial)C[1]=C[2]=S->WetBankMaterial;
    if(S->BankMaterial)C[3]=C[4]=S->BankMaterial;
    for(auto* M:W)if(!IsValid(M))return false;for(auto* M:C)if(!IsValid(M))return false;return true;
}
bool MatchMesh(const UProceduralMeshComponent* A,const UProceduralMeshComponent* B,int32 ACount,int32 BCount,double& PosError,double& UVError)
{
    if(A->GetNumSections()!=B->GetNumSections())return false;
    for(int32 I=0;I<A->GetNumSections();++I)
    {
        const FProcMeshSection* X=const_cast<UProceduralMeshComponent*>(A)->GetProcMeshSection(I);
        const FProcMeshSection* Y=const_cast<UProceduralMeshComponent*>(B)->GetProcMeshSection(I);
        if(!X||!Y||ACount<2||BCount<2||X->ProcVertexBuffer.Num()%ACount||Y->ProcVertexBuffer.Num()%BCount)return false;
        const int32 Cols=X->ProcVertexBuffer.Num()/ACount;
        if(Cols<2||Cols!=Y->ProcVertexBuffer.Num()/BCount||X->ProcIndexBuffer.Num()!=(ACount-1)*(Cols-1)*6||Y->ProcIndexBuffer.Num()!=(BCount-1)*(Cols-1)*6)return false;
        for(int32 C=0;C<Cols;++C)
        {
            const FProcMeshVertex& P=X->ProcVertexBuffer[(ACount-1)*Cols+C];const FProcMeshVertex& Q=Y->ProcVertexBuffer[C];
            PosError=FMath::Max(PosError,FVector::Dist(A->GetComponentTransform().TransformPosition(P.Position),B->GetComponentTransform().TransformPosition(Q.Position)));
            UVError=FMath::Max(UVError,FVector2D::Distance(P.UV0,Q.UV0));UVError=FMath::Max(UVError,FVector2D::Distance(P.UV1,Q.UV1));
            if(!P.Normal.Equals(Q.Normal,1.e-6)||!P.Tangent.TangentX.Equals(Q.Tangent.TangentX,1.e-6)||P.Tangent.bFlipTangentY!=Q.Tangent.bFlipTangentY||P.Color!=Q.Color)return false;
        }
    }
    return PosError<.01&&UVError==0.;
}
}

TArray<AHOERiverSectionActor*> UHOEForgeboxRiverSectionAuthoring::BuildRiverSections(AHOERiverSplineActor* Source,float MaxCm,bool bDisableSourceOutput,FString& Status)
{
    if(!bDisableSourceOutput){Status=TEXT("Explicitly opt in to disabling the intact source actor's mesh display/collision before generating section output.");return {};}
    UWorld* W=SafeWorld(Source,Status);if(!W)return {};
    FHOERiverPlan Full;TArray<FHOERiverStation> Rows;TArray<FHOERiverSectionPlan> Plans;
    if(!Source->BuildPlan(Full,Rows,Status)||!FHOERiverSectionMath::Slice(Full,Rows,MaxCm,Plans,Status))return {};
    TArray<UMaterialInterface*> WM,CM;if(!Materials(Source,WM,CM)){Status=TEXT("Build the source with its assigned materials before sectioning.");return {};}
    TArray<AHOERiverSectionActor*> Previous;if(!FindSections(W,Source->GetActorGuid(),Previous,Status))return {};
    if(Previous.Num()&&!Previous[0]->bSourceStateCaptured){Status=TEXT("Missing generated source visibility snapshot; no changes made.");return {};}
    FScopedTransaction Tx(LOCTEXT("SplitRiver","HOE: Generate independent river sections"));
    TArray<AHOERiverSectionActor*> Result=Previous;
    // Allocate all missing actors before editing any existing actors or source.
    for(int32 I=Result.Num();I<Plans.Num();++I)
    {
        FTransform T=Source->GetActorTransform();T.SetLocation(T.TransformPosition(Plans[I].SourceLocalOrigin));
        FActorSpawnParameters P;P.OverrideLevel=Source->GetLevel();P.ObjectFlags|=RF_Transactional;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* A=W->SpawnActor<AHOERiverSectionActor>(AHOERiverSectionActor::StaticClass(),T,P);
        if(!A)
        {
            for(int32 J=Previous.Num();J<Result.Num();++J)W->EditorDestroyActor(Result[J],true);
            Tx.Cancel();Status=TEXT("Cannot allocate section output actors; existing source/output preserved.");return {};
        }
        Result.Add(A);
    }
    for(int32 I=0;I<Plans.Num();++I)
    {
        auto* A=Result[I];A->Modify();A->WaterMesh->Modify();A->ChannelMesh->Modify();
        FTransform T=Source->GetActorTransform();T.SetLocation(T.TransformPosition(Plans[I].SourceLocalOrigin));
        A->SetActorTransform(T,false,nullptr,ETeleportType::TeleportPhysics);A->SourceGuid=Source->GetActorGuid();A->SectionIndex=I;
        A->SetActorLabel(FString::Printf(TEXT("%s_Section_%03d"),*Source->GetActorLabel(),I));A->SetFolderPath(Source->GetFolderPath());
        if(A->CanChangeIsSpatiallyLoadedFlag())A->SetIsSpatiallyLoaded(true);
        A->Install(Plans[I],WM,CM,Source->bChannelCollision,Source->bReverseFlow);A->MarkPackageDirty();
    }
    CaptureSource(Result[0],Source);DisableSource(Source);
    for(int32 I=Result.Num()-1;I>=Plans.Num();--I)if(!W->EditorDestroyActor(Result[I],true))
    {Status=TEXT("Could not remove a stale output actor. Undo the operation before retrying.");return {};}
    Result.SetNum(Plans.Num());
    Status=FString::Printf(TEXT("Generated %d independently serialized river actors; source path/profile intact, source mesh display/collision disabled."),Result.Num());
    return Result;
}
bool UHOEForgeboxRiverSectionAuthoring::RestoreRiverSource(AHOERiverSplineActor* Source,FString& Status)
{
    UWorld* W=SafeWorld(Source,Status);if(!W)return false;
    TArray<AHOERiverSectionActor*> Found;if(!FindSections(W,Source->GetActorGuid(),Found,Status))return false;
    if(!Found.Num()||!Found[0]->bSourceStateCaptured){Status=TEXT("No section output/source snapshot found.");return false;}
    const FScopedTransaction Tx(LOCTEXT("RestoreRiver","HOE: Restore unsplit river source"));
    for(int32 I=Found.Num()-1;I>0;--I)if(!W->EditorDestroyActor(Found[I],true))
    {Status=TEXT("Cannot remove all section outputs. Source remains disabled; Undo before retrying.");return false;}
    RestoreSourceFlags(Source,Found[0]);
    if(!W->EditorDestroyActor(Found[0],true))
    {DisableSource(Source);Status=TEXT("Cannot remove final section; source remains disabled. Undo before retrying.");return false;}
    Status=TEXT("Removed only this source's generated actors and restored original source visibility/collision flags.");return true;
}
bool UHOEForgeboxRiverSectionAuthoring::ValidateRiverSections(AHOERiverSplineActor* Source,FString& Status)
{
    UWorld* W=SafeWorld(Source,Status);if(!W)return false;
    TArray<AHOERiverSectionActor*> Found;if(!FindSections(W,Source->GetActorGuid(),Found,Status))return false;
    if(!Found.Num()||!Found[0]->bSourceStateCaptured||!Source->bIsEditorOnlyActor||Source->GetActorEnableCollision()||Source->WaterMesh->IsVisible()||Source->ChannelMesh->IsVisible())
    {Status=TEXT("Missing split output or duplicate source visibility/collision.");return false;}
    double PosError=0.,UVError=0.;
    for(int32 I=0;I<Found.Num();++I)
    {
        const auto* A=Found[I];if(A->StationCount<2||A->SourceEndCm<=A->SourceStartCm||!A->GetIsSpatiallyLoaded()||A->IsEditorOnly()||A->WaterMesh->GetNumSections()!=3||A->ChannelMesh->GetNumSections()!=5)
        {Status=TEXT("Generated actor invalid or not spatially loaded.");return false;}
        if(I==0)continue;const auto* B=Found[I-1];
        if(B->SourceEndCm!=A->SourceStartCm||!MatchMesh(B->WaterMesh,A->WaterMesh,B->StationCount,A->StationCount,PosError,UVError)||!MatchMesh(B->ChannelMesh,A->ChannelMesh,B->StationCount,A->StationCount,PosError,UVError))
        {Status=FString::Printf(TEXT("Nonidentical actual installed seam between section %d/%d (position %.8fcm, UV %.8f)."),I-1,I,PosError,UVError);return false;}
    }
    Status=FString::Printf(TEXT("%d actors; %d seams; max installed position error %.8fcm, UV exact %.8f; normals/tangents/colors match."),Found.Num(),Found.Num()-1,PosError,UVError);return true;
}
#undef LOCTEXT_NAMESPACE

