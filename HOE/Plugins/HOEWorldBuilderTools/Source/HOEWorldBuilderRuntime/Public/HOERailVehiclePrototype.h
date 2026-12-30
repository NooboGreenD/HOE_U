#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERailRouteNetwork.h"
#include "HOERailWagonPrototype.h"
#include "HOERailVehiclePrototype.generated.h"
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class ACharacter;
class USoundBase;
class UPointLightComponent;
class UPrimitiveComponent;
class UBoxComponent;
class UStaticMesh;


USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailDriveSettings
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail",meta=(ClampMin="1")) float MaxSpeedCmS=600.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail",meta=(ClampMin="1")) float AccelerationCmS2=80.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail",meta=(ClampMin="1")) float BrakeCmS2=180.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail",meta=(ClampMin="1")) float CoastCmS2=30.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail",meta=(ClampMin="0")) float EndpointClearanceCm=230.f;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailMotionState
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FHOERailCursor Cursor;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float SpeedCmS=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") double SignedTravelCm=0.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float Power=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bReverse=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bReady=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") EHOERailAdvanceResult LastResult=EHOERailAdvanceResult::Advanced;
    // Rigid transfer on an indexed deck; wheel travel remains unchanged while held.
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bTurntableHeld=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FTransform HeldTransform=FTransform::Identity;
    /** One small simulation step. Throttle sign is direction relative to vehicle, not spline orientation. */
    void Step(const FHOERailGraphData& Graph,const TArray<FHOERailSwitchState>& Switches,const FHOERailDriveSettings& Config,float Throttle,bool bBrake,float Dt,const TArray<FHOERailGateState>& Gates={});
    FTransform VehicleTransform(const FHOERailGraphData& Graph) const;
    double WheelAngleRadians(float RadiusCm) const;
};

