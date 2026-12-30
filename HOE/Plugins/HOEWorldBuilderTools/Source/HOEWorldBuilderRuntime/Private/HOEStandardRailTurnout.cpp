#include "HOEStandardRailTurnout.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
bool Reject(FString& Error,const TCHAR* Text){Error=Text;return false;}
}
double FHOEStandardTurnoutGeometry::Length(bool bDiverging)
{
    const double A=FMath::DegreesToRadians(AngleDegrees);
    return RadiusCm*(bDiverging?A:FMath::Sin(A));
}
FTransform FHOEStandardTurnoutGeometry::LocalPose(bool bDiverging,double DistanceCm)
{
    const double D=FMath::Clamp(DistanceCm,0.,Length(bDiverging));
    if(!bDiverging)return FTransform(FRotator::ZeroRotator,FVector(D,0,0));
    const double A=D/RadiusCm;
    return FTransform(FRotator(0,FMath::RadiansToDegrees(A),0),FVector(RadiusCm*FMath::Sin(A),RadiusCm*(1.-FMath::Cos(A)),0));
}
bool FHOEStandardTurnoutGeometry::RailFrame(const FHOERailSegment& Stem,FName Node,FTransform& Frame,FString& Error)
{
    if(!Stem.IsEndpoint(Node)||Stem.Samples.Num()<2)return Reject(Error,TEXT("Select a valid free standard track terminal."));
    const bool bAtEnd=Stem.EndNode==Node;
    const auto& P=bAtEnd?Stem.Samples.Last():Stem.Samples[0];
    const FQuat Q=P.Rotation.Quaternion();const FVector Forward=Q.GetForwardVector()*(bAtEnd?1.:-1.);
    // The authored kit is truly level and unbanked, not warped to fit arbitrary terrain.
    if(P.Position.ContainsNaN()||FMath::Abs(Forward.Z)>0.00087||FVector::DotProduct(Q.GetUpVector(),FVector::UpVector)<0.9999996)
        return Reject(Error,TEXT("Measured standard turnout requires a level, unbanked terminal (0.05 degrees)."));
    const double Yaw=FMath::RadiansToDegrees(FMath::Atan2(Forward.Y,Forward.X));
    Frame=FTransform(FRotator(0,Yaw,0),P.Position);return true;
}
void FHOEStandardTurnoutGeometry::AddMeasuredPrefix(FHOERailSegment& Segment,const FTransform& Frame,bool bDiverging)
{
    Segment.Samples.Reset();const double L=Length(bDiverging);const int32 Count=FMath::CeilToInt(L/25.);
    Segment.Samples.Reserve(Count+1);
    for(int32 I=0;I<=Count;++I)
    {
        const double D=L*I/Count;const auto Pose=LocalPose(bDiverging,D)*Frame;
        auto& S=Segment.Samples.AddDefaulted_GetRef();S.DistanceCm=D;S.Position=Pose.GetLocation();S.Rotation=Pose.Rotator();
    }
}
bool FHOEStandardTurnoutGeometry::ValidateJunction(const FHOERailGraphData& Graph,const FHOERailJunction& J,FString& Error)
{
    if(!J.bStandardMeasuredTurnout||!J.bRequiresActuator||J.Branches.Num()!=2||J.ProtectionDistanceCm<ProtectionCm-.01)
        return Reject(Error,TEXT("Standard branching requires the separate measured 1435 mm actuator kit; implicit branches are disabled."));
    const auto* Stem=Graph.FindSegment(J.Stem);FTransform Frame;
    if(!Stem||!RailFrame(*Stem,J.Node,Frame,Error))return false;
    // Keep occupancy clearance wholly within an adjacent edge; no gap through a short next segment.
    const double SafeEdge=J.ProtectionDistanceCm+1500.;
    if(Stem->Length()<SafeEdge)return Reject(Error,TEXT("Measured turnout requires at least 50 metres continuous approach edge."));
    for(int32 B=0;B<2;++B)
    {
        const auto* Edge=Graph.FindSegment(J.Branches[B]);const bool bDiverge=B==1;
        const double L=Length(bDiverge);
        if(!Edge||Edge->StartNode!=J.Node||Edge->Length()<SafeEdge||Edge->Length()<L+1.)
            return Reject(Error,TEXT("Measured turnout needs two outward continuous branch edges with full protection clearance."));
        const int32 Count=FMath::CeilToInt(L/25.);
        for(int32 I=0;I<=Count;++I)
        {
            const double D=L*I/Count;const FTransform Actual=Edge->Sample(D),Expected=LocalPose(bDiverge,D)*Frame;
            if(FVector::Dist(Actual.GetLocation(),Expected.GetLocation())>.45||Actual.GetRotation().AngularDistance(Expected.GetRotation())>FMath::DegreesToRadians(.12))
                return Reject(Error,TEXT("Standard turnout branch samples do not match measured railhead and tangent geometry."));
        }
    }
    return true;
}
AHOEStandardRailTurnout::AHOEStandardRailTurnout()
{
    auto Part=[this](FName Name)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);C->SetupAttachment(GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);return C;
    };
    CheckRails=Part(TEXT("StandardCheckRails"));LongSleepers=Part(TEXT("StandardLongSleepers"));Chairs=Part(TEXT("StandardChairs"));LeverStand=Part(TEXT("StandardLeverStand"));
    KeeperHut=Part(TEXT("KeeperHut"));KeeperDoor=Part(TEXT("KeeperDoor"));
    KeeperHut->SetRelativeLocation(FVector(595,435,0));KeeperDoor->SetRelativeLocation(FVector(507.8,346,16));KeeperDoor->SetRelativeRotation(FRotator(0,90,0));
    ThrowSeconds=2.f;PrimaryActorTick.TickInterval=.05f;
}
void AHOEStandardRailTurnout::RefreshKeeperHut()
{
    const FString Root=TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Meshes/StandardKeeperHut/");
    const TCHAR* Names[]={TEXT("SM_StdTurnout_KeeperHut_Body"),TEXT("SM_StdTurnout_KeeperHut_Door")};UStaticMeshComponent* Parts[]={KeeperHut,KeeperDoor};
    for(int32 I=0;I<2;++I)if(auto* C=Parts[I])
    {
        if(bShowKeeperHut&&!C->GetStaticMesh()){const FString Path=Root+Names[I]+TEXT(".")+Names[I];C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));}
        C->SetVisibility(bShowKeeperHut&&C->GetStaticMesh());C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        C->SetCollisionEnabled(bShowKeeperHut&&C->GetStaticMesh()?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    }
}
void AHOEStandardRailTurnout::OnConstruction(const FTransform& T){Super::OnConstruction(T);RefreshKeeperHut();}
void AHOEStandardRailTurnout::BeginPlay(){Super::BeginPlay();RefreshKeeperHut();}bool AHOEStandardRailTurnout::IsMeasuredKitAligned() const
{
    if(!IsValid(RouteNetwork)||!RouteNetwork->bStandardGauge||!FMath::IsNearlyEqual(RouteNetwork->StandardGaugeCm,143.5f,.01f)||
       !GetActorScale3D().Equals(FVector::OneVector,.001))return false;
    const auto* J=RouteNetwork->Graph.FindJunction(JunctionNode);
    if(!J||!J->bStandardMeasuredTurnout||J->Branches.Num()!=2||J->Branches[0]!=StraightBranch||J->Branches[1]!=DivergingBranch)return false;
    const auto* Stem=RouteNetwork->Graph.FindSegment(J->Stem);FString Error;FTransform Frame;
    if(!Stem||!FHOEStandardTurnoutGeometry::RailFrame(*Stem,JunctionNode,Frame,Error))return false;
    if(FVector::Dist(Frame.GetLocation()-FVector(0,0,FHOEStandardTurnoutGeometry::HeadOffsetCm),GetActorLocation())>.5||
       Frame.GetRotation().AngularDistance(GetActorQuat())>FMath::DegreesToRadians(.12))return false;
    const UStaticMeshComponent* Parts[]={Fixed,BladeStraight,BladeBranch,Crossing,Lever,Stretcher,CheckRails,LongSleepers,Chairs,LeverStand};
    static const FName Keys[]={TEXT("SM_StdTurnout_StockClosure"),TEXT("SM_StdTurnout_BladeStraight"),TEXT("SM_StdTurnout_BladeDiverge"),TEXT("SM_StdTurnout_CastFrog"),TEXT("SM_StdTurnout_Lever"),TEXT("SM_StdTurnout_Stretcher"),TEXT("SM_StdTurnout_CheckRails"),TEXT("SM_StdTurnout_LongSleepers"),TEXT("SM_StdTurnout_Chairs"),TEXT("SM_StdTurnout_LeverStand")};
    for(int32 I=0;I<10;++I)
    {
        const auto* P=Parts[I];
        if(!P||!P->GetStaticMesh()||P->GetStaticMesh()->GetFName()!=Keys[I]||!P->GetRelativeScale3D().Equals(FVector::OneVector,.001))return false;
        if((I<4||I==6)&&(P->GetCollisionEnabled()!=ECollisionEnabled::QueryOnly||P->GetCollisionResponseToChannel(ECC_Visibility)!=ECR_Block))return false;
        if((I==0||I>=6)&&(!P->GetRelativeLocation().Equals(FVector::ZeroVector,.01)||!P->GetRelativeRotation().Equals(FRotator::ZeroRotator,.001)))return false;
    }
    auto PoseOK=[](const FHOERailTurnoutPartPose& Pose,FVector Location,FRotator A=FRotator::ZeroRotator,FRotator B=FRotator::ZeroRotator,FVector Shift=FVector::ZeroVector)
    {return Pose.StraightLocation.Equals(Location,.02)&&Pose.DivergingLocation.Equals(Location+Shift,.02)&&Pose.StraightRotation.Equals(A,.002)&&Pose.DivergingRotation.Equals(B,.002);};
    const FRotator Throw(0,.8089084649591971,0);
    return PoseOK(BladeStraightPose,FVector(1200,75.25,0),FRotator::ZeroRotator,Throw)&&
           PoseOK(BladeBranchPose,FVector(1200,-27.41370171527535,0),FRotator::ZeroRotator,Throw)&&PoseOK(CrossingPose,FVector::ZeroVector)&&
           PoseOK(LeverPose,FVector(415,210,38),FRotator(0,0,-30),FRotator(0,0,30))&&
           PoseOK(StretcherPose,FVector(415,0,0),FRotator::ZeroRotator,FRotator::ZeroRotator,FVector(0,-11.08235294117647,0));
}void AHOEStandardRailTurnout::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if(HasAuthority()&&EndPlayReason==EEndPlayReason::Destroyed&&IsValid(RouteNetwork))RouteNetwork->NotifyStandardActuatorLost(this);
    Super::EndPlay(EndPlayReason);
}