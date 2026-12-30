#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Components/SplineMeshComponent.h"
#include "Components/SplineComponent.h"
#include "HOEWorldSplineActor.generated.h"

class USplineComponent;
class UStaticMesh;
class UMaterialInterface;

UENUM(BlueprintType)
enum class EHOEWorldSplineFamily : uint8
{
    RuralRoad, IndustrialRoad, Footpath, NarrowGauge, EternalRail,
    SteamPipe, RiverBank, Fence, RetainingWall, Quay, RopeBridge, Decoration, StandardRail
};

UENUM(BlueprintType)
enum class EHOESplinePlacement : uint8
{
    DeformMesh, RepeatedMesh
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOESplineLayer
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    TObjectPtr<UStaticMesh> Mesh = nullptr;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Layer") FName LayerRole;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    EHOESplinePlacement Placement = EHOESplinePlacement::DeformMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer", meta=(ClampMin="10", UIMin="50", Units="cm"))
    float SpacingCm = 400.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    TEnumAsByte<ESplineMeshAxis::Type> ForwardAxis = ESplineMeshAxis::X;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    FVector Scale = FVector::OneVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer", meta=(Units="cm"))
    FVector Offset = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    FRotator RotationOffset = FRotator::ZeroRotator;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    FName CollisionProfile = TEXT("BlockAll");

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    bool bIncludeEnd = true;

    // Place rigid repeated pieces halfway between interval boundaries, never on a section seam.
    // Useful for sleepers: scale is preserved, bIncludeEnd has no effect in this mode.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    bool bCenterRepeatedMeshes = false;

    // Spline length is float and can drift by a fraction of a millimeter after splitting.
    // Avoid a full extra interval for at most 0.05 cm above a nominal integer boundary.
    static double CountIntervals(double LengthCm, double SpacingCm)
    {
        const double Step = FMath::Max(10., SpacingCm);
        const double Ratio = LengthCm / Step;
        if (!FMath::IsFinite(Ratio)) return Ratio;
        const double Lower = FMath::FloorToDouble(Ratio);
        return FMath::Max(1., (LengthCm - Lower*Step <= .05) ? Lower : FMath::CeilToDouble(Ratio));
    }

    int32 RepeatedCount(int32 IntervalCount, bool bClosed) const
    {
        return FMath::Max(1, IntervalCount) + ((!bCenterRepeatedMeshes && bIncludeEnd && !bClosed) ? 1 : 0);
    }
    float RepeatedDistance(float Length, int32 IntervalCount, int32 Index) const
    {
        return FMath::Clamp(Length * (float(Index) + (bCenterRepeatedMeshes ? .5f : 0.f)) /
            float(FMath::Max(1, IntervalCount)), 0.f, Length);
    }
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer")
    TObjectPtr<UMaterialInterface> MaterialOverride = nullptr;

    // Visual infrastructure can conform to terrain; authoritative rail routes should use authored grades.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer|Terrain")
    bool bSnapLayerToTerrain = false;

    // Opt-in: ignore other blocking geometry instead of snapping roads onto props.
    // Existing authored actors retain the legacy visibility trace default.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer|Terrain", meta=(EditCondition="bSnapLayerToTerrain"))
    bool bLandscapeOnly = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer|Terrain", meta=(Units="cm"))
    float GroundOffsetCm = 0.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Layer|Terrain", meta=(ClampMin="10", ClampMax="100000", Units="cm"))
    float TraceReachCm = 10000.f;

};

