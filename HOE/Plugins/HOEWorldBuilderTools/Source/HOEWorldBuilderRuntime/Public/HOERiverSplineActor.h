#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERiverSplineActor.generated.h"

class USceneComponent;
class USplineComponent;
class UProceduralMeshComponent;
class UMaterialInterface;

UENUM(BlueprintType)
enum class EHOERiverPreset : uint8
{
    Stream,
    MountainTorrent,
    WideRiver
};

/** Centimeters. Authored spline Z is the free surface, not the bed; spline point Scale Y/Z varies width/depth. */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERiverProfile
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Channel",meta=(ClampMin="100",ClampMax="10000",Units="cm"))
    float WaterWidthCm=240.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Channel",meta=(ClampMin="10",ClampMax="1500",Units="cm"))
    float DepthCm=45.f;
    /** Fraction of the full water width occupied by the shallow shelf on EACH side. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Channel",meta=(ClampMin=".05",ClampMax=".4"))
    float ShallowFraction=.22f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Channel",meta=(ClampMin="20",ClampMax="3000",Units="cm"))
    float BankWidthCm=80.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Channel",meta=(ClampMin="0",ClampMax="1000",Units="cm"))
    float BankRiseCm=35.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Flow",meta=(ClampMin="0",ClampMax="1200",Units="cm/s"))
    float FlowSpeedCmPerSecond=45.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Flow",meta=(ClampMin=".1",ClampMax="100"))
    float MaxDownhillGradePct=12.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Flow",meta=(ClampMin=".1",ClampMax="100"))
    float RapidGradePct=5.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sampling",meta=(ClampMin="25",ClampMax="500",Units="cm"))
    float SampleStepCm=75.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sampling",meta=(ClampMin="25",ClampMax="2000",Units="cm"))
    float UVTileCm=250.f;

    /** Opt-in natural asymmetric channel and rounded irregular submerged bed. Legacy default unchanged. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel")
    bool bNaturalBed=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel")
    int32 NaturalSeed=1947;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel",meta=(ClampMin="0",ClampMax=".25"))
    float NaturalBankVariation=.12f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel",meta=(ClampMin="0",ClampMax=".3"))
    float NaturalBedRelief=.18f;
    /** Optional read-only Landscape crest fitting; bed and water remain authored. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel")
    bool bFitNaturalBankCrests=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel",meta=(ClampMin="0",ClampMax="100",Units="cm"))
    float NaturalCrestFitLimitCm=35.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Channel",meta=(ClampMin="0",ClampMax="5",Units="cm"))
    float NaturalCrestClearanceCm=.75f;

    static FHOERiverProfile ForPreset(EHOERiverPreset Preset);
};

/** Pure, local sampled input. Distance monotonically increases with authored spline, even for reverse flow. */
struct HOEWORLDBUILDERRUNTIME_API FHOERiverStation
{
    FVector Center=FVector::ZeroVector;
    FVector Forward=FVector::ForwardVector;
    double DistanceCm=0.;
    float WidthScale=1.f;
    float DepthScale=1.f;
    bool bHasNaturalCrestFit=false;
    double LeftCrestZ=0.,RightCrestZ=0.;
};

struct HOEWORLDBUILDERRUNTIME_API FHOERiverMeshSection
{
    TArray<FVector> Vertices;
    TArray<int32> Triangles;
    TArray<FVector> Normals;
    TArray<FVector> Tangents;
    TArray<FVector2D> UV0;
    TArray<FVector2D> UV1;
    TArray<FLinearColor> Colors;
};

/** One continuous river ribbon from shared station frames. Sections share seam vertices in position/normal/UV. */
struct HOEWORLDBUILDERRUNTIME_API FHOERiverPlan
{
    TArray<FHOERiverMeshSection> WaterSections; // deep, left shelf, right shelf
    TArray<FHOERiverMeshSection> ChannelSections; // bed, left & right wet, left & right bank
    TArray<FVector> BedCenters;
    TArray<FVector> LeftBankEdges;
    TArray<FVector> RightBankEdges;
    float LengthCm=0.f;
    float MaxAbsGradePct=0.f;
    int32 RapidIntervals=0;
    float MinWaterWidthCm=0.f;
    float MaxWaterWidthCm=0.f;
    int32 SampleCount=0;
};

struct HOEWORLDBUILDERRUNTIME_API FHOERiverSplineMath
{
    static constexpr int32 MaxStations=2001;
    static constexpr float UphillTolerancePercent=.2f;
    static bool ValidateProfile(const FHOERiverProfile& Profile,FString& Error);
    /** Reject uphill/over-grade/folded or self-overlapping ribbon, without modifying Out unless success. */
    static bool Build(const TArray<FHOERiverStation>& Stations,const FHOERiverProfile& Profile,
        bool bReverseFlow,float UVOriginCm,FHOERiverPlan& Out,FString& Error);
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERiverTerrainStation
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float DistanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector BedPosition=FVector::ZeroVector;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector LeftBankPosition=FVector::ZeroVector;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector RightBankPosition=FVector::ZeroVector;
    /** Bits 1 bed, 2 left bank, 4 right bank. Missing is not zero clearance. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 LandscapeMask=0;
    /** Positive = fill needed; negative = cut needed. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float BedClearanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float LeftBankClearanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float RightBankClearanceCm=0.f;
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERiverTerrainSurvey
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") bool bValid=false;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 LandscapeHits=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 MissingSamples=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxCutCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxFillCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") TArray<FHOERiverTerrainStation> Stations;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FString Status;
};

/** Authorable free-surface ribbon and separate bank/bed geometry. No landscape mutation and no swimming simulation. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERiverSplineActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERiverSplineActor();

    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River")
    TObjectPtr<USplineComponent> PathSpline;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River")
    TObjectPtr<UProceduralMeshComponent> WaterMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River")
    TObjectPtr<UProceduralMeshComponent> ChannelMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|River",meta=(ShowOnlyInnerProperties))
    FHOERiverProfile Profile;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Flow")
    bool bReverseFlow=false;
    /** Add cumulative distance when authoring adjoining actors to avoid restarting longitudinal UV phase. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Flow",meta=(Units="cm"))
    float UVOriginCm=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|River")
    bool bChannelCollision=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|River")
    bool bRebuildOnConstruction=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials")
    TObjectPtr<UMaterialInterface> WaterMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials")
    TObjectPtr<UMaterialInterface> ShallowMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials")
    TObjectPtr<UMaterialInterface> BedMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials")
    TObjectPtr<UMaterialInterface> WetBankMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials")
    TObjectPtr<UMaterialInterface> BankMaterial;

    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    bool bLastBuildValid=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    FString GenerationStatus;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    float LastValidLengthCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    float LastValidMaxGradePct=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    float LastValidMinWidthCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    float LastValidMaxWidthCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    int32 LastValidSampleCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation")
    int32 LastValidRapidIntervals=0;

    /** Presets change only river settings, not the authored spline or any terrain. */
    UFUNCTION(BlueprintCallable,Category="HOE|River")
    bool ApplyPreset(EHOERiverPreset Preset);
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|River")
    void RebuildRiver();
    /** Route and cross-section readback. The returned plan is local, used for a read-only survey/verification. */
    bool BuildPlan(FHOERiverPlan& Plan,TArray<FHOERiverStation>& Stations,FString& Error) const;
    UFUNCTION(BlueprintCallable,Category="HOE|Survey")
    FHOERiverTerrainSurvey SurveyRiverTerrain(float TraceReachCm=10000.f) const;

protected:
    virtual void OnConstruction(const FTransform& Transform)override;
private:
    bool Generate();
};
