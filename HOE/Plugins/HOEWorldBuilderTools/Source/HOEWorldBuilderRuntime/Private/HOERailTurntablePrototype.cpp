#include "HOERailTurntablePrototype.h"
#include "HOERailWagonPrototype.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HOERailVehiclePrototype.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

namespace
{
float Smooth(float Value){const float T=FMath::Clamp(Value,0.f,1.f);return T*T*(3.f-2.f*T);}
bool Finite(float A){return FMath::IsFinite(A);}
}
bool FHOETurntableState::Begin(int32 Index,double Now,float Secure,float PerQuarter,float Lock)
{
    if(bMoving||bFault||Index<0||Index>3||CommittedIndex<0||CommittedIndex>3||Index==CommittedIndex||
        !FMath::IsFinite(Now)||!Finite(Secure)||!Finite(PerQuarter)||!Finite(Lock)||
        Secure<.5f||Secure>10.f||PerQuarter<.5f||PerQuarter>30.f||Lock<.5f||Lock>10.f)return false;
    float Delta=-90.f*float(Index-CommittedIndex);
    if(Delta>180.f)Delta-=360.f;else if(Delta<-180.f)Delta+=360.f;
    StartAngleDegrees=CommittedAngleDegrees;TargetAngleDegrees=StartAngleDegrees+Delta;
    TargetIndex=Index;StartSeconds=Now;SecureSeconds=Secure;TurnSeconds=PerQuarter*FMath::Abs(Delta)/90.f;LockSeconds=Lock;
    bMoving=true;return true;
}
FHOETurntablePose FHOETurntableState::PoseAt(double Now)const
{
    FHOETurntablePose P;
    P.AngleDegrees=CommittedAngleDegrees;P.SelectorIndex=float(CommittedIndex);
    if(bFault){P.AngleDegrees=TargetAngleDegrees;P.SelectorIndex=float(TargetIndex);P.UnlockAlpha=P.BarrierAlpha=1.f;return P;}
    if(!bMoving)return P;
    const float T=FMath::Max(0.f,float(Now-StartSeconds));
    if(T<SecureSeconds)
    {
        P.BarrierAlpha=Smooth(T/(SecureSeconds*.45f));
        P.UnlockAlpha=Smooth((T-SecureSeconds*.45f)/(SecureSeconds*.55f));
        P.SelectorIndex=FMath::Lerp(float(CommittedIndex),float(TargetIndex),P.BarrierAlpha);
        P.AngleDegrees=StartAngleDegrees;
    }
    else if(T<SecureSeconds+TurnSeconds)
    {
        P.UnlockAlpha=P.BarrierAlpha=1.f;P.SelectorIndex=float(TargetIndex);
        P.AngleDegrees=FMath::Lerp(StartAngleDegrees,TargetAngleDegrees,Smooth((T-SecureSeconds)/TurnSeconds));
    }
    else
    {
        const float Stage=T-SecureSeconds-TurnSeconds;
        P.AngleDegrees=TargetAngleDegrees;P.SelectorIndex=float(TargetIndex);
        P.UnlockAlpha=1.f-Smooth(Stage/(LockSeconds*.55f));
        P.BarrierAlpha=1.f-Smooth((Stage-LockSeconds*.55f)/(LockSeconds*.45f));
    }
    return P;
}
bool FHOETurntableState::IsComplete(double Now)const
{
    return bMoving&&!bFault&&FMath::IsFinite(Now)&&Now>=StartSeconds+SecureSeconds+TurnSeconds+LockSeconds;
}
bool FHOETurntableState::Commit(double Now)
{
    if(!IsComplete(Now))return false;
    CommittedIndex=TargetIndex;CommittedAngleDegrees=TargetAngleDegrees;bMoving=false;return true;
}

