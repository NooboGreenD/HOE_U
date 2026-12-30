#include "HOERailWagonPrototype.h"
#include "HOERailVehiclePrototype.h"
#include "HOEStandardRailVehicles.h"
#include "Components/SceneComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Net/UnrealNetwork.h"
#include "Math/RotationMatrix.h"
#include "Engine/World.h"

bool FHOERailConsistMath::Park(const FHOERailGraphData& Graph,const TArray<FHOERailSwitchState>& Switches,
    const TArray<FHOERailGateState>& Gates,const FHOERailCursor& Center,float FrontAxleCm,float RearAxleCm,FHOERailWagonPlacement& Out)
{
    if(!Graph.FindSegment(Center.SegmentId)||!FMath::IsFinite(Center.DistanceCm)||
       !FMath::IsFinite(FrontAxleCm)||!FMath::IsFinite(RearAxleCm)||FrontAxleCm<1.f||RearAxleCm<1.f)return false;
    FHOERailWagonPlacement P;P.Center=Center;P.FrontAxle=Center;P.RearAxle=Center;P.RearAxle.bForward=!P.RearAxle.bForward;
    float F=0,R=0;
    if(Graph.Advance(Switches,P.FrontAxle,FrontAxleCm,F,Gates)!=EHOERailAdvanceResult::Advanced||
       Graph.Advance(Switches,P.RearAxle,RearAxleCm,R,Gates)!=EHOERailAdvanceResult::Advanced||
       FMath::Abs(F-FrontAxleCm)>.05f||FMath::Abs(R-RearAxleCm)>.05f)return false;
    const FVector A=Graph.Sample(P.FrontAxle).GetLocation(),B=Graph.Sample(P.RearAxle).GetLocation();
    const float Wheelbase=FrontAxleCm+RearAxleCm;
    if(FVector::Dist(A,B)<Wheelbase*.95f)return false;
    const FVector Up=Graph.Sample(Center).GetRotation().GetUpVector(),Forward=(A-B).GetSafeNormal();
    if(Forward.IsNearlyZero()||FMath::Abs(FVector::DotProduct(Up,Forward))>.999)return false;
    P.WorldPose=FTransform(FRotationMatrix::MakeFromXZ(Forward,Up).ToQuat(),FMath::Lerp(A,B,FrontAxleCm/Wheelbase));
    Out=P;return true;
}
bool FHOERailConsistMath::Place(const FHOERailGraphData& Graph,const TArray<FHOERailSwitchState>& Switches,
    const TArray<FHOERailGateState>& Gates,const FHOERailCursor& Lead,bool bLeadReverse,
    float CenterBehind,float FrontAxleCm,float RearAxleCm,FHOERailWagonPlacement& Out)
{
    if(!FMath::IsFinite(CenterBehind)||!FMath::IsFinite(FrontAxleCm)||!FMath::IsFinite(RearAxleCm)||
        FrontAxleCm<1.f||RearAxleCm<1.f||CenterBehind<=FrontAxleCm)return false;
    FHOERailCursor Tail=Lead;
    if(!bLeadReverse)Tail.bForward=!Tail.bForward;
    auto At=[&](float Back,FHOERailCursor& C)
    {
        C=Tail;float Consumed=0.f;
        return Graph.Advance(Switches,C,Back,Consumed,Gates)==EHOERailAdvanceResult::Advanced&&FMath::Abs(Consumed-Back)<.02f;
    };
    FHOERailWagonPlacement P;
    if(!At(CenterBehind, P.Center)||!At(CenterBehind-FrontAxleCm,P.FrontAxle)||
       !At(CenterBehind+RearAxleCm,P.RearAxle))return false;
    const FVector F=Graph.Sample(P.FrontAxle).GetLocation(),R=Graph.Sample(P.RearAxle).GetLocation();
    const float Wheelbase=FrontAxleCm+RearAxleCm;
    if(FVector::Dist(F,R)<Wheelbase*.95f)return false; // no sharp, unrealistic chord shortcut
    const FVector Up=Graph.Sample(P.Center).GetRotation().GetUpVector();
    const FVector Forward=(F-R).GetSafeNormal();if(Forward.IsNearlyZero()||FMath::Abs(FVector::DotProduct(Up,Forward))>.999)return false;
    P.WorldPose=FTransform(FRotationMatrix::MakeFromXZ(Forward,Up).ToQuat(), FMath::Lerp(F,R,FrontAxleCm/Wheelbase));
    Out=P;return true;
}
AHOERailWagonPrototype::AHOERailWagonPrototype()
{
    PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=false;PassengerSeats.SetNum(2);bReplicates=true;SetReplicateMovement(false);SetNetUpdateFrequency(20.f);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("WagonRoot")));
    Visual=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Visual"));Visual->SetupAttachment(GetRootComponent());
    Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    auto Part=[this](FName Name)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);C->SetupAttachment(Visual);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);return C;
    };
    WheelFront=Part(TEXT("WheelFront"));WheelRear=Part(TEXT("WheelRear"));LinkFront=Part(TEXT("LinkFront"));LinkRear=Part(TEXT("LinkRear"));
    EntryBar1=Part(TEXT("EntryBar1"));EntryBar2=Part(TEXT("EntryBar2"));
    ParkedHull=CreateDefaultSubobject<UBoxComponent>(TEXT("ParkedWagonHull"));
    ParkedHull->SetupAttachment(GetRootComponent());ParkedHull->SetRelativeLocation(FVector(0,0,110));
    ParkedHull->SetBoxExtent(FVector(135,85,65));
    ParkedHull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    ParkedHull->SetCollisionResponseToAllChannels(ECR_Ignore);ParkedHull->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