/** A centerline station: true only for blocking Landscape collision; no hit is not flat ground. */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOESplineTerrainStation
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float DistanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector RoutePosition=FVector::ZeroVector;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") bool bHasLandscape=false;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float LandscapeZ=0.f;
    /** Positive = fill needed; negative = cut needed. Relative to authored centerline + DatumOffset. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float ClearanceCm=0.f;
    /** Signed slope of the interval ending here, run in horizontal XY. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float GradePercent=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") bool bGradeDefined=false;
    /** Bits: 1 excessive cut; 2 excessive fill; 4 excessive/undefined grade; 8 missing landscape. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 IssueMask=0;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOESplineTerrainIssue
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float StartCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float EndCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 IssueMask=0;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOESplineTerrainSurvey
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") bool bValid=false;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float LengthCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float ActualStepCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 LandscapeHits=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 MissingSamples=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxCutCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxFillCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxAbsGradePercent=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 UndefinedGradeIntervals=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") TArray<FHOESplineTerrainStation> Stations;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") TArray<FHOESplineTerrainIssue> Issues;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FString Status;
};
struct HOEWORLDBUILDERRUNTIME_API FHOESplineTerrainMath
{
    static bool CountIntervals(double LengthCm,float StepCm,int32& Count);
    static bool Grade(const FVector& A,const FVector& B,float& Percent);
    static void Summarize(FHOESplineTerrainSurvey& Survey,float GradeLimitPct,float CutFillLimitCm);
};

/** Lightweight, section-sized static infrastructure. Dynamic transport is not tied to these components. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEWorldSplineActor : public AActor
{
    GENERATED_BODY()

public:
    AHOEWorldSplineActor();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="HOE|Spline")
    TObjectPtr<USplineComponent> PathSpline;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Spline")
    EHOEWorldSplineFamily Family = EHOEWorldSplineFamily::Footpath;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Spline")
    TArray<FHOESplineLayer> SplineLayers;

    // Running head height for baked rail paths; final rail assets may override the prototype value.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Rail", meta=(Units="cm"))
    float RailHeadOffsetCm = 15.5f;
    // StandardRail only: measured between inner rail-head faces, not centerlines.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail",meta=(ClampMin="100",ClampMax="200",Units="cm",EditCondition="Family == EHOEWorldSplineFamily::StandardRail",EditConditionHides)) float StandardGaugeCm=143.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail",meta=(ClampMin="4",ClampMax="12",Units="cm",EditCondition="Family == EHOEWorldSplineFamily::StandardRail",EditConditionHides)) float StandardRailHeadWidthCm=7.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rail",meta=(ClampMin="10",ClampMax="35",EditCondition="Family == EHOEWorldSplineFamily::StandardRail",EditConditionHides)) float StandardAxleLoadTonnes=18.f;
    UFUNCTION(BlueprintCallable,Category="HOE|Standard Rail") void ConfigureStandardRailPreset();
    bool IsValidatedRailFamily()const {return Family==EHOEWorldSplineFamily::NarrowGauge||Family==EHOEWorldSplineFamily::StandardRail;}
    bool IsRailValidationEnabled()const {return (Family==EHOEWorldSplineFamily::NarrowGauge&&bEnforceRailGeometry)||Family==EHOEWorldSplineFamily::StandardRail;}
    UFUNCTION(BlueprintPure,Category="HOE|Rail|Validation") bool ValidateRailGeometry(FString& Error,float& WorstRadiusCm,float& WorstGradePercent)const;
    // New narrow-gauge preset enforces these limits. Old saved test routes are opt-in to avoid changing accepted maps.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail|Validation") bool bEnforceRailGeometry=false;
    // Longest R479 timber wheelbase 265.68cm, adjacent coupler centers 514.2cm.
    // 1600cm bounds neighboring body yaw ~18.4deg and wheel chord error ~0.12%.
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail|Validation",meta=(ClampMin="300",Units="cm")) float MinimumRailBendRadiusCm=1600.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail|Validation",meta=(ClampMin="0.5",ClampMax="15")) float MaximumRailGradePercent=4.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail|Validation",meta=(ClampMin="0.1",ClampMax="5")) float MaximumRailJoinAngleDegrees=2.f;
    UFUNCTION(BlueprintPure,Category="HOE|Rail|Validation") bool ValidateNarrowGauge(FString& Error,float& WorstRadiusCm,float& WorstGradePercent)const;
    static bool ValidateRailSpline(const USplineComponent& Spline,float RadiusLimit,float GradeLimit,float JoinLimit,FString& Error,float& Radius,float& Grade);

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Streaming")
    FName RouteId;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Streaming", meta=(ClampMin="0"))
    int32 SectionIndex = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Streaming")
    bool bGenerateGeometry = true;


    // Generation is deliberately bounded. Author kilometer routes as spatially loaded sections.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Streaming", meta=(ClampMin="1", ClampMax="10000"))
    int32 MaxGeneratedPieces = 2048;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="HOE|Validation")
    int32 GeneratedPieces = 0;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="HOE|Validation")
    FString GenerationStatus;

    UFUNCTION(BlueprintPure, Category="HOE|Route")
    FTransform SampleRoute(float DistanceCm) const;

    // Read-only, bounded sampling; does not modify spline, actors, Landscape or generated geometry.
    UFUNCTION(BlueprintCallable, Category="HOE|Survey")
    FHOESplineTerrainSurvey SurveyTerrain(float StepCm=200.f,float TraceReachCm=10000.f,float GradeLimitPct=8.f,float CutFillLimitCm=100.f,float DatumOffsetCm=0.f)const;

    UFUNCTION(BlueprintCallable, CallInEditor, Category="HOE|Spline")
    void RebuildSpline();

protected:
    virtual void OnConstruction(const FTransform& Transform) override;

private:
    void Generate();
    void ClearGenerated();
    UPROPERTY() TArray<FSplinePoint> LastValidRailPoints;
    UPROPERTY() TArray<FHOESplineLayer> LastValidRailLayers;
    UPROPERTY() bool bLastValidRailClosed=false;
    bool bRebuildingLastValidRail=false;
};



