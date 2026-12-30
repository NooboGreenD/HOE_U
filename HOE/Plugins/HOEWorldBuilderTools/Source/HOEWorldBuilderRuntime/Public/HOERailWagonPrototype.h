#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERailRouteNetwork.h"
#include "HOERailWagonPrototype.generated.h"
class UStaticMeshComponent;
class UBoxComponent;
class AHOERailVehiclePrototype;
class ACharacter;

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailWagonPlacement
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FHOERailCursor Center;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FHOERailCursor FrontAxle;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FHOERailCursor RearAxle;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FTransform WorldPose=FTransform::Identity;
};

/** Route-space chord for two rigid axles. Backward traversal uses the same protected route graph. */
struct HOEWORLDBUILDERRUNTIME_API FHOERailConsistMath
{
    static bool Park(const FHOERailGraphData& Graph,const TArray<FHOERailSwitchState>& Switches,
        const TArray<FHOERailGateState>& Gates,const FHOERailCursor& Center,float FrontAxleCm,float RearAxleCm,FHOERailWagonPlacement& Out);
    static bool Place(const FHOERailGraphData& Graph,const TArray<FHOERailSwitchState>& Switches,
        const TArray<FHOERailGateState>& Gates,const FHOERailCursor& Lead,bool bLeadReverse,
        float CenterBehind,float FrontAxleCm,float RearAxleCm,FHOERailWagonPlacement& Out);
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailWagonState
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FHOERailWagonPlacement Placement;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") double SignedTravelCm=0.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bReady=false;
};

/** Authored rigid wagon follower with body collision and validated passenger access. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERailWagonPrototype : public AActor
{
    GENERATED_BODY()
public:
    AHOERailWagonPrototype();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> Visual;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> WheelFront;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> WheelRear;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> LinkFront;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> LinkRear;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> EntryBar1;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rig") TObjectPtr<UStaticMeshComponent> EntryBar2;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") float WheelRadiusCm=47.9f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") bool bStandardGaugeWagon=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") float StandardGaugeCm=143.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") float StandardAxleLoadTonnes=16.f;
    bool IsCompatibleNetwork(const AHOERailRouteNetwork* Network)const;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector FrontAxlePivot=FVector(-69.8,0,47.9);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector RearAxlePivot=FVector(69.8,0,47.9);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector FrontLinkPivot=FVector(-146.8,0,84.5);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector RearLinkPivot=FVector(146.8,0,84.5);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector EntryBar1Pivot=FVector::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FVector EntryBar2Pivot=FVector::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") float EntryBar1OpenDegrees=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") float EntryBar2OpenDegrees=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Authoring") bool bPreviewEntryOpen=false;
    UPROPERTY(ReplicatedUsing=OnRep_State,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") FHOERailWagonState State;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<AHOERailRouteNetwork> InitialParkedNetwork;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="HOE|Rail") FHOERailCursor InitialParkedCursor;
    UPROPERTY(Replicated,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<AHOERailRouteNetwork> ParkedNetwork;
    UPROPERTY(ReplicatedUsing=OnRep_Parked,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") bool bParked=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UBoxComponent> ParkedHull;

    // Passenger R479: two independent seats and one pair of entry bars. Standard
    // coaches override access actions for their own rigid hinged/sliding doors.
    UPROPERTY(ReplicatedUsing=OnRep_Entry,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Passenger") bool bEntryOpen=false;
    UPROPERTY(ReplicatedUsing=OnRep_PassengerSeats,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Passenger") TArray<TObjectPtr<ACharacter>> PassengerSeats;
    bool HasPassengerCabin()const;
    static AHOERailWagonPrototype* FindPassengerVehicle(const AActor* Character);
    static bool FindAccessTarget(ACharacter* Player,AHOERailWagonPrototype*& Wagon,uint8& Action);
    virtual bool FindAccessAction(ACharacter* Player,uint8& Action,FVector& Location)const;
    virtual FString AccessActionLabel(uint8 Action)const;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Passenger") virtual bool RequestAccessAction(ACharacter* Player,uint8 Action);
    virtual bool CanSecureForTravel()const;
    virtual void SecureForTravel();
    void ForcePassengerRelease(ACharacter* Player);
    virtual void Tick(float DeltaSeconds)override;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Authoring") void RefreshRig();
    UFUNCTION(BlueprintPure,Category="HOE|Rail") bool ValidateRig()const;
    virtual void OnConstruction(const FTransform& Transform)override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const override;
protected:
    bool IsStationaryForAccess()const;
    bool DoorMeshSweepClear(UStaticMeshComponent* Component,const FTransform& Open,const FTransform& Closed,const FTransform& Parent)const;
    virtual void BeginPlay()override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason)override;
private:
    friend class AHOERailVehiclePrototype;
    bool ParkFromConsist(AHOERailVehiclePrototype* Vehicle,AHOERailRouteNetwork* Network);
    void RefreshParkedOccupancy();
    void ClearParkedOccupancy();
    UFUNCTION() void OnRep_Parked();
    TSet<FName> ParkedNodes;
    bool Claim(AHOERailVehiclePrototype* Vehicle);
    void Release(AHOERailVehiclePrototype* Vehicle);
    void ApplyFollowerPose(const FHOERailWagonPlacement& Placement,double Travel);
    void ApplyVisuals(bool bOpen);
    UFUNCTION() void OnRep_State();
    TWeakObjectPtr<AHOERailVehiclePrototype> LeadVehicle;
    UFUNCTION() void OnRep_Entry();
    UFUNCTION() void OnRep_PassengerSeats();
    bool EntryClosureClear()const;
    bool FindPassengerExit(ACharacter* Player,FVector& Exit)const;
    void ApplyPassengerSeat(ACharacter* Player);
    void RestorePassengerSeat(ACharacter* Player);
    void ReleasePassenger(int32 Index,bool bForce);
    struct FPassengerLocalState
    {
        float Radius=35.f,Half=90.f;uint8 Collision=0,Smoothing=0;bool bYaw=true,bMovementTick=true;
        FVector MeshLocation=FVector::ZeroVector;
    };
    TMap<TWeakObjectPtr<ACharacter>,FPassengerLocalState> LocalPassengerStates;
};