#include "EternalTrain/HoeEtP1Lab.h"

#include "Animation/AnimationAsset.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/EngineTypes.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMemory.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Kismet/GameplayStatics.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogEtP1, Log, All);

namespace
{
    constexpr double LoopCm = 2.0 * AHoeEtP1Lab::StraightCm + 2.0 * UE_DOUBLE_PI * AHoeEtP1Lab::RadiusCm;
    constexpr double RampSeconds = 6.;
    constexpr double RampDist = 0.5 * RampSeconds * AHoeEtP1Lab::SpeedCm;
    constexpr double CruiseSeconds = (LoopCm - 2. * RampDist) / AHoeEtP1Lab::SpeedCm;
    constexpr double TripSeconds = 2. * RampSeconds + CruiseSeconds;
    constexpr double EyeFootCm = 90.;
    constexpr double L0 = 260., L1 = 660., L2 = 1120., L3 = 1550.;
    constexpr double Decks[] = {L0,L1,L2,L3};
    constexpr double DockX = AHoeEtP1Lab::DockS + 250.;
    constexpr double DockY = -1450.;

    bool Flag(const TCHAR* Key) { return FParse::Param(FCommandLine::Get(), Key); }
    FString Arg(const TCHAR* Key) { FString S; FParse::Value(FCommandLine::Get(), Key, S); return S; }
    bool CanRunAudit()
    {
#if UE_BUILD_SHIPPING
        return false;
#else
        return true;
#endif
    }
    FString SafeTag(FString S)
    {
        for (TCHAR& C : S) if (!FChar::IsAlnum(C) && C != TEXT('_') && C != TEXT('-')) C = TEXT('_');
        return S.Left(64);
    }
    FString EvidenceDir()
    {
        FString Run = SafeTag(Arg(TEXT("ETP1Run=")));
        if (Run.IsEmpty()) Run = TEXT("manual");
        const FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Saved/ET_P1") / Run);
        IFileManager::Get().MakeDirectory(*Path, true);
        return Path;
    }
    void SaveEvidence(const FString& Name, const TSharedRef<FJsonObject>& Data)
    {
        FString Text;
        auto Writer = TJsonWriterFactory<>::Create(&Text);
        FJsonSerializer::Serialize(Data, Writer);
        const FString Where = EvidenceDir() / (SafeTag(Name) + TEXT(".json"));
        if (!FPaths::FileExists(Where)) FFileHelper::SaveStringToFile(Text, *Where, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    double Pct(TArray<double> V, double Fraction)
    {
        if (V.IsEmpty()) return 0.;
        V.Sort();
        return V[FMath::FloorToInt(Fraction * (V.Num()-1))];
    }
    UStaticMeshComponent* Cube(AActor& Owner, FName Name, USceneComponent* Parent)
    {
        static ConstructorHelpers::FObjectFinder<UStaticMesh> Basic(TEXT("/Engine/BasicShapes/Cube.Cube"));
        UStaticMeshComponent* C = Owner.CreateDefaultSubobject<UStaticMeshComponent>(Name);
        C->SetupAttachment(Parent);
        C->SetStaticMesh(Basic.Object);
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        C->SetGenerateOverlapEvents(false);
        C->SetCanEverAffectNavigation(false);
        return C;
    }
    void Box(UStaticMeshComponent& Mesh, const FVector& At, const FVector& Size)
    {
        Mesh.SetRelativeLocation(At);
        Mesh.SetRelativeScale3D(Size / 100.);
    }
    void ShowSolid(UStaticMeshComponent& Mesh, bool bShow)
    {
        Mesh.SetVisibility(bShow);
        const auto Collision = bShow ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
        if (Mesh.GetCollisionEnabled() != Collision) Mesh.SetCollisionEnabled(Collision);
    }
    void ReplicatedStatic(AActor& A)
    {
        A.bAlwaysRelevant = true;
        A.SetReplicates(true);
        A.SetReplicateMovement(false);
    }
}

AHoeEtP1Frame::AHoeEtP1Frame()
{
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("SectionRoot"));
    RootComponent->SetMobility(EComponentMobility::Movable);
    ReplicatedStatic(*this);
}

void AHoeEtP1Frame::BeginPlay()
{
    Super::BeginPlay();
    TInlineComponentArray<UPrimitiveComponent*> Components(this);
    for (UPrimitiveComponent* C : Components) C->SetNetAddressable();
}

void AHoeEtP1Frame::MoveFrame(const FTransform& Pose, const FVector& Velocity)
{
    SetActorLocationAndRotation(Pose.GetLocation(), Pose.GetRotation(), false, nullptr, ETeleportType::None);
    RootComponent->ComponentVelocity = Velocity;
    TInlineComponentArray<UPrimitiveComponent*> Components(this);
    for (UPrimitiveComponent* C : Components)
        if (C->GetCollisionEnabled() != ECollisionEnabled::NoCollision) C->ComponentVelocity = Velocity;
}

AHoeEtP1Bridge::AHoeEtP1Bridge()
{
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("BridgeRoot"));
    RootComponent->SetMobility(EComponentMobility::Movable);
    Deck = Cube(*this, TEXT("Deck"), RootComponent);
    SideLeft = Cube(*this, TEXT("SideLeft"), RootComponent);
    SideRight = Cube(*this, TEXT("SideRight"), RootComponent);
    BarrierA = Cube(*this, TEXT("BarrierA"), RootComponent);
    BarrierB = Cube(*this, TEXT("BarrierB"), RootComponent);
    ReplicatedStatic(*this);
}

