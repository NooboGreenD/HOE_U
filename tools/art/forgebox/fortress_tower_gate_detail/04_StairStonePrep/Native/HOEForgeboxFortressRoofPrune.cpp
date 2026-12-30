#include "HOEForgeboxFortressRoofPrune.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "GameFramework/Actor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "CollisionQueryParams.h"

namespace
{
const TCHAR* CandidateClass=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate.BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate_C");
const TCHAR* RoofPath=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/Meshes/SM_Fortress_Tower_ObservationRoof_Detailed.SM_Fortress_Tower_ObservationRoof_Detailed");
const TCHAR* TreadPath=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/StairStoneCandidate/Meshes/SM_Fortress_Tower_CurvedTread4deg_StairStoneCandidate.SM_Fortress_Tower_CurvedTread4deg_StairStoneCandidate");
struct FRoofSample { int32 Roof=INDEX_NONE; int32 Tread=INDEX_NONE; FTransform Transform; };
struct FRestoreCollision
{
    UInstancedStaticMeshComponent* C; ECollisionEnabled::Type Mode;
    ~FRestoreCollision(){if(IsValid(C))C->SetCollisionEnabled(Mode);}
};
bool SameCenter(const FVector& A,const FVector& B)
{return FMath::Square(A.X-B.X)+FMath::Square(A.Y-B.Y)<=FMath::Square(.05);}
bool TreadWedgeAt(const FTransform& Roof,const FTransform& T,double Angle,double HeightTolerance)
{
    if(!SameCenter(Roof.GetLocation(),T.GetLocation()))return false;
    if(!FMath::IsNearlyEqual(T.GetScale3D().X,1.,.001)||!FMath::IsNearlyEqual(T.GetScale3D().Y,1.,.001))return false;
    const FVector P=Roof.InverseTransformPosition(T.TransformPosition(FVector(535,-18,0)));
    const double A=FMath::RadiansToDegrees(FMath::Atan2(P.Y,P.X));
    return FMath::Abs(FMath::FindDeltaAngleDegrees(A,Angle))<.15&&FMath::Abs(P.Z)<=HeightTolerance;
}
bool LessTransform(const FTransform& A,const FTransform& B)
{
    const FVector X=A.GetLocation(),Y=B.GetLocation();
    if(X.X!=Y.X)return X.X<Y.X;if(X.Y!=Y.Y)return X.Y<Y.Y;if(X.Z!=Y.Z)return X.Z<Y.Z;
    const FQuat Q=A.GetRotation(),R=B.GetRotation();
    if(Q.X!=R.X)return Q.X<R.X;if(Q.Y!=R.Y)return Q.Y<R.Y;if(Q.Z!=R.Z)return Q.Z<R.Z;if(Q.W!=R.W)return Q.W<R.W;
    const FVector U=A.GetScale3D(),V=B.GetScale3D();return U.X!=V.X?U.X<V.X:U.Y!=V.Y?U.Y<V.Y:U.Z<V.Z;
}
bool SameSurvivors(UInstancedStaticMeshComponent* C,const TArray<FTransform>& Expected)
{
    if(C->GetInstanceCount()!=Expected.Num())return false;
    TArray<FTransform> Actual,Sorted=Expected;Actual.Reserve(Expected.Num());
    for(int32 I=0;I<C->GetInstanceCount();++I){FTransform T;if(!C->GetInstanceTransform(I,T,true))return false;Actual.Add(T);}
    Actual.Sort([](const FTransform& A,const FTransform& B){return LessTransform(A,B);});Sorted.Sort([](const FTransform& A,const FTransform& B){return LessTransform(A,B);});
    for(int32 I=0;I<Actual.Num();++I)if(!Actual[I].Equals(Sorted[I],.001))return false;
    return true;
}
}