/** Route-space locomotive with optional narrow-gauge driver seat; authored consist remains a prototype.
 * Authority advances route state, clients display replicated motion and driver snapshots.
 */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERailVehiclePrototype : public AActor
{
    GENERATED_BODY()
public:
    AHOERailVehiclePrototype();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> Visual;
    // Optional rigid preview pieces; body remains Visual. All child pivots are in body local space.
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> WheelFront;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> WheelRear;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> RodLeft;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> RodRight;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> Vein;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig",meta=(ClampMin="1")) float WheelRadiusCm=47.9f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig",meta=(ClampMin="0")) float CrankRadiusCm=17.4f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector FrontAxlePivot=FVector(-107.1,0,47.9);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector RearAxlePivot=FVector(39,0,47.9);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector LeftRodPivot=FVector(-89.7,69.3,47.9);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector RightRodPivot=FVector(-89.7,-69.3,47.9);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector VeinPivot=FVector(15.4,66.6,130);
    UPROPERTY(EditAnywhere,ReplicatedUsing=OnRep_Motion,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<AHOERailRouteNetwork> RouteNetwork;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") FHOERailCursor InitialCursor;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") FHOERailDriveSettings DriveSettings;
    // Explicit family assignment; old maps retain the narrow default.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") bool bStandardGaugeVehicle=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") float StandardGaugeCm=143.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") float StandardAxleLoadTonnes=16.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") float VisualYawOffset=180.f;
    // Conservative single-vehicle junction clearance, not yet whole consist occupancy.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="300")) float JunctionClearanceCm=350.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail|Testing",meta=(ClampMin="-1",ClampMax="1")) float InitialTestThrottle=0.f;
    // Authored, fixed-order consist for prototype testing. Runtime player coupling is separate.
    UPROPERTY(EditAnywhere,Replicated,BlueprintReadOnly,Category="HOE|Consist") TArray<TObjectPtr<AHOERailWagonPrototype>> ConsistWagons;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Consist",meta=(ClampMin="1")) float RearCouplerOffsetCm=215.9f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Consist",meta=(ClampMin="20",ClampMax="100")) float CouplerPinGapCm=30.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Consist") bool bConsistReady=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Consist") float TailClearanceCm=230.f;
    UPROPERTY(ReplicatedUsing=OnRep_Motion,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") FHOERailMotionState Motion;
    /** Opt in per locomotive; existing test/preview and Eternal Train actors are unaffected. */
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="HOE|Driver") bool bPlayerDriveEnabled=false;
    // R479 visual-local: the model faces -X; +Y is the open entry, not the closed window side.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Driver") FVector DriverSeatCenter=FVector(128,-18,151);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Driver") FVector DriverEntry=FVector(140,155,75);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Driver") TArray<float> DriverSpeedStepsKmh={5.f,15.f,30.f,45.f};
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Driver",meta=(ClampMin="1")) float DriverAccelerationCmS2=100.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Driver",meta=(ClampMin="1")) float DriverBrakeCmS2=220.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Driver") TObjectPtr<USoundBase> DriverWhistleSound;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Driver") TObjectPtr<UStaticMeshComponent> DriverLanternMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Driver") TObjectPtr<UPointLightComponent> DriverLanternLight;
    UPROPERTY(ReplicatedUsing=OnRep_Driver,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Driver") TObjectPtr<ACharacter> Driver;
    UPROPERTY(Replicated,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Driver") int32 DriverNotch=0;
    UPROPERTY(ReplicatedUsing=OnRep_DriverLight,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Driver") bool bDriverLantern=false;
    UFUNCTION(BlueprintPure,Category="HOE|Driver") bool CanBoardDriver(ACharacter* Candidate)const;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Driver") bool RequestDriverBoard(ACharacter* Candidate);
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Driver") bool RequestDriverExit(ACharacter* Candidate);
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Driver") bool RequestDriverNotch(ACharacter* Candidate,int32 Delta);
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Driver") bool RequestDriverBrake(ACharacter* Candidate);
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Driver") bool RequestDriverWhistle(ACharacter* Candidate);
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Driver") virtual bool RequestDriverLantern(ACharacter* Candidate);
    void ForceDriverRelease(ACharacter* Candidate);
    UPROPERTY(Replicated,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Consist") TObjectPtr<AHOERailWagonPrototype> ShuntReadyWagon;
    UFUNCTION(BlueprintPure,Category="HOE|Consist") bool CanPlayerCouple(ACharacter* Player,AHOERailWagonPrototype* Wagon)const;
    UFUNCTION(BlueprintPure,Category="HOE|Consist") bool CanPlayerUncouple(ACharacter* Player,AHOERailWagonPrototype* Wagon)const;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Consist") bool RequestPlayerCouple(ACharacter* Player,AHOERailWagonPrototype* Wagon);
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Consist") bool RequestPlayerUncouple(ACharacter* Player,AHOERailWagonPrototype* Wagon);
    static bool FindCouplingTarget(ACharacter* Player,AHOERailVehiclePrototype*& Lead,AHOERailWagonPrototype*& Wagon,bool& bDetach);
    static AHOERailVehiclePrototype* FindDriverVehicle(const AActor* Character);
    static AHOERailVehiclePrototype* FindBoardingVehicle(ACharacter* Character);
    UFUNCTION(BlueprintCallable,Category="HOE|Driver") void ToggleDriverView(ACharacter* Candidate);
    UFUNCTION(BlueprintPure,Category="HOE|Driver") FVector GetDriverEntryWorld()const;
    FVector GetDriverCameraOffset()const{return bDriverOutsideView?FVector(0,115,145):FVector(0,0,66);}
    static bool IsValidDriverSteps(const TArray<float>& Steps);
    static int32 NextDriverNotch(int32 Current,int32 Delta,int32 Steps,float Speed,bool bReverse);
    static float DriverStepThrottle(int32 Notch,const TArray<float>& Steps);

    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Rail") bool SetDriveCommand(float Throttle,bool bBrake);
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const override;
    virtual void Tick(float DeltaSeconds) override;
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
private:
    friend class AHOERailTurntablePrototype;
    bool BeginTurntableHold();
    void UpdateTurntableHold(const FTransform& Transform);
    bool FinishTurntableHold(const FHOERailCursor& NewCursor);
    UFUNCTION() void OnRep_Motion();
    void ApplyMotion();
    void RefreshOccupancy();
    bool InitializeConsist();
    bool ComputeConsist(const FHOERailMotionState& MotionState,TArray<FHOERailWagonPlacement>& Placements)const;
    bool ComputeCouplingPlan(AHOERailWagonPrototype* Wagon,float& Offset,float& Tail,FHOERailWagonPlacement& Placement,bool bAllowDriver=false)const;
    bool FindShuntTarget(AHOERailWagonPrototype*& Wagon,float& RemainingCm)const;
    void RefreshShuntReady();
    FVector TailCouplerWorld(const AHOERailWagonPrototype* Before=nullptr)const;
    bool CouplerPlayerNear(ACharacter* Player,const FVector& Point,const AHOERailWagonPrototype* Wagon)const;
    void ApplyConsist(const TArray<FHOERailWagonPlacement>& Placements);
    TArray<float> WagonOffsetsCm;
    TArray<double> WagonTravelOrigins;
    bool bConsistRouteFault=false;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> VeinMaterial;
    float DriveThrottle=0.f;
    bool bDriveBrake=false;
    TSet<FName> OccupiedNodes;
    UFUNCTION() void OnRep_Driver(ACharacter* Old);
    UFUNCTION() void OnRep_DriverLight();
    UFUNCTION(NetMulticast,Unreliable) void MulticastDriverWhistle();
    bool IsCurrentDriver(ACharacter* Candidate)const;
    bool FindDriverExit(ACharacter* Candidate,FVector& Position)const;
    void ApplyDriverSeat(ACharacter* Candidate);
    void RestoreDriverSeat(ACharacter* Candidate);
    void ApplyDriverCamera(ACharacter* Candidate);
    void UpdateDriverView();
    void ReleaseDriver(ACharacter* Candidate,const FVector* Exit);
    void TickDriverAuthority();
    FHOERailDriveSettings ActiveDriverSettings()const;
    bool DriverRouteBlocked(const FHOERailMotionState& Next,const TArray<FHOERailWagonPlacement>& Placements)const;
    bool WagonSnapBlocked(const AHOERailWagonPrototype* Wagon,const FHOERailWagonPlacement& Placement)const;
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> NarrowBodyCollision;
    void UpdateCouplingVisuals();
    UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> CouplingVisualParts;
    UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> NarrowCouplingRings;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> NarrowLinkMesh;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> StandardLinkEye;
    UPROPERTY(Transient) TObjectPtr<UStaticMesh> StandardLinkStem;
    bool bCouplingArtLoaded=false;
    TWeakObjectPtr<ACharacter> LocalSeatedCharacter;
    TMap<TWeakObjectPtr<UPrimitiveComponent>,bool> SavedOwnerNoSee;
    float SavedCapsuleRadius=35.f,SavedCapsuleHalf=90.f;
    FVector SavedMeshLocation=FVector::ZeroVector;
    uint8 SavedCapsuleCollision=0,SavedSmoothing=0;
    bool bSavedRotationYaw=true,bSavedMovementTick=true;
    bool bDriverOutsideView=false,bDriverCameraSaved=false,bSavedCameraCollision=true,bSavedCameraLag=false;
    float SavedCameraArm=220.f,SavedCameraFov=70.f;
    FVector SavedCameraOffset=FVector::ZeroVector;
    float LastShownDriverYaw=0.f;
    double NextDriverNotchTime=0.,NextDriverWhistleTime=0.;

};