AHOERailTurntablePrototype::AHOERailTurntablePrototype()
{
    PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=true;
    bReplicates=true;bAlwaysRelevant=true;SetReplicateMovement(false);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("TurntableRoot")));
    auto Part=[this](const FName Name,USceneComponent* Parent)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);
        C->SetupAttachment(Parent);C->SetMobility(EComponentMobility::Movable);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);return C;
    };
    Fixed=Part(TEXT("Fixed"),GetRootComponent());Deck=Part(TEXT("Deck"),GetRootComponent());
    CircularWings=Part(TEXT("CircularWings"),Deck);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> WingsAsset(TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/TurntablePreview/SM_Forgebox_TurntablePreview_CircularWings.SM_Forgebox_TurntablePreview_CircularWings"));
    if(WingsAsset.Succeeded())CircularWings->SetStaticMesh(WingsAsset.Object);
    // Fixed radial pedestrian guards are active only during rotation/fault. The wooden
    // disc remains solid; a person cannot enter its swept zone once motion begins.
    for(int32 I=0;I<32;++I)
    {
        const float A=360.f*I/32.f;const auto R=FRotator(0,A,0);
        auto* C=CreateDefaultSubobject<UBoxComponent>(FName(*FString::Printf(TEXT("WalkGuard%02d"),I)));
        C->SetupAttachment(GetRootComponent());C->SetRelativeLocation(R.Vector()*334.f+FVector(0,0,72));C->SetRelativeRotation(R);
        C->SetBoxExtent(FVector(7,35,75));C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);WalkGuards.Add(C);
    }
    const TCHAR* Names[]={TEXT("Lock1"),TEXT("Lock2"),TEXT("Lock3"),TEXT("Lock4"),TEXT("Barrier1"),TEXT("Barrier2"),
      TEXT("Roller1"),TEXT("Roller2"),TEXT("Roller3"),TEXT("Roller4"),TEXT("Drive"),TEXT("Indicator"),TEXT("Selector"),TEXT("Flag")};
    for(int32 I=0;I<14;++I)PartComponents.Add(Part(FName(Names[I]),I<11?static_cast<USceneComponent*>(Deck.Get()):GetRootComponent()));
    PartPoses.SetNum(14);
#if WITH_EDITOR
    SetIsSpatiallyLoaded(false);
#endif
}
bool AHOERailTurntablePrototype::HasWalkableDisk()const
{
    return IsValid(CircularWings)&&CircularWings->GetStaticMesh()!=nullptr;
}
void AHOERailTurntablePrototype::ConfigureWalkCollision()
{
    for(UStaticMeshComponent* C:{Fixed.Get(),Deck.Get(),CircularWings.Get()})if(C&&C->GetStaticMesh())
    {
        C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        C->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    }
}FTransform AHOERailTurntablePrototype::DeckWorld(float Angle)const
{
    return FTransform(FRotator(0.f,Angle,0.f))*GetActorTransform();
}
void AHOERailTurntablePrototype::ApplyPose(const FHOETurntablePose& P)
{
    VisualPose=P;Deck->SetRelativeRotation(FRotator(0.f,P.AngleDegrees,0.f));
    for(auto& Guard:WalkGuards)if(Guard)Guard->SetCollisionEnabled(HasWalkableDisk()&&(State.bMoving||State.bFault)?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    for(int32 I=0;I<PartComponents.Num()&&I<PartPoses.Num();++I)
    {
        UStaticMeshComponent* C=PartComponents[I];if(!C)continue;
        const FHOETurntablePartPose& Part=PartPoses[I];float Alpha=0.f,Angle=0.f;
        switch(Part.Function)
        {
            case EHOETurntablePart::LockPin: Alpha=P.UnlockAlpha;break;
            case EHOETurntablePart::Barrier: Alpha=P.BarrierAlpha;break;
            case EHOETurntablePart::Roller:case EHOETurntablePart::Drive:case EHOETurntablePart::Indicator:
                Angle=P.AngleDegrees*Part.RotationFactor;break;
            case EHOETurntablePart::Selector:Angle=P.SelectorIndex*Part.RotationFactor;break;
            case EHOETurntablePart::Flag:Alpha=P.UnlockAlpha;Angle=Alpha*Part.RotationFactor;break;
        }
        C->SetRelativeLocation(FMath::Lerp(Part.RestLocation,Part.ActiveLocation,Alpha));
        C->SetRelativeRotation(FQuat(Part.Axis.GetSafeNormal(SMALL_NUMBER,FVector::UpVector),
            FMath::DegreesToRadians(FMath::Fmod(Angle,360.f))));
    }
}
void AHOERailTurntablePrototype::RefreshPreview()
{
    if(GetWorld()&&GetWorld()->IsGameWorld())return;
    FHOETurntablePose P;P.SelectorIndex=float(FMath::Clamp(PreviewIndex,0,3));P.AngleDegrees=-90.f*P.SelectorIndex;
    ConfigureWalkCollision();ApplyPose(P);
}
void AHOERailTurntablePrototype::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);RefreshPreview();
}