bool UHOEForgeboxFortressRoofPrune::PruneVerifiedRoofTreads(AActor* Wall,bool bApply,FString& Report)
{
    Report.Reset();UWorld* W=IsValid(Wall)?Wall->GetWorld():nullptr;
    if(!W||Wall->GetClass()->GetPathName()!=CandidateClass)
    {Report=TEXT("Only the separate StairStoneSeamCandidate class may be evaluated.");return false;}
    UInstancedStaticMeshComponent* Roof=nullptr;UInstancedStaticMeshComponent* Treads=nullptr;
    TInlineComponentArray<UInstancedStaticMeshComponent*> Components(Wall);
    for(auto* C:Components)
    {
        if(!IsValid(C)||!C->GetStaticMesh())continue;
        if(C->GetName()==TEXT("ModularObservationRoofs")&&C->GetStaticMesh()->GetPathName()==RoofPath){if(Roof)return false;Roof=C;}
        if(C->GetName()==TEXT("ModularTreads")&&C->GetStaticMesh()->GetPathName()==TreadPath){if(Treads)return false;Treads=C;}
    }
    if(!Roof||!Treads||Roof->GetInstanceCount()<1||Treads->GetInstanceCount()<1||!Roof->IsRegistered()||!Treads->IsRegistered()||Treads->NumCustomDataFloats!=0)
    {Report=TEXT("Exact registered roof/tread roles unavailable; no edits.");return false;}
    if(Roof->GetCollisionEnabled()==ECollisionEnabled::NoCollision||Treads->GetCollisionEnabled()==ECollisionEnabled::NoCollision)
    {Report=TEXT("Required operational collision roles disabled; no edits.");return false;}
    TArray<FTransform> All;All.Reserve(Treads->GetInstanceCount());
    for(int32 I=0;I<Treads->GetInstanceCount();++I){FTransform T;if(!Treads->GetInstanceTransform(I,T,true))return false;All.Add(T);}
    TArray<FRoofSample> Samples;TSet<int32> Remove;
    for(int32 I=0;I<Roof->GetInstanceCount();++I)
    {
        FTransform R;if(!Roof->GetInstanceTransform(I,R,true)||!R.GetScale3D().Equals(FVector::OneVector,.001))return false;
        TArray<int32> Matches;bool bPenultimate=false;
        for(int32 J=0;J<All.Num();++J)
        {
            const FTransform& T=All[J];if(!SameCenter(R.GetLocation(),T.GetLocation()))continue;
            if(FMath::Abs(T.GetLocation().Z-R.GetLocation().Z)<.05)
            {
                if(!TreadWedgeAt(R,T,-15.927,.05)){Report=TEXT("Roof-level tread does not match the confirmed redundant 4-degree wedge; no edits.");return false;}
                Matches.Add(J);
            }
            const double Drop=R.GetLocation().Z-T.GetLocation().Z;
            if(Drop>1.&&Drop<19.&&TreadWedgeAt(R,T,-19.927,19.))bPenultimate=true;
        }
        if(Matches.Num()>1||!bPenultimate){Report=TEXT("Ambiguous final tread or missing adjacent functional tread; no edits.");return false;}
        const int32 Match=Matches.IsEmpty()?INDEX_NONE:Matches[0];
        if(Match!=INDEX_NONE){if(Remove.Contains(Match))return false;Remove.Add(Match);}
        Samples.Add({I,Match,R});
    }
    // Actual roof-only support. A construction call before physics registration
    // must fail closed; the editor authoring wrapper can rerun after registration.
    int32 Probes=0;double MaxError=0.;
    {
        FRestoreCollision Guard{Treads,Treads->GetCollisionEnabled()};Treads->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        FCollisionQueryParams Params(SCENE_QUERY_STAT(HOEFortressRoofSupport),false);
        for(const FRoofSample& S:Samples)
        {
            for(const double Radius:{455.,535.,620.})for(const double Degree:{-17.5,-16.,-14.5})
            {
                const double A=FMath::DegreesToRadians(Degree);const FVector P=S.Transform.TransformPosition(FVector(Radius*FMath::Cos(A),Radius*FMath::Sin(A),0));
                FHitResult H;if(!W->LineTraceSingleByChannel(H,P+FVector(0,0,20),P-FVector(0,0,20),ECC_Visibility,Params)||H.GetComponent()!=Roof||H.Item!=S.Roof||FMath::Abs(H.ImpactPoint.Z-P.Z)>.2)
                {Report=FString::Printf(TEXT("Roof-only support not proven for roof %d sample %d; zero instances modified."),S.Roof,Probes);return false;}
                MaxError=FMath::Max(MaxError,FMath::Abs(H.ImpactPoint.Z-P.Z));++Probes;
            }
            const FVector P=S.Transform.TransformPosition(FVector(0,-535,0));FHitResult H;
            if(W->LineTraceSingleByChannel(H,P+FVector(0,0,50),P-FVector(0,0,50),ECC_Visibility,Params))
            {Report=TEXT("Expected roof hatch is blocked; no edits.");return false;}
        }
    }
    if(Treads->GetCollisionEnabled()==ECollisionEnabled::NoCollision){Report=TEXT("Tread collision restoration failed; no edits.");return false;}
    if(!bApply||Remove.IsEmpty())
    {Report=FString::Printf(TEXT("Roof-only support verified: %d samples, max %.3fcm error; %d redundant tread candidates, %s."),Probes,MaxError,Remove.Num(),bApply?TEXT("already absent"):TEXT("preview/no edits"));return true;}
    TArray<FTransform> Expected;Expected.Reserve(All.Num()-Remove.Num());for(int32 I=0;I<All.Num();++I)if(!Remove.Contains(I))Expected.Add(All[I]);
    TArray<int32> Indices=Remove.Array();Indices.Sort([](int32 A,int32 B){return A>B;});
    const bool bRemoved=Treads->RemoveInstances(Indices,true);
    if(!bRemoved||!SameSurvivors(Treads,Expected))
    {
        // Custom per-instance data was explicitly forbidden above; exact transforms
        // are the complete per-instance contract in this prototype role.
        Treads->ClearInstances();for(const FTransform& T:All)Treads->AddInstance(T,true);
        const bool bSafe=SameSurvivors(Treads,All);
        Report=bSafe?TEXT("Unexpected removal result: original tread transforms restored."):TEXT("Removal failed and restoration cannot be proven; DO NOT SAVE candidate.");return false;
    }
    Report=FString::Printf(TEXT("Removed %d exact roof-level duplicate treads after %d roof-only support samples, max %.3fcm error; all other tread transforms preserved."),Remove.Num(),Probes,MaxError);return true;
}

