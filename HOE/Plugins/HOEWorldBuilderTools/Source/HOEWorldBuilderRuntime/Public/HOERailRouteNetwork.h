#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERailRouteNetwork.generated.h"

class AHOEWorldSplineActor;
class AHOERailTurntablePrototype;

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailSample
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") float DistanceCm=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FVector Position=FVector::ZeroVector;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FRotator Rotation=FRotator::ZeroRotator;
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailSegment
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName Id;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName StartNode;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName EndNode;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") TArray<FHOERailSample> Samples;
    float Length() const { return Samples.IsEmpty()?0.f:Samples.Last().DistanceCm; }
    bool IsEndpoint(FName Node) const { return StartNode==Node || EndNode==Node; }
    FTransform Sample(float DistanceCm) const;
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailJunction
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName Node;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName Stem;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") TArray<FName> Branches;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName InitialBranch;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail", meta=(ClampMin="0")) float ProtectionDistanceCm=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") bool bRequiresActuator=false;
    // Only the measured standard authoring kit sets this marker; branch order [straight, diverging].
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") bool bStandardMeasuredTurnout=false;
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailSwitchState
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") FName Node;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") FName SelectedBranch;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") int32 OccupiedConsists=0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") bool bSwitchMoving=false;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") FName PendingBranch;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") double TransitionStartSeconds=0.;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") float TransitionDurationSeconds=0.f;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Rail") bool bActuatorUnavailable=false;
};

/** Two-edge rail connection controlled by a mechanical indexable deck; default closed. */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailGate
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FName Node;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail",meta=(ClampMin="0")) float ProtectionDistanceCm=100.f;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailGateState
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") FName Node;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="Rail") bool bBlocked=true;
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailCursor
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") FName SegmentId;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") float DistanceCm=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") bool bForward=true;
};

UENUM(BlueprintType)
enum class EHOERailAdvanceResult : uint8
{
    Advanced, EndOfTrack, SwitchBlocked, InvalidRoute, HopLimit
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailGraphData
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") TArray<FHOERailSegment> Segments;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rail") TArray<FHOERailJunction> Junctions;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") TArray<FHOERailGate> Gates;
    const FHOERailGate* FindGate(FName Node) const;
    void MakeInitialGateStates(TArray<FHOERailGateState>& States) const;
    const FHOERailSegment* FindSegment(FName Id) const;
    const FHOERailJunction* FindJunction(FName Node) const;
    bool Validate(FString& Error) const;
    /** Add one sampled segment without changing any existing nodes, segments, gates or turnout IDs. */
    bool TryAppendOpenSegment(FHOERailSegment Segment,FString& Error);
    /** Connect a small newly authored graph to free terminals and remap only its node names. */
    bool TryAttachGraph(const FHOERailGraphData& Other,TMap<FName,FName>& NodeRemap,FString& Error);
    void MakeInitialStates(TArray<FHOERailSwitchState>& States) const;
    bool TrySetSwitch(TArray<FHOERailSwitchState>& States,FName Node,FName Branch) const;
    bool TryBeginSwitchTransition(TArray<FHOERailSwitchState>& States,FName Node,FName Branch,double Now,float Duration) const;
    bool TryCompleteSwitchTransition(TArray<FHOERailSwitchState>& States,FName Node,double Now) const;
    EHOERailAdvanceResult Advance(const TArray<FHOERailSwitchState>& States,FHOERailCursor& Cursor,float TravelCm,float& ConsumedCm,const TArray<FHOERailGateState>& GateStates={}) const;
    FTransform Sample(const FHOERailCursor& Cursor) const;
};

/** Always-loaded, compact route data. No dependency on streamed geometry or ticking rails.
 *  Mutations are authority only; future player interaction must validate range/permissions in its owned controller.
 */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERailRouteNetwork : public AActor
{
    GENERATED_BODY()
public:
    AHOERailRouteNetwork();
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="HOE|Rail") FHOERailGraphData Graph;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") bool bStandardGauge=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") float StandardGaugeCm=143.5f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") float StandardAxleLoadTonnes=18.f;
    UPROPERTY(Replicated, VisibleAnywhere, BlueprintReadOnly, Category="HOE|Rail") TArray<FHOERailSwitchState> SwitchStates;
    UPROPERTY(Replicated,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TArray<FHOERailGateState> GateStates;
    UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category="HOE|Rail") bool SetSwitch(FName Node,FName Branch);
    UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category="HOE|Rail") bool SetJunctionOccupied(FName Node,FName ConsistId,bool bOccupied);
    UFUNCTION(BlueprintCallable, BlueprintPure, Category="HOE|Rail") bool ValidateGraph(FString& Error) const;
    UFUNCTION(BlueprintCallable, Category="HOE|Rail") EHOERailAdvanceResult AdvanceCursor(UPARAM(ref) FHOERailCursor& Cursor,float TravelCm,float& ConsumedCm) const;
    UFUNCTION(BlueprintPure, Category="HOE|Rail") FTransform SampleCursor(FHOERailCursor Cursor) const;
    UFUNCTION(BlueprintCallable, Category="HOE|Rail|Authoring") bool BakeSelectedSplines(const TArray<AHOEWorldSplineActor*>& Sources,float SampleStepCm,FString& Error);
    UFUNCTION(BlueprintCallable, Category="HOE|Rail|Authoring") bool AppendOpenSpline(AHOEWorldSplineActor* Source,float SampleStepCm,FString& Error);
    bool BeginSwitchTransition(FName Node,FName Branch,float Duration);
    void NotifyStandardActuatorLost(const class AHOEStandardRailTurnout* Turnout);
    double RailTimeSeconds() const;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
protected:
    virtual void BeginPlay() override;
private:
    friend class AHOERailTurntablePrototype;
    // Atomic port-mask change; only the claimed turntable can modify its four gates.
    bool SetTurntableGateMask(AActor* TurntableOwner,const TArray<FName>& Ports,int32 AlignedIndex,bool bLocked);
    void ReleaseTurntableGates(AActor* TurntableOwner);
    TMap<FName,TWeakObjectPtr<AActor>> GateOwners;
    TMap<FName,TSet<FName>> JunctionOccupancy;
};



