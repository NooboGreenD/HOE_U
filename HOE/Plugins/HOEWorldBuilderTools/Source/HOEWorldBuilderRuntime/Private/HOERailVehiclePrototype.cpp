#include "HOERailVehiclePrototype.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Net/UnrealNetwork.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/Character.h"

void FHOERailMotionState::Step(const FHOERailGraphData& Graph,const TArray<FHOERailSwitchState>& Switches,const FHOERailDriveSettings& Config,float Throttle,bool bBrake,float Dt,const TArray<FHOERailGateState>& Gates)
{
    if(!bReady || bTurntableHeld || !FMath::IsFinite(Dt) || Dt<=0.f || !FMath::IsFinite(Throttle)
        || !FMath::IsFinite(Config.MaxSpeedCmS) || !FMath::IsFinite(Config.AccelerationCmS2)
        || !FMath::IsFinite(Config.BrakeCmS2) || !FMath::IsFinite(Config.CoastCmS2) || !FMath::IsFinite(Config.EndpointClearanceCm))return;
    Dt=FMath::Min(Dt,.1f);
    Throttle=FMath::Clamp(Throttle,-1.f,1.f);
    const bool bPowered=!bBrake && FMath::Abs(Throttle)>KINDA_SMALL_NUMBER;
    const bool bWantReverse=Throttle<0.f;
    if(bPowered && SpeedCmS<=KINDA_SMALL_NUMBER && bReverse!=bWantReverse)
    {
        bReverse=bWantReverse;
        Cursor.bForward=!Cursor.bForward;
    }
    const bool bOpposite=bPowered && bReverse!=bWantReverse;
    float Target=bPowered&&!bOpposite?FMath::Abs(Throttle)*FMath::Max(1.f,Config.MaxSpeedCmS):0.f;
    const float Brake=FMath::Max(1.f,Config.BrakeCmS2);
    const float Clearance=FMath::Max(0.f,Config.EndpointClearanceCm);
    float Allowed=MAX_FLT;
    EHOERailAdvanceResult Boundary=EHOERailAdvanceResult::Advanced;
    bool bAutoBrake=false;
    // Look ahead at most the service stopping distance at max speed plus body clearance.
    // Probe a temporary cursor, never move or mutate the actual network.
    if(Clearance>0.f && (SpeedCmS>0.f||Target>0.f))
    {
        const float Top=FMath::Max(SpeedCmS,Target);
        FHOERailCursor Probe=Cursor;float Available=0.f;
        const float Look=Clearance+Top*Top/(2.f*Brake)+2.f*Top*Dt+1.f;
        Boundary=Graph.Advance(Switches,Probe,Look,Available,Gates);
        if(Boundary!=EHOERailAdvanceResult::Advanced)
        {
            if(Boundary==EHOERailAdvanceResult::EndOfTrack||Boundary==EHOERailAdvanceResult::SwitchBlocked)
                Allowed=FMath::Max(0.f,Available-Clearance);
            else Allowed=0.f;
            const float Limit=FMath::Sqrt(2.f*Brake*Allowed);
            if(Limit<Target){Target=Limit;bAutoBrake=true;}
            if(SpeedCmS>Limit)bAutoBrake=true;
        }
    }
    const float Rate=Target>SpeedCmS?FMath::Max(1.f,Config.AccelerationCmS2):
        ((bBrake||bOpposite||bAutoBrake)?Brake:FMath::Max(1.f,Config.CoastCmS2));
    const float OldSpeed=SpeedCmS;
    SpeedCmS=FMath::FInterpConstantTo(SpeedCmS,Target,Dt,Rate);
    const float MovingTime=FMath::Min(Dt,FMath::Abs(Target-OldSpeed)/Rate);
    const float Travel=.5f*(OldSpeed+SpeedCmS)*MovingTime + SpeedCmS*(Dt-MovingTime);
    Power=bPowered&&!bOpposite&&!bAutoBrake?FMath::Abs(Throttle):0.f;
    if(Allowed<=KINDA_SMALL_NUMBER){SpeedCmS=0.f;Power=0.f;LastResult=Boundary;return;}
    if(Travel<=KINDA_SMALL_NUMBER)return;
    const float SafeTravel=FMath::Min(Travel,Allowed);
    float Consumed=0.f;
    LastResult=Graph.Advance(Switches,Cursor,SafeTravel,Consumed,Gates);
    if(Travel>=Allowed-KINDA_SMALL_NUMBER){LastResult=Boundary;SpeedCmS=0.f;Power=0.f;}
    SignedTravelCm+=(bReverse?-1.:1.)*Consumed;
    if(LastResult!=EHOERailAdvanceResult::Advanced){SpeedCmS=0.f;Power=0.f;}
}
FTransform FHOERailMotionState::VehicleTransform(const FHOERailGraphData& Graph)const
{
    if(bTurntableHeld)return HeldTransform;
    FTransform T=Graph.Sample(Cursor);
    if(bReverse)T.ConcatenateRotation(FQuat(FVector::UpVector,PI));
    return T;
}
double FHOERailMotionState::WheelAngleRadians(float RadiusCm) const
{
    return FMath::IsFinite(RadiusCm)&&RadiusCm>0.f? FMath::Fmod(-SignedTravelCm/double(RadiusCm),2.*double(PI)):0.;
}
AHOERailVehiclePrototype::AHOERailVehiclePrototype()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=true;
    SetReplicateMovement(false);
    SetNetUpdateFrequency(20.f);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RailVehicleRoot")));
    Visual=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Visual"));
    Visual->SetupAttachment(GetRootComponent());
    Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    // Measured R479 hull blockers, not a solid cab box. Open entry is +Y.
    auto BodyBox=[this](const TCHAR* Name,FVector Center,FVector Half)
    {
        auto* C=CreateDefaultSubobject<UBoxComponent>(FName(Name));
        C->SetupAttachment(Visual);C->SetRelativeLocation(Center);C->SetBoxExtent(Half);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCollisionResponseToAllChannels(ECR_Ignore);
        C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        NarrowBodyCollision.Add(C);
    };
    BodyBox(TEXT("R479EngineHull"),FVector(-75,0,141),FVector(134,67,81));
    BodyBox(TEXT("R479FrameHull"),FVector(0,0,54),FVector(202,67,27));
    BodyBox(TEXT("R479CabRearHull"),FVector(190,0,142),FVector(8,70,62));
    BodyBox(TEXT("R479CabClosedSideHull"),FVector(143,-68,136),FVector(42,5,50));
    BodyBox(TEXT("R479CabRoofHull"),FVector(144,0,250),FVector(60,73,11));
    auto Part=[this](const FName Name,const FVector& Pivot)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);
        C->SetupAttachment(Visual);C->SetRelativeLocation(Pivot);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        return C;
    };
    WheelFront=Part(TEXT("WheelFront"),FrontAxlePivot);WheelRear=Part(TEXT("WheelRear"),RearAxlePivot);
    RodLeft=Part(TEXT("RodLeft"),LeftRodPivot);RodRight=Part(TEXT("RodRight"),RightRodPivot);
    Vein=Part(TEXT("Vein"),VeinPivot);
    DriverLanternMesh=Part(TEXT("DriverLanternMesh"),FVector(181,69,199));
    DriverLanternLight=CreateDefaultSubobject<UPointLightComponent>(TEXT("DriverLanternLight"));
    DriverLanternLight->SetupAttachment(DriverLanternMesh);
    DriverLanternLight->SetRelativeLocation(FVector(0,0,-12));
    DriverLanternLight->SetIntensity(450);
    DriverLanternLight->SetAttenuationRadius(600);
    DriverLanternLight->SetLightColor(FLinearColor(1.f,.62f,.24f));
    DriverLanternLight->SetVisibility(false);
