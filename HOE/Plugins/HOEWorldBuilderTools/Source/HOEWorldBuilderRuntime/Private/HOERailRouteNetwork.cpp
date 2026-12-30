#include "HOERailRouteNetwork.h"
#include "HOEStandardRailTurnout.h"
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"
#include "Components/SceneComponent.h"
#include "Net/UnrealNetwork.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "EngineUtils.h"

namespace
{
constexpr float JoinToleranceCm=2.f;
constexpr int32 MaxSamples=20000;
constexpr int32 MaxHops=256;
// Full-size rail uses stricter seams; only the measured actuator kit permits a branching node.
bool ValidateStandardSeams(const FHOERailGraphData& Graph,FString& Error)
{
    struct FEnd{FVector Away,Up;};
    TMap<FName,TArray<FEnd>> Ends;
    for(const auto& S:Graph.Segments)
        for(bool bStart:{true,false})
        {
            const auto& P=bStart?S.Samples[0]:S.Samples.Last();const FQuat Q=P.Rotation.Quaternion();
            Ends.FindOrAdd(bStart?S.StartNode:S.EndNode).Add({Q.GetForwardVector()*(bStart?1.:-1.),Q.GetUpVector()});
        }
    const double MinDot=FMath::Cos(FMath::DegreesToRadians(2.));
    for(const auto& Pair:Ends)
    {
        if(Pair.Value.Num()>2)
        {
            const auto* J=Graph.FindJunction(Pair.Key);
            if(Pair.Value.Num()!=3||!J){Error=TEXT("Standard branching requires a separate measured actuator kit.");return false;}
            if(!FHOEStandardTurnoutGeometry::ValidateJunction(Graph,*J,Error))return false;
            continue;
        }
        if(Pair.Value.Num()==2)
        {
            const auto& A=Pair.Value[0];const auto& B=Pair.Value[1];
            if(FVector::DotProduct(A.Away,B.Away)>-MinDot||FVector::DotProduct(A.Up,B.Up)<MinDot)
            {Error=FString::Printf(TEXT("Standard rail node %s: tangent or bank differs by more than two degrees."),*Pair.Key.ToString());return false;}
        }
    }
    return true;
}
const FHOERailSwitchState* StateAt(const TArray<FHOERailSwitchState>& States,FName Node)
{
    return States.FindByPredicate([Node](const FHOERailSwitchState& S){return S.Node==Node;});
}
}
FTransform FHOERailSegment::Sample(float DistanceCm) const
{
    if(Samples.IsEmpty()) return FTransform::Identity;
    if(Samples.Num()==1 || DistanceCm<=0.f) return FTransform(Samples[0].Rotation,Samples[0].Position);
    if(DistanceCm>=Length()) return FTransform(Samples.Last().Rotation,Samples.Last().Position);
    int32 Lo=0,Hi=Samples.Num()-1;
    while(Lo+1<Hi) {const int32 Mid=(Lo+Hi)/2;if(Samples[Mid].DistanceCm<=DistanceCm)Lo=Mid;else Hi=Mid;}
    const FHOERailSample& A=Samples[Lo];const FHOERailSample& B=Samples[Hi];
    const float Alpha=FMath::Clamp((DistanceCm-A.DistanceCm)/FMath::Max(KINDA_SMALL_NUMBER,B.DistanceCm-A.DistanceCm),0.f,1.f);
    return FTransform(FQuat::Slerp(A.Rotation.Quaternion(),B.Rotation.Quaternion(),Alpha).GetNormalized(),FMath::Lerp(A.Position,B.Position,Alpha));
}
const FHOERailSegment* FHOERailGraphData::FindSegment(FName Id) const
{
    return Segments.FindByPredicate([Id](const FHOERailSegment& S){return S.Id==Id;});
}
const FHOERailJunction* FHOERailGraphData::FindJunction(FName Node) const
{
    return Junctions.FindByPredicate([Node](const FHOERailJunction& J){return J.Node==Node;});
}
const FHOERailGate* FHOERailGraphData::FindGate(FName Node) const
{
    return Gates.FindByPredicate([Node](const FHOERailGate& G){return G.Node==Node;});
}
void FHOERailGraphData::MakeInitialGateStates(TArray<FHOERailGateState>& States) const
{
    States.Reset();
    for(const FHOERailGate& G:Gates){auto& S=States.AddDefaulted_GetRef();S.Node=G.Node;S.bBlocked=true;}
}
bool FHOERailGraphData::Validate(FString& Error) const
{
    Error.Reset();
    auto Fail=[&Error](const TCHAR* Msg){Error=Msg;return false;};
    if(Segments.IsEmpty())return Fail(TEXT("No route segments."));
    TSet<FName> Ids;
    TMap<FName,FVector> NodePositions;
    TMap<FName,TArray<FName>> Connected;
    int64 Count=0;
    for(const FHOERailSegment& S:Segments)
    {
        if(S.Id.IsNone()||Ids.Contains(S.Id)||S.StartNode.IsNone()||S.EndNode.IsNone()||S.StartNode==S.EndNode)return Fail(TEXT("Missing/duplicate segment or invalid endpoints."));
        Ids.Add(S.Id);
        if(S.Samples.Num()<2||!FMath::IsNearlyZero(S.Samples[0].DistanceCm)||S.Length()<1.f)return Fail(TEXT("Insufficient route samples."));
        Count+=S.Samples.Num();if(Count>MaxSamples)return Fail(TEXT("Graph sample budget exceeded; bake coarser samples or smaller networks."));
        float Previous=-1.f;
        for(const FHOERailSample& P:S.Samples)
        {
            if(!FMath::IsFinite(P.DistanceCm)||P.DistanceCm<=Previous||P.Position.ContainsNaN()||P.Rotation.ContainsNaN())return Fail(TEXT("Unordered or invalid route samples."));
            Previous=P.DistanceCm;
        }
        auto Node=[&](FName Name,const FVector& Pos)
        {
            if(const FVector* Saved=NodePositions.Find(Name))if(FVector::Dist(*Saved,Pos)>JoinToleranceCm)return false;
            NodePositions.FindOrAdd(Name,Pos);Connected.FindOrAdd(Name).Add(S.Id);return true;
        };
        if(!Node(S.StartNode,S.Samples[0].Position)||!Node(S.EndNode,S.Samples.Last().Position))return Fail(TEXT("Connected endpoints differ by more than 2 cm."));
    }
    TSet<FName> SeenJunctions;
    for(const FHOERailJunction& J:Junctions)
    {
        const TArray<FName>* Edges=Connected.Find(J.Node);
        if(!FMath::IsFinite(J.ProtectionDistanceCm)||J.ProtectionDistanceCm<0.f)return Fail(TEXT("Invalid turnout protection distance."));
        if(!Edges||Edges->Num()<3||SeenJunctions.Contains(J.Node)||!Edges->Contains(J.Stem)||J.Branches.Num()!=Edges->Num()-1||!J.Branches.Contains(J.InitialBranch))return Fail(TEXT("Invalid junction wiring."));
        SeenJunctions.Add(J.Node);
        TSet<FName> BranchSet;
        for(FName B:J.Branches)
        {
            if(B==J.Stem||!Edges->Contains(B)||BranchSet.Contains(B))return Fail(TEXT("Invalid or duplicate junction branch."));
            BranchSet.Add(B);
        }
    }
    for(const auto& KV:Connected)if(KV.Value.Num()>2&&!SeenJunctions.Contains(KV.Key))return Fail(TEXT("Branching node requires explicit switch configuration."));
    TSet<FName> SeenGates;
    for(const FHOERailGate& G:Gates)
    {
        const auto* Edges=Connected.Find(G.Node);
        if(!Edges||Edges->Num()!=2||SeenJunctions.Contains(G.Node)||SeenGates.Contains(G.Node)||
            !FMath::IsFinite(G.ProtectionDistanceCm)||G.ProtectionDistanceCm<0.f)
            return Fail(TEXT("Invalid or duplicate turntable gate node."));
        SeenGates.Add(G.Node);
    }
    return true;
}

