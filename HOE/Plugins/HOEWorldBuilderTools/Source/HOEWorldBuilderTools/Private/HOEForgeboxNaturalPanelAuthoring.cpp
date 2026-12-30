#include "HOEForgeboxNaturalPanelAuthoring.h"
#include "HOERoadProfileActor.h"
#include "HOERiverSplineActor.h"
#include "HOERiverAquaticSectionActor.h"
#include "ProceduralMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#include "Materials/MaterialInterface.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionHelpers.h"
#include "WorldPartition/WorldPartitionActorDescInstance.h"
#define LOCTEXT_NAMESPACE "HOEForgeboxNaturalPanel"
namespace
{
bool Active(AActor* Actor,UProceduralMeshComponent* Mesh)
{
    return GEditor&&!GEditor->PlayWorld&&IsValid(Actor)&&Actor->GetWorld()==GEditor->GetEditorWorldContext().World()&&
        !Actor->bIsEditorOnlyActor&&Actor->GetActorEnableCollision()&&IsValid(Mesh)&&Mesh->IsVisible();
}
UMaterialInterface* LoadMat(const TCHAR* Folder,const TCHAR* Name)
{
    const FString Path=FString(Folder)+Name+TEXT(".")+Name;
    return LoadObject<UMaterialInterface>(nullptr,*Path);
}
}
bool UHOEForgeboxNaturalPanelAuthoring::ApplyNaturalRoad(AHOERoadProfileActor* R,bool bPresetRoadside,FString& Status)
{
    if(!IsValid(R)||!Active(R,R->RoadMesh)){Status=TEXT("Select one active original road, restore any sections/junction first.");return false;}
    const TCHAR* Key=nullptr;
    switch(R->Kind)
    {
        case EHOERoadProfileKind::CobbledIntercity: Key=TEXT("M_RoadNatural_Cobble");break;
        case EHOERoadProfileKind::RuralGravel: Key=TEXT("M_RoadNatural_Gravel");break;
        case EHOERoadProfileKind::DirtCartRoad: Key=TEXT("M_RoadNatural_Dirt");break;
        case EHOERoadProfileKind::Footpath: Key=TEXT("M_RoadNatural_Footpath");break;
        default: Status=TEXT("Unsupported road kind.");return false;
    }
    auto* Material=LoadMat(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Materials/"),Key);
    if(!Material){Status=TEXT("Verified natural road material missing; nothing changed.");return false;}
    const FHOERoadProfile Old=R->Profile;
    UMaterialInterface* OldRoad=R->CarriagewayMaterial.Get(),*OldL=R->LeftShoulderMaterial.Get(),*OldR=R->RightShoulderMaterial.Get();
    const bool bOldValid=R->bLastBuildValid;
    FScopedTransaction Tx(LOCTEXT("NaturalRoad","HOE: Apply selected natural road"));
    R->Modify();R->CarriagewayMaterial=R->LeftShoulderMaterial=R->RightShoulderMaterial=Material;
    bool bOK=false;
    if(bPresetRoadside)bOK=R->ApplyNaturalRoadsidePreset();
    else
    {
        R->Profile.bNaturalSurface=true;
        if(R->Kind==EHOERoadProfileKind::DirtCartRoad)R->Profile.NaturalRutDepthCm=1.5f;
        R->RebuildRoad();bOK=R->bLastBuildValid;
    }
    if(!bOK)
    {
        Status=R->GenerationStatus;R->Profile=Old;R->CarriagewayMaterial=OldRoad;R->LeftShoulderMaterial=OldL;R->RightShoulderMaterial=OldR;
        R->bLastBuildValid=bOldValid;Tx.Cancel();return false;
    }
    R->MarkPackageDirty();Status=R->GenerationStatus+TEXT(" Natural materials installed. Terrain fit remains authored; edit in Details.");
    if(bPresetRoadside)Status+=TEXT(" Profile roadside applied; optional lights, spacing and exclusions in Details.");
    return true;
}
bool UHOEForgeboxNaturalPanelAuthoring::ApplyNaturalRiver(AHOERiverSplineActor* R,FString& Status)
{
    if(!IsValid(R)||!Active(R,R->ChannelMesh)){Status=TEXT("Select one active original river, restore sections first.");return false;}
    UWorld* W=R->GetWorld();
    if(UWorldPartition* WP=W->GetWorldPartition())
    {
        bool Loaded=true;FWorldPartitionHelpers::ForEachActorDescInstance<AHOERiverAquaticSectionActor>(WP,[&](const FWorldPartitionActorDescInstance* D){Loaded&=D->IsLoaded()&&IsValid(D->GetActor());return Loaded;});
        if(!Loaded){Status=TEXT("Load aquatic descriptors first.");return false;}
    }
    for(TActorIterator<AHOERiverAquaticSectionActor> I(W);I;++I)
        if(I->SourceGuid==R->GetActorGuid()){Status=TEXT("Remove this river's plants before changing its bed; rebuild afterwards.");return false;}
    auto* Water=LoadMat(TEXT("/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/Materials/"),TEXT("M_RiverNatural_unified"));
    const TCHAR* Folder=TEXT("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/SurfaceVariants/");
    auto* Bed=LoadMat(Folder,TEXT("M_RiverBankArt_BedBlend"));
    auto* Wet=LoadMat(Folder,TEXT("M_RiverBankArt_WetBankBlend"));
    auto* Bank=LoadMat(Folder,TEXT("M_RiverBankArt_BankBlend"));
    if(!Water||!Bed||!Wet||!Bank){Status=TEXT("Verified natural river materials missing; nothing changed.");return false;}
    const FHOERiverProfile Old=R->Profile;
    // Pure plan check before any geometry/transaction.
    R->Profile.bNaturalBed=true;FHOERiverPlan Plan;TArray<FHOERiverStation> Rows;
    const bool bPlan=R->BuildPlan(Plan,Rows,Status);R->Profile=Old;if(!bPlan)return false;
    FScopedTransaction Tx(LOCTEXT("NaturalRiver","HOE: Apply selected natural river"));
    R->Modify();
    const bool bOldValid=R->bLastBuildValid;
    UMaterialInterface* OldW=R->WaterMaterial.Get(),*OldS=R->ShallowMaterial.Get(),*OldB=R->BedMaterial.Get(),*OldWet=R->WetBankMaterial.Get(),*OldBank=R->BankMaterial.Get();
    R->Profile.bNaturalBed=true;R->WaterMaterial=R->ShallowMaterial=Water;R->BedMaterial=Bed;R->WetBankMaterial=Wet;R->BankMaterial=Bank;
    R->RebuildRiver();
    if(!R->bLastBuildValid)
    {
        Status=R->GenerationStatus;R->Profile=Old;R->WaterMaterial=OldW;R->ShallowMaterial=OldS;R->BedMaterial=OldB;R->WetBankMaterial=OldWet;R->BankMaterial=OldBank;
        R->bLastBuildValid=bOldValid;Tx.Cancel();return false;
    }
    R->MarkPackageDirty();Status=R->GenerationStatus+TEXT(" Natural bed and verified unified water; optional crest fit in Details. No terrain changed.");
    return true;
}
bool UHOEForgeboxNaturalPanelAuthoring::PreviewRoadJunction(const TArray<AHOERoadProfileActor*>& Roads,TArray<bool>& TrimStarts,FVector& Center,FString& Status)
{
    TrimStarts.Reset();Center=FVector::ZeroVector;
    const int32 N=Roads.Num();if(N<2||N>4){Status=TEXT("Select 2-4 original road actors. Prepare adjoining endpoints manually.");return false;}
    TArray<FVector> Start,End;TSet<FGuid> Ids;
    for(AHOERoadProfileActor* R:Roads)
    {
        if(!IsValid(R)||!Active(R,R->RoadMesh)||!R->bLastBuildValid||!R->bRoadCollision||!R->GetActorGuid().IsValid()||Ids.Contains(R->GetActorGuid()))
        {Status=TEXT("Select distinct, active, valid original roads. Restore existing sections/junctions first.");return false;}
        Ids.Add(R->GetActorGuid());
        FHOERoadPlan P;TArray<FHOERoadStation> Rows;
        if(!R->BuildPlan(P,Rows,Status)||P.CrownCenters.Num()<3)return false;
        Start.Add(R->GetActorTransform().TransformPosition(P.CrownCenters[0]));
        End.Add(R->GetActorTransform().TransformPosition(P.CrownCenters.Last()));
    }
    int32 Found=0,MaskFound=0;FVector Best=FVector::ZeroVector;
    for(int32 Mask=0;Mask<(1<<N);++Mask)
    {
        FVector C=FVector::ZeroVector;
        for(int32 I=0;I<N;++I)C+=(Mask&(1<<I))?Start[I]:End[I];
        C/=N;
        bool Fits=true;
        for(int32 I=0;I<N;++I)Fits&=FVector::Dist2D(C,(Mask&(1<<I))?Start[I]:End[I])<=100.;
        if(Fits){++Found;Best=C;MaskFound=Mask;}
    }
    if(Found!=1)
    {Status=Found?TEXT("Multiple endpoint clusters: ambiguous; move/split endpoints manually."):TEXT("No common endpoint cluster within 100cm. Interior crossing is not an endpoint; split roads manually.");return false;}
    Center=Best;
    Status=FString::Printf(TEXT("Unique junction crown center (cm): %.1f, %.1f, %.1f\n"),Center.X,Center.Y,Center.Z);
    for(int32 I=0;I<N;++I)
    {
        const bool bStart=(MaskFound&(1<<I))!=0;TrimStarts.Add(bStart);
        Status+=FString::Printf(TEXT("%s: %s\n"),*Roads[I]->GetActorLabel(),bStart?TEXT("Start"):TEXT("End"));
    }
    return true;
}
#undef LOCTEXT_NAMESPACE

