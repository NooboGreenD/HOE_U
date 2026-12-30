#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERailRouteNetwork.h"
#include "HOERailTurntablePrototype.generated.h"
class AHOERailVehiclePrototype;
class UStaticMeshComponent;
class UBoxComponent;
class ACharacter;

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOETurntablePose
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float AngleDegrees=0.f;
    // 0=seated pin/down stop, 1=retracted pin/raised stop.
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float UnlockAlpha=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float BarrierAlpha=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float SelectorIndex=0.f;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOETurntableState
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") int32 CommittedIndex=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") int32 TargetIndex=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bMoving=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bFault=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float CommittedAngleDegrees=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float StartAngleDegrees=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float TargetAngleDegrees=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") double StartSeconds=0.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float SecureSeconds=1.5f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float TurnSeconds=4.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") float LockSeconds=1.5f;
    bool Begin(int32 Index,double Now,float Secure,float SecondsPerQuarter,float Lock);
    FHOETurntablePose PoseAt(double Now)const;
    bool IsComplete(double Now)const;
    bool Commit(double Now);
};

UENUM(BlueprintType)
enum class EHOETurntablePart : uint8
{
    LockPin, Barrier, Roller, Drive, Indicator, Selector, Flag
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOETurntablePartPose
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") EHOETurntablePart Function=EHOETurntablePart::LockPin;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FVector RestLocation=FVector::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FVector ActiveLocation=FVector::ZeroVector;
    // Delta from the authored rest orientation, all axes in attachment-parent space.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FVector Axis=FVector::UpVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") float RotationFactor=0.f;
};

/** Authored four-index deck; one stationary, uncoupled locomotive only.
 * All route and drive mutations remain on authority. Player interaction/UI and full consist are later layers.
 */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERailTurntablePrototype : public AActor
{
    GENERATED_BODY()
public:
    AHOERailTurntablePrototype();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") TObjectPtr<AHOERailRouteNetwork> RouteNetwork;
    // Indices 0:+X, 1:-Y, 2:-X, 3:+Y in actor space.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") TArray<FName> PortNodes;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") TArray<FName> ApproachSegments;
    // Two canonical deck segments: 2->0 and 3->1.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") TArray<FName> DeckSegments;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="1")) float PortRadiusCm=323.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="1")) float UsableHalfLengthCm=280.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") float RailHeadCm=15.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="0",ClampMax="3")) int32 InitialIndex=0;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="0.5",ClampMax="10")) float SecureDuration=1.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="0.5",ClampMax="30")) float SecondsPerQuarter=4.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="0.5",ClampMax="10")) float LockDuration=1.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Authoring",meta=(ClampMin="0",ClampMax="3")) int32 PreviewIndex=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> Fixed;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> Deck;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> CircularWings;
    UFUNCTION(BlueprintPure,Category="HOE|Rail") bool HasWalkableDisk()const;
    // Stable order: lock1..4, barrier1..2, roller1..4, drive, indicator, selector, flag.
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TArray<TObjectPtr<UStaticMeshComponent>> PartComponents;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") TArray<FHOETurntablePartPose> PartPoses;
    UPROPERTY(ReplicatedUsing=OnRep_State,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") FHOETurntableState State;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") FHOETurntablePose VisualPose;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") bool bBindingReady=false;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Rail") bool RequestIndex(int32 Index);
    UFUNCTION(BlueprintPure,Category="HOE|Rail") FVector GetConsoleWorldPosition()const;
    UFUNCTION(BlueprintPure,Category="HOE|Rail") bool CanUseConsole(ACharacter* Player)const;
    UFUNCTION(BlueprintPure,Category="HOE|Rail") TArray<float> GetPortAngles()const;
    UFUNCTION(BlueprintPure,Category="HOE|Rail") FName GetIndexBlockReason(int32 Index)const;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Rail") bool RequestPlayerIndex(ACharacter* Player,int32 Index);
    static AHOERailTurntablePrototype* FindNearbyConsole(ACharacter* Player);
    UFUNCTION(BlueprintCallable,Category="HOE|Authoring",CallInEditor) void RefreshPreview();
    UFUNCTION(BlueprintPure,Category="HOE|Rail") bool ValidateBinding(FString& Error)const;
    virtual void Tick(float DeltaSeconds) override;
    virtual void OnConstruction(const FTransform& Transform)override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const override;
protected:
    virtual void BeginPlay()override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason)override;
private:
    UFUNCTION() void OnRep_State();
    void ApplyPose(const FHOETurntablePose& Pose);
    void ConfigureWalkCollision();
    UPROPERTY() TArray<TObjectPtr<UBoxComponent>> WalkGuards;
    FTransform DeckWorld(float Angle)const;
    bool TryInitialize();
    FName CheckIndexRequest(int32 Index,AHOERailVehiclePrototype*& Candidate)const;
    void Fault();
    TWeakObjectPtr<AHOERailVehiclePrototype> HeldVehicle;
    FTransform HeldRelative=FTransform::Identity;
    FHOERailCursor ExitCursor;
    bool bHadVehicle=false;
};