#include "HOEForgeboxFortressDecorAuthoring.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "StaticMeshResources.h"
#include "Editor.h"
#include "ScopedTransaction.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxFortressDecor"
namespace
{
const TCHAR* ShowcasePath=TEXT("/Game/HOE/Maps/Forgebox_FortressArtShowcase");
const TCHAR* DetailClass=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed.BP_HOE_FortressWallSpline_Detailed_C");
const TCHAR* ScupperPath=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/Meshes/SM_Fortress_Scupper.SM_Fortress_Scupper");
const TCHAR* MaterialPath=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/Weathered/Materials/M_Fortress_Weathered_Metal.M_Fortress_Weathered_Metal");
const FName DecorTag(TEXT("HOE.Fortress.Showcase.Scupper.v1"));
struct FSection
{
    UStaticMeshComponent* Component=nullptr;
    int32 Instance=INDEX_NONE;
    FTransform Mid;
    FVector DeckPoint;
};
struct FMount
{
    FTransform World;
    FVector LocalSort;
};
bool IsCore(const FString& N){return N==TEXT("SM_Fortress_Core610_Straight_Weathered")||N==TEXT("SM_Fortress_Core610_Curve_Weathered");}
bool IsParapet(const FString& N){return N.StartsWith(TEXT("SM_Fortress_Parapet610_StraightA_Weathered"))||N.StartsWith(TEXT("SM_Fortress_Parapet610_CurveA_Weathered"));}
// Evaluate the actual LOD0 render triangles, not the intentionally coarse
// gameplay collision proxy. Project the requested mount sample into X/Z, choose
// the outermost actual triangle along the local outward Y direction.
bool FaceAt(UStaticMesh* Mesh,double X,double Z,double Side,double& Face)
{
    const FStaticMeshRenderData* Data=Mesh?Mesh->GetRenderData():nullptr;
    if(!Data||!Data->LODResources.IsValidIndex(0))return false;
    const FStaticMeshLODResources& LOD=Data->LODResources[0];
    const FPositionVertexBuffer& Vert=LOD.VertexBuffers.PositionVertexBuffer;
    if(!Vert.GetVertexData()||Vert.GetNumVertices()==0)return false;
    const FIndexArrayView Indices=LOD.IndexBuffer.GetArrayView();
    if(Indices.Num()<3||Indices.Num()%3)return false;
    bool bHit=false; Face=-TNumericLimits<double>::Max();
    for(int32 I=0;I<Indices.Num();I+=3)
    {
        const uint32 IA=Indices[I],IB=Indices[I+1],IC=Indices[I+2];
        if(IA>=Vert.GetNumVertices()||IB>=Vert.GetNumVertices()||IC>=Vert.GetNumVertices())return false;
        const FVector A(Vert.VertexPosition(IA)),B(Vert.VertexPosition(IB)),C(Vert.VertexPosition(IC));
        const FVector2D U(B.X-A.X,B.Z-A.Z),V(C.X-A.X,C.Z-A.Z),P(X-A.X,Z-A.Z);
        const double D=U.X*V.Y-U.Y*V.X;
        if(FMath::Abs(D)<1.e-8)continue;
        const double BaryB=(P.X*V.Y-P.Y*V.X)/D,BaryC=(U.X*P.Y-U.Y*P.X)/D;
        if(BaryB>=-1.e-5&&BaryC>=-1.e-5&&BaryB+BaryC<=1.00001)
        {
            Face=FMath::Max(Face,Side*(A.Y+BaryB*(B.Y-A.Y)+BaryC*(C.Y-A.Y)));bHit=true;
        }
    }
    return bHit;
}
void Collect(UStaticMeshComponent* C,bool bCore,TArray<FSection>& Out)
{
    if(!C||!C->GetStaticMesh())return;
    auto Add=[&](const FTransform& T,int32 Instance)
    {
        if(T.ContainsNaN()||T.GetScale3D().GetMin()<=0.)return;
        FSection S;S.Component=C;S.Instance=Instance;S.Mid=T;
        // Core render deck Z=2340 while matching parapet begins at Z=0.
        S.DeckPoint=T.TransformPosition(FVector(0,0,bCore?2340.:0.));Out.Add(S);
    };
    if(const USplineMeshComponent* S=Cast<USplineMeshComponent>(C))
    {
        if(S->GetForwardAxis()!=ESplineMeshAxis::X)return;
        Add(S->CalcSliceTransform(0.f)*S->GetComponentTransform(),INDEX_NONE);
    }
    else if(UInstancedStaticMeshComponent* Instances=Cast<UInstancedStaticMeshComponent>(C))
    {
        for(int32 I=0;I<Instances->GetInstanceCount();++I){FTransform T;if(Instances->GetInstanceTransform(I,T,true))Add(T,I);}
    }
    else Add(C->GetComponentTransform(),INDEX_NONE);
}
bool ClearMount(UWorld* W,const FSection& Core,const FTransform& Mount)
{
    const FVector P=Mount.GetLocation(),Out=Mount.GetRotation().GetAxisY(),X=Mount.GetRotation().GetAxisX(),Z=Mount.GetRotation().GetAxisZ();
    // Exterior rays for the whole mounting plate must see the actual structural
    // component first. This rejects tower/gate/foundation/adjacent-object clipping.
    FCollisionQueryParams Params(SCENE_QUERY_STAT(ForgeboxFortressScupper),false);
    for(const FVector2D& D:{FVector2D(0,0),FVector2D(-11,-9),FVector2D(-11,9),FVector2D(11,-9),FVector2D(11,9)})
    {
        const FVector Q=P+X*D.X+Z*D.Y;
        FHitResult Hit;
        if(!W->LineTraceSingleByChannel(Hit,Q+Out*100.,Q-Out*65.,ECC_Visibility,Params)||Hit.GetComponent()!=Core.Component)return false;
        if(Core.Instance!=INDEX_NONE&&Hit.Item!=INDEX_NONE&&Hit.Item!=Core.Instance)return false;
    }
    return true;
}
bool Same(UInstancedStaticMeshComponent* D,const TArray<FMount>& Desired)
{
    if(!D||D->GetInstanceCount()!=Desired.Num())return false;
    for(int32 I=0;I<Desired.Num();++I){FTransform T;if(!D->GetInstanceTransform(I,T,true)||!T.Equals(Desired[I].World,.02))return false;}
    return true;
}
}
bool UHOEForgeboxFortressDecorAuthoring::ApplyShowcaseScuppers(AActor* Wall,bool bEnable,FString& Report)
{
    Report.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||W->GetOutermost()->GetName()!=ShowcasePath||!IsValid(Wall)||Wall->GetWorld()!=W||Wall->GetClass()->GetPathName()!=DetailClass||!Wall->GetRootComponent())
    {Report=TEXT("Opt-in proof limited to the separate fortress art showcase and exact detailed BP outside PIE.");return false;}
    UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,ScupperPath);UMaterialInterface* Material=LoadObject<UMaterialInterface>(nullptr,MaterialPath);
    if(!IsValid(Mesh)||!Material){Report=TEXT("Required verified scupper and weathered metal assets unavailable.");return false;}
    const FBox Bounds=Mesh->GetBoundingBox();
    if(!Bounds.IsValid||!Bounds.Min.Equals(FVector(-14.2,0,-11.6),.2)||!Bounds.Max.Equals(FVector(14.2,20.9,11.6),.2))
    {Report=TEXT("Scupper local mounting geometry changed; no edits.");return false;}
    TInlineComponentArray<UStaticMeshComponent*> Components(Wall);TArray<FSection> Cores,Parapets;
    UInstancedStaticMeshComponent* Decor=nullptr;
    for(UStaticMeshComponent* C:Components)
    {
        if(C->ComponentHasTag(DecorTag))
        {
            auto* I=Cast<UInstancedStaticMeshComponent>(C);
            if(Decor||!I||I->GetOwner()!=Wall||I->CreationMethod!=EComponentCreationMethod::Instance)
            {Report=TEXT("Unexpected decoration ownership/tag; no edits.");return false;}
            Decor=I;continue;
        }
        if(!C->GetStaticMesh())continue;
        const FString Name=C->GetStaticMesh()->GetName();
        if(IsCore(Name))Collect(C,true,Cores);else if(IsParapet(Name))Collect(C,false,Parapets);
    }
    TArray<FSection> Top;
    for(const FSection& C:Cores)
        for(const FSection& P:Parapets)if(FVector::DistSquared(C.DeckPoint,P.DeckPoint)<=100.){Top.Add(C);break;}
    const FTransform WallTransform=Wall->GetActorTransform();
    Top.Sort([&](const FSection& A,const FSection& B){const FVector X=WallTransform.InverseTransformPosition(A.DeckPoint),Y=WallTransform.InverseTransformPosition(B.DeckPoint);return X.X!=Y.X?X.X<Y.X:X.Y!=Y.Y?X.Y<Y.Y:X.Z<Y.Z;});
    TArray<FMount> Desired;int32 Skipped=0;
    if(bEnable)
    {
        if(Top.Num()<3||Top.Num()!=Parapets.Num())
        {Report=FString::Printf(TEXT("Could not prove exact top-core/parapet pairing (%d/%d); no edits."),Top.Num(),Parapets.Num());return false;}
        // Midpoints only (3.05m from nominal seams), every third section; actual
        // generated transforms and actual face samples control placement.
        for(int32 I=1;I<Top.Num()-1;I+=3)
        {
            const FSection& Core=Top[I];
            for(const double Side:{-1.,1.})
            {
                double MaxFace=-1.e9,MinFace=1.e9;bool bFace=true;
                for(const FVector2D& D:{FVector2D(0,0),FVector2D(-12,-9),FVector2D(-12,9),FVector2D(12,-9),FVector2D(12,9)})
                {
                    double Face=0.;if(!FaceAt(Core.Component->GetStaticMesh(),D.X,2130.+D.Y,Side,Face)){bFace=false;break;}
                    MaxFace=FMath::Max(MaxFace,Face);MinFace=FMath::Min(MinFace,Face);
                }
                if(!bFace||MaxFace-MinFace>2.||MaxFace<345.||MaxFace>385.){++Skipped;continue;}
                const FVector Position=Core.Mid.TransformPosition(FVector(0,Side*(MaxFace-.5),2130.));
                const FQuat Rotation=Core.Mid.GetRotation()*FQuat(FVector::UpVector,Side<0?PI:0.);
                FTransform M(Rotation,Position,FVector::OneVector);
                if(!ClearMount(W,Core,M)){++Skipped;continue;}
                if(Desired.ContainsByPredicate([&](const FMount& Other){return FVector::DistSquared(Other.World.GetLocation(),Position)<FMath::Square(90.);}))
                {++Skipped;continue;}
                Desired.Add({M,WallTransform.InverseTransformPosition(Position)});
            }
        }
        if(Desired.Num()==0){Report=TEXT("No safe visible mount positions; no edits.");return false;}
    }
    if(!bEnable&&!Decor){Report=TEXT("No decoration was enabled; no edits.");return true;}
    if(Decor&&(Decor->GetStaticMesh()!=Mesh||Decor->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||Decor->GetMaterial(0)!=Material))
    {Report=TEXT("Unexpected decoration asset/material/collision; no edits.");return false;}
    if(Decor&&Same(Decor,Desired))
    {Report=FString::Printf(TEXT("Scuppers already identical; %d instances, %d seam/face candidates skipped."),Desired.Num(),Skipped);return true;}
    FScopedTransaction Tx(LOCTEXT("ApplyShowcaseScuppers","HOE: Explicit fortress scupper dressing"));Wall->Modify();
    const bool bNew=!Decor;
    if(bNew)
    {
        Decor=NewObject<UInstancedStaticMeshComponent>(Wall,NAME_None,RF_Transactional);
        Decor->SetStaticMesh(Mesh);Decor->SetMaterial(0,Material);Decor->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Decor->SetGenerateOverlapEvents(false);Decor->SetCanEverAffectNavigation(false);Decor->SetMobility(Wall->GetRootComponent()->GetMobility());
        Decor->ComponentTags.Add(DecorTag);Decor->SetupAttachment(Wall->GetRootComponent());
        Wall->AddInstanceComponent(Decor);Decor->RegisterComponent();
    }
    Decor->Modify();TArray<FTransform> Before;
    for(int32 I=0;I<Decor->GetInstanceCount();++I){FTransform T;if(Decor->GetInstanceTransform(I,T,true))Before.Add(T);}
    Decor->ClearInstances();bool bOk=true;
    for(const FMount& M:Desired)if(Decor->AddInstance(M.World,true)==INDEX_NONE){bOk=false;break;}
    if(!bOk||!Same(Decor,Desired))
    {
        Decor->ClearInstances();for(const FTransform& T:Before)Decor->AddInstance(T,true);
        if(bNew){Wall->RemoveInstanceComponent(Decor);Decor->DestroyComponent();}
        Tx.Cancel();Report=TEXT("Decoration update failed validation and reverted; source structural components untouched.");return false;
    }
    Wall->MarkPackageDirty();Report=FString::Printf(TEXT("Scuppers %s: %d collision-free instances, %d top sections, %d blocked/uneven candidates skipped; explicit rerun after spline edits."),bEnable?TEXT("applied"):TEXT("cleared"),Desired.Num(),Top.Num(),Skipped);return true;
}
#undef LOCTEXT_NAMESPACE