bool AHOERailTurntablePrototype::ValidateBinding(FString& Error)const
{
    Error.Reset();auto Fail=[&](const TCHAR* Msg){Error=Msg;return false;};
    if(!IsValid(RouteNetwork)||RouteNetwork->GetWorld()!=GetWorld()||!RouteNetwork->ValidateGraph(Error))return false;
    if(PortNodes.Num()!=4||ApproachSegments.Num()!=4||DeckSegments.Num()!=2||
       !Finite(PortRadiusCm)||!Finite(UsableHalfLengthCm)||!Finite(RailHeadCm)||
       PortRadiusCm<1.f||UsableHalfLengthCm<1.f||UsableHalfLengthCm>=PortRadiusCm||
       InitialIndex<0||InitialIndex>3||!GetActorScale3D().Equals(FVector::OneVector,.001)||
       !GetActorUpVector().Equals(FVector::UpVector,.001))return Fail(TEXT("Invalid turntable dimensions, tilt or port count."));
    if(!Fixed->GetStaticMesh()||!Deck->GetStaticMesh()||PartComponents.Num()!=14||PartPoses.Num()!=14)
        return Fail(TEXT("Missing authored turntable rigid parts."));
    for(int32 I=0;I<PartComponents.Num();++I)
    {
        const auto& P=PartPoses[I];
        if(!PartComponents[I]||!PartComponents[I]->GetStaticMesh()||P.RestLocation.ContainsNaN()||
            P.ActiveLocation.ContainsNaN()||P.Axis.ContainsNaN()||P.Axis.IsNearlyZero()||!Finite(P.RotationFactor))
            return Fail(TEXT("Invalid turntable part pose or mesh."));
    }
    const FHOERailGraphData& Graph=RouteNetwork->Graph;
    TSet<FName> SeenPorts,SeenSegments;
    for(int32 I=0;I<4;++I)
    {
        FName Node=PortNodes[I];
        const auto* G=Graph.FindGate(Node);const auto* A=Graph.FindSegment(ApproachSegments[I]);
        if(SeenPorts.Contains(Node)||!G||!A||SeenSegments.Contains(A->Id)||!A->IsEndpoint(Node))return Fail(TEXT("Invalid turntable approach gate."));
        SeenPorts.Add(Node);SeenSegments.Add(A->Id);
        const FVector Dir=FRotator(0.,-90.*I,0.).Vector();
        const FVector Want=GetActorTransform().TransformPosition(Dir*PortRadiusCm+FVector(0,0,RailHeadCm));
        const FVector End=A->Sample(A->StartNode==Node?0.f:A->Length()).GetLocation();
        const FVector Outside=A->Sample(A->StartNode==Node?A->Length():0.f).GetLocation();
        if(FVector::Dist(Want,End)>.5f||FVector::DotProduct((Outside-End).GetSafeNormal(),GetActorQuat().RotateVector(Dir))<.99)
            return Fail(TEXT("Approach does not align with the physical deck port."));
    }
    for(int32 I=0;I<2;++I)
    {
        const auto* S=Graph.FindSegment(DeckSegments[I]);
        if(!S||SeenSegments.Contains(S->Id)||S->StartNode!=PortNodes[I+2]||S->EndNode!=PortNodes[I]||
            FMath::Abs(S->Length()-2.f*PortRadiusCm)>.5f)return Fail(TEXT("Invalid canonical deck segment."));
        SeenSegments.Add(S->Id);
        const FVector Dir=FRotator(0.,-90.*I,0.).Vector();
        for(const auto& Sample:S->Samples)
        {
            const FVector Expected=GetActorTransform().TransformPosition(Dir*(Sample.DistanceCm-PortRadiusCm)+FVector(0,0,RailHeadCm));
            if(FVector::Dist(Expected,Sample.Position)>.5f||
                FVector::DotProduct(Sample.Rotation.Vector(),GetActorQuat().RotateVector(Dir))<.99999)
                return Fail(TEXT("Deck segment must be straight and match its authored port line."));
        }
    }
    return true;
}
bool AHOERailTurntablePrototype::TryInitialize()
{
    if(!HasAuthority()||!IsValid(RouteNetwork)||!RouteNetwork->HasActorBegunPlay())return false;
    FString Error;
    if(!ValidateBinding(Error)||!RouteNetwork->SetTurntableGateMask(this,PortNodes,InitialIndex,true))
    {
        UE_LOG(LogTemp,Warning,TEXT("HOE turntable %s remains closed: %s"),*GetName(),*Error);
        Fault();return false;
    }
    State=FHOETurntableState();State.CommittedIndex=State.TargetIndex=InitialIndex;
    State.CommittedAngleDegrees=State.StartAngleDegrees=State.TargetAngleDegrees=-90.f*InitialIndex;
    bBindingReady=true;ApplyPose(State.PoseAt(RouteNetwork->RailTimeSeconds()));ForceNetUpdate();return true;
}
void AHOERailTurntablePrototype::BeginPlay()
{
    Super::BeginPlay();ConfigureWalkCollision();
    if(HasAuthority())TryInitialize();
    else OnRep_State();
}
FVector AHOERailTurntablePrototype::GetConsoleWorldPosition()const
{
    return PartPoses.IsValidIndex(12)?GetActorTransform().TransformPosition(PartPoses[12].RestLocation):GetActorLocation();
}
bool AHOERailTurntablePrototype::CanUseConsole(ACharacter* Player)const
{
    if(!IsValid(Player)||Player->GetWorld()!=GetWorld()||Player->GetAttachParentActor()||!Player->GetController()||
       !Player->GetCharacterMovement()||!Player->GetCharacterMovement()->IsMovingOnGround()||!RouteNetwork||
       FVector::Dist(Player->GetActorLocation(),GetConsoleWorldPosition())>230.)return false;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HOENarrowRailConsole),false,this);Q.AddIgnoredActor(Player);
    FHitResult Hit;return !GetWorld()->LineTraceSingleByChannel(Hit,Player->GetActorLocation(),GetConsoleWorldPosition(),ECC_Visibility,Q);
}
AHOERailTurntablePrototype* AHOERailTurntablePrototype::FindNearbyConsole(ACharacter* Player)
{
    if(!IsValid(Player)||!Player->GetWorld())return nullptr;
    AHOERailTurntablePrototype* Best=nullptr;double Distance=TNumericLimits<double>::Max();
    for(TActorIterator<AHOERailTurntablePrototype> It(Player->GetWorld());It;++It)
        if(It->CanUseConsole(Player))
        {
            const double D=FVector::DistSquared(Player->GetActorLocation(),It->GetConsoleWorldPosition());
            if(D<Distance){Distance=D;Best=*It;}
        }
    return Best;
}
TArray<float> AHOERailTurntablePrototype::GetPortAngles()const
{
    TArray<float> Out;
    if(!RouteNetwork||PortNodes.Num()!=ApproachSegments.Num())return Out;
    for(int32 I=0;I<PortNodes.Num();++I)
    {
        const auto* S=RouteNetwork->Graph.FindSegment(ApproachSegments[I]);if(!S||!S->IsEndpoint(PortNodes[I]))return {};
        const FVector P=GetActorTransform().InverseTransformPosition(S->Sample(S->StartNode==PortNodes[I]?0.f:S->Length()).GetLocation());
        Out.Add(float(FMath::RadiansToDegrees(FMath::Atan2(P.Y,P.X))));
    }
    return Out;
}
FName AHOERailTurntablePrototype::CheckIndexRequest(int32 Index,AHOERailVehiclePrototype*& Candidate)const
{
    Candidate=nullptr;
    if(!RouteNetwork||!HasActorBegunPlay()||State.bFault||!PortNodes.IsValidIndex(Index)||PortNodes.Num()!=4)return TEXT("Fault");
    if(State.bMoving)return TEXT("Rotating");
    if(State.CommittedIndex==Index)return TEXT("SameIndex");
    FHOETurntableState Next=State;
    if(!Next.Begin(Index,RouteNetwork->RailTimeSeconds(),SecureDuration,SecondsPerQuarter,LockDuration))return TEXT("Fault");
    // A person standing inside the sweep area must exit to the rim before any movement.
    for(TActorIterator<ACharacter> It(GetWorld());It;++It)
    {
        if(It->GetAttachParentActor())continue;
        const FVector Offset=It->GetActorLocation()-GetActorLocation();
        const auto* Cap=It->GetCapsuleComponent();
        const float Radius=Cap?Cap->GetScaledCapsuleRadius():35.f;
        if(Offset.Size2D()<PortRadiusCm+Radius+15.f&&FMath::Abs(Offset.Z)<300.f)return TEXT("People");
    }
    auto IsNearGate=[&](const FHOERailCursor& C,float Margin,float Speed,float Brake)->bool
    {
        const auto* S=RouteNetwork->Graph.FindSegment(C.SegmentId);if(!S)return true;
        if(DeckSegments.Contains(C.SegmentId))return true;
        for(int32 I=0;I<PortNodes.Num();++I)if(S->IsEndpoint(PortNodes[I]))
        {
            const auto* G=RouteNetwork->Graph.FindGate(PortNodes[I]);if(!G)return true;
            const float Dist=S->StartNode==PortNodes[I]?C.DistanceCm:S->Length()-C.DistanceCm;
            const float Extra=Speed>.01f?Speed*Speed/(2.f*FMath::Max(1.f,Brake))+FMath::Max(1.f,Speed*.1f):0.f;
            if(Dist<G->ProtectionDistanceCm+Margin+Extra-.05f)return true;
        }
        return false;
    };
    for(TActorIterator<AHOERailVehiclePrototype> It(GetWorld());It;++It)
    {
        auto* V=*It;if(V->RouteNetwork!=RouteNetwork||!V->Motion.bReady)continue;
        const auto& C=V->Motion.Cursor;const auto* S=RouteNetwork->Graph.FindSegment(C.SegmentId);if(!S)return TEXT("Fault");
        const float Margin=FMath::Max(230.f,V->DriveSettings.EndpointClearanceCm);
        if(DeckSegments.Contains(C.SegmentId))
        {
            if(!V->ConsistWagons.IsEmpty())return TEXT("WagonNear");
            if(V->Driver)return TEXT("DriverInside");
            if(Candidate||C.SegmentId!=DeckSegments[State.CommittedIndex%2]||V->Motion.bTurntableHeld||
                V->Motion.SpeedCmS>.01f||FMath::Abs(V->DriveThrottle)>KINDA_SMALL_NUMBER||
                FMath::Abs(C.DistanceCm-S->Length()*.5f)+Margin>UsableHalfLengthCm)return TEXT("NotCentered");
            Candidate=V;
        }
        else if(IsNearGate(C,Margin,FMath::Max(0.f,V->Motion.SpeedCmS),V->DriveSettings.BrakeCmS2))
            return TEXT("Approach");
        for(const AHOERailWagonPrototype* W:V->ConsistWagons)if(W&&W->State.bReady)
        {
            const float M=float(FMath::Max(-W->FrontLinkPivot.X,W->RearLinkPivot.X))+15.f;
            if(IsNearGate(W->State.Placement.Center,M,V->Motion.SpeedCmS,V->DriveSettings.BrakeCmS2))return TEXT("WagonNear");
        }
    }
    for(TActorIterator<AHOERailWagonPrototype> It(GetWorld());It;++It)
        if(It->bParked&&It->ParkedNetwork==RouteNetwork&&It->State.bReady)
        {
            const float M=float(FMath::Max(-It->FrontLinkPivot.X,It->RearLinkPivot.X))+15.f;
            if(IsNearGate(It->State.Placement.Center,M,0.f,1.f))return TEXT("WagonNear");
        }
    return NAME_None;
}
FName AHOERailTurntablePrototype::GetIndexBlockReason(int32 Index)const
{
    AHOERailVehiclePrototype* Candidate=nullptr;return CheckIndexRequest(Index,Candidate);
}
bool AHOERailTurntablePrototype::RequestPlayerIndex(ACharacter* Player,int32 Index)
{
    return HasAuthority()&&CanUseConsole(Player)&&RequestIndex(Index);
}
bool AHOERailTurntablePrototype::RequestIndex(int32 Index)
{
    if(!HasAuthority()||!HasActorBegunPlay()||!bBindingReady||!IsValid(RouteNetwork))return false;
    AHOERailVehiclePrototype* Candidate=nullptr;
    if(!CheckIndexRequest(Index,Candidate).IsNone())return false;
    FHOETurntableState Next=State;const double Now=RouteNetwork->RailTimeSeconds();
    if(!Next.Begin(Index,Now,SecureDuration,SecondsPerQuarter,LockDuration))return false;
    if(!RouteNetwork->SetTurntableGateMask(this,PortNodes,State.CommittedIndex,false))return false;
    bHadVehicle=Candidate!=nullptr;HeldVehicle=Candidate;
    if(Candidate)
    {
        if(!Candidate->BeginTurntableHold())
        {
            bHadVehicle=false;HeldVehicle.Reset();RouteNetwork->SetTurntableGateMask(this,PortNodes,State.CommittedIndex,true);return false;
        }
        HeldRelative=Candidate->Motion.HeldTransform.GetRelativeTransform(DeckWorld(State.CommittedAngleDegrees));
        ExitCursor=Candidate->Motion.Cursor;ExitCursor.SegmentId=DeckSegments[Index%2];
        if((State.CommittedIndex>=2)!=(Index>=2))
        {
            ExitCursor.DistanceCm=RouteNetwork->Graph.FindSegment(ExitCursor.SegmentId)->Length()-ExitCursor.DistanceCm;
            ExitCursor.bForward=!ExitCursor.bForward;
        }
    }
    State=Next;ApplyPose(State.PoseAt(Now));SetActorTickEnabled(true);ForceNetUpdate();return true;
}
void AHOERailTurntablePrototype::Fault()
{
    State.TargetAngleDegrees=VisualPose.AngleDegrees;State.bFault=true;State.bMoving=false;bBindingReady=false;
    if(IsValid(RouteNetwork))RouteNetwork->SetTurntableGateMask(this,PortNodes,State.CommittedIndex,false);
    ApplyPose(State.PoseAt(0.));ForceNetUpdate();SetActorTickEnabled(false);
}
void AHOERailTurntablePrototype::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if(HasAuthority()&&!bBindingReady&&!State.bFault)
    {
        if(!TryInitialize())return;
    }
    const double Now=IsValid(RouteNetwork)?RouteNetwork->RailTimeSeconds():0.;
    const auto P=State.PoseAt(Now);ApplyPose(P);
    if(HasAuthority()&&State.bMoving)
    {
        if(!IsValid(RouteNetwork)||(bHadVehicle&&!HeldVehicle.IsValid())){Fault();return;}
        if(HeldVehicle.IsValid())HeldVehicle->UpdateTurntableHold(HeldRelative*DeckWorld(P.AngleDegrees));
        if(State.IsComplete(Now))
        {
            // The final cursor must match the rotated pose, before opening either gate.
            if(HeldVehicle.IsValid()&&!HeldVehicle->FinishTurntableHold(ExitCursor)){Fault();return;}
            if(!RouteNetwork->SetTurntableGateMask(this,PortNodes,State.TargetIndex,true)){Fault();return;}
            State.Commit(Now);ApplyPose(State.PoseAt(Now));HeldVehicle.Reset();bHadVehicle=false;ForceNetUpdate();
        }
    }
    if(!State.bMoving&&(bBindingReady||State.bFault||!HasAuthority()))SetActorTickEnabled(false);
}
void AHOERailTurntablePrototype::OnRep_State()
{
    ApplyPose(State.PoseAt(IsValid(RouteNetwork)?RouteNetwork->RailTimeSeconds():0.));
    SetActorTickEnabled(State.bMoving);
}
void AHOERailTurntablePrototype::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if(HasAuthority()&&IsValid(RouteNetwork))RouteNetwork->ReleaseTurntableGates(this);
    Super::EndPlay(EndPlayReason);
}
void AHOERailTurntablePrototype::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHOERailTurntablePrototype,State);
}