bool FHOERailGraphData::TryAppendOpenSegment(FHOERailSegment Segment,FString& Error)
{
    if(!Validate(Error))return false;
    auto Fail=[&Error](const TCHAR* Msg){Error=Msg;return false;};
    if(Segment.Id.IsNone()||FindSegment(Segment.Id))return Fail(TEXT("Route ID already exists or is missing."));
    if(Segment.Samples.Num()<2||Segment.Length()<1.f)return Fail(TEXT("An open sampled path is required."));
    // Check candidate independently before using coordinates or orientations.
    FHOERailGraphData Single;
    Segment.StartNode=TEXT("CandidateStart");Segment.EndNode=TEXT("CandidateEnd");
    Single.Segments.Add(Segment);
    if(!Single.Validate(Error))return false;
    struct FEnd {FName Node;FVector Position;FVector Away;FVector Up;};
    TArray<FEnd> Ends;TMap<FName,int32> Degree;
    auto MakeEnd=[](const FHOERailSegment& S,bool bStart)
    {
        const auto& P=bStart?S.Samples[0]:S.Samples.Last();
        const FQuat Q=P.Rotation.Quaternion();
        return FEnd{bStart?S.StartNode:S.EndNode,P.Position,Q.GetForwardVector()*(bStart?1.:-1.),Q.GetUpVector()};
    };
    for(const auto& S:Segments)
    {
        Ends.Add(MakeEnd(S,true));Ends.Add(MakeEnd(S,false));
        Degree.FindOrAdd(S.StartNode)++;Degree.FindOrAdd(S.EndNode)++;
    }
    const double MinDot=FMath::Cos(FMath::DegreesToRadians(5.0));
    int32 Matches=0;
    auto Resolve=[&](bool bStart,FName& Node)
    {
        const FEnd NewEnd=MakeEnd(Segment,bStart);const FEnd* Match=nullptr;
        for(const FEnd& E:Ends)
        {
            if(FVector::Dist(E.Position,NewEnd.Position)>JoinToleranceCm)continue;
            if(Match&&Match->Node!=E.Node)return Fail(TEXT("Ambiguous coincident route endpoints."));
            Match=&E;
        }
        if(!Match)
        {
            // Deterministic new names; do not recycle names or alter existing cursors.
            int32 Index=Degree.Num();
            do{Node=FName(*FString::Printf(TEXT("N_Ext_%04d"),Index++));}while(Degree.Contains(Node));
            Degree.Add(Node,1);return true;
        }
        if(Degree.FindRef(Match->Node)!=1||FindJunction(Match->Node)||FindGate(Match->Node))
            return Fail(TEXT("Attach only to a free terminal; do not bypass switches or gates."));
        if(FVector::DotProduct(NewEnd.Away,Match->Away)>-MinDot||
            FVector::DotProduct(NewEnd.Up,Match->Up)<MinDot)
            return Fail(TEXT("Rail endpoint tangent or bank differs by more than five degrees."));
        Node=Match->Node;Matches++;return true;
    };
    FName A,B;
    if(!Resolve(true,A)||!Resolve(false,B))return false;
    if(Matches==0)return Fail(TEXT("No existing free terminal within two centimetres."));
    if(A==B)return Fail(TEXT("Both ends cannot attach to the same node."));
    Segment.StartNode=A;Segment.EndNode=B;
    FHOERailGraphData Next=*this;Next.Segments.Add(MoveTemp(Segment));
    if(!Next.Validate(Error))return false;
    *this=MoveTemp(Next);return true;
}


