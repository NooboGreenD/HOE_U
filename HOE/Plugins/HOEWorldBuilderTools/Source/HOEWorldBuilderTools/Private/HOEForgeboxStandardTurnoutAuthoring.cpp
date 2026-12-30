#include "HOEForgeboxStandardTurnoutAuthoring.h"
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "CollisionQueryParams.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxStandardTurnout"
namespace
{
using Geometry=FHOEStandardTurnoutGeometry;
bool Fail(FString& E,const TCHAR* Text){E=Text;return false;}
constexpr double ReverseRadius=16000.; // minimum 150m, small curvature margin for spline approximation
bool InEditor(const AActor* A){return IsValid(A)&&GEditor&&!GEditor->PlayWorld&&A->GetWorld()==GEditor->GetEditorWorldContext().World()&&!A->GetWorld()->IsGameWorld();}
bool MeasuredTrack(const AHOEWorldSplineActor* A)
{
    if(!A||A->SplineLayers.Num()!=5||!FMath::IsNearlyEqual(A->StandardGaugeCm,143.5f,.01f)||
       !FMath::IsNearlyEqual(A->StandardRailHeadWidthCm,7.f,.01f)||!FMath::IsNearlyEqual(A->RailHeadOffsetCm,28.f,.01f))return false;
    int32 Rails=0;
    for(const auto& L:A->SplineLayers)
    {
        if(L.LayerRole!=TEXT("StandardArtLeftRail")&&L.LayerRole!=TEXT("StandardArtRightRail"))continue;
        ++Rails;const bool Left=L.LayerRole==TEXT("StandardArtLeftRail");
        if(!L.Mesh||L.Mesh->GetFName()!=FName(TEXT("SM_StdTrack_Rail4m"))||!L.Scale.Equals(FVector::OneVector,.001)||
           !L.Offset.Equals(FVector(0,Left?-75.25:75.25,0),.01))return false;
    }
    return Rails==2;
}
template<typename T> T* Spawn(AHOERailRouteNetwork* N,const FTransform& Pose,const FString& Name)
{
    FActorSpawnParameters P;P.OverrideLevel=N->GetLevel();P.ObjectFlags|=RF_Transactional;P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* A=N->GetWorld()->SpawnActor<T>(T::StaticClass(),Pose,P);if(A){A->SetActorLabel(Name);A->SetFolderPath(N->GetFolderPath());}return A;
}
void SetPart(UStaticMeshComponent* C,UStaticMesh* M,bool bRail)
{
    C->Modify();C->SetStaticMesh(M);
    if(bRail){C->SetCollisionProfileName(TEXT("BlockAll"));C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);}
    else C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
void Pose(FHOERailTurnoutPartPose& P,FVector V,FRotator A=FRotator::ZeroRotator,FRotator B=FRotator::ZeroRotator,FVector Shift=FVector::ZeroVector)
{P.StraightLocation=V;P.DivergingLocation=V+Shift;P.StraightRotation=A;P.DivergingRotation=B;}
AHOEWorldSplineActor* Track(AHOERailRouteNetwork* Net,const FString& Name,const TArray<FVector>& Points,const TArray<FVector>& Tangents,FString& E)
{
    auto* A=Spawn<AHOEWorldSplineActor>(Net,FTransform(FRotator::ZeroRotator,Points[0]),Name);
    if(!A){Fail(E,TEXT("Could not spawn turnout continuation spline."));return nullptr;}
    A->Modify();A->RouteId=FName(*Name);A->ConfigureStandardRailPreset();A->StandardAxleLoadTonnes=Net->StandardAxleLoadTonnes;
    auto* S=A->PathSpline.Get();S->SetSplinePoints(Points,ESplineCoordinateSpace::World,false);
    for(int32 I=0;I<Points.Num();++I)
    {
        S->SetSplinePointType(I,Tangents.IsEmpty()?ESplinePointType::Linear:ESplinePointType::CurveCustomTangent,false);
        if(!Tangents.IsEmpty())S->SetTangentsAtSplinePoint(I,Tangents[I],Tangents[I],ESplineCoordinateSpace::World,false);
    }
    S->UpdateSpline();A->RebuildSpline();float R=0,G=0;
    if(!A->ValidateRailGeometry(E,R,G)||A->GeneratedPieces<1||!MeasuredTrack(A))
    {if(E.IsEmpty())E=A->GenerationStatus;Net->GetWorld()->DestroyActor(A);return nullptr;}
    return A;
}
bool AppendSamples(FHOERailSegment& Segment,const AHOEWorldSplineActor* A,FString& E)
{
    const auto* S=A->PathSpline.Get();const double L=S->GetSplineLength(),Offset=Segment.Length();const int32 Count=FMath::CeilToInt(L/100.);
    if(Count<1)return Fail(E,TEXT("Invalid turnout continuation length."));
    const auto Head=[&](double D){const auto T=S->GetTransformAtDistanceAlongSpline(D,ESplineCoordinateSpace::World);return FTransform(T.GetRotation(),T.TransformPosition(FVector(0,0,A->RailHeadOffsetCm)));};
    const auto Last=Segment.Sample(Offset),Start=Head(0);
    if(FVector::Dist(Last.GetLocation(),Start.GetLocation())>.25||Last.GetRotation().AngularDistance(Start.GetRotation())>FMath::DegreesToRadians(.12))
        return Fail(E,TEXT("Measured turnout and continuation railhead or tangent do not meet."));
    for(int32 I=1;I<=Count;++I){const double D=L*I/Count;const auto T=Head(D);auto& P=Segment.Samples.AddDefaulted_GetRef();P.DistanceCm=Offset+D;P.Position=T.GetLocation();P.Rotation=T.Rotator();}
    return true;
}
}
AHOEStandardRailTurnout* UHOEForgeboxStandardTurnoutAuthoring::AppendRightTurnout(AHOERailRouteNetwork* N,int32 Index,bool bAtEnd,float ContinuationLengthCm,FString& E)
{
    E.Reset();
    if(!InEditor(N)||!N->bStandardGauge||!FMath::IsNearlyEqual(N->StandardGaugeCm,143.5f,.01f)||!N->Graph.Segments.IsValidIndex(Index)||
       !FMath::IsFinite(ContinuationLengthCm)||ContinuationLengthCm<6000.f||ContinuationLengthCm>25000.f)
    {E=TEXT("Choose a standard 1435 mm network, valid segment index and 60-250m extension length outside Play.");return nullptr;}
    if(!N->ValidateGraph(E))return nullptr;
    const auto& Stem=N->Graph.Segments[Index];const FName Node=bAtEnd?Stem.EndNode:Stem.StartNode;FTransform Frame;
    int32 Degree=0;for(const auto& S:N->Graph.Segments)if(S.IsEndpoint(Node))++Degree;
    if(Degree!=1||N->Graph.FindJunction(Node)||N->Graph.FindGate(Node)||Stem.Length()<Geometry::ProtectionCm+1500.)
    {E=TEXT("The selected endpoint must be free, with at least 50 metres continuous approach edge.");return nullptr;}
    if(!Geometry::RailFrame(Stem,Node,Frame,E))return nullptr;
    // Do not infer the physical stem kit from a graph alone: require its actual measured rail source at the terminal.
    AHOEWorldSplineActor* Source=nullptr;
    for(TActorIterator<AHOEWorldSplineActor> It(N->GetWorld());It;++It)
        if(It->Family==EHOEWorldSplineFamily::StandardRail&&(It->RouteId==Stem.Id||It->GetFName()==Stem.Id))
        {if(Source){E=TEXT("Ambiguous source track (master and duplicate). Choose unique authored rail.");return nullptr;}Source=*It;}
    if(!Source||!Source->PathSpline||!Source->bGenerateGeometry||Source->GeneratedPieces<1||!FMath::IsNearlyEqual(Source->StandardGaugeCm,143.5f,.01f)||
       !FMath::IsNearlyEqual(Source->StandardRailHeadWidthCm,7.f,.01f)||!FMath::IsNearlyEqual(Source->RailHeadOffsetCm,28.f,.01f)||!MeasuredTrack(Source))
    {E=TEXT("Measured switch requires a visible 1435mm, 7cm-head, 28cm-height standard source spline; no proxy or rescale.");return nullptr;}
    float Rad,Grade;if(!Source->ValidateRailGeometry(E,Rad,Grade))return nullptr;
    if(Source->MinimumRailBendRadiusCm>Geometry::RadiusCm+.01){E=TEXT("This measured 150m switch violates the source track minimum bend radius; choose a different geometry.");return nullptr;}
    const auto End=Source->PathSpline->GetTransformAtDistanceAlongSpline(bAtEnd?Source->PathSpline->GetSplineLength():0.,ESplineCoordinateSpace::World);
    const FVector EndForward=End.GetRotation().GetForwardVector()*(bAtEnd?1.:-1.);
    if(FVector::Dist(End.TransformPosition(FVector(0,0,28)),Frame.GetLocation())>.5||
       FVector::DotProduct(EndForward,Frame.GetRotation().GetForwardVector())<FMath::Cos(FMath::DegreesToRadians(.12)))
    {E=TEXT("Source spline moved or changed terminal tangent since baking; rebake open route before appending switch.");return nullptr;}
    const auto Probe=Source->PathSpline->GetTransformAtDistanceAlongSpline(bAtEnd?Source->PathSpline->GetSplineLength()-10.:10.,ESplineCoordinateSpace::World);
    for(const double Side:{-75.25,75.25})
    {
        const FVector Head=Probe.TransformPosition(FVector(0,Side,28));FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(HOEStandardTurnoutApproach),true);
        if(!N->GetWorld()->LineTraceSingleByChannel(Hit,Head+FVector(0,0,20),Head-FVector(0,0,20),ECC_Visibility,Query)||Hit.GetActor()!=Source||FMath::Abs(Hit.ImpactPoint.Z-Head.Z)>.5)
        {E=TEXT("Actual terminal railhead collision does not match the measured kit; rebuild the source track and clear obstructions.");return nullptr;}
    }
    const TCHAR* Keys[]={TEXT("StockClosure"),TEXT("BladeStraight"),TEXT("BladeDiverge"),TEXT("CastFrog"),TEXT("Lever"),TEXT("Stretcher"),TEXT("CheckRails"),TEXT("LongSleepers"),TEXT("Chairs"),TEXT("LeverStand")};
    UStaticMesh* Meshes[10]={};
    for(int32 I=0;I<10;++I)
    {
        const FString Name=FString(TEXT("SM_StdTurnout_"))+Keys[I];const FString Path=TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Meshes/StandardTurnout/")+Name+TEXT(".")+Name;
        Meshes[I]=LoadObject<UStaticMesh>(nullptr,*Path);if(!Meshes[I]){E=TEXT("Import all ten measured standard turnout meshes first. No route changed.");return nullptr;}
    }
    const FString Tag=TEXT("StdTurnout_")+FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8);
    FHOERailGraphData Next=N->Graph;
    FHOERailSegment Main,Branch;Main.Id=FName(*(Tag+TEXT("_Main")));Branch.Id=FName(*(Tag+TEXT("_Siding")));
    Main.StartNode=Branch.StartNode=Node;Main.EndNode=FName(*(Tag+TEXT("_MainEnd")));Branch.EndNode=FName(*(Tag+TEXT("_SidingEnd")));
    Geometry::AddMeasuredPrefix(Main,Frame,false);Geometry::AddMeasuredPrefix(Branch,Frame,true);
    const FTransform Ground(Frame.GetRotation(),Frame.GetLocation()-FVector(0,0,28));
    auto W=[&](FVector Local){return Ground.TransformPosition(Local);};
    auto D=[&](FVector Local){return Ground.TransformVectorNoScale(Local);};
    const FVector MainExit=Geometry::LocalPose(false,Geometry::Length(false)).GetLocation(),BranchExit=Geometry::LocalPose(true,Geometry::Length(true)).GetLocation();
    const double A=FMath::DegreesToRadians(Geometry::AngleDegrees),Half=A*.5,TanMag=4.*ReverseRadius*FMath::Tan(Half/4.);
    TArray<FVector> ArcP,ArcT;
    for(int32 I=0;I<3;++I)
    {
        const double T=A-I*Half;ArcP.Add(W(BranchExit+FVector(ReverseRadius*(FMath::Sin(A)-FMath::Sin(T)),ReverseRadius*(FMath::Cos(T)-FMath::Cos(A)),0)));
        ArcT.Add(D(FVector(TanMag*FMath::Cos(T),TanMag*FMath::Sin(T),0)));
    }
    const FVector StraightEnd=W(MainExit+FVector(ContinuationLengthCm,0,0)),SidingEnd=ArcP.Last()+D(FVector(ContinuationLengthCm,0,0));
    // Reject a template overlapping the existing network away from the single intended terminal.
    for(const auto& Existing:N->Graph.Segments)for(const auto& P:Existing.Samples)
    {
        const FVector L=Ground.InverseTransformPosition(P.Position);
        if(L.X>500.&&L.X<FMath::Max(MainExit.X+ContinuationLengthCm,Ground.InverseTransformPosition(SidingEnd).X)+250.&&L.Y>-250.&&L.Y<Ground.InverseTransformPosition(SidingEnd).Y+250.&&FMath::Abs(L.Z-28.)<300.)
        {E=TEXT("Existing network occupies the proposed switch/siding corridor. Pick a clear free terminal.");return nullptr;}
    }
    FScopedTransaction Tx(LOCTEXT("AppendMeasuredTurnout","HOE: Append measured standard turnout"));TArray<AActor*> Created;
    auto Rollback=[&](){for(int32 I=Created.Num()-1;I>=0;--I)if(IsValid(Created[I]))N->GetWorld()->DestroyActor(Created[I]);Tx.Cancel();return static_cast<AHOEStandardRailTurnout*>(nullptr);};
    auto* M=Track(N,Tag+TEXT("_MainContinuation"),{W(MainExit),StraightEnd},{},E);if(!M)return Rollback();Created.Add(M);
    auto* C=Track(N,Tag+TEXT("_SidingCurve"),ArcP,ArcT,E);if(!C)return Rollback();Created.Add(C);
    auto* S=Track(N,Tag+TEXT("_SidingContinuation"),{ArcP.Last(),SidingEnd},{},E);if(!S)return Rollback();Created.Add(S);
    if(!AppendSamples(Main,M,E)||!AppendSamples(Branch,C,E)||!AppendSamples(Branch,S,E))return Rollback();
    Next.Segments.Add(Main);Next.Segments.Add(Branch);auto& J=Next.Junctions.AddDefaulted_GetRef();J.Node=Node;J.Stem=Stem.Id;J.Branches={Main.Id,Branch.Id};J.InitialBranch=Main.Id;
    J.bRequiresActuator=true;J.bStandardMeasuredTurnout=true;J.ProtectionDistanceCm=Geometry::ProtectionCm;
    if(!Next.Validate(E)||!Geometry::ValidateJunction(Next,J,E))return Rollback();
    auto* V=Spawn<AHOEStandardRailTurnout>(N,Ground,Tag);if(!V){E=TEXT("Could not spawn measured switch actuator.");return Rollback();}Created.Add(V);
    V->Modify();V->RouteNetwork=N;V->JunctionNode=Node;V->StraightBranch=Main.Id;V->DivergingBranch=Branch.Id;V->ThrowSeconds=2.;
    UStaticMeshComponent* Parts[]={V->Fixed,V->BladeStraight,V->BladeBranch,V->Crossing,V->Lever,V->Stretcher,V->CheckRails,V->LongSleepers,V->Chairs,V->LeverStand};
    for(int32 I=0;I<10;++I)SetPart(Parts[I],Meshes[I],I<4||I==6);
    const FRotator Throw(0,.8089084649591971,0);
    Pose(V->BladeStraightPose,FVector(1200,75.25,0),FRotator::ZeroRotator,Throw);
    Pose(V->BladeBranchPose,FVector(1200,-27.41370171527535,0),FRotator::ZeroRotator,Throw);
    Pose(V->CrossingPose,FVector::ZeroVector);Pose(V->LeverPose,FVector(415,210,38),FRotator(0,0,-30),FRotator(0,0,30));
    Pose(V->StretcherPose,FVector(415,0,0),FRotator::ZeroRotator,FRotator::ZeroRotator,FVector(0,-11.08235294117647,0));
    V->PreviewAlpha=0.;V->RefreshPreview();
    // Commit graph only after every art/geometry operation succeeds; retain previous graph on any rejection.
    N->Modify();FHOERailGraphData Old=N->Graph;N->Graph=MoveTemp(Next);
    if(!N->ValidateGraph(E)||!V->IsMeasuredKitAligned()){N->Graph=MoveTemp(Old);if(E.IsEmpty())E=TEXT("Measured standard kit actor not aligned to graph.");return Rollback();}
    N->Graph.MakeInitialStates(N->SwitchStates);N->MarkPackageDirty();for(AActor* CreatedActor:Created)CreatedActor->MarkPackageDirty();
    E=FString::Printf(TEXT("Measured 1435mm right-hand switch, straight extension and parallel dead-end siding (%.2fm spacing). Check ground/clearance; Undo removes only new assembly."),Ground.InverseTransformPosition(SidingEnd).Y*.01);
    return V;
}
#undef LOCTEXT_NAMESPACE