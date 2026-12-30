#pragma once
#include "CoreMinimal.h"
#include "HOERailRouteNetwork.h"
#include "HOERailTurnoutVisual.h"
#include "HOEStandardRailTurnout.generated.h"
class UStaticMeshComponent;

/** Measured, level 1435-mm right-hand switch. Coordinates in centimetres, +X stem to exits, +Y diverge. */
struct FHOEStandardTurnoutGeometry
{
    static constexpr double RadiusCm=15000.;
    static constexpr double AngleDegrees=10.;
    static constexpr double HeadOffsetCm=28.;
    static constexpr double ProtectionCm=3500.;
    static HOEWORLDBUILDERRUNTIME_API double Length(bool bDiverging);
    static HOEWORLDBUILDERRUNTIME_API FTransform LocalPose(bool bDiverging,double DistanceCm);
    static HOEWORLDBUILDERRUNTIME_API bool RailFrame(const FHOERailSegment& Stem,FName Node,FTransform& Frame,FString& Error);
    static HOEWORLDBUILDERRUNTIME_API void AddMeasuredPrefix(FHOERailSegment& Segment,const FTransform& Frame,bool bDiverging);
    static HOEWORLDBUILDERRUNTIME_API bool ValidateJunction(const FHOERailGraphData& Graph,const FHOERailJunction& Junction,FString& Error);
};

/** Independent full-size kit. Never bind a narrow visual to a standard junction or vice versa. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEStandardRailTurnout : public AHOERailTurnoutVisual
{
    GENERATED_BODY()
public:
    AHOEStandardRailTurnout();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") TObjectPtr<UStaticMeshComponent> CheckRails;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") TObjectPtr<UStaticMeshComponent> LongSleepers;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") TObjectPtr<UStaticMeshComponent> Chairs;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") TObjectPtr<UStaticMeshComponent> LeverStand;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail") bool bShowKeeperHut=true;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") TObjectPtr<UStaticMeshComponent> KeeperHut;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") TObjectPtr<UStaticMeshComponent> KeeperDoor;
    virtual void OnConstruction(const FTransform& Transform)override;
    UFUNCTION(BlueprintPure,Category="HOE|Standard Rail") bool IsMeasuredKitAligned() const;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
protected:
    virtual void BeginPlay()override;
private:
    void RefreshKeeperHut();
};