bool FHOERailGraphData::TryAttachGraph(const FHOERailGraphData& Other,TMap<FName,FName>& NodeRemap,FString& Error)
{
    NodeRemap.Reset();
    if(!Validate(Error)||!Other.Validate(Error))return false;
    auto Fail=[&Error](const TCHAR* Msg){Error=Msg;return false;};
    if(Other.Segments.Num()>64)return Fail(TEXT("Attach one small authored assembly at a time."));
    for(const auto& S:Other.Segments)if(FindSegment(S.Id))return Fail(TEXT("A new assembly segment ID already exists."));
    struct FEnd{FName Node;FVector P,Away,Up;};
    auto Collect=[](const FHOERailGraphData& G,TArray<FEnd>& Ends,TMap<FName,int32>& Degree)
    {
        for(const auto& S:G.Segments)
            for(bool bStart:{true,false})
            {
                const auto& P=bStart?S.Samples[0]:S.Samples.Last();const FQuat Q=P.Rotation.Quaternion();
                const FName Node=bStart?S.StartNode:S.EndNode;
                Ends.Add({Node,P.Position,Q.GetForwardVector()*(bStart?1.:-1.),Q.GetUpVector()});Degree.FindOrAdd(Node)++;
            }
    };
    TArray<FEnd> TargetEnds,NewEnds;TMap<FName,int32> TargetDegree,NewDegree;
    Collect(*this,TargetEnds,TargetDegree);Collect(Other,NewEnds,NewDegree);
    TArray<FName> NewNodes;NewDegree.GetKeys(NewNodes);NewNodes.Sort(FNameLexicalLess());
    TSet<FName> Claimed;TMap<FName,FName> Map;
    const double MinDot=FMath::Cos(FMath::DegreesToRadians(5.0));
    int32 Index=TargetDegree.Num();
    for(FName Node:NewNodes)
    {
        const FEnd* Match=nullptr;const FEnd* Contact=nullptr;
        for(const auto& B:NewEnds)
        {
            if(B.Node!=Node)continue;
            for(const auto& A:TargetEnds)
            {
                if(FVector::Dist(A.P,B.P)>JoinToleranceCm)continue;
                if(Match&&Match->Node!=A.Node)return Fail(TEXT("Ambiguous coincident assembly terminals."));
                Match=&A;Contact=&B;
            }
        }
        if(Match)
        {
            if(Claimed.Contains(Match->Node)||TargetDegree.FindRef(Match->Node)!=1||NewDegree.FindRef(Node)!=1||
                FindJunction(Match->Node)||FindGate(Match->Node)||Other.FindJunction(Node)||Other.FindGate(Node))
                return Fail(TEXT("Assembly must join free terminals, not existing crossings, junctions or gates."));
            if(FVector::DotProduct(Contact->Away,Match->Away)>-MinDot||FVector::DotProduct(Contact->Up,Match->Up)<MinDot)
                return Fail(TEXT("Assembly endpoint tangent or bank differs by more than five degrees."));
            Claimed.Add(Match->Node);Map.Add(Node,Match->Node);
        }
        else
        {
            FName Fresh;
            do{Fresh=FName(*FString::Printf(TEXT("N_Join_%04d"),Index++));}while(TargetDegree.Contains(Fresh));
            TargetDegree.Add(Fresh,1);Map.Add(Node,Fresh);
        }
    }
    if(Claimed.IsEmpty())return Fail(TEXT("No uniquely matching free terminal within two centimetres."));
    FHOERailGraphData Next=*this;
    for(auto S:Other.Segments){S.StartNode=Map.FindChecked(S.StartNode);S.EndNode=Map.FindChecked(S.EndNode);Next.Segments.Add(MoveTemp(S));}
    for(auto J:Other.Junctions){J.Node=Map.FindChecked(J.Node);Next.Junctions.Add(MoveTemp(J));}
    for(auto G:Other.Gates){G.Node=Map.FindChecked(G.Node);Next.Gates.Add(MoveTemp(G));}
    if(!Next.Validate(Error))return false;
    *this=MoveTemp(Next);NodeRemap=MoveTemp(Map);return true;
}