#if WITH_EDITOR
    SetIsSpatiallyLoaded(false);
#endif
}
void AHOERailVehiclePrototype::BeginPlay()
{
    Super::BeginPlay();
    for(auto& C:NarrowBodyCollision)if(C)C->SetCollisionEnabled(!bStandardGaugeVehicle&&bPlayerDriveEnabled?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    if(!HasAuthority())return;
    FString Error;
    const FHOERailSegment* S=IsValid(RouteNetwork)?RouteNetwork->Graph.FindSegment(InitialCursor.SegmentId):nullptr;
    if(!S || !RouteNetwork->ValidateGraph(Error) || bStandardGaugeVehicle!=RouteNetwork->bStandardGauge ||
        (bStandardGaugeVehicle&&(!FMath::IsFinite(StandardGaugeCm)||!FMath::IsNearlyEqual(StandardGaugeCm,RouteNetwork->StandardGaugeCm,.01f)||
            !FMath::IsFinite(StandardAxleLoadTonnes)||StandardAxleLoadTonnes<=0.f||StandardAxleLoadTonnes>RouteNetwork->StandardAxleLoadTonnes)) ||
        !FMath::IsFinite(InitialCursor.DistanceCm) ||
        InitialCursor.DistanceCm<0.f || InitialCursor.DistanceCm>S->Length())
    {
        UE_LOG(LogTemp,Warning,TEXT("HOE Rail vehicle %s not initialized: %s"),*GetName(),*Error);
        return;
    }
    Motion.Cursor=InitialCursor;Motion.bReady=true;
    if(!InitializeConsist())
    {
        Motion.bReady=false;DriveThrottle=0.f;bDriveBrake=true;
        UE_LOG(LogTemp,Warning,TEXT("HOE Rail vehicle %s: invalid authored consist or insufficient initial route."),*GetName());
        return;
    }
    SetDriveCommand(InitialTestThrottle,false);
    ApplyMotion();RefreshOccupancy();ForceNetUpdate();
}
bool AHOERailVehiclePrototype::SetDriveCommand(float Throttle,bool bBrake)
{
    if(!HasAuthority()||!bConsistReady||Motion.bTurntableHeld||!FMath::IsFinite(Throttle))return false;
    DriveThrottle=FMath::Clamp(Throttle,-1.f,1.f);bDriveBrake=bBrake;return true;
}
bool AHOERailVehiclePrototype::BeginTurntableHold()
{
    if(!HasAuthority()||Driver||!Motion.bReady||Motion.bTurntableHeld||!ConsistWagons.IsEmpty()||!IsValid(RouteNetwork)||
        Motion.SpeedCmS>.01f||FMath::Abs(DriveThrottle)>KINDA_SMALL_NUMBER)return false;
    const FTransform Rest=Motion.VehicleTransform(RouteNetwork->Graph);
    Motion.HeldTransform=Rest;Motion.bTurntableHeld=true;
    Motion.SpeedCmS=0.f;Motion.Power=0.f;DriveThrottle=0.f;bDriveBrake=true;
    ApplyMotion();ForceNetUpdate();return true;
}
void AHOERailVehiclePrototype::UpdateTurntableHold(const FTransform& Transform)
{
    if(!HasAuthority()||!Motion.bTurntableHeld||Transform.ContainsNaN())return;
    Motion.HeldTransform=Transform;ApplyMotion();
}
bool AHOERailVehiclePrototype::FinishTurntableHold(const FHOERailCursor& NewCursor)
{
    if(!HasAuthority()||!Motion.bTurntableHeld||!IsValid(RouteNetwork))return false;
    const FHOERailSegment* S=RouteNetwork->Graph.FindSegment(NewCursor.SegmentId);
    if(!S||!FMath::IsFinite(NewCursor.DistanceCm)||NewCursor.DistanceCm<0.f||NewCursor.DistanceCm>S->Length())return false;
    FHOERailMotionState Next=Motion;Next.bTurntableHeld=false;Next.Cursor=NewCursor;
    const FTransform Target=Next.VehicleTransform(RouteNetwork->Graph);
    if(FVector::Dist(Target.GetLocation(),Motion.HeldTransform.GetLocation())>1.f||
        Target.GetRotation().AngularDistance(Motion.HeldTransform.GetRotation())>.002f)return false;
    Motion=Next;Motion.LastResult=EHOERailAdvanceResult::Advanced;
    ApplyMotion();RefreshOccupancy();ForceNetUpdate();return true;
}
bool AHOERailVehiclePrototype::InitializeConsist()
{
    WagonOffsetsCm.Reset();WagonTravelOrigins.Reset();TailClearanceCm=FMath::Max(0.f,DriveSettings.EndpointClearanceCm);
    if(ConsistWagons.Num()>16)return false;
    auto Fail=[&](){for(AHOERailWagonPrototype* V:ConsistWagons)if(IsValid(V))V->Release(this);WagonOffsetsCm.Reset();return false;};
    if(!ConsistWagons.IsEmpty()&&(!FMath::IsFinite(RearCouplerOffsetCm)||RearCouplerOffsetCm<1.f||
        !FMath::IsFinite(CouplerPinGapCm)||CouplerPinGapCm<20.f||CouplerPinGapCm>100.f))return false;
    TSet<AHOERailWagonPrototype*> Unique;
    float PreviousRear=RearCouplerOffsetCm;
    for(AHOERailWagonPrototype* V:ConsistWagons)
    {
        if(!IsValid(V)||Unique.Contains(V)||!V->Claim(this))return Fail();
        Unique.Add(V);
        const float Back=PreviousRear+CouplerPinGapCm+float(-V->FrontLinkPivot.X);
        WagonOffsetsCm.Add(Back);WagonTravelOrigins.Add(0.);PreviousRear=Back+float(V->RearLinkPivot.X);
    }
    if(!ConsistWagons.IsEmpty())TailClearanceCm=FMath::Max(TailClearanceCm,PreviousRear+15.f);
    TArray<FHOERailWagonPlacement> P;
    if(!ComputeConsist(Motion,P))return Fail();
    bConsistReady=true;ApplyConsist(P);return true;
}
bool AHOERailVehiclePrototype::ComputeConsist(const FHOERailMotionState& MotionState,TArray<FHOERailWagonPlacement>& Placements)const
{
    Placements.Reset();
    if(ConsistWagons.IsEmpty())return true;
    if(!IsValid(RouteNetwork)||ConsistWagons.Num()!=WagonOffsetsCm.Num()||MotionState.bTurntableHeld)return false;
    for(int32 I=0;I<ConsistWagons.Num();++I)
    {
        const AHOERailWagonPrototype* V=ConsistWagons[I];if(!IsValid(V)||V->LeadVehicle.Get()!=this)return false;
        FHOERailWagonPlacement P;
        if(!FHOERailConsistMath::Place(RouteNetwork->Graph,RouteNetwork->SwitchStates,RouteNetwork->GateStates,
            MotionState.Cursor,MotionState.bReverse,WagonOffsetsCm[I],float(-V->FrontAxlePivot.X),float(V->RearAxlePivot.X),P))return false;
        Placements.Add(P);
    }
    // Require space behind the complete rear body as well as both axles.
    FHOERailCursor Tail=MotionState.Cursor;if(!MotionState.bReverse)Tail.bForward=!Tail.bForward;
    float Consumed=0.f;
    return RouteNetwork->Graph.Advance(RouteNetwork->SwitchStates,Tail,TailClearanceCm,Consumed,RouteNetwork->GateStates)
        ==EHOERailAdvanceResult::Advanced&&FMath::Abs(Consumed-TailClearanceCm)<.05f;
}
void AHOERailVehiclePrototype::ApplyConsist(const TArray<FHOERailWagonPlacement>& Placements)
{
    if(Placements.Num()!=ConsistWagons.Num())return;
    for(int32 I=0;I<Placements.Num();++I)if(IsValid(ConsistWagons[I]))
        ConsistWagons[I]->ApplyFollowerPose(Placements[I],Motion.SignedTravelCm+(WagonTravelOrigins.IsValidIndex(I)?WagonTravelOrigins[I]:0.));
}
void AHOERailVehiclePrototype::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    UpdateDriverView();
    if(HasAuthority())TickDriverAuthority();
    if(!HasAuthority()||!Motion.bReady||Motion.bTurntableHeld||!IsValid(RouteNetwork)){UpdateCouplingVisuals();return;}
    // Bound per-frame work; no client extrapolating across switches.
    float Remaining=FMath::Clamp(DeltaSeconds,0.f,.25f);
    while(Remaining>KINDA_SMALL_NUMBER)
    {
        const float Dt=FMath::Min(Remaining,1.f/30.f);
        RefreshOccupancy();
        FHOERailDriveSettings Settings=Driver?ActiveDriverSettings():DriveSettings;
        if(!ConsistWagons.IsEmpty()&&(Motion.bReverse||(Motion.SpeedCmS<=KINDA_SMALL_NUMBER&&DriveThrottle<0.f)))
            Settings.EndpointClearanceCm=FMath::Max(Settings.EndpointClearanceCm,TailClearanceCm);
        FHOERailMotionState Next=Motion;
        AHOERailWagonPrototype* Shunt=nullptr;float ShuntRemaining=0.f;
        const bool bShunting=bPlayerDriveEnabled&&DriveThrottle<0.f&&FindShuntTarget(Shunt,ShuntRemaining);
        if(bShunting&&ShuntRemaining<500.f)
        {
            // Low-speed final approach; keep the driver's normal notches unchanged outside the coupling zone.
            Settings.MaxSpeedCmS=FMath::Min(Settings.MaxSpeedCmS,70.f/FMath::Max(.01f,FMath::Abs(DriveThrottle)));
        }
        Next.Step(RouteNetwork->Graph,RouteNetwork->SwitchStates,Settings,DriveThrottle,bDriveBrake,Dt,RouteNetwork->GateStates);
        bool bAtShuntGap=false;
        if(bShunting&&Next.bReverse&&Next.SignedTravelCm<Motion.SignedTravelCm&&Motion.SignedTravelCm-Next.SignedTravelCm>=ShuntRemaining)
        {
            FHOERailCursor C=Motion.Cursor;if(!Motion.bReverse)C.bForward=!C.bForward;float Used=0.f;
            if(ShuntRemaining<=.01f||RouteNetwork->Graph.Advance(RouteNetwork->SwitchStates,C,ShuntRemaining,Used,RouteNetwork->GateStates)==EHOERailAdvanceResult::Advanced)
            {
                Next.Cursor=C;Next.SignedTravelCm=Motion.SignedTravelCm-Used;Next.SpeedCmS=0.f;Next.Power=0.f;bAtShuntGap=true;
            }
        }
        TArray<FHOERailWagonPlacement> Placements;
        if(!ComputeConsist(Next,Placements))
        {
            if(!bConsistRouteFault)UE_LOG(LogTemp,Warning,TEXT("HOE Rail consist %s stopped before an invalid wagon placement."),*GetName());
            bConsistRouteFault=true;Motion.SpeedCmS=0.f;Motion.Power=0.f;Motion.LastResult=EHOERailAdvanceResult::InvalidRoute;
            DriveThrottle=0.f;bDriveBrake=true;break;
        }
        if(bPlayerDriveEnabled&&!FMath::IsNearlyEqual(Next.SignedTravelCm,Motion.SignedTravelCm,.0001))
        {
            bool bPassengerSafe=true;
            for(const AHOERailWagonPrototype* W:ConsistWagons)if(W&&!W->CanSecureForTravel()){bPassengerSafe=false;break;}
            if(!bPassengerSafe)
            {
                Motion.SpeedCmS=0.f;Motion.Power=0.f;DriverNotch=0;DriveThrottle=0.f;bDriveBrake=true;ForceNetUpdate();break;
            }
            for(AHOERailWagonPrototype* W:ConsistWagons)if(W)W->SecureForTravel();
        }
        if(bPlayerDriveEnabled&&DriverRouteBlocked(Next,Placements))
        {
            Motion.SpeedCmS=0.f;Motion.Power=0.f;DriverNotch=0;DriveThrottle=0.f;bDriveBrake=true;
            ForceNetUpdate();break;
        }
        bConsistRouteFault=false;Motion=Next;ApplyConsist(Placements);
        if(bAtShuntGap){DriverNotch=0;DriveThrottle=0.f;bDriveBrake=true;ForceNetUpdate();}
        RefreshOccupancy();
        Remaining-=Dt;
    }
    ApplyMotion();RefreshShuntReady();UpdateCouplingVisuals();
}
void AHOERailVehiclePrototype::RefreshOccupancy()
{
    if(!IsValid(RouteNetwork)||!RouteNetwork->HasActorBegunPlay())return;
    TSet<FName> NewNodes;
    auto Mark=[&](const FHOERailCursor& Cursor,float BodyMargin)
    {
        if(const FHOERailSegment* S=RouteNetwork->Graph.FindSegment(Cursor.SegmentId))
        {
            auto LockRange=[&](FName Node,float Distance)
            {
                const FHOERailJunction* J=RouteNetwork->Graph.FindJunction(Node);if(!J)return false;
                const float Range=FMath::Max(FMath::Max(300.f,JunctionClearanceCm),J->ProtectionDistanceCm+BodyMargin);
                return Distance<Range-.05f;
            };
            if(LockRange(S->StartNode,Cursor.DistanceCm))NewNodes.Add(S->StartNode);
            if(LockRange(S->EndNode,S->Length()-Cursor.DistanceCm))NewNodes.Add(S->EndNode);
        }
    };
    Mark(Motion.Cursor,FMath::Max(0.f,DriveSettings.EndpointClearanceCm));
    if(!ConsistWagons.IsEmpty())
    {
        TArray<FHOERailWagonPlacement> P;if(!ComputeConsist(Motion,P))return; // preserve previous locks on failure
        for(int32 I=0;I<P.Num();++I)
        {
            const auto* V=ConsistWagons[I].Get();
            const float Margin=float(FMath::Max(-V->FrontLinkPivot.X,V->RearLinkPivot.X))+15.f;
            Mark(P[I].Center,Margin);Mark(P[I].FrontAxle,Margin);Mark(P[I].RearAxle,Margin);
        }
    }
    const FName Token(*GetPathName());
    for(FName Node:OccupiedNodes)if(!NewNodes.Contains(Node))RouteNetwork->SetJunctionOccupied(Node,Token,false);
    TSet<FName> Accepted;
    for(FName Node:NewNodes)
        if(OccupiedNodes.Contains(Node)||RouteNetwork->SetJunctionOccupied(Node,Token,true))Accepted.Add(Node);
    OccupiedNodes=MoveTemp(Accepted);
}
void AHOERailVehiclePrototype::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if(HasAuthority()&&Driver&&EndPlayReason==EEndPlayReason::Destroyed)ForceDriverRelease(Driver);
    if(HasAuthority()&&IsValid(RouteNetwork))
    {
        const FName Token(*GetPathName());
        for(FName Node:OccupiedNodes)RouteNetwork->SetJunctionOccupied(Node,Token,false);
    }
    if(HasAuthority())for(AHOERailWagonPrototype* V:ConsistWagons)if(IsValid(V))V->Release(this);
    Super::EndPlay(EndPlayReason);
}
void AHOERailVehiclePrototype::ApplyMotion()
{
    if(!Motion.bReady||!IsValid(RouteNetwork)||!RouteNetwork->Graph.FindSegment(Motion.Cursor.SegmentId))return;
    SetActorTransform(Motion.VehicleTransform(RouteNetwork->Graph),false,nullptr,ETeleportType::TeleportPhysics);
    Visual->SetRelativeRotation(FRotator(0,VisualYawOffset,0));
    const FQuat Spin(FVector::RightVector,Motion.WheelAngleRadians(WheelRadiusCm));
    WheelFront->SetRelativeLocation(FrontAxlePivot);WheelRear->SetRelativeLocation(RearAxlePivot);
    WheelFront->SetRelativeRotation(Spin);WheelRear->SetRelativeRotation(Spin);
    const FVector Crank(FMath::Max(0.f,CrankRadiusCm),0,0);
    const FVector RodShift=Spin.RotateVector(Crank)-Crank;
    RodLeft->SetRelativeLocation(LeftRodPivot+RodShift);RodRight->SetRelativeLocation(RightRodPivot+RodShift);
    Vein->SetRelativeLocation(VeinPivot);
    if(Vein->GetStaticMesh())
    {
        if(!VeinMaterial)VeinMaterial=Vein->CreateDynamicMaterialInstance(0);
        if(VeinMaterial)VeinMaterial->SetScalarParameterValue(TEXT("VeinPower"),Motion.Power);
    }
}
void AHOERailVehiclePrototype::OnRep_Motion(){ApplyMotion();}
void AHOERailVehiclePrototype::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHOERailVehiclePrototype,RouteNetwork);
    DOREPLIFETIME(AHOERailVehiclePrototype,Motion);
    DOREPLIFETIME(AHOERailVehiclePrototype,Driver);
    DOREPLIFETIME(AHOERailVehiclePrototype,DriverNotch);
    DOREPLIFETIME(AHOERailVehiclePrototype,ConsistWagons);
    DOREPLIFETIME(AHOERailVehiclePrototype,ShuntReadyWagon);
    DOREPLIFETIME(AHOERailVehiclePrototype,bDriverLantern);
}




