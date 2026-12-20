#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "HoeEtP1Lab.generated.h"

class ACameraActor;
class AHoeEtP1Lab;
class UCameraComponent;
class USceneComponent;
class USpringArmComponent;
class UStaticMeshComponent;

/** ET-P1 only. An authored load-bearing frame, independent of the legacy train. */
UCLASS()
class HOE_API AHoeEtP1Frame : public AActor
{
    GENERATED_BODY()
public:
    AHoeEtP1Frame();
    virtual void BeginPlay() override;
    void MoveFrame(const FTransform& Pose, const FVector& Velocity);
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 FrameId = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) double BodyHalfCm = 1210.;
};

/** The bridge deck is its own stable movement base; barrier meshes close on invalid articulation. */
UCLASS()
class HOE_API AHoeEtP1Bridge : public AActor
{
    GENERATED_BODY()
public:
    AHoeEtP1Bridge();
    void Align(const FVector& A, const FVector& B, bool bUsable, const FVector& Velocity);
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 BridgeId = 0; // 2=concourse, 3=service, 4=berth
    UPROPERTY(EditAnywhere, BlueprintReadOnly) double WidthCm = 390.;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Deck;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> SideLeft;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> SideRight;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> BarrierA;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> BarrierB;
};

UCLASS()
class HOE_API AHoeEtP1Door : public AActor
{
    GENERATED_BODY()
public:
    AHoeEtP1Door();
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    void Pose(float Dt, const AHoeEtP1Lab& Lab);
    bool TryUse(const APawn& Pawn, const AHoeEtP1Lab& Lab);
    void Close();
    bool IsOpen() const { return bOpen; }
    bool IsSealed() const { return !bOpen && Alpha <= 0.05f; }
    bool Occupied(const UWorld& World) const;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<AHoeEtP1Frame> Frame;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FVector FloorLocal = FVector::ZeroVector;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float LocalYaw = 0.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) float WidthCm = 240.f;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bOuterDockDoor = false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bInitiallyOpen = false;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FName DoorId;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> LeafA;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> LeafB;
protected:
    virtual void BeginPlay() override;
private:
    UPROPERTY(Replicated) bool bOpen = false;
    float Alpha = 0.f;
    double LastUseAt = -100.;
};

UCLASS()
class HOE_API AHoeEtP1Lab : public AActor
{
    GENERATED_BODY()
public:
    AHoeEtP1Lab();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    static constexpr double DockS = 19800.;
    static constexpr double PitchCm = 2750.;
    static constexpr double RadiusCm = 16000.;
    static constexpr double StraightCm = 24000.;
    static constexpr double SpeedCm = 900.;
    static FVector PathPoint(double S);
    static FTransform ChordPose(double S);
    UFUNCTION(BlueprintPure) static FTransform PreviewPose(double S) { return ChordPose(S); }
    UFUNCTION(BlueprintPure) static FVector PreviewRailPoint(double S) { return PathPoint(S); }
    static AHoeEtP1Lab* Find(const UWorld* World);
    bool IsDocked() const { return bDocked; }
    bool CanOpenOuter() const;
    bool IsBridgeUsable() const { return bLinkUsable; }
    double Speed() const { return CurrentSpeed; }
    double Bend() const { return CurrentYaw; }
    double Along() const { return CurrentS; }
    double Clock() const;
    int32 IdentifyBase(const AActor* Actor) const;
    FVector PosOn(int32 FrameId, const FVector& Local) const;
    double ElapsedSinceDeparture() const { return Clock() - DepartureAt; }
    void Report() const;

    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<AHoeEtP1Frame> Hospital;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<AHoeEtP1Frame> Plaza;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<AHoeEtP1Bridge> BridgeL0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<AHoeEtP1Bridge> BridgeL1;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TObjectPtr<AHoeEtP1Bridge> Berth;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<TObjectPtr<AHoeEtP1Door>> Doors;
private:
    UPROPERTY(Replicated) double DepartureAt = 0.;
    double CurrentS = DockS, CurrentSpeed = 0., CurrentYaw = 0.;
    double MaxYaw = 0., MaxPitch = 0., MinLinkCm = TNumericLimits<double>::Max(), MaxLinkCm = 0.;
    double StartedReal = 0., LastSample = 0.;
    int32 UnsafeTicks = 0;
    bool bDocked = true, bLinkUsable = false, bFixedStand = false, bTimedExit = false, bAuditArmed = false;
    TArray<double> MotionUs, BenchFrameMs;
};

UCLASS()
class HOE_API AHoeEtP1Pawn : public ACharacter
{
    GENERATED_BODY()
public:
    AHoeEtP1Pawn();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void BaseChange() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    FName AuditName() const;
    FString Hint() const;
    void Report() const;
private:
    void Forward(float Value);
    void Right(float Value);
    void LookYaw(float Value);
    void LookPitch(float Value);
    void Interact();
    UFUNCTION(Server, Reliable) void ServerUseDoor(AHoeEtP1Door* Door);
    UFUNCTION(Server, Unreliable) void ServerPoseSample(FVector_NetQuantize100 Position, int32 BaseCode, float SpeedCm);
    bool GoTo(int32 FrameId, const FVector& Foot, float Delta, double Radius = 75.);
    void RunAudit(float Dt);
    void UpdateCapture();
    void RecordWalk();
    void LookForShot(int32 FrameId, const FVector& Eye, const FVector& Focus);
    void Sample(float Dt);
    AHoeEtP1Door* NearbyDoor() const;
    UPROPERTY() TObjectPtr<USpringArmComponent> Arm;
    UPROPERTY() TObjectPtr<UCameraComponent> Camera;
    UPROPERTY() TObjectPtr<ACameraActor> AuditCamera;
    UPROPERTY() TObjectPtr<AHoeEtP1Lab> Lab;
    TWeakObjectPtr<AActor> PreviousBase;
    FString Scenario;
    double Began = 0., StageStarted = 0., FinishedAt = 0., NextNet = 0., NextShot = 0.;
    int32 Step = 0, LastBase = -9, LinkTicks = 0, CurveTicks = 0, DockTicks = 0, VisitedDeckBits = 0, MaxStep = 0;
    int32 StartSide = -1, LastSection = -1, Crossings = 0, UnbasedMovingTicks = 0, LowestZ = MAX_int32;
    int32 MovieFrame = 0, LastPhoto = -1;
    bool bCapture = false, bMovie = false, bWalkFilm = false, bHaveUnit = false, bAuditPass = false, bEnded = false;
    TArray<double> FrameMs, LocalNetErrorCm, GameThreadMs, GpuMs;
};

UCLASS()
class HOE_API AHoeEtP1Hud : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};

UCLASS()
class HOE_API AHoeEtP1GameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AHoeEtP1GameMode();
    virtual FString InitNewPlayer(APlayerController* Player, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
};