void FHOERailGraphData::MakeInitialStates(TArray<FHOERailSwitchState>& States) const
{
    States.Reset();
    for(const FHOERailJunction& J:Junctions){auto& S=States.AddDefaulted_GetRef();S.Node=J.Node;S.SelectedBranch=J.InitialBranch;}
}
bool FHOERailGraphData::TrySetSwitch(TArray<FHOERailSwitchState>& States,FName Node,FName Branch) const
{
    const FHOERailJunction* J=FindJunction(Node);
    FHOERailSwitchState* S=States.FindByPredicate([Node](const FHOERailSwitchState& A){return A.Node==Node;});
    if(!J||!S||J->bRequiresActuator||S->bSwitchMoving||S->OccupiedConsists>0||!J->Branches.Contains(Branch))return false;
    S->SelectedBranch=Branch;return true;
}
bool FHOERailGraphData::TryBeginSwitchTransition(TArray<FHOERailSwitchState>& States,FName Node,FName Branch,double Now,float Duration) const
{
    const FHOERailJunction* J=FindJunction(Node);
    FHOERailSwitchState* S=States.FindByPredicate([Node](const FHOERailSwitchState& A){return A.Node==Node;});
    if(!J||!S||S->bActuatorUnavailable||S->bSwitchMoving||S->OccupiedConsists>0||!J->Branches.Contains(Branch)||
       Branch==S->SelectedBranch||!FMath::IsFinite(Now)||!FMath::IsFinite(Duration)||Duration<.1f||Duration>30.f)return false;
    S->PendingBranch=Branch;S->bSwitchMoving=true;S->TransitionStartSeconds=Now;S->TransitionDurationSeconds=Duration;return true;
}
bool FHOERailGraphData::TryCompleteSwitchTransition(TArray<FHOERailSwitchState>& States,FName Node,double Now) const
{
    FHOERailSwitchState* S=States.FindByPredicate([Node](const FHOERailSwitchState& A){return A.Node==Node;});
    if(!S||S->bActuatorUnavailable||!S->bSwitchMoving||S->OccupiedConsists>0||!FMath::IsFinite(Now)||
        Now<S->TransitionStartSeconds+S->TransitionDurationSeconds)return false;
    S->SelectedBranch=S->PendingBranch;S->PendingBranch=NAME_None;S->bSwitchMoving=false;S->TransitionDurationSeconds=0.f;return true;
}
EHOERailAdvanceResult FHOERailGraphData::Advance(const TArray<FHOERailSwitchState>& States,FHOERailCursor& Cursor,float TravelCm,float& ConsumedCm,const TArray<FHOERailGateState>& GateStates) const
{
    ConsumedCm=0.f;
    if(!FMath::IsFinite(TravelCm)||TravelCm<0.f||!FMath::IsFinite(Cursor.DistanceCm))return EHOERailAdvanceResult::InvalidRoute;
    float Remaining=TravelCm;
    for(int32 Hop=0;Hop<MaxHops;++Hop)
    {
        const FHOERailSegment* Current=FindSegment(Cursor.SegmentId);
        if(!Current||Current->Length()<1.f||Cursor.DistanceCm<-0.01f||Cursor.DistanceCm>Current->Length()+0.01f)return EHOERailAdvanceResult::InvalidRoute;
        Cursor.DistanceCm=FMath::Clamp(Cursor.DistanceCm,0.f,Current->Length());
        const float Available=Cursor.bForward?Current->Length()-Cursor.DistanceCm:Cursor.DistanceCm;
        const FName Node=Cursor.bForward?Current->EndNode:Current->StartNode;
        if(const FHOERailGate* G=FindGate(Node))
        {
            const FHOERailGateState* S=GateStates.FindByPredicate([Node](const FHOERailGateState& X){return X.Node==Node;});
            // Fail closed until an authoritative mechanical owner locks the deck in alignment.
            if(!S||S->bBlocked)
            {
                const float Safe=FMath::Max(0.f,Available-FMath::Max(0.f,G->ProtectionDistanceCm));
                const float Step=FMath::Min(Safe,Remaining);
                Cursor.DistanceCm+=Cursor.bForward?Step:-Step;ConsumedCm+=Step;Remaining-=Step;
                return Remaining<=KINDA_SMALL_NUMBER?EHOERailAdvanceResult::Advanced:EHOERailAdvanceResult::SwitchBlocked;
            }
        }
        if(const FHOERailJunction* J=FindJunction(Node))
        {
            const FHOERailSwitchState* S=StateAt(States,Node);
            const FName Selected=S?S->SelectedBranch:J->InitialBranch;
            const bool bBlocked=(J->bStandardMeasuredTurnout&&(!S||S->bActuatorUnavailable))||(S&&S->bSwitchMoving)||(Current->Id!=J->Stem&&Current->Id!=Selected);
            if(bBlocked)
            {
                const float Safe=FMath::Max(0.f,Available-FMath::Max(0.f,J->ProtectionDistanceCm));
                const float Step=FMath::Min(Safe,Remaining);
                Cursor.DistanceCm+=Cursor.bForward?Step:-Step;ConsumedCm+=Step;Remaining-=Step;
                return Remaining<=KINDA_SMALL_NUMBER?EHOERailAdvanceResult::Advanced:EHOERailAdvanceResult::SwitchBlocked;
            }
        }
        const float Step=FMath::Min(Available,Remaining);
        Cursor.DistanceCm+=Cursor.bForward?Step:-Step;ConsumedCm+=Step;Remaining-=Step;
        if(Remaining<=KINDA_SMALL_NUMBER)return EHOERailAdvanceResult::Advanced;
        FName Next;
        if(const FHOERailJunction* J=FindJunction(Node))
        {
            const FHOERailSwitchState* S=StateAt(States,Node);
            const FName Selected=S?S->SelectedBranch:J->InitialBranch;
            if(Current->Id==J->Stem && J->Branches.Contains(Selected))Next=Selected;
            else if(Current->Id==Selected && J->Branches.Contains(Current->Id))Next=J->Stem;
            else return EHOERailAdvanceResult::SwitchBlocked;
        }
        else
        {
            for(const auto& S:Segments) if(S.Id!=Current->Id&&S.IsEndpoint(Node))
            {
                if(!Next.IsNone())return EHOERailAdvanceResult::InvalidRoute;
                Next=S.Id;
            }
        }
        if(Next.IsNone())return EHOERailAdvanceResult::EndOfTrack;
        const FHOERailSegment* N=FindSegment(Next);if(!N||!N->IsEndpoint(Node))return EHOERailAdvanceResult::InvalidRoute;
        Cursor.SegmentId=Next;Cursor.bForward=N->StartNode==Node;Cursor.DistanceCm=Cursor.bForward?0.f:N->Length();
    }
    return EHOERailAdvanceResult::HopLimit;
}
FTransform FHOERailGraphData::Sample(const FHOERailCursor& Cursor) const
{
    const FHOERailSegment* S=FindSegment(Cursor.SegmentId);if(!S)return FTransform::Identity;
    FTransform T=S->Sample(Cursor.DistanceCm);
    if(!Cursor.bForward)T.ConcatenateRotation(FQuat(FVector::UpVector,PI));
    return T;
}
AHOERailRouteNetwork::AHOERailRouteNetwork()
{
    PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=false;bReplicates=true;bAlwaysRelevant=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RailNetworkRoot")));
#if WITH_EDITOR
    SetIsSpatiallyLoaded(false);
#endif
}
void AHOERailRouteNetwork::BeginPlay()
{
    Super::BeginPlay();if(!HasAuthority())return;Graph.MakeInitialStates(SwitchStates);Graph.MakeInitialGateStates(GateStates);
    if(!bStandardGauge)return;
    for(auto& State:SwitchStates)
    {
        const auto* J=Graph.FindJunction(State.Node);if(!J||!J->bStandardMeasuredTurnout)continue;
        int32 Count=0;for(TActorIterator<AHOEStandardRailTurnout> It(GetWorld());It;++It)
            if(It->RouteNetwork==this&&It->JunctionNode==State.Node&&It->IsMeasuredKitAligned())++Count;
        State.bActuatorUnavailable=Count!=1;
        if(State.bActuatorUnavailable)UE_LOG(LogTemp,Error,TEXT("Standard turnout %s has %d measured actuators; routes locked."),*State.Node.ToString(),Count);
    }
}
void AHOERailRouteNetwork::NotifyStandardActuatorLost(const AHOEStandardRailTurnout* Turnout)
{
    if(!HasAuthority()||!bStandardGauge||!Turnout||Turnout->RouteNetwork!=this)return;
    if(auto* State=SwitchStates.FindByPredicate([Turnout](const FHOERailSwitchState& S){return S.Node==Turnout->JunctionNode;}))
    {State->bActuatorUnavailable=true;State->bSwitchMoving=false;State->PendingBranch=NAME_None;ForceNetUpdate();}
}
void AHOERailRouteNetwork::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(AHOERailRouteNetwork,SwitchStates);DOREPLIFETIME(AHOERailRouteNetwork,GateStates);
}
bool AHOERailRouteNetwork::SetTurntableGateMask(AActor* TurntableOwner,const TArray<FName>& Ports,int32 AlignedIndex,bool bLocked)
{
    if(!HasAuthority()||!HasActorBegunPlay()||!IsValid(TurntableOwner)||TurntableOwner->GetWorld()!=GetWorld()||
       Ports.Num()!=4||AlignedIndex<0||AlignedIndex>3)return false;
    TSet<FName> Unique;
    for(FName Port:Ports)
    {
        if(Unique.Contains(Port)||!Graph.FindGate(Port)||!GateStates.ContainsByPredicate([Port](const FHOERailGateState& G){return G.Node==Port;}))return false;
        const auto* Existing=GateOwners.Find(Port);
        if(Existing&&Existing->IsValid()&&Existing->Get()!=TurntableOwner)return false;
        Unique.Add(Port);
    }
    for(int32 I=0;I<4;++I)
    {
        const FName Port=Ports[I];GateOwners.FindOrAdd(Port)=TurntableOwner;
        auto* S=GateStates.FindByPredicate([Port](const FHOERailGateState& G){return G.Node==Port;});
        S->bBlocked=!bLocked||(I%2!=AlignedIndex%2);
    }
    ForceNetUpdate();return true;
}
void AHOERailRouteNetwork::ReleaseTurntableGates(AActor* TurntableOwner)
{
    if(!HasAuthority())return;
    bool bChanged=false;
    for(auto It=GateOwners.CreateIterator();It;++It)if(It.Value().Get()==TurntableOwner)
    {
        const FName Node=It.Key();
        if(auto* S=GateStates.FindByPredicate([Node](const FHOERailGateState& G){return G.Node==Node;}))S->bBlocked=true;
        It.RemoveCurrent();bChanged=true;
    }
    if(bChanged)ForceNetUpdate();
}
bool AHOERailRouteNetwork::SetSwitch(FName Node,FName Branch)
{
    if(!HasAuthority())return false;
    if(!Graph.TrySetSwitch(SwitchStates,Node,Branch))return false;ForceNetUpdate();return true;
}
double AHOERailRouteNetwork::RailTimeSeconds() const
{
    const UWorld* W=GetWorld();if(!W)return 0.;
    const AGameStateBase* GS=W->GetGameState();return GS?GS->GetServerWorldTimeSeconds():W->GetTimeSeconds();
}
bool AHOERailRouteNetwork::BeginSwitchTransition(FName Node,FName Branch,float Duration)
{
    if(!HasAuthority()||!HasActorBegunPlay())return false;
    if(!Graph.TryBeginSwitchTransition(SwitchStates,Node,Branch,RailTimeSeconds(),Duration))return false;
    SetActorTickEnabled(true);ForceNetUpdate();return true;
}
void AHOERailRouteNetwork::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if(!HasAuthority()){SetActorTickEnabled(false);return;}
    bool bMoving=false,bChanged=false;
    const double Now=RailTimeSeconds();
    for(auto& S:SwitchStates)if(S.bSwitchMoving)
    {
        bChanged|=Graph.TryCompleteSwitchTransition(SwitchStates,S.Node,Now);
        bMoving|=S.bSwitchMoving;
    }
    if(bChanged)ForceNetUpdate();
    if(!bMoving)SetActorTickEnabled(false);
}
bool AHOERailRouteNetwork::SetJunctionOccupied(FName Node,FName ConsistId,bool bOccupied)
{
    if(!HasAuthority()||ConsistId.IsNone())return false;
    FHOERailSwitchState* S=SwitchStates.FindByPredicate([Node](const FHOERailSwitchState& A){return A.Node==Node;});
    if(!S)return false;
    TSet<FName>& IDs=JunctionOccupancy.FindOrAdd(Node);
    if(bOccupied)IDs.Add(ConsistId);else IDs.Remove(ConsistId);
    S->OccupiedConsists=IDs.Num();ForceNetUpdate();return true;
}
bool AHOERailRouteNetwork::ValidateGraph(FString& Error)const
{
    if(bStandardGauge&&(!FMath::IsFinite(StandardGaugeCm)||StandardGaugeCm<100.f||StandardGaugeCm>200.f||
        !FMath::IsFinite(StandardAxleLoadTonnes)||StandardAxleLoadTonnes<10.f||StandardAxleLoadTonnes>35.f))
    {Error=TEXT("Invalid standard route gauge or axle-load class.");return false;}
    return Graph.Validate(Error)&&(!bStandardGauge||ValidateStandardSeams(Graph,Error));
}
EHOERailAdvanceResult AHOERailRouteNetwork::AdvanceCursor(FHOERailCursor& Cursor,float TravelCm,float& ConsumedCm)const
{return Graph.Advance(SwitchStates,Cursor,TravelCm,ConsumedCm,GateStates);}
FTransform AHOERailRouteNetwork::SampleCursor(FHOERailCursor Cursor)const{return Graph.Sample(Cursor);}
bool AHOERailRouteNetwork::BakeSelectedSplines(const TArray<AHOEWorldSplineActor*>& Sources,float SampleStepCm,FString& Error)
{
#if WITH_EDITOR
    Error.Reset();
    if(!GetWorld()||GetWorld()->IsGameWorld()||Sources.IsEmpty()){Error=TEXT("Bake only selected authored rail splines in editor.");return false;}
    if(!FMath::IsFinite(SampleStepCm)){Error=TEXT("Invalid sample step.");return false;}
    const float Step=FMath::Clamp(SampleStepCm,25.f,500.f);
    FHOERailGraphData NewGraph;
    const bool bNewStandard=IsValid(Sources[0])&&Sources[0]->Family==EHOEWorldSplineFamily::StandardRail;
    const float NewGauge=bNewStandard?Sources[0]->StandardGaugeCm:143.5f;
    float NewLoad=bNewStandard?Sources[0]->StandardAxleLoadTonnes:18.f;
    if(!Graph.Segments.IsEmpty()&&(bStandardGauge!=bNewStandard||(bNewStandard&&!FMath::IsNearlyEqual(StandardGaugeCm,NewGauge,.01f)))){Error=TEXT("Cannot replace a route with another railway family.");return false;}
    TArray<FVector> Nodes;
    TMap<FName,TArray<FName>> Connections;
    auto GetNode=[&](const FVector& P)
    {
        int32 Index=Nodes.IndexOfByPredicate([&P](const FVector& N){return FVector::Dist(N,P)<=JoinToleranceCm;});
        if(Index==INDEX_NONE)Index=Nodes.Add(P);
        return FName(*FString::Printf(TEXT("N_%04d"),Index));
    };
    TSet<FName> SegmentIds;
    int64 Total=0;
    for(AHOEWorldSplineActor* Source:Sources)
    {
        if(!IsValid(Source)||Source->GetWorld()!=GetWorld()||!Source->PathSpline||!Source->IsValidatedRailFamily()||
           (Source->Family==EHOEWorldSplineFamily::StandardRail)!=bNewStandard||
           (bNewStandard&&!FMath::IsNearlyEqual(Source->StandardGaugeCm,NewGauge,.01f)))
        {Error=TEXT("Selection must contain one railway family and one gauge; do not connect standard and narrow rail.");return false;}
        if(Source->IsRailValidationEnabled()){float R,G;if(!Source->ValidateRailGeometry(Error,R,G))return false;}
        if(bNewStandard)NewLoad=FMath::Min(NewLoad,Source->StandardAxleLoadTonnes);
        const float Len=Source->PathSpline->GetSplineLength();
        if(!FMath::IsFinite(Len)||Len<1.f||Source->PathSpline->IsClosedLoop()){Error=TEXT("Open finite route required.");return false;}
        const int32 Count=FMath::CeilToInt(Len/Step);
        Total+=Count+1;if(Total>MaxSamples){Error=TEXT("Graph sample budget exceeded.");return false;}
        FHOERailSegment& S=NewGraph.Segments.AddDefaulted_GetRef();
        // Stable route ID preferred. Explicitly reject duplicate IDs to avoid baking master + sections.
        S.Id=Source->RouteId.IsNone()?Source->GetFName():Source->RouteId;
        if(SegmentIds.Contains(S.Id)){Error=TEXT("Duplicate route id; select only master or unique routes.");return false;}
        SegmentIds.Add(S.Id);
        S.Samples.Reserve(Count+1);
        for(int32 I=0;I<=Count;++I)
        {
            auto& P=S.Samples.AddDefaulted_GetRef();P.DistanceCm=Len*float(I)/Count;
            const FTransform T=Source->SampleRoute(P.DistanceCm);
            // Existing narrow-gauge prototype's running surface is 15.5 cm above spline.
            P.Position=T.TransformPosition(FVector(0,0,Source->RailHeadOffsetCm));P.Rotation=T.Rotator();
        }
        S.StartNode=GetNode(S.Samples[0].Position);S.EndNode=GetNode(S.Samples.Last().Position);
        Connections.FindOrAdd(S.StartNode).Add(S.Id);Connections.FindOrAdd(S.EndNode).Add(S.Id);
    }
    for(const auto& KV:Connections)
    {
        if(KV.Value.Num()<3)continue;
        // A turnout has one stem pointing away from all branches. Ambiguous crossings require manual wiring.
        auto Away=[&](FName Id)
        {
            const auto* S=NewGraph.FindSegment(Id);
            const bool bStart=S->StartNode==KV.Key;
            const auto& A=bStart?S->Samples[0]:S->Samples.Last();
            const auto& B=bStart?S->Samples[1]:S->Samples[S->Samples.Num()-2];
            return (B.Position-A.Position).GetSafeNormal();
        };
        FName Stem;double Best=-1.;double Second=-1.;
        for(FName Candidate:KV.Value)
        {
            const FVector V=Away(Candidate);double Score=1.;
            for(FName Other:KV.Value)if(Other!=Candidate)Score=FMath::Min(Score,-FVector::DotProduct(V,Away(Other)));
            if(Score>Best){Second=Best;Best=Score;Stem=Candidate;}else Second=FMath::Max(Second,Score);
        }
        if(Stem.IsNone()||Best<0.7||Best-Second<0.1){Error=TEXT("Ambiguous junction: author a turnout with a clear single stem.");return false;}
        auto& J=NewGraph.Junctions.AddDefaulted_GetRef();J.Node=KV.Key;J.Stem=Stem;
        for(FName Id:KV.Value)if(Id!=Stem)J.Branches.Add(Id);
        J.Branches.Sort(FNameLexicalLess());
        J.InitialBranch=J.Branches[0];
    }
    if(!NewGraph.Validate(Error)||(bNewStandard&&!ValidateStandardSeams(NewGraph,Error)))return false;
    Modify();Graph=MoveTemp(NewGraph);bStandardGauge=bNewStandard;StandardGaugeCm=NewGauge;StandardAxleLoadTonnes=NewLoad;Graph.MakeInitialStates(SwitchStates);MarkPackageDirty();return true;
#else
    Error=TEXT("Authoring only.");return false;
#endif
}