void AHoeEtP1Bridge::Align(const FVector& A, const FVector& B, bool bUsable, const FVector& Velocity)
{
    const FVector Span = B - A;
    const double L = Span.Size();
    SetActorLocationAndRotation((A+B)*.5, Span.Rotation(), false, nullptr, ETeleportType::None);
    // The tread extends a little under both fixed floor lips, even on a curve.
    Box(*Deck, FVector(0,0,-11), FVector(L+92., WidthCm, 22));
    Box(*SideLeft, FVector(0,-WidthCm*.5+7.,56), FVector(L+16.,14.,112.));
    Box(*SideRight, FVector(0,WidthCm*.5-7.,56), FVector(L+16.,14.,112.));
    Box(*BarrierA, FVector(-L*.5,0,110), FVector(28.,WidthCm,220.));
    Box(*BarrierB, FVector(L*.5,0,110), FVector(28.,WidthCm,220.));
    for (UStaticMeshComponent* C : {Deck.Get(),SideLeft.Get(),SideRight.Get()})
    {
        ShowSolid(*C,bUsable);
        C->ComponentVelocity = Velocity;
    }
    ShowSolid(*BarrierA,!bUsable && BridgeId != 4);
    ShowSolid(*BarrierB,!bUsable && BridgeId != 4);
}

AHoeEtP1Door::AHoeEtP1Door()
{
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("DoorRoot"));
    RootComponent->SetMobility(EComponentMobility::Movable);
    LeafA = Cube(*this, TEXT("LeafA"), RootComponent);
    LeafB = Cube(*this, TEXT("LeafB"), RootComponent);
    ReplicatedStatic(*this);
}

void AHoeEtP1Door::BeginPlay()
{
    Super::BeginPlay();
    if (HasAuthority()) bOpen = bInitiallyOpen && !bOuterDockDoor;
    Alpha = bOpen ? 1.f : 0.f;
}

void AHoeEtP1Door::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHoeEtP1Door,bOpen);
}

void AHoeEtP1Door::Pose(float Dt, const AHoeEtP1Lab& Lab)
{
    if (!Frame) return;
    const FTransform DoorToFrame(FRotator(0,LocalYaw,0),FloorLocal);
    const FTransform Pose = DoorToFrame * Frame->GetActorTransform();
    SetActorLocationAndRotation(Pose.GetLocation(),Pose.GetRotation(),false,nullptr,ETeleportType::None);
    const bool bPass = bOpen && (!bOuterDockDoor || Lab.IsDocked());
    Alpha = FMath::FInterpConstantTo(Alpha,bPass?1.f:0.f,Dt,2.4f);
    const double Lateral = WidthCm*(.25+.51*Alpha);
    Box(*LeafA, FVector(0,-Lateral,153),FVector(17,WidthCm*.5+1,306));
    Box(*LeafB, FVector(0,Lateral,153),FVector(17,WidthCm*.5+1,306));
    for (auto* Leaf : {LeafA.Get(),LeafB.Get()}) ShowSolid(*Leaf, Alpha < .985f);
}

bool AHoeEtP1Door::Occupied(const UWorld& World) const
{
    for (TActorIterator<ACharacter> It(&World); It; ++It)
    {
        const FVector Local = GetActorTransform().InverseTransformPosition(It->GetActorLocation());
        if (FMath::Abs(Local.X)<105. && FMath::Abs(Local.Y)<WidthCm*.5+40. && Local.Z>10. && Local.Z<313.) return true;
    }
    return false;
}

void AHoeEtP1Door::Close()
{
    if (HasAuthority() && bOpen && GetWorld() && !Occupied(*GetWorld())) { bOpen=false; ForceNetUpdate(); }
}

bool AHoeEtP1Door::TryUse(const APawn& Pawn, const AHoeEtP1Lab& Lab)
{
    if (!HasAuthority() || !Frame || Pawn.GetWorld()!=GetWorld() || FVector::Dist(Pawn.GetActorLocation(),GetActorLocation()+FVector(0,0,90))>255.
        || (bOuterDockDoor && !Lab.CanOpenOuter()) || (bOpen && Occupied(*GetWorld()))) return false;
    FVector Eye;
    FRotator Rot;
    Pawn.GetActorEyesViewPoint(Eye,Rot);
    FCollisionQueryParams Params(SCENE_QUERY_STAT(EtDoorUse),false,&Pawn);
    Params.AddIgnoredActor(this);
    FHitResult Obstacle;
    if (GetWorld()->LineTraceSingleByChannel(Obstacle,Eye,GetActorLocation()+FVector(0,0,125),ECC_Visibility,Params)) return false;
    if (Lab.Clock()-LastUseAt<.3) return false;
    LastUseAt=Lab.Clock();
    bOpen=!bOpen;
    ForceNetUpdate();
    UE_LOG(LogEtP1,Display,TEXT("[ET-P1] door=%s open=%d docked=%d"),*DoorId.ToString(),bOpen,Lab.IsDocked());
    return true;
}

AHoeEtP1Lab::AHoeEtP1Lab()
{
    RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("LabRoot"));
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;
    ReplicatedStatic(*this);
}

AHoeEtP1Lab* AHoeEtP1Lab::Find(const UWorld* World)
{
    if (!World) return nullptr;
    TActorIterator<AHoeEtP1Lab> It(World);
    return It ? *It : nullptr;
}

FVector AHoeEtP1Lab::PathPoint(double S)
{
    double D=FMath::Fmod(S,LoopCm);
    if (D<0.) D+=LoopCm;
    if (D<StraightCm) return FVector(D,0,0);
    D-=StraightCm;
    if (D<UE_DOUBLE_PI*RadiusCm)
    {
        const double T=D/RadiusCm;
        return FVector(StraightCm+RadiusCm*FMath::Sin(T), RadiusCm*(1.-FMath::Cos(T)), 180.*FMath::Square(FMath::Sin(T)));
    }
    D-=UE_DOUBLE_PI*RadiusCm;
    if (D<StraightCm) return FVector(StraightCm-D,2.*RadiusCm,0);
    const double T=(D-StraightCm)/RadiusCm;
    return FVector(-RadiusCm*FMath::Sin(T),RadiusCm*(1.+FMath::Cos(T)),-180.*FMath::Square(FMath::Sin(T)));
}

