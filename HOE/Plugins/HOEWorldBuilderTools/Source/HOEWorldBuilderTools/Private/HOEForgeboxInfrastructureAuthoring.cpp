#include "HOEForgeboxInfrastructureAuthoring.h"
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#define LOCTEXT_NAMESPACE "HOEForgeboxInfrastructureAuthoring"
bool UHOEForgeboxInfrastructureAuthoring::ApplyDetailedSteamPipe(AHOEWorldSplineActor* Actor,FString& Error)
{
    Error.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(Actor)||Actor->GetWorld()!=W||!IsValid(Actor->PathSpline)||Actor->Family!=EHOEWorldSplineFamily::SteamPipe||
       !Actor->bGenerateGeometry||Actor->PathSpline->GetNumberOfSplinePoints()<2)
    {Error=TEXT("Select a generated Forgebox steam pipe spline in the editable level.");return false;}
    const float Length=Actor->PathSpline->GetSplineLength();
    if(!FMath::IsFinite(Length)||Length<10.f){Error=TEXT("Invalid steam pipe path.");return false;}
    auto* Pipe=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/HOE/Art/Infrastructure/Forgebox/SteamPipe/Meshes/SM_SteamPipe_PipeBody.SM_SteamPipe_PipeBody"));
    auto* Flange=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/HOE/Art/Infrastructure/Forgebox/SteamPipe/Meshes/SM_SteamPipe_Flange.SM_SteamPipe_Flange"));
    if(!Pipe||!Flange||!Pipe->GetBoundingBox().GetSize().Equals(FVector(60,60,300),.6)||!Flange->GetBoundingBox().GetSize().Equals(FVector(76,76,10),1.5))
    {Error=TEXT("Detailed steam pipe kit not imported or dimensions do not match Z-axis contract (60x60x300, 76x76x10).");return false;}
    FScopedTransaction Tx(LOCTEXT("ApplySteamPipe","HOE: Apply detailed steam pipe kit"));
    Actor->Modify();const TArray<FHOESplineLayer> Old=Actor->SplineLayers;
    FHOESplineLayer Body;Body.Mesh=Pipe;Body.SpacingCm=300.f;Body.ForwardAxis=ESplineMeshAxis::Z;Body.CollisionProfile=TEXT("BlockAll");
    FHOESplineLayer Joint;Joint.Mesh=Flange;Joint.SpacingCm=300.f;Joint.Placement=EHOESplinePlacement::RepeatedMesh;Joint.RotationOffset=FRotator(90.,0.,0.);Joint.CollisionProfile=TEXT("NoCollision");
    Actor->SplineLayers={Body,Joint};Actor->RebuildSpline();
    if(Actor->GeneratedPieces<=0)
    {
        Error=Actor->GenerationStatus;Actor->SplineLayers=Old;Actor->RebuildSpline();Tx.Cancel();return false;
    }
    Actor->MarkPackageDirty();return true;
}
bool UHOEForgeboxInfrastructureAuthoring::ApplyDetailedRetainingQuay(AHOEWorldSplineActor* Actor,float H,FString& Error)
{
    Error.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(Actor)||Actor->GetWorld()!=W||!IsValid(Actor->PathSpline)||!Actor->bGenerateGeometry||
       (Actor->Family!=EHOEWorldSplineFamily::RetainingWall&&Actor->Family!=EHOEWorldSplineFamily::Quay)||
       Actor->PathSpline->GetNumberOfSplinePoints()<2||!FMath::IsFinite(H)||H<150.f||H>300.f)
    {Error=TEXT("Select a generated Forgebox retaining wall/quay, wall body height 150-300cm.");return false;}
    const float Length=Actor->PathSpline->GetSplineLength();
    if(!FMath::IsFinite(Length)||Length<10.f){Error=TEXT("Invalid wall route.");return false;}
    const bool bQuay=Actor->Family==EHOEWorldSplineFamily::Quay;
    auto Mesh=[](const TCHAR* Key)
    {
        const FString Name=FString(TEXT("SM_RetainingQuay_"))+Key;
        return LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/RetainingQuay/Meshes/"))+Name+TEXT(".")+Name));
    };
    UStaticMesh* Wall=Mesh(TEXT("Wall"));UStaticMesh* Plinth=Mesh(TEXT("Plinth"));UStaticMesh* Coping=Mesh(TEXT("Coping"));
    UStaticMesh* Walk=bQuay?Mesh(TEXT("Walk")):nullptr;UStaticMesh* Bollard=bQuay?Mesh(TEXT("Bollard")):nullptr;
    if(!Wall||!Plinth||!Coping||(bQuay&&(!Walk||!Bollard))||
       !Wall->GetBoundingBox().GetSize().Equals(FVector(400,80,200),.3)||
       !Plinth->GetBoundingBox().GetSize().Equals(FVector(400,100,20),.3)||
       !Coping->GetBoundingBox().GetSize().Equals(FVector(400,100,20),.3)||
       (bQuay&&!Walk->GetBoundingBox().GetSize().Equals(FVector(400,200,20),.3)))
    {Error=TEXT("Detailed retaining/quay art kit is missing or dimensions differ from the 4m contract.");return false;}
    FScopedTransaction Tx(LOCTEXT("ApplyRetainingQuay","HOE: Apply detailed retaining wall/quay kit"));
    Actor->Modify();const TArray<FHOESplineLayer> Old=Actor->SplineLayers;TArray<FHOESplineLayer> Layers;
    auto Add=[&Layers](UStaticMesh* M,FVector Offset,FVector Scale)
    {
        FHOESplineLayer L;L.Mesh=M;L.SpacingCm=400.f;L.Offset=Offset;L.Scale=Scale;L.CollisionProfile=TEXT("BlockAll");
        Layers.Add(L);
    };
    Add(Plinth,{0,0,10},FVector::OneVector);
    Add(Wall,{0,0,20.+H*.5},{1.,1.,H/200.});
    Add(Coping,{0,0,H+30.},FVector::OneVector);
    if(bQuay)
    {
        // Blender +Y is the land side; on UE imported kit this is -Y.
        Add(Walk,{0,-150,H+30.},FVector::OneVector);
        FHOESplineLayer Props;Props.Mesh=Bollard;Props.SpacingCm=800.f;Props.Placement=EHOESplinePlacement::RepeatedMesh;
        Props.bCenterRepeatedMeshes=true;Props.bIncludeEnd=false;Props.Offset=FVector(0,17.8,H+40.);Props.CollisionProfile=TEXT("BlockAll");
        Layers.Add(Props);
    }
    Actor->SplineLayers=MoveTemp(Layers);Actor->RebuildSpline();
    if(Actor->GeneratedPieces<=0)
    {
        Error=Actor->GenerationStatus;Actor->SplineLayers=Old;Actor->RebuildSpline();Tx.Cancel();return false;
    }
    Actor->MarkPackageDirty();return true;
}
#undef LOCTEXT_NAMESPACE