bool AHOERailRouteNetwork::AppendOpenSpline(AHOEWorldSplineActor* Source,float SampleStepCm,FString& Error)
{
#if WITH_EDITOR
    Error.Reset();
    if(!GetWorld()||GetWorld()->IsGameWorld()||!IsValid(Source)||Source->GetWorld()!=GetWorld()||
        !Source->PathSpline||!Source->IsValidatedRailFamily()||
          (Source->Family==EHOEWorldSplineFamily::StandardRail)!=bStandardGauge||
          (bStandardGauge&&!FMath::IsNearlyEqual(Source->StandardGaugeCm,StandardGaugeCm,.01f)))
    {Error=TEXT("Select an authored spline of the same railway family and gauge.");return false;}
    if(!FMath::IsFinite(SampleStepCm)||!FMath::IsFinite(Source->RailHeadOffsetCm))
    {Error=TEXT("Invalid sample step or rail head offset.");return false;}
    if(Source->IsRailValidationEnabled()){float R,G;if(!Source->ValidateRailGeometry(Error,R,G))return false;}
    const float Step=FMath::Clamp(SampleStepCm,25.f,500.f);
    const float Len=Source->PathSpline->GetSplineLength();
    if(!FMath::IsFinite(Len)||Len<1.f||Source->PathSpline->IsClosedLoop()||Len/Step>=MaxSamples)
    {Error=TEXT("Open finite route within the sample budget required.");return false;}
    FHOERailSegment Segment;Segment.Id=Source->RouteId.IsNone()?Source->GetFName():Source->RouteId;
    for(TActorIterator<AHOERailRouteNetwork> It(GetWorld());It;++It)
        if(*It!=this&&It->Graph.FindSegment(Segment.Id))
        {Error=TEXT("This route is already assigned to another loaded network; no implicit merge.");return false;}
    if(Source->bGenerateGeometry&&!Source->RouteId.IsNone())
        for(TActorIterator<AHOEWorldSplineActor> It(GetWorld());It;++It)
            if(*It!=Source&&It->RouteId==Source->RouteId&&!It->bGenerateGeometry)
            {Error=TEXT("Select the always-loaded master rather than a streamed section.");return false;}
    const int32 Count=FMath::CeilToInt(Len/Step);
    Segment.Samples.Reserve(Count+1);
    for(int32 I=0;I<=Count;++I)
    {
        auto& P=Segment.Samples.AddDefaulted_GetRef();P.DistanceCm=Len*float(I)/Count;
        const FTransform T=Source->SampleRoute(P.DistanceCm);
        P.Position=T.TransformPosition(FVector(0,0,Source->RailHeadOffsetCm));P.Rotation=T.Rotator();
    }
    FHOERailGraphData Next=Graph;
    if(!Next.TryAppendOpenSegment(MoveTemp(Segment),Error)||(bStandardGauge&&!ValidateStandardSeams(Next,Error)))return false;
    Modify();Graph=MoveTemp(Next);if(bStandardGauge)StandardAxleLoadTonnes=FMath::Min(StandardAxleLoadTonnes,Source->StandardAxleLoadTonnes);MarkPackageDirty();return true;
#else
    Error=TEXT("Authoring only.");return false;
#endif
}