FTransform AHoeEtP1Lab::ChordPose(double S)
{
    const FVector F=PathPoint(S+760.), B=PathPoint(S-760.);
    return FTransform((F-B).Rotation(),(F+B)*.5);
}

bool AHoeEtP1Lab::CanOpenOuter() const
{
    return bDocked && DepartureAt-Clock() > 4.;
}

double AHoeEtP1Lab::Clock() const
{
    if (!GetWorld()) return 0.;
    if (const AGameStateBase* S = GetWorld()->GetGameState()) return S->GetServerWorldTimeSeconds();
    return GetWorld()->GetTimeSeconds();
}

void AHoeEtP1Lab::BeginPlay()
{
    Super::BeginPlay();
    StartedReal=FPlatformTime::Seconds();
    bFixedStand=CanRunAudit()&&Flag(TEXT("ETP1Static"));
    bTimedExit=CanRunAudit()&&Flag(TEXT("ETP1AuditServer"));
    if (!Hospital || !Plaza || !BridgeL0 || !BridgeL1 || !Berth)
    {
        UE_LOG(LogEtP1,Error,TEXT("[ET-P1] Missing authored frames, bridge or berth"));
        SetActorTickEnabled(false);
        return;
    }
    if (HasAuthority())
    {
        const bool bShow = CanRunAudit() && (Flag(TEXT("ETP1Showcase")) || Flag(TEXT("ETP1WalkFilm")) || Flag(TEXT("ETP1Perf")));
        DepartureAt = Clock() + (bFixedStand?10000.:(bShow?8.:(bTimedExit?175.:55.)));
    }
}

void AHoeEtP1Lab::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AHoeEtP1Lab,DepartureAt);
}

int32 AHoeEtP1Lab::IdentifyBase(const AActor* Actor) const
{
    if (!Actor) return -1;
    if (Actor==Hospital) return 0;
    if (Actor==Plaza) return 1;
    if (Actor==BridgeL1) return 2;
    if (Actor==BridgeL0) return 3;
    if (Actor==Berth) return 4;
    return 5;
}

FVector AHoeEtP1Lab::PosOn(int32 FrameId, const FVector& Local) const
{
    const AHoeEtP1Frame* Frame = FrameId==0?Hospital.Get():Plaza.Get();
    return Frame ? Frame->GetActorTransform().TransformPosition(Local) : Local;
}

void AHoeEtP1Lab::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!Hospital || !Plaza || !BridgeL0 || !BridgeL1 || !Berth) return;
    const double Beg=FPlatformTime::Seconds();
    const double T=Clock();
    if (bTimedExit && HasAuthority() && !bAuditArmed)
    {
        auto* Mode = GetWorld()->GetAuthGameMode();
        if (Mode && Mode->GetNumPlayers() >= 2)
        {
            bAuditArmed = true;
            DepartureAt = T + 28.;
            ForceNetUpdate();
            UE_LOG(LogEtP1,Display,TEXT("[ET-P1] two clients connected, 28 s berth window"));
        }
    }
    if (HasAuthority() && T>DepartureAt+TripSeconds)
    {
        DepartureAt=T+32.;
        ForceNetUpdate();
    }
    if (HasAuthority() && bDocked && T>=DepartureAt-4.)
    {
        bool Blocked=false;
        for (const auto& Gate : Doors) if (Gate && Gate->bOuterDockDoor)
        {
            Gate->Close();
            Blocked |= !Gate->IsSealed() || Gate->Occupied(*GetWorld());
        }
        for (TActorIterator<AHoeEtP1Pawn> It(GetWorld()); It; ++It)
        {
            const FVector P=It->GetActorLocation();
            Blocked |= APawn::GetMovementBaseActor(*It)==Berth ||
                (FMath::Abs(P.X-DockX)<210. && P.Y>DockY-12. && P.Y<-1080. && P.Z>262. && P.Z<620.);
        }
        if (Blocked && T>=DepartureAt-.15) { DepartureAt=T+2.; ForceNetUpdate(); }
    }
    const double Age=DepartureAt>0.?FMath::Clamp(T-DepartureAt,0.,TripSeconds):0.;
    const bool DockNow = Age<=0. || Age>=TripSeconds;
    double Dist=0.;
    if (Age<RampSeconds)
    {
        CurrentSpeed=SpeedCm*Age/RampSeconds;
        Dist=.5*Age*CurrentSpeed;
    }
    else if (Age<RampSeconds+CruiseSeconds)
    {
        CurrentSpeed=SpeedCm;
        Dist=RampDist+SpeedCm*(Age-RampSeconds);
    }
    else
    {
        const double Left=TripSeconds-Age;
        CurrentSpeed=SpeedCm*Left/RampSeconds;
        Dist=LoopCm-.5*Left*CurrentSpeed;
    }
    CurrentS=DockS+Dist;
    if (DockNow) { CurrentS=DockS; CurrentSpeed=0.; }
    if (HasAuthority() && DockNow!=bDocked)
        UE_LOG(LogEtP1,Display,TEXT("[ET-P1] berth %s | speed=%.1f"), DockNow?TEXT("aligned"):TEXT("released"),CurrentSpeed);
    bDocked=DockNow;
    const FTransform Front=ChordPose(CurrentS), Rear=ChordPose(CurrentS-PitchCm);
    Hospital->MoveFrame(Front,Front.GetRotation().GetForwardVector()*CurrentSpeed);
    Plaza->MoveFrame(Rear,Rear.GetRotation().GetForwardVector()*CurrentSpeed);
    const auto Joint=[&](AHoeEtP1Bridge& Bridge,double Level)
    {
        const FVector A=Front.TransformPosition(FVector(-Hospital->BodyHalfCm,0,Level));
        const FVector B=Rear.TransformPosition(FVector(Plaza->BodyHalfCm,0,Level));
        Bridge.Align(A,B,bLinkUsable,(Front.GetRotation().GetForwardVector()+Rear.GetRotation().GetForwardVector())*.5*CurrentSpeed);
    };
    const FVector Start=Front.TransformPosition(FVector(-Hospital->BodyHalfCm,0,L1));
    const FVector Finish=Rear.TransformPosition(FVector(Plaza->BodyHalfCm,0,L1));
    const double Gap=FVector::Dist(Start,Finish);
    CurrentYaw=FMath::Abs(FMath::FindDeltaAngleDegrees(Front.Rotator().Yaw,Rear.Rotator().Yaw));
    const double Pitch=FMath::Abs((Finish-Start).Rotation().Pitch);
    bLinkUsable=Gap>=200. && Gap<=370. && CurrentYaw<=13. && Pitch<=7.;
    if (!bLinkUsable) ++UnsafeTicks;
    Joint(*BridgeL0,L0);
    Joint(*BridgeL1,L1);
    const FVector DockFixed(DockX,DockY,L0);
    const FVector DockEdge=Front.TransformPosition(FVector(250,-1100,L0));
    Berth->Align(bDocked?DockEdge:DockFixed+FVector(0,25,0),DockFixed,bDocked,FVector::ZeroVector);
    for (auto& Door : Doors) if (Door) Door->Pose(Dt,*this);
    if (CurrentSpeed>25.)
    {
        MaxYaw=FMath::Max(MaxYaw,CurrentYaw); MaxPitch=FMath::Max(MaxPitch,Pitch);
        MaxLinkCm=FMath::Max(MaxLinkCm,Gap); MinLinkCm=FMath::Min(MinLinkCm,Gap);
        if (MotionUs.Num()<3600) MotionUs.Add((FPlatformTime::Seconds()-Beg)*1e6);
    }
    if (Beg-StartedReal>5. && BenchFrameMs.Num()<5000 && Dt>0.f) BenchFrameMs.Add(Dt*1000.);
    if (bTimedExit && Beg-StartedReal>165. && LastSample==0.) { LastSample=Beg; Report(); FPlatformMisc::RequestExit(false); }
}

