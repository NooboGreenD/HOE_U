#include "HOERailVehiclePrototype.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
    constexpr float CouplingReachCm=170.f;
    constexpr float CouplingGapToleranceCm=25.f;
}
bool AHOERailVehiclePrototype::CouplerPlayerNear(ACharacter* Player,const FVector& Point,const AHOERailWagonPrototype* Wagon)const
{
    if(!IsValid(Player)||Player->GetWorld()!=GetWorld()||!Player->GetController()||Player->GetAttachParentActor()||
       !Player->GetCharacterMovement()||!Player->GetCharacterMovement()->IsMovingOnGround()||
       FVector::Dist(Player->GetActorLocation(),Point)>(bStandardGaugeVehicle?240.f:CouplingReachCm))return false;
    // The operator stands to the side of the joint, never inside a car or between moving buffers.
    const FVector Offset=(Wagon?Wagon->GetActorQuat():GetActorQuat()).UnrotateVector(Player->GetActorLocation()-Point);
    if(FMath::Abs(Offset.Y)<(bStandardGaugeVehicle?120.:65.)||FMath::Abs(Offset.X)>(bStandardGaugeVehicle?140.:100.))return false;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HOENarrowRailCouple),false,this);
    Q.AddIgnoredActor(Player);if(Wagon)Q.AddIgnoredActor(Wagon);
    const AHOERailWagonPrototype* Preceding=nullptr;
    for(const AHOERailWagonPrototype* W:ConsistWagons){if(W==Wagon)break;if(W)Preceding=W;}
    if(Preceding)Q.AddIgnoredActor(Preceding);
    FHitResult Hit;return !GetWorld()->LineTraceSingleByChannel(Hit,Player->GetActorLocation(),Point,ECC_Visibility,Q);
}
FVector AHOERailVehiclePrototype::TailCouplerWorld(const AHOERailWagonPrototype* Before)const
{
    const AHOERailWagonPrototype* Last=nullptr;
    for(const AHOERailWagonPrototype* W:ConsistWagons)
    {
        if(W==Before)break;
        if(IsValid(W))Last=W;
    }
    return Last?Last->Visual->GetComponentTransform().TransformPosition(Last->RearLinkPivot):
        (bStandardGaugeVehicle?GetActorTransform().TransformPosition(FVector(-RearCouplerOffsetCm,0,100.)):
        Visual->GetComponentTransform().TransformPosition(FVector(RearCouplerOffsetCm,0,84.5)));
}
bool AHOERailVehiclePrototype::ComputeCouplingPlan(AHOERailWagonPrototype* Wagon,float& Offset,float& Tail,FHOERailWagonPlacement& P,bool bAllowDriver)const
{
    if(!bPlayerDriveEnabled||!Motion.bReady||(!bAllowDriver&&Driver)||Motion.SpeedCmS>.01f||Motion.bTurntableHeld||
      !IsValid(RouteNetwork)||!IsValid(Wagon)||Wagon->GetWorld()!=GetWorld()||ConsistWagons.Num()>=16||
      !Wagon->bParked||Wagon->ParkedNetwork!=RouteNetwork||!Wagon->State.bReady||!Wagon->ValidateRig()||
      !Wagon->IsCompatibleNetwork(RouteNetwork)||(!bStandardGaugeVehicle&&!FMath::IsNearlyEqual(WheelRadiusCm,Wagon->WheelRadiusCm,.01f))||
      !FMath::IsFinite(CouplerPinGapCm)||CouplerPinGapCm<20.f||CouplerPinGapCm>100.f)return false;
    float Rear=RearCouplerOffsetCm;
    for(const AHOERailWagonPrototype* W:ConsistWagons)
    {
        if(!IsValid(W)||W==Wagon||!W->ValidateRig())return false;
        Rear+=CouplerPinGapCm+float(-W->FrontLinkPivot.X+W->RearLinkPivot.X);
    }
    Offset=Rear+CouplerPinGapCm+float(-Wagon->FrontLinkPivot.X);
    Tail=Offset+float(Wagon->RearLinkPivot.X)+15.f;
    if(!FHOERailConsistMath::Place(RouteNetwork->Graph,RouteNetwork->SwitchStates,RouteNetwork->GateStates,
        Motion.Cursor,Motion.bReverse,Offset,float(-Wagon->FrontAxlePivot.X),float(Wagon->RearAxlePivot.X),P))return false;
    const FVector Error=P.WorldPose.InverseTransformPosition(Wagon->GetActorLocation());
    if(FMath::Abs(Error.X)>CouplingGapToleranceCm||FMath::Abs(Error.Y)>5.||FMath::Abs(Error.Z)>3.||
       P.WorldPose.GetRotation().AngularDistance(Wagon->GetActorQuat())>FMath::DegreesToRadians(5.))return false;
    {
        const FVector A=TailCouplerWorld(),B=Wagon->Visual->GetComponentTransform().TransformPosition(Wagon->FrontLinkPivot);
        if(FMath::Abs(FVector::Dist(A,B)-CouplerPinGapCm)>25.f||FMath::Abs(A.Z-B.Z)>5.f)return false;
    }
    FHOERailCursor TailCursor=Motion.Cursor;if(!Motion.bReverse)TailCursor.bForward=!TailCursor.bForward;
    float Consumed=0.f;
    return RouteNetwork->Graph.Advance(RouteNetwork->SwitchStates,TailCursor,Tail,Consumed,RouteNetwork->GateStates)
        ==EHOERailAdvanceResult::Advanced&&FMath::Abs(Consumed-Tail)<.05f;
}
bool AHOERailVehiclePrototype::FindShuntTarget(AHOERailWagonPrototype*& Wagon,float& RemainingCm)const
{
    Wagon=nullptr;RemainingCm=0.f;
    if(!bPlayerDriveEnabled||!Motion.bReady||!IsValid(RouteNetwork)||Motion.bTurntableHeld||ConsistWagons.Num()>=16)return false;
    float Rear=RearCouplerOffsetCm;
    for(const AHOERailWagonPrototype* W:ConsistWagons)
    {
        if(!IsValid(W)||!W->ValidateRig())return false;
        Rear+=CouplerPinGapCm+float(-W->FrontLinkPivot.X+W->RearLinkPivot.X);
    }
    float Best=501.f;
    for(TActorIterator<AHOERailWagonPrototype> It(GetWorld());It;++It)
    {
        auto* W=*It;if(!W->bParked||W->ParkedNetwork!=RouteNetwork||!W->State.bReady||!W->ValidateRig()||!W->IsCompatibleNetwork(RouteNetwork))continue;
        FHOERailWagonPlacement Expected;
        const float Offset=Rear+CouplerPinGapCm+float(-W->FrontLinkPivot.X);
        if(!FHOERailConsistMath::Place(RouteNetwork->Graph,RouteNetwork->SwitchStates,RouteNetwork->GateStates,Motion.Cursor,Motion.bReverse,Offset,float(-W->FrontAxlePivot.X),float(W->RearAxlePivot.X),Expected))continue;
        const auto& P=W->State.Placement.Center;const auto& E=Expected.Center;
        // Same connected route leg; never infer alignment from world proximity across adjacent tracks.
        if(P.SegmentId!=E.SegmentId)continue;
        const float Gap=(P.DistanceCm-E.DistanceCm)*(E.bForward?1.f:-1.f);
        if(Gap<-.2f||Gap>=Best)continue;
        if(Expected.WorldPose.GetRotation().AngularDistance(W->GetActorQuat())>FMath::DegreesToRadians(20.))continue;
        Best=FMath::Max(0.f,Gap);Wagon=W;
    }
    if(!Wagon)return false;RemainingCm=Best;return true;
}
void AHOERailVehiclePrototype::RefreshShuntReady()
{
    if(!HasAuthority()||!bPlayerDriveEnabled)return;
    AHOERailWagonPrototype* Ready=nullptr;
    if(Motion.bReady&&!Motion.bTurntableHeld&&Motion.SpeedCmS<=.01f)
    {
        float Best=MAX_FLT;
        for(TActorIterator<AHOERailWagonPrototype> It(GetWorld());It;++It)
        {
            float Offset,Tail;FHOERailWagonPlacement P;
            if(!ComputeCouplingPlan(*It,Offset,Tail,P,true)||WagonSnapBlocked(*It,P)||!It->CanSecureForTravel())continue;
            const float D=float(FVector::DistSquared((*It)->GetActorLocation(),P.WorldPose.GetLocation()));
            if(D<Best){Best=D;Ready=*It;}
        }
    }
    if(ShuntReadyWagon!=Ready){ShuntReadyWagon=Ready;ForceNetUpdate();}
}
bool AHOERailVehiclePrototype::CanPlayerCouple(ACharacter* Player,AHOERailWagonPrototype* Wagon)const
{
    float Offset,Tail;FHOERailWagonPlacement P;
    if(!ComputeCouplingPlan(Wagon,Offset,Tail,P)||WagonSnapBlocked(Wagon,P)||!Wagon->CanSecureForTravel())return false;
    const FVector Joint=(TailCouplerWorld()+Wagon->Visual->GetComponentTransform().TransformPosition(Wagon->FrontLinkPivot))*.5;
    return CouplerPlayerNear(Player,Joint,Wagon);
}
bool AHOERailVehiclePrototype::CanPlayerUncouple(ACharacter* Player,AHOERailWagonPrototype* Wagon)const
{
    if(!bPlayerDriveEnabled||!Motion.bReady||Driver||Motion.SpeedCmS>.01f||Motion.bTurntableHeld||
       !IsValid(Wagon)||ConsistWagons.IsEmpty()||ConsistWagons.Last()!=Wagon||!Wagon->State.bReady)return false;
    const FVector Joint=(TailCouplerWorld(Wagon)+Wagon->Visual->GetComponentTransform().TransformPosition(Wagon->FrontLinkPivot))*.5;
    return CouplerPlayerNear(Player,Joint,Wagon);
}
bool AHOERailVehiclePrototype::RequestPlayerCouple(ACharacter* Player,AHOERailWagonPrototype* Wagon)
{
    if(!HasAuthority()||!bConsistReady||!CanPlayerCouple(Player,Wagon)||Wagon->LeadVehicle.IsValid())return false;
    float Offset,Tail;FHOERailWagonPlacement P;TArray<FHOERailWagonPlacement> Current;
    if(!ComputeCouplingPlan(Wagon,Offset,Tail,P)||!ComputeConsist(Motion,Current)||WagonSnapBlocked(Wagon,P)||!Wagon->CanSecureForTravel())return false;
    // All placement/route/range checks before mutation. Keep the parked wheel phase.
    const double Origin=Wagon->State.SignedTravelCm-Motion.SignedTravelCm;
    if(!Wagon->Claim(this))return false;Wagon->SecureForTravel();
    ShuntReadyWagon=nullptr;ConsistWagons.Add(Wagon);WagonOffsetsCm.Add(Offset);WagonTravelOrigins.Add(Origin);
    TailClearanceCm=FMath::Max(DriveSettings.EndpointClearanceCm,Tail);
    Current.Add(P);ApplyConsist(Current);RefreshOccupancy();Wagon->ForceNetUpdate();ForceNetUpdate();
    UE_LOG(LogTemp,Log,TEXT("HOE narrow coupling attached %s, count=%d, tail=%.2f"),*GetNameSafe(Wagon),ConsistWagons.Num(),TailClearanceCm);
    return true;
}
bool AHOERailVehiclePrototype::RequestPlayerUncouple(ACharacter* Player,AHOERailWagonPrototype* Wagon)
{
    if(!HasAuthority()||!bConsistReady||!CanPlayerUncouple(Player,Wagon)||!RouteNetwork||
       !Wagon->ParkFromConsist(this,RouteNetwork))return false;
    ConsistWagons.Pop();WagonOffsetsCm.Pop();WagonTravelOrigins.Pop();
    TailClearanceCm=ConsistWagons.IsEmpty()?DriveSettings.EndpointClearanceCm:
        FMath::Max(DriveSettings.EndpointClearanceCm,WagonOffsetsCm.Last()+float(ConsistWagons.Last()->RearLinkPivot.X)+15.f);
    RefreshOccupancy();ForceNetUpdate();
    UE_LOG(LogTemp,Log,TEXT("HOE narrow coupling parked %s, remaining=%d"),*GetNameSafe(Wagon),ConsistWagons.Num());
    return true;
}
bool AHOERailVehiclePrototype::FindCouplingTarget(ACharacter* Player,AHOERailVehiclePrototype*& Lead,AHOERailWagonPrototype*& Wagon,bool& bDetach)
{
    Lead=nullptr;Wagon=nullptr;bDetach=false;
    if(!IsValid(Player)||!Player->GetWorld()||Player->GetAttachParentActor())return false;
    double Best=TNumericLimits<double>::Max();
    for(TActorIterator<AHOERailVehiclePrototype> It(Player->GetWorld());It;++It)
    {
        auto* V=*It;if(!V->bPlayerDriveEnabled||V->Driver||V->Motion.SpeedCmS>.01f)continue;
        if(V->ConsistWagons.Num()>0)
        {
            auto* W=V->ConsistWagons.Last().Get();
            if(V->CanPlayerUncouple(Player,W))
            {
                const FVector Joint=(V->TailCouplerWorld(W)+W->Visual->GetComponentTransform().TransformPosition(W->FrontLinkPivot))*.5;
                const double D=FVector::DistSquared(Joint,Player->GetActorLocation());
                if(D<Best){Best=D;Lead=V;Wagon=W;bDetach=true;}
            }
        }
        for(TActorIterator<AHOERailWagonPrototype> WI(Player->GetWorld());WI;++WI)
        {
            auto* W=*WI;if(!V->CanPlayerCouple(Player,W))continue;
            const FVector Joint=(V->TailCouplerWorld()+W->Visual->GetComponentTransform().TransformPosition(W->FrontLinkPivot))*.5;
            const double D=FVector::DistSquared(Joint,Player->GetActorLocation());
            if(D<Best){Best=D;Lead=V;Wagon=W;bDetach=false;}
        }
    }
    return Lead&&Wagon;
}
