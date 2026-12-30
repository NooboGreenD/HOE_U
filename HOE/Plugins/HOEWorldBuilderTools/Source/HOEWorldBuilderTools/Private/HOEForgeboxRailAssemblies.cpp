#include "HOEForgeboxRailAuthoring.h"
#include "HOERailTurnoutVisual.h"
#include "HOERailTurntablePrototype.h"
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Editor.h"
#include "ScopedTransaction.h"

#define LOCTEXT_NAMESPACE "HOEForgeboxRailAssemblies"
namespace
{
constexpr TCHAR Root[] = TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/");
UStaticMesh* Mesh(const FString& Folder,const FString& Name)
{
    return LoadObject<UStaticMesh>(nullptr,*(FString(Root)+Folder+TEXT("/")+Name+TEXT(".")+Name));
}
bool CheckAnchor(AActor* Anchor,FString& Error)
{
    if(!IsValid(Anchor)||!Anchor->IsA<ATargetPoint>()||!GEditor||GEditor->PlayWorld||
        Anchor->GetWorld()!=GEditor->GetEditorWorldContext().World()||
        !Anchor->GetActorScale3D().Equals(FVector::OneVector,.001)||
        FMath::Abs(Anchor->GetActorRotation().Pitch)>.01||FMath::Abs(Anchor->GetActorRotation().Roll)>.01)
    {Error=TEXT("Выберите TargetPoint с масштабом 1 и без наклона. Ось X задаёт направление шаблона.");return false;}
    for(TActorIterator<AHOERailRouteNetwork> It(Anchor->GetWorld());It;++It)
        if(FVector::DistSquared(It->GetActorLocation(),Anchor->GetActorLocation())<1.)
        {Error=TEXT("В этой точке уже есть граф. Выберите другую точку.");return false;}
    return true;
}
struct FAssembly
{
    AActor* Anchor;
    FString Id;
    FName Folder;
    TArray<AActor*> Created;
    UStaticMesh* Rails=nullptr;
    UStaticMesh* Sleepers=nullptr;
    FAssembly(AActor* InAnchor,const TCHAR* Kind): Anchor(InAnchor)
    {
        Id=FString(TEXT("R479_"))+Kind+TEXT("_")+FGuid::NewGuid().ToString(EGuidFormats::Digits);
        const FString Existing=Anchor->GetFolderPath().ToString();
        Folder=FName(*(Anchor->GetFolderPath().IsNone()?Id:Existing+TEXT("/")+Id));
    }
    bool LoadTrack()
    {
        Rails=Mesh(TEXT("TrackPreview"),TEXT("SM_Forgebox_TrackPreview_RailPair4m"));
        Sleepers=Mesh(TEXT("TrackPreview"),TEXT("SM_Forgebox_TrackPreview_SleeperFasteners"));
        return Rails&&Sleepers;
    }
    FName Route(const TCHAR* Part)const{return FName(*(Id+TEXT("_")+Part));}
    template<class T> T* Spawn(const TCHAR* Label)
    {
        FActorSpawnParameters P;P.OverrideLevel=Anchor->GetLevel();P.ObjectFlags|=RF_Transactional;
        P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        T* A=Anchor->GetWorld()->SpawnActor<T>(T::StaticClass(),Anchor->GetActorTransform(),P);
        if(A)
        {
            Created.Add(A);A->Modify();A->SetActorLabel(Id.Left(28)+TEXT("_")+Label);
            A->SetFolderPath(Folder);A->MarkPackageDirty();
        }
        return A;
    }
    AHOEWorldSplineActor* Path(const TCHAR* Part,const TArray<FVector>& Points,bool bGeometry)
    {
        if(Points.Num()<2)return nullptr;
        auto* A=Spawn<AHOEWorldSplineActor>(Part);if(!A)return nullptr;
        A->Family=EHOEWorldSplineFamily::NarrowGauge;A->RouteId=Route(Part);
        A->RailHeadOffsetCm=15.5f;A->bGenerateGeometry=bGeometry;A->SplineLayers.Reset();
        if(bGeometry)
        {
            auto& L=A->SplineLayers.AddDefaulted_GetRef();L.Mesh=Rails;L.SpacingCm=400.f;L.CollisionProfile=TEXT("NoCollision");
            auto& S=A->SplineLayers.AddDefaulted_GetRef();S.Mesh=Sleepers;S.SpacingCm=50.f;S.Placement=EHOESplinePlacement::RepeatedMesh;
            S.bCenterRepeatedMeshes=true;S.bIncludeEnd=false;S.CollisionProfile=TEXT("NoCollision");
        }
        A->PathSpline->Modify();A->PathSpline->ClearSplinePoints(false);
        for(int32 I=0;I<Points.Num();++I)
        {
            A->PathSpline->AddSplinePoint(Points[I],ESplineCoordinateSpace::Local,false);
            A->PathSpline->SetSplinePointType(I,ESplinePointType::Linear,false);
        }
        A->PathSpline->UpdateSpline();A->RebuildSpline();
        if(bGeometry&&A->GeneratedPieces<=0)return nullptr;
        return A;
    }
    void Rollback(FScopedTransaction& Tx)
    {
        for(int32 I=Created.Num()-1;I>=0;--I)if(IsValid(Created[I]))Anchor->GetWorld()->DestroyActor(Created[I]);
        Tx.Cancel();
    }
};
bool Parts(const TCHAR* Folder,const TCHAR* Prefix,const TArray<const TCHAR*>& Names,TArray<UStaticMesh*>& Out,FString& Error)
{
    for(const TCHAR* Name:Names)
    {
        auto* M=Mesh(Folder,FString(Prefix)+Name);
        if(!M){Error=FString::Printf(TEXT("Не найден меш %s"),Name);return false;}
        Out.Add(M);
    }
    return true;
}
void SetMesh(UStaticMeshComponent* C,UStaticMesh* M)
{
    C->Modify();C->SetStaticMesh(M);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
FHOERailTurnoutPartPose TurnoutPose(FVector From,FVector To,FQuat Delta)
{
    FHOERailTurnoutPartPose P;P.StraightLocation=From;P.DivergingLocation=To;P.DivergingRotation=Delta.GetNormalized().Rotator();return P;
}
FHOETurntablePartPose TablePose(EHOETurntablePart Kind,FVector Rest,FVector Active,FVector Axis=FVector::UpVector,float Factor=0)
{
    FHOETurntablePartPose P;P.Function=Kind;P.RestLocation=Rest;P.ActiveLocation=Active;P.Axis=Axis;P.RotationFactor=Factor;return P;
}
FHOETurntablePartPose TableRot(EHOETurntablePart Kind,FVector Rest,FQuat Delta,bool bPerDegree)
{
    Delta.Normalize();
    return TablePose(Kind,Rest,Rest,Delta.GetRotationAxis(),FMath::RadiansToDegrees(Delta.GetAngle())*(bPerDegree?-1.f/90.f:1.f));
}
}

AHOERailRouteNetwork* UHOEForgeboxRailAuthoring::CreateTurnoutAssembly(AActor* PlacementAnchor,FString& Error)
{
    Error.Reset();if(!CheckAnchor(PlacementAnchor,Error))return nullptr;
    FAssembly A(PlacementAnchor,TEXT("Turnout"));TArray<UStaticMesh*> M;
    if(!A.LoadTrack()){Error=TEXT("Не найдены рельсы и шпалы R479.");return nullptr;}
    if(!Parts(TEXT("TurnoutPreview"),TEXT("SM_Forgebox_TurnoutPreview_"),{TEXT("Fixed"),TEXT("BladeStraight"),TEXT("BladeBranch"),TEXT("Crossing"),TEXT("Lever"),TEXT("Stretcher")},M,Error))return nullptr;
    FScopedTransaction Tx(LOCTEXT("CreateTurnout","HOE: Create measured turnout template"));
    auto Reject=[&](const TCHAR* Why)->AHOERailRouteNetwork*{if(Error.IsEmpty())Error=Why;A.Rollback(Tx);return nullptr;};
    constexpr double R=5000.,Angle=.16,X=100.;
    auto Y=[=](double DX)
    {
        const double Theta=DX>X?FMath::Asin(FMath::Min(FMath::Sin(Angle),(DX-X)/R)):0.;
        return -(R-R*FMath::Cos(Theta)+(DX-X-R*FMath::Sin(Theta))*FMath::Tan(Theta));
    };
    const double ExitY=Y(2200.),BX=2200.+4000.*FMath::Cos(Angle),BY=ExitY-4000.*FMath::Sin(Angle);
    TArray<FVector> Branch;
    for(int32 I=0;I<=32;++I){const double DX=X+R*FMath::Sin(Angle*I/32.);Branch.Add(FVector(DX,Y(DX),0));}
    Branch.Add(FVector(2200,ExitY,0));Branch.Add(FVector(BX,BY,0));
    auto* Stem=A.Path(TEXT("Stem"),{FVector(-4000,0,0),FVector(100,0,0)},false);
    auto* Through=A.Path(TEXT("Straight"),{FVector(100,0,0),FVector(2200,0,0),FVector(6200,0,0)},false);
    auto* Diverge=A.Path(TEXT("Branch"),Branch,false);
    if(!Stem||!Through||!Diverge||
       !A.Path(TEXT("ViewStem"),{FVector(-4000,0,0),FVector(0,0,0)},true)||
       !A.Path(TEXT("ViewStraight"),{FVector(2200,0,0),FVector(6200,0,0)},true)||
       !A.Path(TEXT("ViewBranch"),{FVector(2200,ExitY,0),FVector(BX,BY,0)},true))
        return Reject(TEXT("Не удалось создать пути стрелки."));
    auto* Net=A.Spawn<AHOERailRouteNetwork>(TEXT("Network"));
    if(!Net||!Net->BakeSelectedSplines({Stem,Through,Diverge},25.f,Error)||Net->Graph.Junctions.Num()!=1)
        return Reject(TEXT("Не удалось собрать граф стрелки."));
    auto& J=Net->Graph.Junctions[0];
    if(J.Stem!=Stem->RouteId||J.Branches.Num()!=2||!J.Branches.Contains(Through->RouteId)||!J.Branches.Contains(Diverge->RouteId))
        return Reject(TEXT("Граф не соответствует измеренной схеме стрелки."));
    Net->Modify();J.InitialBranch=Through->RouteId;J.bRequiresActuator=true;J.ProtectionDistanceCm=2200.f;
    if(!Net->ValidateGraph(Error))return Reject(TEXT("Граф не прошёл проверку."));
    auto* V=A.Spawn<AHOERailTurnoutVisual>(TEXT("Turnout"));
    if(!V)return Reject(TEXT("Не удалось создать привод стрелки."));
    V->RouteNetwork=Net;V->JunctionNode=J.Node;V->StraightBranch=Through->RouteId;V->DivergingBranch=Diverge->RouteId;V->ThrowSeconds=2.f;V->PreviewAlpha=0.f;
    SetMesh(V->Fixed,M[0]);SetMesh(V->BladeStraight,M[1]);SetMesh(V->BladeBranch,M[2]);SetMesh(V->Crossing,M[3]);SetMesh(V->Lever,M[4]);SetMesh(V->Stretcher,M[5]);
    const FVector P1(550,-38.96,6.6),P2(549.684095,18.854661,6.6),P3(1030.971718,-42.5,6.6),P4(200,235.5,29.4);
    const FQuat Blade(0,0,-.0194349512,.9998111129);
    V->BladeStraightPose=TurnoutPose(P1,P1,Blade);V->BladeBranchPose=TurnoutPose(P2,P2,Blade);
    V->CrossingPose=TurnoutPose(P3,P3,FQuat(0,0,-.0799146965,.996801734));
    V->LeverPose=TurnoutPose(P4,P4,FQuat(.548023939,0,0,.836462677));
    V->StretcherPose=TurnoutPose(FVector(200,-6.7954965,4.5),FVector(200,6.7954965,4.5),FQuat::Identity);
    V->RefreshPreview();V->MarkPackageDirty();Net->MarkPackageDirty();return Net;
}
AHOERailRouteNetwork* UHOEForgeboxRailAuthoring::CreateTurntableAssembly(AActor* PlacementAnchor,FString& Error)
{
    Error.Reset();if(!CheckAnchor(PlacementAnchor,Error))return nullptr;
    FAssembly A(PlacementAnchor,TEXT("Turntable"));TArray<UStaticMesh*> M;
    if(!A.LoadTrack()){Error=TEXT("Не найдены рельсы и шпалы R479.");return nullptr;}
    if(!Parts(TEXT("TurntablePreview"),TEXT("SM_Forgebox_TurntablePreview_"),
        {TEXT("Fixed"),TEXT("Deck"),TEXT("Lock1"),TEXT("Lock2"),TEXT("Lock3"),TEXT("Lock4"),TEXT("Barrier1"),TEXT("Barrier2"),TEXT("Roller1"),TEXT("Roller2"),TEXT("Roller3"),TEXT("Roller4"),TEXT("Drive"),TEXT("Indicator"),TEXT("Selector"),TEXT("Flag")},M,Error))return nullptr;
    FScopedTransaction Tx(LOCTEXT("CreateTurntable","HOE: Create measured turntable template"));
    auto Reject=[&](const TCHAR* Why)->AHOERailRouteNetwork*{if(Error.IsEmpty())Error=Why;A.Rollback(Tx);return nullptr;};
    const FVector Dir[]={FVector(1,0,0),FVector(0,-1,0),FVector(-1,0,0),FVector(0,1,0)};
    TArray<AHOEWorldSplineActor*> Paths;
    TArray<FName> ApproachIds,DeckIds,Ports;
    for(int32 I=0;I<4;++I)
    {
        const FString Port=FString::Printf(TEXT("Port%d"),I),View=FString::Printf(TEXT("View%d"),I);
        auto* Approach=A.Path(*Port,{323.*Dir[I],2500.*Dir[I]},false);
        if(!Approach||!A.Path(*View,{500.*Dir[I],2500.*Dir[I]},true))return Reject(TEXT("Не удалось создать подходы к кругу."));
        Paths.Add(Approach);ApproachIds.Add(Approach->RouteId);
    }
    for(int32 I=0;I<2;++I)
    {
        const FString Deck=FString::Printf(TEXT("Deck%d"),I);
        auto* Path=A.Path(*Deck,{323.*Dir[I+2],323.*Dir[I]},false);
        if(!Path)return Reject(TEXT("Не удалось создать курсор платформы."));
        Paths.Add(Path);DeckIds.Add(Path->RouteId);
    }
    auto* Net=A.Spawn<AHOERailRouteNetwork>(TEXT("Network"));
    if(!Net||!Net->BakeSelectedSplines(Paths,25.f,Error))return Reject(TEXT("Не удалось собрать граф круга."));
    Net->Modify();
    for(FName Id:ApproachIds)
    {
        const auto* S=Net->Graph.FindSegment(Id);
        if(!S)return Reject(TEXT("Не найден подход."));
        FHOERailGate Gate;Gate.Node=S->StartNode;Gate.ProtectionDistanceCm=100.f;
        Ports.Add(Gate.Node);Net->Graph.Gates.Add(Gate);
    }
    if(!Net->ValidateGraph(Error))return Reject(TEXT("Граф круга не прошёл проверку."));
    auto* V=A.Spawn<AHOERailTurntablePrototype>(TEXT("Turntable"));
    if(!V||V->PartComponents.Num()!=14)return Reject(TEXT("Не удалось создать механизм круга."));
    V->RouteNetwork=Net;V->PortNodes=Ports;V->ApproachSegments=ApproachIds;V->DeckSegments=DeckIds;
    SetMesh(V->Fixed,M[0]);SetMesh(V->Deck,M[1]);
    for(int32 I=0;I<14;++I)SetMesh(V->PartComponents[I],M[I+2]);
    V->PartPoses={
        TablePose(EHOETurntablePart::LockPin,FVector(-293.9,79.4,-28.2),FVector(-274.2,79.4,-28.2)),
        TablePose(EHOETurntablePart::LockPin,FVector(-293.9,-79.4,-28.2),FVector(-274.2,-79.4,-28.2)),
        TablePose(EHOETurntablePart::LockPin,FVector(293.9,79.4,-28.2),FVector(274.2,79.4,-28.2)),
        TablePose(EHOETurntablePart::LockPin,FVector(293.9,-79.4,-28.2),FVector(274.2,-79.4,-28.2)),
        TablePose(EHOETurntablePart::Barrier,FVector(-283.5,0,9.6),FVector(-283.5,0,99.3)),
        TablePose(EHOETurntablePart::Barrier,FVector(283.5,0,9.6),FVector(283.5,0,99.3)),
        TablePose(EHOETurntablePart::Roller,FVector(-238.035917,-57.99914,-68.2),FVector(-238.035917,-57.99914,-68.2),FVector(.9715752,.23673117,0),2.45f/.152f),
        TablePose(EHOETurntablePart::Roller,FVector(-238.035917,57.99914,-68.2),FVector(-238.035917,57.99914,-68.2),FVector(.9715752,-.2367311,0),2.45f/.152f),
        TablePose(EHOETurntablePart::Roller,FVector(238.035917,57.99914,-68.2),FVector(238.035917,57.99914,-68.2),FVector(-.9715752,-.23673116,0),2.45f/.152f),
        TablePose(EHOETurntablePart::Roller,FVector(238.035917,-57.99914,-68.2),FVector(238.035917,-57.99914,-68.2),FVector(-.9715752,.23673116,0),2.45f/.152f),
        TablePose(EHOETurntablePart::Drive,FVector(180.089426,86.993104,-86.9),FVector(180.089426,86.993104,-86.9),FVector::UpVector,9.f),
        TableRot(EHOETurntablePart::Indicator,FVector(288.42392,301.57609,141.2),FQuat(.5,-.5,0,.70710683),true),
        TableRot(EHOETurntablePart::Selector,FVector(276.261687,313.738322,77.4),FQuat(-.155346557,.155346557,0,.97556901),false),
        TableRot(EHOETurntablePart::Flag,FVector(275.766706,275.766706,104),FQuat(-.487141043,.487141043,0,.72483605),false)
    };
    V->PortRadiusCm=323.f;V->UsableHalfLengthCm=280.f;V->RailHeadCm=15.5f;V->InitialIndex=0;V->PreviewIndex=0;
    if(!V->ValidateBinding(Error))return Reject(TEXT("Привязка круга не прошла проверку."));
    V->RefreshPreview();V->MarkPackageDirty();Net->MarkPackageDirty();return Net;
}

AHOERailRouteNetwork* UHOEForgeboxRailAuthoring::AttachNewRailAssembly(AHOERailRouteNetwork* Target,AActor* PlacementAnchor,bool bTurntable,FString& Error)
{
    Error.Reset();
    if(!IsValid(Target)||Target->bStandardGauge||!IsValid(PlacementAnchor)||!GEditor||GEditor->PlayWorld||
        Target->GetWorld()!=GEditor->GetEditorWorldContext().World()||PlacementAnchor->GetWorld()!=Target->GetWorld()||
        PlacementAnchor->GetLevel()!=Target->GetLevel()||!Target->ValidateGraph(Error))
    {if(Error.IsEmpty())Error=TEXT("Select one valid route network and one TargetPoint in the same editor level.");return nullptr;}
    UWorld* W=Target->GetWorld();
    TSet<AActor*> Existing;
    for(TActorIterator<AActor> It(W);It;++It)Existing.Add(*It);
    FScopedTransaction Tx(LOCTEXT("AttachRailAssembly","HOE: Attach new measured rail assembly"));
    // The existing native assembler creates only new actors in a unique folder.
    // No preexisting reference or actor may be deleted by this operation.
    AHOERailRouteNetwork* Temp=bTurntable?CreateTurntableAssembly(PlacementAnchor,Error):CreateTurnoutAssembly(PlacementAnchor,Error);
    if(!Temp){Tx.Cancel();return nullptr;}
    const FName Folder=Temp->GetFolderPath();
    TArray<AActor*> Created;
    AHOERailTurnoutVisual* Switch=nullptr;AHOERailTurntablePrototype* Table=nullptr;
    for(TActorIterator<AActor> It(W);It;++It)
    {
        AActor* A=*It;
        if(Existing.Contains(A)||A->GetLevel()!=PlacementAnchor->GetLevel()||A->GetFolderPath()!=Folder)continue;
        Created.Add(A);
        if(auto* V=Cast<AHOERailTurnoutVisual>(A))if(V->RouteNetwork==Temp)Switch=V;
        if(auto* V=Cast<AHOERailTurntablePrototype>(A))if(V->RouteNetwork==Temp)Table=V;
    }
    auto Reject=[&](const TCHAR* Why)->AHOERailRouteNetwork*
    {
        if(Error.IsEmpty())Error=Why;
        for(AActor* A:Created)if(IsValid(A)&&!Existing.Contains(A))W->DestroyActor(A);
        Tx.Cancel();return nullptr;
    };
    if(Existing.Contains(Temp)||!Created.Contains(Temp)||Created.Num()!=(bTurntable?12:8)||
        (bTurntable?(!Table||Switch):(!Switch||Table)))
        return Reject(TEXT("New assembly ownership could not be established."));
    FHOERailGraphData Combined=Target->Graph;TMap<FName,FName> Remap;
    if(!Combined.TryAttachGraph(Temp->Graph,Remap,Error))return Reject(TEXT("Assembly does not align with target."));
    // Validate the new mechanical binding using a temporary copy before touching the target.
    Temp->Modify();Temp->Graph=Combined;
    if(Table)
    {
        Table->Modify();
        for(FName& Node:Table->PortNodes)Node=Remap.FindChecked(Node);
        if(!Table->ValidateBinding(Error))return Reject(TEXT("Remapped turntable binding is invalid."));
        Table->RouteNetwork=Target;Table->MarkPackageDirty();
    }
    if(Switch)
    {
        Switch->Modify();Switch->JunctionNode=Remap.FindChecked(Switch->JunctionNode);
        const auto* J=Combined.FindJunction(Switch->JunctionNode);
        if(!J||!J->bRequiresActuator||J->Branches.Num()!=2||!J->Branches.Contains(Switch->StraightBranch)||!J->Branches.Contains(Switch->DivergingBranch))
            return Reject(TEXT("Remapped turnout binding is invalid."));
        Switch->RouteNetwork=Target;Switch->MarkPackageDirty();
    }
    if(!W->DestroyActor(Temp))return Reject(TEXT("Could not retire the temporary assembly network."));
    Target->Modify();Target->Graph=MoveTemp(Combined);
    // Keep already authored state entries; add only remapped new mechanisms.
    TArray<FHOERailSwitchState> InitialSwitches;Target->Graph.MakeInitialStates(InitialSwitches);
    for(const auto& S:InitialSwitches)
        if(!Target->SwitchStates.ContainsByPredicate([&](const FHOERailSwitchState& X){return X.Node==S.Node;}))Target->SwitchStates.Add(S);
    TArray<FHOERailGateState> InitialGates;Target->Graph.MakeInitialGateStates(InitialGates);
    for(const auto& S:InitialGates)
        if(!Target->GateStates.ContainsByPredicate([&](const FHOERailGateState& X){return X.Node==S.Node;}))Target->GateStates.Add(S);
    Target->MarkPackageDirty();
    if(Table)Table->RefreshPreview();if(Switch)Switch->RefreshPreview();
    return Target;
}

#undef LOCTEXT_NAMESPACE