void AHoeEtP1Lab::Report() const
{
    const auto O=MakeShared<FJsonObject>();
    O->SetNumberField(TEXT("net_mode"),uint8(GetNetMode()));
    O->SetNumberField(TEXT("max_joint_yaw_deg"),MaxYaw);
    O->SetNumberField(TEXT("max_bridge_pitch_deg"),MaxPitch);
    O->SetNumberField(TEXT("min_gap_cm"),MinLinkCm>1e8?0.:MinLinkCm);
    O->SetNumberField(TEXT("max_gap_cm"),MaxLinkCm);
    O->SetNumberField(TEXT("unsafe_ticks"),UnsafeTicks);
    O->SetNumberField(TEXT("moving_lab_ticks"),MotionUs.Num());
    O->SetNumberField(TEXT("motion_cpu_p95_us"),Pct(MotionUs,.95));
    O->SetNumberField(TEXT("scene_frame_count"),BenchFrameMs.Num());
    O->SetNumberField(TEXT("scene_frame_p50_ms"),Pct(BenchFrameMs,.5));
    O->SetNumberField(TEXT("scene_frame_p95_ms"),Pct(BenchFrameMs,.95));
    O->SetNumberField(TEXT("process_resident_mib"),double(FPlatformMemory::GetStats().UsedPhysical)/1048576.);
    SaveEvidence(TEXT("lab_" )+SafeTag(Arg(TEXT("ETP1Peer="))),O);
}

void AHoeEtP1Lab::EndPlay(const EEndPlayReason::Type Reason)
{
    if (CanRunAudit() && !Arg(TEXT("ETP1Run=")).IsEmpty()) Report();
    Super::EndPlay(Reason);
}

AHoeEtP1Pawn::AHoeEtP1Pawn()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PrePhysics;
    bUseControllerRotationYaw = true;
    GetCapsuleComponent()->InitCapsuleSize(35,90);
    auto* Move=GetCharacterMovement();
    Move->MaxWalkSpeed=420.f;
    Move->MaxStepHeight=45.f;
    Move->JumpZVelocity=420.f;
    Move->AirControl=.15f;
    Move->BrakingDecelerationWalking=1200.f;
    Arm=CreateDefaultSubobject<USpringArmComponent>(TEXT("ThirdPerson"));
    Arm->SetupAttachment(RootComponent);
    Arm->TargetArmLength=220.f;
    Arm->SocketOffset=FVector(0,40,30);
    Arm->bUsePawnControlRotation=true;
    Arm->bEnableCameraLag=false;
    Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(Arm,USpringArmComponent::SocketName);
    Camera->SetFieldOfView(70.f);
    static ConstructorHelpers::FObjectFinder<USkeletalMesh> Model(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
    GetMesh()->SetSkeletalMesh(Model.Object);
    GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-90),FRotator(0,-90,0));
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    static ConstructorHelpers::FObjectFinder<UAnimationAsset> Idle(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle"));
    if (Idle.Succeeded())
    {
        GetMesh()->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        GetMesh()->SetAnimation(Idle.Object);
        GetMesh()->bPauseAnims=false;
    }
}

