#include "HOEForgeboxRiverAquaticAuthoring.h"
#include "HOERiverSplineActor.h"
#include "HOERiverAquaticSectionActor.h"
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
#define LOCTEXT_NAMESPACE "HOEForgeboxRiverAquaticAuthoring"
namespace
{
struct FGroup
{
    int32 Section=0,Species=0;FVector Origin=FVector::ZeroVector;TArray<FHOERiverAquaticInstance> Data;
};
UWorld* Safe(AHOERiverSplineActor* S,FString& Status)
{
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(S)||S->GetWorld()!=W||!S->GetActorGuid().IsValid()){Status=TEXT("Select river authoring source outside Play.");return nullptr;}
    if(UWorldPartition* WP=W->GetWorldPartition())
    {
        bool Loaded=true;FWorldPartitionHelpers::ForEachActorDescInstance<AHOERiverAquaticSectionActor>(WP,[&](const FWorldPartitionActorDescInstance* D){Loaded&=D->IsLoaded()&&IsValid(D->GetActor());return Loaded;});
        if(!Loaded){Status=TEXT("Load aquatic output descriptors first; refusing mutation.");return nullptr;}
    }
    return W;
}
int32 Key(int32 Section,int32 Species){return Section*3+Species;}
bool Find(UWorld* W,const FGuid& Guid,TMap<int32,AHOERiverAquaticSectionActor*>& Found,FString& Status)
{
    for(TActorIterator<AHOERiverAquaticSectionActor> I(W);I;++I)
    {
        auto* A=*I;if(A->SourceGuid!=Guid)continue;
        if(A->SectionIndex<0||A->SpeciesIndex<0||A->SpeciesIndex>2||Found.Contains(Key(A->SectionIndex,A->SpeciesIndex)))
        {Status=TEXT("Duplicate/invalid aquatic section identity.");return false;}
        Found.Add(Key(A->SectionIndex,A->SpeciesIndex),A);
    }
    return true;
}
}
TArray<AHOERiverAquaticSectionActor*> UHOEForgeboxRiverAquaticAuthoring::BuildAquaticPlants(AHOERiverSplineActor* S,const TArray<UStaticMesh*>& Species,
    float SectionLength,int32 Seed,float Density,FString& Status)
{
    UWorld* W=Safe(S,Status);if(!W)return {};
    if(!S->Profile.bNaturalBed||!S->bLastBuildValid||!S->bChannelCollision||!S->GetActorEnableCollision()||!S->ChannelMesh||!S->ChannelMesh->IsVisible())
    {Status=TEXT("Build an active natural-bed river source with actual channel collision first.");return {};}
    if(Species.Num()!=3||!FMath::IsFinite(SectionLength)||SectionLength<1000.f||SectionLength>100000.f||!FMath::IsFinite(Density)||Density<.05f||Density>1.f)
    {Status=TEXT("Require 3 measured species meshes, 10–1000m sections and bounded density.");return {};}
    TArray<double> Heights;
    for(auto* M:Species)
    {
        if(!IsValid(M)){Status=TEXT("Missing aquatic plant mesh.");return {};}
        const FBox B=M->GetBoundingBox();const double H=B.Max.Z-B.Min.Z;
        if(H<10.||H>150.||FMath::Abs(B.Min.Z)>1.){Status=TEXT("Aquatic plant art requires measured ground-origin pivot and 10–150cm height.");return {};}Heights.Add(H);
    }
    FHOERiverPlan Plan;TArray<FHOERiverStation> Rows;
    if(!S->BuildPlan(Plan,Rows,Status))return {};
    const auto& Bed=Plan.ChannelSections[0];const int32 Cols=Bed.Vertices.Num()/Rows.Num();
    if(Cols<13||Cols*Rows.Num()!=Bed.Vertices.Num()){Status=TEXT("Expected dense natural underwater bed rows.");return {};}
    FCollisionQueryParams Trace(SCENE_QUERY_STAT(HOEAquaticBed),false);
    for(TActorIterator<AActor> I(W);I;++I)if(*I!=S)Trace.AddIgnoredActor(*I);
    const FTransform T=S->GetActorTransform();TMap<int32,FGroup> Groups;int32 Count=0;double Next=0.;
    const double Spacing=200./Density;
    for(int32 I=1;I<Rows.Num()-1;++I)
    {
        const auto& Row=Rows[I];if(Row.DistanceCm<Next)continue;
        const double Absolute=double(S->UVOriginCm)+Row.DistanceCm;
        FRandomStream RNG(int32(HashCombine(GetTypeHash(Seed),GetTypeHash(FMath::RoundToInt64(Absolute)))));
        Next=Row.DistanceCm+Spacing*RNG.FRandRange(.65f,1.35f);
        const float Rapid=Bed.Colors[I*Cols+Cols/2].G;
        if(Rapid>.70f&&RNG.FRand()<.65f)continue; // sparse resilient plants in fastest water
        const int32 SpeciesIndex=Rapid>.6f?2:RNG.RandRange(0,1);
        // Off-center pockets, deterministic same source mileage. Keep main fast current mostly clear.
        const int32 Col=RNG.FRand()<.5f?RNG.RandRange(1,Cols/3):RNG.RandRange(2*Cols/3,Cols-2);
        const int32 V=I*Cols+Col;const FVector Target=T.TransformPosition(Bed.Vertices[V]);
        const float Depth=float(Bed.UV1[V].Y);
        if(Depth<18.f)continue;
        const double Scale=FMath::Min(double(RNG.FRandRange(.55f,1.1f)),(Depth-8.)/Heights[SpeciesIndex]);
        if(Scale<.24)continue;
        FHitResult H;
        if(!W->LineTraceSingleByChannel(H,Target+FVector(0,0,500),Target-FVector(0,0,500),ECC_Visibility,Trace)||H.GetActor()!=S||
            FMath::Abs(H.ImpactPoint.Z-Target.Z)>.5)
        {Status=TEXT("Actual natural bed collision footprint mismatch; no plant output changed.");return {};}
        FVector Dir=T.TransformVectorNoScale(Row.Forward);Dir.Z=0.;Dir=Dir.GetSafeNormal()*(S->bReverseFlow?-1.:1.);
        if(Dir.IsNearlyZero()){Status=TEXT("Invalid local current direction.");return {};}
        const int32 Section=FMath::FloorToInt32(Row.DistanceCm/SectionLength);
        const int32 Id=Key(Section,SpeciesIndex);FGroup* G=Groups.Find(Id);
        if(!G){auto& New=Groups.Add(Id);New.Section=Section;New.Species=SpeciesIndex;New.Origin=T.TransformPosition(Row.Center);G=&New;}
        auto& A=G->Data.AddDefaulted_GetRef();A.DistanceCm=Row.DistanceCm;
        A.Transform=FTransform(FRotator(0.,RNG.FRandRange(-180.f,180.f),0.),H.ImpactPoint-FVector(0,0,1.)-G->Origin,FVector(Scale));
        A.FlowDirection=FVector2D(Dir.X,Dir.Y);A.Speed01=FMath::Clamp(float(Bed.UV1[V].X*S->Profile.UVTileCm/300.),0.f,1.f);
        A.Phase=RNG.FRand();A.Strength=RNG.FRandRange(.55f,.9f);
        if(++Count>3000){Status=TEXT("Plant count exceeds 3000 bounded instances.");return {};}
    }
    if(!Count){Status=TEXT("No suitable submerged bed plant sites.");return {};}
    TMap<int32,AHOERiverAquaticSectionActor*> Previous;if(!Find(W,S->GetActorGuid(),Previous,Status))return {};
    FScopedTransaction Tx(LOCTEXT("BuildPlants","HOE: build independent river plants"));
    TArray<int32> Keys;Groups.GenerateKeyArray(Keys);Keys.Sort();
    TArray<AHOERiverAquaticSectionActor*> Result,Created;
    FActorSpawnParameters Spawn;Spawn.OverrideLevel=S->GetLevel();Spawn.ObjectFlags|=RF_Transactional;Spawn.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    for(int32 Id:Keys)
    {
        const auto& G=Groups[Id];auto* A=Previous.FindRef(Id);
        if(!A){A=W->SpawnActor<AHOERiverAquaticSectionActor>(AHOERiverAquaticSectionActor::StaticClass(),FTransform(G.Origin),Spawn);if(!A){for(auto* X:Created)W->EditorDestroyActor(X,true);Tx.Cancel();Status=TEXT("Cannot allocate plant actor; previous output retained.");return {};}Created.Add(A);}
        Result.Add(A);
    }
    for(int32 I=0;I<Keys.Num();++I)
    {
        const auto& G=Groups[Keys[I]];auto* A=Result[I];A->Modify();A->Plants->Modify();A->SetActorLocation(G.Origin,false,nullptr,ETeleportType::TeleportPhysics);
        A->SourceGuid=S->GetActorGuid();A->SectionIndex=G.Section;A->SpeciesIndex=G.Species;A->SetActorLabel(FString::Printf(TEXT("%s_Plants_%03d_%d"),*S->GetActorLabel(),G.Section,G.Species));
        if(A->CanChangeIsSpatiallyLoadedFlag())A->SetIsSpatiallyLoaded(true);A->Install(Species[G.Species],G.Data);A->MarkPackageDirty();
        if(!A->ValidateInstalled()){Status=TEXT("Plant custom data installation failed; Undo before retrying.");return {};}
    }
    for(const auto& K:Previous)if(!Groups.Contains(K.Key)&&!W->EditorDestroyActor(K.Value,true)){Status=TEXT("Cannot remove stale plant section; Undo.");return {};}
    Status=FString::Printf(TEXT("%d submerged actual-bed plants in %d independent no-collision HISM actors; local flow data persisted, no foam automatically assigned."),Count,Result.Num());return Result;
}
bool UHOEForgeboxRiverAquaticAuthoring::RemoveAquaticPlants(AHOERiverSplineActor* S,FString& Status)
{
    UWorld* W=Safe(S,Status);if(!W)return false;
    TMap<int32,AHOERiverAquaticSectionActor*> Found;if(!Find(W,S->GetActorGuid(),Found,Status))return false;
    FScopedTransaction Tx(LOCTEXT("RemovePlants","HOE: remove explicit river plants"));
    for(const auto& P:Found)if(!W->EditorDestroyActor(P.Value,true)){Status=TEXT("Cannot remove all owned plant actors; Undo.");return false;}
    Status=TEXT("Removed only selected river's plant dressing.");return true;
}
#undef LOCTEXT_NAMESPACE
