#include "HOEForgeboxDistrictAuthoring.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionHelpers.h"
#include "WorldPartition/WorldPartitionActorDescInstance.h"
#define LOCTEXT_NAMESPACE "HOEForgeboxDistrictAuthoring"
namespace
{
UWorld* Safe(AHOEDistrictBlockActor* S,FString& Status){UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;if(!W||(S&&(!IsValid(S)||S->GetWorld()!=W))){Status=TEXT("Use district authoring only outside Play in the selected editor world.");return nullptr;}return W;}
FName OwnerTag(const FGuid& Guid){return FName(*FString::Printf(TEXT("HOEDistrict_%s"),*Guid.ToString(EGuidFormats::Digits)));}
FBox Bounds2D(const FHOEDistrictFootprint& R){FBox Box(ForceInit);const double Y=FMath::DegreesToRadians(R.YawDegrees);const FVector2D X(FMath::Cos(Y),FMath::Sin(Y)),N(-X.Y,X.X);for(int I:{-1,1})for(int J:{-1,1}){const FVector2D P=R.Center+X*(I*R.HalfSize.X)+N*(J*R.HalfSize.Y);Box+=FVector(P.X,P.Y,-WORLD_MAX*.25);Box+=FVector(P.X,P.Y,WORLD_MAX*.25);}return Box;}
bool LoadedArea(UWorld* W,const FBox& Area,FString& Status){if(auto* WP=W->GetWorldPartition()){bool Loaded=true;FWorldPartitionHelpers::ForEachActorDescInstance<AActor>(WP,[&](const FWorldPartitionActorDescInstance* D){if(!D->IsLoaded()&&D->GetEditorBounds().Intersect(Area)){Loaded=false;return false;}return true;});if(!Loaded){Status=TEXT("Load every intersecting World Partition actor before planning; no mutation.");return false;}}return true;}
bool Resolve(UWorld* W,AHOEDistrictBlockActor* S,TArray<AStaticMeshActor*>& Out,FString& Status)
{
    if(!S->OwnershipGuid.IsValid()||S->InstalledLots.Num()!=S->OutputActorGuids.Num()||S->OutputActorGuids.IsEmpty()){Status=TEXT("No committed district output.");return false;}
    const FName Tag=OwnerTag(S->OwnershipGuid);TMap<FGuid,AStaticMeshActor*> Found;
    for(TActorIterator<AStaticMeshActor> I(W);I;++I)if(I->ActorHasTag(Tag)){if(!S->OutputActorGuids.Contains(I->GetActorGuid())||Found.Contains(I->GetActorGuid())){Status=TEXT("Unexpected/duplicate owner-tagged output; refusing modification.");return false;}Found.Add(I->GetActorGuid(),*I);}
    if(Found.Num()!=S->OutputActorGuids.Num()){Status=TEXT("Missing/unloaded owned outputs; load all before validation or restore.");return false;}
    for(int32 I=0;I<S->OutputActorGuids.Num();++I){auto* A=Found.FindRef(S->OutputActorGuids[I]);const auto& L=S->InstalledLots[I];if(!IsValid(A)||!S->Catalog.IsValidIndex(L.CatalogIndex)||A->GetStaticMeshComponent()->GetStaticMesh()!=S->Catalog[L.CatalogIndex].Mesh||!A->GetActorTransform().Equals(L.Transform,.01)){Status=TEXT("Owned house was changed; refusing automatic restore. Review manually.");return false;}Out.Add(A);}return true;
}
bool Same(const TArray<FHOEDistrictLot>& A,const TArray<FHOEDistrictLot>& B){if(A.Num()!=B.Num())return false;for(int32 I=0;I<A.Num();++I)if(A[I].CatalogIndex!=B[I].CatalogIndex||A[I].SegmentIndex!=B[I].SegmentIndex||A[I].Side!=B[I].Side||!A[I].Transform.Equals(B[I].Transform,.01))return false;return true;}
bool Ground(UWorld* W,const TArray<AActor*>& GroundActors,AHOEDistrictBlockActor* S,FHOEDistrictLot& L)
{
    const auto& H=S->Catalog[L.CatalogIndex];const double R=FMath::DegreesToRadians(L.House.YawDegrees);const FVector2D X(FMath::Cos(R),FMath::Sin(R)),Y(-X.Y,X.X);FCollisionQueryParams Q(SCENE_QUERY_STAT(HOEDistrictGround),false);for(TActorIterator<AActor> I(W);I;++I)if(!GroundActors.Contains(*I))Q.AddIgnoredActor(*I);
    double Min=DBL_MAX,Max=-DBL_MAX;const double Datum=L.Transform.GetLocation().Z+H.LocalMin.Z;
    for(const FVector2D& B:{L.House.Center,L.House.Center+X*L.House.HalfSize.X+Y*L.House.HalfSize.Y,L.House.Center-X*L.House.HalfSize.X+Y*L.House.HalfSize.Y,L.House.Center+X*L.House.HalfSize.X-Y*L.House.HalfSize.Y,L.House.Center-X*L.House.HalfSize.X-Y*L.House.HalfSize.Y,L.Entry.Center,L.Courtyard.Center})
    {FHitResult Hit;if(!W->LineTraceSingleByChannel(Hit,FVector(B.X,B.Y,Datum+1000.),FVector(B.X,B.Y,Datum-1000.),ECC_Visibility,Q)||!GroundActors.Contains(Hit.GetActor()))return false;Min=FMath::Min(Min,Hit.ImpactPoint.Z);Max=FMath::Max(Max,Hit.ImpactPoint.Z);}
    if(Max-Min>S->Settings.MaxGroundVariationCm||FMath::Abs(Max-Datum)>100.)return false;FVector P=L.Transform.GetLocation();P.Z=Min-H.LocalMin.Z;L.Transform.SetLocation(P);return true;
}
}
AHOEDistrictBlockActor* UHOEForgeboxDistrictAuthoring::CreateDistrictSource(FVector P,FString& Status){UWorld* W=Safe(nullptr,Status);if(!W||P.ContainsNaN())return nullptr;FScopedTransaction Tx(LOCTEXT("Create","Create district authoring source"));FActorSpawnParameters Sp;Sp.ObjectFlags|=RF_Transactional;auto* A=W->SpawnActor<AHOEDistrictBlockActor>(AHOEDistrictBlockActor::StaticClass(),FTransform(P),Sp);if(A){A->Modify();A->OwnershipGuid=FGuid::NewGuid();A->SetActorLabel(TEXT("HOE District Frontage"));A->bIsEditorOnlyActor=true;A->MarkPackageDirty();Status=TEXT("New isolated district frontage source; no buildings placed.");}return A;}
bool UHOEForgeboxDistrictAuthoring::MeasureHouseMesh(UStaticMesh* Mesh,double EntryX,double EntryWidth,bool FrontPositive,FHOEDistrictHouse& H,FString& Status){if(!IsValid(Mesh)||!FMath::IsFinite(EntryX)||!FMath::IsFinite(EntryWidth)){Status=TEXT("Supply measured whole-house mesh and verified entrance metadata.");return false;}const FBox B=Mesh->GetBoundingBox();H.Mesh=Mesh;H.LocalMin=B.Min;H.LocalMax=B.Max;H.EntryLocalX=EntryX;H.EntryWidthCm=EntryWidth;H.bFrontPositiveY=FrontPositive;Status=TEXT("Actual mesh bounds copied in cm; entrance orientation must be explicitly verified by author.");return true;}
TArray<FHOEDistrictLot> UHOEForgeboxDistrictAuthoring::PreviewDistrict(AHOEDistrictBlockActor* S,const TArray<AActor*>& GroundActors,FString& Status)
{
    UWorld* W=Safe(S,Status);if(!W||!IsValid(S)||!S->Frontage||!S->OutputActorGuids.IsEmpty()||GroundActors.IsEmpty()){Status=TEXT("Select empty district source and explicit colliding support actors; restore existing output first.");return {};}
    for(auto* A:GroundActors)if(!IsValid(A)||A->GetWorld()!=W||A==S){Status=TEXT("Invalid explicit ground actor.");return {};}
    for(const auto& H:S->Catalog)if(!IsValid(H.Mesh)||!H.Mesh->GetBoundingBox().Min.Equals(H.LocalMin,.01)||!H.Mesh->GetBoundingBox().Max.Equals(H.LocalMax,.01)){Status=TEXT("Catalog bounds stale or missing; measure mesh again.");return {};}
    if(S->Frontage->IsClosedLoop()){Status=TEXT("Use explicit open linear frontage (one per street edge or connected corners).");return {};}
    TArray<FVector> P;for(int32 I=0;I<S->Frontage->GetNumberOfSplinePoints();++I){if(S->Frontage->GetSplinePointType(I)!=ESplinePointType::Linear){Status=TEXT("Curve frontage requires explicit segmented corner guidance; V1 rejects curves.");return {};}P.Add(S->Frontage->GetLocationAtSplinePoint(I,ESplineCoordinateSpace::World));}
    TArray<FHOEDistrictLot> Preliminary;if(!FHOEDistrictMath::Pack(P,S->Catalog,S->Settings,S->ProtectedFootprints,Preliminary,Status))return {};
    double Reach=S->Settings.StreetHalfWidthCm+S->Settings.FrontSetbackCm+S->Settings.RearCourtyardCm+S->Settings.SideClearanceCm;double MaxHouse=0.;for(const auto& H:S->Catalog)MaxHouse=FMath::Max(MaxHouse,(H.LocalMax-H.LocalMin).Size());Reach+=MaxHouse;FBox Area(ForceInit);for(const auto& X:P){Area+=FVector(X.X-Reach,X.Y-Reach,-WORLD_MAX*.25);Area+=FVector(X.X+Reach,X.Y+Reach,WORLD_MAX*.25);}if(!LoadedArea(W,Area,Status))return {};
    TArray<FHOEDistrictFootprint> Block=S->ProtectedFootprints;
    for(TActorIterator<AActor> I(W);I;++I){auto* A=*I;if(A==S||GroundActors.Contains(A))continue;const bool WholeMesh=A->IsA<AStaticMeshActor>();if(!WholeMesh&&!A->GetActorEnableCollision())continue;FVector Origin,Extent;A->GetActorBounds(!WholeMesh,Origin,Extent);if(Extent.X<1.||Extent.Y<1.||Extent.Z<1.)continue;FBox B(Origin-Extent,Origin+Extent);if(!Area.Intersect(B))continue;FHOEDistrictFootprint R;R.Center=FVector2D(Origin.X,Origin.Y);R.HalfSize=FVector2D(Extent.X,Extent.Y);Block.Add(R);}
    TArray<FHOEDistrictLot> Actual;if(!FHOEDistrictMath::Pack(P,S->Catalog,S->Settings,Block,Actual,Status))return {};
    // Strict all-or-nothing terrain proof; failed lots remain absent and no accepted building is altered.
    int32 Rejected=0;for(int32 I=Actual.Num()-1;I>=0;--I)if(!Ground(W,GroundActors,S,Actual[I])){Actual.RemoveAt(I);++Rejected;}
    Status=FString::Printf(TEXT("%d measured unit-scale houses; %d ground-support failures excluded. Preview has no spawned output."),Actual.Num(),Rejected);return Actual;
}
bool UHOEForgeboxDistrictAuthoring::CommitDistrict(AHOEDistrictBlockActor* S,const TArray<AActor*>& GroundActors,const TArray<FHOEDistrictLot>& Approved,bool Explicit,FString& Status)
{
    UWorld* W=Safe(S,Status);if(!W||!Explicit||!IsValid(S)||!S->OwnershipGuid.IsValid()||Approved.IsEmpty()){Status=TEXT("Explicit commit of nonempty preview required.");return false;}
    const auto Plan=PreviewDistrict(S,GroundActors,Status);if(Plan.IsEmpty()||!Same(Plan,Approved)){Status=TEXT("Preview changed or unsupported; regenerate and review before commit.");return false;}
    FScopedTransaction Tx(LOCTEXT("Commit","Commit explicit district houses"));S->Modify();TArray<AStaticMeshActor*> Created;
    for(int32 I=0;I<Plan.Num();++I){const auto& L=Plan[I];FActorSpawnParameters Sp;Sp.OverrideLevel=S->GetLevel();Sp.ObjectFlags|=RF_Transactional;Sp.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;auto* A=W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),L.Transform,Sp);if(!A){for(auto* X:Created)W->EditorDestroyActor(X,true);Tx.Cancel();Status=TEXT("Spawn failed; no prior actors touched.");return false;}Created.Add(A);A->Modify();auto* C=A->GetStaticMeshComponent();C->SetStaticMesh(S->Catalog[L.CatalogIndex].Mesh);C->SetCollisionProfileName(TEXT("BlockAll"));A->Tags.Add(OwnerTag(S->OwnershipGuid));A->SetActorLabel(FString::Printf(TEXT("HOE District House %03d"),I));if(A->CanChangeIsSpatiallyLoadedFlag())A->SetIsSpatiallyLoaded(true);A->MarkPackageDirty();}
    S->InstalledLots=Plan;for(auto* A:Created)S->OutputActorGuids.Add(A->GetActorGuid());S->MarkPackageDirty();Status=FString::Printf(TEXT("Committed %d new independent houses only; no previous houses replaced."),Created.Num());return true;
}
bool UHOEForgeboxDistrictAuthoring::ValidateDistrict(AHOEDistrictBlockActor* S,FString& Status){UWorld* W=Safe(S,Status);TArray<AStaticMeshActor*> A;if(!W||!IsValid(S)||!Resolve(W,S,A,Status))return false;Status=FString::Printf(TEXT("%d owned whole houses, exact transforms and asset identity verified."),A.Num());return true;}
bool UHOEForgeboxDistrictAuthoring::RestoreDistrict(AHOEDistrictBlockActor* S,FString& Status){UWorld* W=Safe(S,Status);TArray<AStaticMeshActor*> A;if(!W||!IsValid(S)||!Resolve(W,S,A,Status))return false;FScopedTransaction Tx(LOCTEXT("Restore","Remove owned district houses"));S->Modify();for(auto* X:A)if(!W->EditorDestroyActor(X,true)){Status=TEXT("Remove failed; Undo before retrying.");return false;}S->OutputActorGuids.Reset();S->InstalledLots.Reset();S->MarkPackageDirty();Status=TEXT("Removed only exact verified owned outputs; frontage and catalog retained.");return true;}
#undef LOCTEXT_NAMESPACE