void AHoeEtP1Pawn::BeginPlay()
{
    Super::BeginPlay();
    Began=FPlatformTime::Seconds();
    StageStarted=Began;
    Lab=AHoeEtP1Lab::Find(GetWorld());
    if (Lab)
    {
        AddTickPrerequisiteActor(Lab);
        GetCharacterMovement()->AddTickPrerequisiteActor(Lab);
        Arm->AddTickPrerequisiteComponent(GetCharacterMovement());
    }
    if (CanRunAudit())
    {
        Scenario=Arg(TEXT("ETP1Audit="));
        bCapture=Flag(TEXT("ETP1Showcase"));
        bMovie=bCapture && Flag(TEXT("ETP1Movie"));
        bWalkFilm=Flag(TEXT("ETP1WalkFilm"));
        if (Flag(TEXT("ETP1Perf"))) Scenario=TEXT("Perf");
    }
    if (bCapture && IsLocallyControlled()) Scenario.Reset();
}

void AHoeEtP1Pawn::BaseChange()
{
    Super::BaseChange();
    if (AActor* Old=PreviousBase.Get()) GetCharacterMovement()->RemoveTickPrerequisiteActor(Old);
    AActor* Base=GetMovementBaseActor(this);
    PreviousBase=Base;
    if (Base && (Base->IsA<AHoeEtP1Frame>() || Base->IsA<AHoeEtP1Bridge>())) GetCharacterMovement()->AddTickPrerequisiteActor(Base);
}

void AHoeEtP1Pawn::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindAxisKey(EKeys::MouseX,this,&AHoeEtP1Pawn::LookYaw);
    Input->BindAxisKey(EKeys::MouseY,this,&AHoeEtP1Pawn::LookPitch);
    Input->BindKey(EKeys::E,IE_Pressed,this,&AHoeEtP1Pawn::Interact);
}

void AHoeEtP1Pawn::LookYaw(float Value) { AddControllerYawInput(Value*.55f); }
void AHoeEtP1Pawn::LookPitch(float Value) { AddControllerPitchInput(-Value*.48f); }
void AHoeEtP1Pawn::Forward(float Value) { if (Controller && Value!=0.f) AddMovementInput(FRotator(0,Controller->GetControlRotation().Yaw,0).Vector(),Value); }
void AHoeEtP1Pawn::Right(float Value) { if (Controller && Value!=0.f) AddMovementInput(FRotator(0,Controller->GetControlRotation().Yaw+90,0).Vector(),Value); }

AHoeEtP1Door* AHoeEtP1Pawn::NearbyDoor() const
{
    if (!Lab) return nullptr;
    AHoeEtP1Door* Best=nullptr;
    double Score=255.;
    for (auto& Gate : Lab->Doors)
    {
        if (!Gate) continue;
        const FVector Change=Gate->GetActorLocation()+FVector(0,0,90)-GetActorLocation();
        const double Range=Change.Size();
        const double Dot=FVector::DotProduct(GetActorForwardVector(),Change.GetSafeNormal());
        const double Cost=Range+(Dot<-.1?120.:0.);
        if (Cost<Score) { Score=Cost; Best=Gate; }
    }
    return Best;
}

void AHoeEtP1Pawn::Interact()
{
    if (auto* Door=NearbyDoor()) ServerUseDoor(Door);
}

void AHoeEtP1Pawn::ServerUseDoor_Implementation(AHoeEtP1Door* Door)
{
    if (Door && Lab && Lab->Doors.Contains(Door)) Door->TryUse(*this,*Lab);
}

FName AHoeEtP1Pawn::AuditName() const
{
    if (const auto* S=GetPlayerState()) return FName(*S->GetPlayerName());
    return FName(*GetName());
}

void AHoeEtP1Pawn::ServerPoseSample_Implementation(FVector_NetQuantize100 P, int32 BaseCode, float ClientSpeed)
{
    if (!CanRunAudit() || !Flag(TEXT("ETP1AuditServer")) || !Lab || BaseCode<0 || BaseCode>4) return;
    const AActor* Base=GetMovementBaseActor(this);
    if (!Base || Lab->IdentifyBase(Base)!=BaseCode || ClientSpeed>630.f) return;
    const FVector ServerP=Base->GetActorTransform().InverseTransformPosition(GetActorLocation());
    if (LocalNetErrorCm.Num()<3500) LocalNetErrorCm.Add(FVector::Dist(ServerP,P));
}

bool AHoeEtP1Pawn::GoTo(int32 FrameId, const FVector& Foot, float Delta, double Radius)
{
    if (!Lab || !Controller) return false;
    const FVector Target=(FrameId<0?Foot:Lab->PosOn(FrameId,Foot))+FVector(0,0,EyeFootCm);
    const FVector Offset=Target-GetActorLocation();
    if (Offset.Size2D()<=Radius && FMath::Abs(Offset.Z)<54.) return true;
    const FVector Dir=Offset.GetSafeNormal2D();
    if (!Dir.IsNearlyZero())
    {
        const FRotator Facing(-12,Dir.Rotation().Yaw,0);
        Controller->SetControlRotation(FMath::RInterpTo(Controller->GetControlRotation(),Facing,Delta,10));
        AddMovementInput(Dir,FMath::Clamp(Offset.Size2D()/170.,.30,1.));
    }
    return false;
}