#if WITH_EDITOR
    SetIsSpatiallyLoaded(false);
#endif
}
bool AHOERailWagonPrototype::IsCompatibleNetwork(const AHOERailRouteNetwork* N)const
{
    return IsValid(N)&&bStandardGaugeWagon==N->bStandardGauge&&(!bStandardGaugeWagon||
        (FMath::IsFinite(StandardGaugeCm)&&FMath::IsNearlyEqual(StandardGaugeCm,N->StandardGaugeCm,.01f)&&
         FMath::IsFinite(StandardAxleLoadTonnes)&&StandardAxleLoadTonnes>0.f&&StandardAxleLoadTonnes<=N->StandardAxleLoadTonnes));
}
bool AHOERailWagonPrototype::ValidateRig()const
{
    return Visual->GetStaticMesh()&&WheelFront->GetStaticMesh()&&WheelRear->GetStaticMesh()&&LinkFront->GetStaticMesh()&&LinkRear->GetStaticMesh()&&
        (bStandardGaugeWagon?(FMath::IsFinite(WheelRadiusCm)&&WheelRadiusCm>=30.f&&WheelRadiusCm<=100.f):FMath::IsNearlyEqual(WheelRadiusCm,47.9f,.01f))&&!FrontAxlePivot.ContainsNaN()&&!RearAxlePivot.ContainsNaN()&&
        !FrontLinkPivot.ContainsNaN()&&!RearLinkPivot.ContainsNaN()&&
        FrontAxlePivot.X<-1.f&&RearAxlePivot.X>1.f&&FrontLinkPivot.X<FrontAxlePivot.X&&RearLinkPivot.X>RearAxlePivot.X&&
        FMath::IsNearlyEqual(FrontAxlePivot.Z,double(WheelRadiusCm),.01)&&FMath::IsNearlyEqual(RearAxlePivot.Z,double(WheelRadiusCm),.01)&&
        FMath::IsNearlyZero(FrontAxlePivot.Y,.01)&&FMath::IsNearlyZero(RearAxlePivot.Y,.01)&&
        FMath::IsNearlyEqual(FrontLinkPivot.Z,bStandardGaugeWagon?100.:84.5,.01)&&FMath::IsNearlyEqual(RearLinkPivot.Z,bStandardGaugeWagon?100.:84.5,.01)&&
        FMath::IsNearlyZero(FrontLinkPivot.Y,.01)&&FMath::IsNearlyZero(RearLinkPivot.Y,.01)&&
        !EntryBar1Pivot.ContainsNaN()&&!EntryBar2Pivot.ContainsNaN()&&FMath::IsFinite(EntryBar1OpenDegrees)&&FMath::IsFinite(EntryBar2OpenDegrees)&&
        GetActorScale3D().Equals(FVector::OneVector,.001);
}
bool AHOERailWagonPrototype::Claim(AHOERailVehiclePrototype* Vehicle)
{
    if(!HasAuthority()||!IsValid(Vehicle)||Vehicle->GetWorld()!=GetWorld()||!ValidateRig()||!IsCompatibleNetwork(Vehicle->RouteNetwork)||
        (LeadVehicle.IsValid()&&LeadVehicle.Get()!=Vehicle))return false;
    if(bStandardGaugeWagon)
    {
        const auto* Standard=Cast<AHOEStandardRailWagon>(this);
        if(!Standard||Standard->RenderNetwork!=Vehicle->RouteNetwork||!Standard->ValidateStandardRig())return false;
    }
    ClearParkedOccupancy();bParked=false;ParkedNetwork=nullptr;OnRep_Parked();
    LeadVehicle=Vehicle;ForceNetUpdate();return true;
}
void AHOERailWagonPrototype::Release(AHOERailVehiclePrototype* Vehicle)
{
    if(HasAuthority()&&LeadVehicle.Get()==Vehicle)LeadVehicle.Reset();
}
void AHOERailWagonPrototype::ApplyFollowerPose(const FHOERailWagonPlacement& Placement,double Travel)
{
    if(!HasAuthority()||!LeadVehicle.IsValid()||Placement.WorldPose.ContainsNaN()||!FMath::IsFinite(Travel))return;
    State.Placement=Placement;State.SignedTravelCm=Travel;State.bReady=true;OnRep_State();
}
void AHOERailWagonPrototype::OnRep_State()
{
    if(State.bReady)SetActorTransform(State.Placement.WorldPose,false,nullptr,ETeleportType::TeleportPhysics);
    ApplyVisuals(bEntryOpen);
}
void AHOERailWagonPrototype::ApplyVisuals(bool bOpen)
{
    Visual->SetRelativeRotation(FRotator(0,180,0));
    WheelFront->SetRelativeLocation(FrontAxlePivot);WheelRear->SetRelativeLocation(RearAxlePivot);
    const double Rad=FMath::IsFinite(WheelRadiusCm)&&WheelRadiusCm>0.f?FMath::Fmod(-State.SignedTravelCm/double(WheelRadiusCm),2.*double(PI)):0.;
    const FQuat Spin(FVector::RightVector,Rad);
    WheelFront->SetRelativeRotation(Spin);WheelRear->SetRelativeRotation(Spin);
    LinkFront->SetRelativeLocation(FrontLinkPivot);LinkRear->SetRelativeLocation(RearLinkPivot);
    EntryBar1->SetRelativeLocation(EntryBar1Pivot);EntryBar2->SetRelativeLocation(EntryBar2Pivot);
    EntryBar1->SetRelativeRotation(FQuat(FVector::RightVector,bOpen?FMath::DegreesToRadians(EntryBar1OpenDegrees):0.f));
    EntryBar2->SetRelativeRotation(FQuat(FVector::RightVector,bOpen?FMath::DegreesToRadians(EntryBar2OpenDegrees):0.f));
}
void AHOERailWagonPrototype::RefreshRig(){if(!GetWorld()||!GetWorld()->IsGameWorld())ApplyVisuals(bPreviewEntryOpen);}
void AHOERailWagonPrototype::OnConstruction(const FTransform& Transform){Super::OnConstruction(Transform);RefreshRig();}
void AHOERailWagonPrototype::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(AHOERailWagonPrototype,State);
    DOREPLIFETIME(AHOERailWagonPrototype,ParkedNetwork);DOREPLIFETIME(AHOERailWagonPrototype,bParked);
    DOREPLIFETIME(AHOERailWagonPrototype,bEntryOpen);DOREPLIFETIME(AHOERailWagonPrototype,PassengerSeats);
}
void AHOERailWagonPrototype::BeginPlay()
{
    Super::BeginPlay();OnRep_Parked();SetActorTickEnabled(HasPassengerCabin()||bStandardGaugeWagon);
    if(!HasAuthority()||!IsCompatibleNetwork(InitialParkedNetwork)||LeadVehicle.IsValid()||!ValidateRig())return;
    if(bStandardGaugeWagon)
    {
        const auto* Standard=Cast<AHOEStandardRailWagon>(this);
        if(!Standard||Standard->RenderNetwork!=InitialParkedNetwork||!Standard->ValidateStandardRig())return;
    }
    TArray<FHOERailSwitchState> Switches;TArray<FHOERailGateState> Gates;
    InitialParkedNetwork->Graph.MakeInitialStates(Switches);InitialParkedNetwork->Graph.MakeInitialGateStates(Gates);
    FHOERailWagonPlacement P;
    if(!FHOERailConsistMath::Park(InitialParkedNetwork->Graph,Switches,Gates,InitialParkedCursor,float(-FrontAxlePivot.X),float(RearAxlePivot.X),P))return;
    // Refuse parked position that was not authoritatively authored on the route.
    if(FVector::Dist(GetActorLocation(),P.WorldPose.GetLocation())>1.f||GetActorQuat().AngularDistance(P.WorldPose.GetRotation())>.01f)return;
    ParkedNetwork=InitialParkedNetwork;State.Placement=P;State.SignedTravelCm=0.;State.bReady=true;bParked=true;
    OnRep_State();OnRep_Parked();RefreshParkedOccupancy();ForceNetUpdate();
}
bool AHOERailWagonPrototype::ParkFromConsist(AHOERailVehiclePrototype* Vehicle,AHOERailRouteNetwork* Network)
{
    if(!HasAuthority()||LeadVehicle.Get()!=Vehicle||!Network||!State.bReady)return false;
    LeadVehicle.Reset();ParkedNetwork=Network;bParked=true;
    OnRep_Parked();RefreshParkedOccupancy();ForceNetUpdate();return true;
}
void AHOERailWagonPrototype::RefreshParkedOccupancy()
{
    if(!HasAuthority()||!bParked||!ParkedNetwork)return;
    const FName Token(*GetPathName());
    const float Margin=float(FMath::Max(-FrontLinkPivot.X,RearLinkPivot.X))+15.f;
    auto Mark=[&](const FHOERailCursor& C)
    {
        if(auto* S=ParkedNetwork->Graph.FindSegment(C.SegmentId))
        {
            auto At=[&](FName Node,float Dist)
            {
                if(auto* J=ParkedNetwork->Graph.FindJunction(Node);J&&Dist<J->ProtectionDistanceCm+Margin)
                    if(ParkedNetwork->SetJunctionOccupied(Node,Token,true))ParkedNodes.Add(Node);
            };
            At(S->StartNode,C.DistanceCm);At(S->EndNode,S->Length()-C.DistanceCm);
        }
    };
    Mark(State.Placement.Center);Mark(State.Placement.FrontAxle);Mark(State.Placement.RearAxle);
}
void AHOERailWagonPrototype::ClearParkedOccupancy()
{
    if(HasAuthority()&&ParkedNetwork)
        for(FName Node:ParkedNodes)ParkedNetwork->SetJunctionOccupied(Node,FName(*GetPathName()),false);
    ParkedNodes.Reset();
}
void AHOERailWagonPrototype::OnRep_Parked()
{
    if(!ParkedHull)return;
    // The historical parked-only solid box obstructed interiors and disappeared on coupling.
    ParkedHull->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    if(Visual&&!bStandardGaugeWagon&&Visual->GetStaticMesh())
    {
        Visual->SetCollisionResponseToAllChannels(ECR_Ignore);
        Visual->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        Visual->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        Visual->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    }
    if(!bStandardGaugeWagon)
        for(UStaticMeshComponent* Gate:{EntryBar1.Get(),EntryBar2.Get()})if(Gate&&Gate->GetStaticMesh())
        {
            Gate->SetCollisionResponseToAllChannels(ECR_Ignore);Gate->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
            Gate->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Gate->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        }
}
void AHOERailWagonPrototype::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if(HasAuthority()&&EndPlayReason==EEndPlayReason::Destroyed)for(int32 I=0;I<PassengerSeats.Num();++I)if(PassengerSeats[I])ReleasePassenger(I,true);
    ClearParkedOccupancy();Super::EndPlay(EndPlayReason);
}