void AHoeEtP1Pawn::RunAudit(float Dt)
{
    if (!Lab || Scenario.IsEmpty() || bEnded) return;
    const double Now=FPlatformTime::Seconds();
    if (Scenario==TEXT("Perf") && FinishedAt<=0. && Now-Began>38.) { bAuditPass=true; FinishedAt=Now; }
    if (Scenario==TEXT("Perf") && FinishedAt<=0.) return;
    if (FinishedAt>0.)
    {
        if (Now-FinishedAt>1.1) { Report(); bEnded=true; FPlatformMisc::RequestExit(false); }
        return;
    }
    if (Now-Began>119.)
    {
        UE_LOG(LogEtP1,Error,TEXT("[ET-P1] timeout %s stage=%d loc=%s base=%d"),*Scenario,Step,*GetActorLocation().ToCompactString(),LastBase);
        Report(); bEnded=true; FPlatformMisc::RequestExit(false);
        return;
    }
    bool bNext=false;
    const bool bDock=Scenario.Equals(TEXT("Dock"),ESearchCase::IgnoreCase);
    if (Scenario.Equals(TEXT("Evac"),ESearchCase::IgnoreCase))
    {
        switch (Step)
        {
        case 0: bNext=GoTo(0,FVector(-1156,55,L1),Dt,41.); break;
        case 1: bNext=GoTo(0,FVector(-1156,-785,L1),Dt,40.); break;
        case 2: bNext=GoTo(0,FVector(-263,-785,L0),Dt,52.); break;
        case 3: bNext=GoTo(0,FVector(-148,-728,L0),Dt); break;
        case 4: bNext=GoTo(0,FVector(-148,0,L0),Dt); break;
        default: bAuditPass=(VisitedDeckBits&3)==3 && LastBase==0; FinishedAt=Now; break;
        }
    }
    else if (bDock && Step<8)
    {
        if (Now-StageStarted>1.0 && (Step==1 || Step==2 || Step==4 || Step==5))
        {
            // At the same position a real player presses E. Never bypass the door handshake.
            if (auto* Door=NearbyDoor(); Door && !Door->IsOpen()) ServerUseDoor(Door);
        }
        switch (Step)
        {
        case 0: bNext=GoTo(-1,FVector(DockX,-1600,L0),Dt); break;
        case 1: bNext=GoTo(-1,FVector(DockX,-1250,L0),Dt,32.); break;
        case 2: bNext=GoTo(0,FVector(250,-830,L0),Dt,38.); break;
        case 3: bNext=GoTo(0,FVector(250,-530,L0),Dt); if (!bNext) if (auto* Door=NearbyDoor(); Door && !Door->IsOpen()) ServerUseDoor(Door); break;
        case 4: bNext=GoTo(-1,FVector(DockX,-1680,L0),Dt); break;
        case 5: bNext=GoTo(0,FVector(250,-520,L0),Dt); break;
        case 6: bNext=GoTo(0,FVector(250,-75,L0),Dt); break;
        case 7: bNext=Lab->Bend()>5. && Lab->Speed()>600.; break;
        }
    }
    else if (bDock)
    {
        switch (Step)
        {
        case 8: bNext=GoTo(1,FVector(510,-75,L0),Dt); break;
        case 9: bNext=GoTo(0,FVector(350,-75,L0),Dt); break;
        default: bAuditPass=DockTicks>2 && Crossings>=2 && CurveTicks>2; FinishedAt=Now; break;
        }
    }
    else
    {
        switch (Step)
        {
        case 0: bNext=Lab->Bend()>5. && Lab->Speed()>600.; break;
        case 1: bNext=GoTo(1,FVector(535,85,L1),Dt); break;
        case 2: bNext=GoTo(0,FVector(450,85,L1),Dt); break;
        case 3: bNext=GoTo(0,FVector(130,90,L1),Dt); break;
        case 4: bNext=GoTo(0,FVector(125,535,L1),Dt,40.); break;
        case 5: bNext=GoTo(0,FVector(-980,535,L2),Dt,44.); break;
        case 6: bNext=GoTo(0,FVector(-975,828,L2),Dt); break;
        case 7: bNext=GoTo(0,FVector(-893,828,L2),Dt,40.); break;
        case 8: bNext=GoTo(0,FVector(125,828,L3),Dt,44.); break;
        case 9: bNext=GoTo(0,FVector(130,530,L3),Dt); break;
        default: bAuditPass=Crossings>=2 && CurveTicks>2 && (VisitedDeckBits&14)==14; FinishedAt=Now; break;
        }
    }
    if (bNext)
    {
        ++Step; MaxStep=FMath::Max(MaxStep,Step); StageStarted=Now;
        UE_LOG(LogEtP1,Display,TEXT("[ET-P1] %s stage=%d bend=%.2f base=%d"),*Scenario,Step,Lab->Bend(),LastBase);
    }
}

void AHoeEtP1Pawn::Sample(float Dt)
{
    if (!Lab || !CanRunAudit() || Arg(TEXT("ETP1Run=")).IsEmpty()) return;
    const AActor* Base=GetMovementBaseActor(this);
    const int32 Code=Lab->IdentifyBase(Base);
    if (Code!=LastBase)
    {
        UE_LOG(LogEtP1,Display,TEXT("[ET-P1] base player=%s side=%d base=%d bend=%.2f speed=%.1f"),
            *AuditName().ToString(),HasAuthority(),Code,Lab->Bend(),Lab->Speed());
        if (Code==0 || Code==1)
        {
            if (LastSection>=0 && LastSection!=Code && (LastBase==2 || LastBase==3 || LastBase==-1)) ++Crossings;
            LastSection=Code;
        }
        LastBase=Code;
    }
    if (Code==2 || Code==3)
    {
        ++LinkTicks;
        if (Lab->Bend()>5. && Lab->Speed()>600.) ++CurveTicks;
    }
    if (Code==4) ++DockTicks;
    if (Code==-1 && Lab->Speed()>600.) ++UnbasedMovingTicks;
    LowestZ=FMath::Min(LowestZ,FMath::RoundToInt(GetActorLocation().Z));
    if (Base && (Code==0 || Code==1))
    {
        const double H=Base->GetActorTransform().InverseTransformPosition(GetActorLocation()).Z-EyeFootCm;
        for (int i=0;i<4;++i) if (FMath::Abs(H-Decks[i])<32.) VisitedDeckBits|=1<<i;
    }
    if (IsLocallyControlled() && FPlatformTime::Seconds()-Began>7. && FrameMs.Num()<4000 && !bCapture) FrameMs.Add(Dt*1000.);
    const double Now=FPlatformTime::Seconds();
    if (IsLocallyControlled() && bHaveUnit && Now-Began>12. && GpuMs.Num()<2400 && GEngine && GEngine->GameViewport)
        if (const auto* Unit=GEngine->GameViewport->GetStatUnitData(); Unit && Unit->RawGPUFrameTime[0]>0.f)
        {
            GameThreadMs.Add(Unit->RawGameThreadTime);
            GpuMs.Add(Unit->RawGPUFrameTime[0]);
            // Stat Unit does not populate per-process GPU memory on every RHI.
        }
    if (IsLocallyControlled() && !HasAuthority() && Base && Code>=0 && Code<=4 && Now>NextNet)
    {
        NextNet=Now+.24;
        ServerPoseSample(Base->GetActorTransform().InverseTransformPosition(GetActorLocation()),Code,GetVelocity().Size2D());
    }
}

void AHoeEtP1Pawn::LookForShot(int32 FrameId, const FVector& Eye, const FVector& Focus)
{
    if (!Lab || !Controller) return;
    auto* PC=Cast<APlayerController>(Controller);
    if (!PC) return;
    if (!AuditCamera)
    {
        AuditCamera=GetWorld()->SpawnActor<ACameraActor>();
        if (!AuditCamera) return;
        AuditCamera->GetCameraComponent()->SetFieldOfView(73.f);
        AuditCamera->GetCameraComponent()->bConstrainAspectRatio=false;
        PC->SetViewTarget(AuditCamera);
    }
    const FVector E=Lab->PosOn(FrameId,Eye), F=Lab->PosOn(FrameId,Focus);
    AuditCamera->SetActorLocationAndRotation(E,(F-E).Rotation());
}

void AHoeEtP1Pawn::UpdateCapture()
{
    if (!bCapture || !Lab || !GEngine || !GEngine->GameViewport || !GEngine->GameViewport->Viewport || bEnded) return;
    struct FView { int32 Frame; FVector Eye, Focus; const TCHAR* File; };
    const FView Views[]={
        {0, FVector(-2550,-5500,3650),FVector(-1240,20,1030),TEXT("01_exterior_two_frames")},
        {0, FVector(800,-155,867),FVector(-1100,15,848),TEXT("02_hospital_main_gallery")},
        {0, FVector(-320,-856,1405),FVector(335,-568,1305),TEXT("03_hospital_ward")},
        {1, FVector(950,5,980),FVector(-1120,0,1320),TEXT("04_civic_atrium")},
        {1, FVector(-585,665,1740),FVector(480,-570,1210),TEXT("05_upper_civic_balcony")},
        {0, FVector(-580,-270,840),FVector(-2250,15,864),TEXT("06_gangway_on_curve")}
    };
    const double Age=GetWorld()->GetTimeSeconds();
    const double At=Age-2.;
    if (At<0.) return;
    if (At>=25.)
    {
        Report(); bEnded=true; FPlatformMisc::RequestExit(false); return;
    }
    const int32 Cut=FMath::Min<int32>(UE_ARRAY_COUNT(Views)-1,FMath::FloorToInt(At/4.));
    const FView& V=Views[Cut];
    LookForShot(V.Frame,V.Eye,V.Focus);
    if (FScreenshotRequest::IsScreenshotRequested()) return;
    const FString Dir=EvidenceDir();
    if (LastPhoto!=Cut && FMath::Fmod(At,4.)>1.5)
    {
        LastPhoto=Cut;
        FScreenshotRequest::RequestScreenshot(Dir/(FString(V.File)+TEXT(".png")),false,false);
    }
    else if (bMovie && At>=NextShot)
    {
        NextShot=At+1./15.;
        IFileManager::Get().MakeDirectory(*(Dir/TEXT("frames")),true);
        FScreenshotRequest::RequestScreenshot(Dir/TEXT("frames")/FString::Printf(TEXT("frame_%04d.png"),MovieFrame++),false,false);
    }
}

void AHoeEtP1Pawn::RecordWalk()
{
    if (Step<1 || Step>3 || bEnded || !GEngine || !GEngine->GameViewport || FScreenshotRequest::IsScreenshotRequested()) return;
    const double At=GetWorld()->GetTimeSeconds();
    if (At+1e-5<NextShot) return;
    NextShot=At+1./15.;
    const FString Dir=EvidenceDir()/TEXT("frames");
    IFileManager::Get().MakeDirectory(*Dir,true);
    FScreenshotRequest::RequestScreenshot(Dir/FString::Printf(TEXT("frame_%04d.png"),MovieFrame++),false,false);
}

void AHoeEtP1Pawn::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!Lab) { Lab=AHoeEtP1Lab::Find(GetWorld()); if (Lab) GetCharacterMovement()->AddTickPrerequisiteActor(Lab); }
    Sample(Dt);
    if (!IsLocallyControlled()) return;
    if (bCapture) { UpdateCapture(); return; }
    if (!Scenario.IsEmpty())
    {
        if (Scenario==TEXT("Perf") && !bHaveUnit)
        {
            if (auto* PC=Cast<APlayerController>(Controller)) { PC->ConsoleCommand(TEXT("stat unit"),false); bHaveUnit=true; }
        }
        RunAudit(Dt);
        if (bWalkFilm) RecordWalk();
        return;
    }
    auto* PC=Cast<APlayerController>(Controller);
    if (!PC) return;
    const auto Down=[&](FKey K){return PC->IsInputKeyDown(K)?1.f:0.f;};
    Forward(Down(EKeys::W)-Down(EKeys::S)); Right(Down(EKeys::D)-Down(EKeys::A));
    if (PC->WasInputKeyJustPressed(EKeys::SpaceBar)) Jump();
    if (PC->WasInputKeyJustReleased(EKeys::SpaceBar)) StopJumping();
}

FString AHoeEtP1Pawn::Hint() const
{
    if (const auto* D=NearbyDoor())
        return D->bOuterDockDoor && Lab && !Lab->CanOpenOuter()?TEXT("P1 locked: berth not ready"):
            FString::Printf(TEXT("E : %s %s"),D->IsOpen()?TEXT("close"):TEXT("open"),*D->DoorId.ToString());
    return TEXT("WASD  Walk     Mouse  Look     Space  Jump     E  Doors");
}

void AHoeEtP1Pawn::Report() const
{
    const auto O=MakeShared<FJsonObject>();
    O->SetStringField(TEXT("player"),AuditName().ToString());
    O->SetStringField(TEXT("scenario"),Scenario);
    O->SetBoolField(TEXT("authority"),HasAuthority());
    O->SetBoolField(TEXT("local"),IsLocallyControlled());
    O->SetBoolField(TEXT("audit_pass"),bAuditPass);
    O->SetNumberField(TEXT("stage"),MaxStep);
    O->SetNumberField(TEXT("base"),LastBase);
    const AActor* Base = GetMovementBaseActor(this);
    const FVector Loc = Base ? Base->GetActorTransform().InverseTransformPosition(GetActorLocation()) : GetActorLocation();
    O->SetStringField(TEXT("last_position_cm_relative_to_base_if_any"),Loc.ToCompactString());
    O->SetNumberField(TEXT("crossings"),Crossings);
    O->SetNumberField(TEXT("bridge_frames"),LinkTicks);
    O->SetNumberField(TEXT("curve_bridge_frames"),CurveTicks);
    O->SetNumberField(TEXT("berth_bridge_frames"),DockTicks);
    O->SetNumberField(TEXT("visited_deck_bits"),VisitedDeckBits);
    O->SetNumberField(TEXT("unbased_moving_frames"),UnbasedMovingTicks);
    O->SetNumberField(TEXT("min_capsule_z_cm"),LowestZ);
    O->SetNumberField(TEXT("network_samples"),LocalNetErrorCm.Num());
    O->SetNumberField(TEXT("moving_base_residual_p95_cm_including_latency"),Pct(LocalNetErrorCm,.95));
    O->SetNumberField(TEXT("player_frame_p95_ms"),Pct(FrameMs,.95));
    O->SetNumberField(TEXT("captured_movie_frames"),MovieFrame);
    O->SetNumberField(TEXT("unit_samples"),GpuMs.Num());
    O->SetNumberField(TEXT("game_thread_p95_ms"),Pct(GameThreadMs,.95));
    O->SetNumberField(TEXT("gpu_frame_p95_ms"),Pct(GpuMs,.95));
    if(GetPlayerState()) O->SetNumberField(TEXT("ping_ms"),GetPlayerState()->GetPingInMilliseconds());
    SaveEvidence(FString::Printf(TEXT("pawn_%s_%s_%s"),*SafeTag(Arg(TEXT("ETP1Peer="))),*AuditName().ToString(),HasAuthority()?TEXT("authority"):TEXT("client")),O);
}

void AHoeEtP1Pawn::EndPlay(const EEndPlayReason::Type Reason)
{
    if (CanRunAudit() && !Arg(TEXT("ETP1Run=")).IsEmpty()) Report();
    Super::EndPlay(Reason);
}

void AHoeEtP1Hud::DrawHUD()
{
    Super::DrawHUD();
    const auto* P=Cast<AHoeEtP1Pawn>(GetOwningPawn());
    if (!P || !P->GetWorld() || Flag(TEXT("ETP1Showcase"))) return;
    auto* L=AHoeEtP1Lab::Find(P->GetWorld());
    if (!L) return;
    const FLinearColor White(0.90f,0.89f,0.80f), Gold(0.94f,.75f,.49f);
    DrawRect(FLinearColor(0.014f,0.025f,0.027f,.83f),22,21,448,84);
    DrawText(TEXT("HOE  /  ET-P1  /  HOSPITAL + CIVIC HALL"),Gold,35,30,nullptr,1.10f,false);
    DrawText(FString::Printf(TEXT("%s    %.1f km/h    Joint %.1f deg"),L->IsDocked()?TEXT("BERTH"):TEXT("RUNNING"),L->Speed()*.036,L->Bend()),White,35,56);
    DrawText(P->Hint(),White,35,81,nullptr,.86f,false);
}

AHoeEtP1GameMode::AHoeEtP1GameMode()
{
    DefaultPawnClass=AHoeEtP1Pawn::StaticClass();
    HUDClass=AHoeEtP1Hud::StaticClass();
    bStartPlayersAsSpectators=false;
}

FString AHoeEtP1GameMode::InitNewPlayer(APlayerController* Player, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal)
{
    if (Player && CanRunAudit() && Flag(TEXT("ETP1AuditServer")) && UGameplayStatics::ParseOption(Options,TEXT("ETP1Role"))==TEXT("Dock"))
        Player->Tags.AddUnique(TEXT("EtP1SpawnAtBerth"));
    return Super::InitNewPlayer(Player,UniqueId,Options,Portal);
}

AActor* AHoeEtP1GameMode::ChoosePlayerStart_Implementation(AController* Player)
{
    const bool bDock=Player && Player->ActorHasTag(TEXT("EtP1SpawnAtBerth"));
    const FName Wanted=bDock?TEXT("ETP1_Dock"):TEXT("ETP1_Hospital");
    for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It) if (It->PlayerStartTag==Wanted) return *It;
    return Super::ChoosePlayerStart_Implementation(Player);
}
