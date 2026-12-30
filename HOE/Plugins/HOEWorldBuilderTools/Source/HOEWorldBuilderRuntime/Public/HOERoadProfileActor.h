#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERoadProfileActor.generated.h"

class USplineComponent;
class UProceduralMeshComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;
class UPointLightComponent;
class USceneComponent;

/** Separate authoring family; never changes the legacy world-spline families or their presets. */
UENUM(BlueprintType)
enum class EHOERoadProfileKind : uint8
{
    CobbledIntercity,
    RuralGravel,
    DirtCartRoad,
    Footpath
};
UENUM(BlueprintType)
enum class EHOERoadTerrainFit : uint8
{
    AuthoredDatum,
    LandscapeCenter,
    LandscapeCenterAndShoulderEdges,
    /** Explicit top-elevation rows, indexed by spline point; does not sculpt or snap to Landscape. */
    ExplicitAuthoredCrossSections
};

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERoadsideExclusion
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(Units="cm")) double StartCm=0.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(Units="cm")) double EndCm=0.;
    /** 0 both, -1 left, +1 right; distance is local source mileage. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="-1",ClampMax="1")) int32 Side=0;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERoadProfile
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Road",meta=(ClampMin="80",ClampMax="2000",Units="cm")) float CarriagewayWidthCm=600.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Road",meta=(ClampMin="0",ClampMax="500",Units="cm")) float LeftShoulderCm=75.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Road",meta=(ClampMin="0",ClampMax="500",Units="cm")) float RightShoulderCm=75.f;
    /** Crown apex is the authored center datum; drop toward edge in percent of horizontal half-width. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Road",meta=(ClampMin="0",ClampMax="10")) float CrownCrossfallPct=2.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Road",meta=(ClampMin="0",ClampMax="20")) float ShoulderFallPct=4.f;
    /** Only for shoulder-edge fit; reject excessively steep transition rather than deforming the carriageway. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Road",meta=(ClampMin="5",ClampMax="100")) float MaxShoulderFitPct=35.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sampling",meta=(ClampMin="25",ClampMax="500",Units="cm")) float SampleStepCm=125.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sampling",meta=(ClampMin="25",ClampMax="2000",Units="cm")) float UVAlongTileCm=200.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Sampling",meta=(ClampMin="25",ClampMax="2000",Units="cm")) float UVAcrossTileCm=200.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Validation",meta=(ClampMin="100",ClampMax="100000",Units="cm")) float MinBendRadiusCm=1000.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Validation",meta=(ClampMin="1",ClampMax="60")) float MaxGradePct=12.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Fence") bool bLeftFence=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Fence") bool bRightFence=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Fence",meta=(ClampMin="100",ClampMax="500",Units="cm")) float FenceSpacingCm=200.f;
    /** Positive = outside the shoulder. Base Z is the authored/fitted shoulder-edge datum, not a terrain mutation. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Fence",meta=(ClampMin="0",ClampMax="150",Units="cm")) float FenceOutsetCm=15.f;
    /** Native modeled rail-panel X span when scale is one. Origin is first post ground datum. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Fence",meta=(ClampMin="100",ClampMax="500",Units="cm")) float FencePanelNativeLengthCm=200.f;
    /** Opt-in denser natural cross section, legacy false preserves exact 0.29 geometry. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Road") bool bNaturalSurface=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Road",meta=(ClampMin=".1",ClampMax="3",Units="cm")) float NaturalClearanceCm=.75f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Road",meta=(ClampMin="0",ClampMax="4")) float NaturalCrownPct=1.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Road",meta=(ClampMin="0",ClampMax="4",Units="cm")) float NaturalRutDepthCm=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Natural Road",meta=(ClampMin="5",ClampMax="35")) float NaturalMaxCrossfallPct=12.f;
    /** Opt-in interrupted runs. Legacy false retains exact existing lattice. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") bool bInterruptedFenceRuns=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="500",ClampMax="50000",Units="cm")) float FenceRunLengthCm=10000.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="100",ClampMax="5000",Units="cm")) float FenceRunGapCm=400.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") TArray<FHOERoadsideExclusion> RoadsideExclusions;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") bool bFitRoadsideToLandscape=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="1",ClampMax="50",Units="cm")) float LampBaseHalfWidthCm=25.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") bool bRoadLamps=false;
    /** 0 alternating, 1 both, 2 left only, 3 right only. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="0",ClampMax="3")) int32 LampSideMode=0;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="1000",ClampMax="10000",Units="cm")) float LampIntervalCm=2500.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="15",ClampMax="300",Units="cm")) float LampOutsetCm=35.f;
    /** The imported arm points to +Y or -Y; use measured mesh contract. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") bool bLampArmPositiveY=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") FVector LampEmitterLocalCm=FVector(0,50,250);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside") bool bLampLights=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Roadside",meta=(ClampMin="0",ClampMax="10000")) float LampIntensity=1800.f;
    static FHOERoadProfile ForKind(EHOERoadProfileKind Kind);
};

/** One explicit top row in actor-local cm, ordered left-to-right by NaturalOffsets (7/9/11 columns). */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERoadAuthoredCrossSection
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Road")
    TArray<double> TopZCm;
};

/** Local coordinates. Center is actual desired crown after optional Landscape snap; WidthScale applies to lane and shoulders. */
struct HOEWORLDBUILDERRUNTIME_API FHOERoadStation
{
    FVector Center=FVector::ZeroVector;
    FVector Forward=FVector::ForwardVector;
    double DistanceCm=0.;
    float WidthScale=1.f;
    bool bHasLeftShoulderDatum=false,bHasRightShoulderDatum=false;
    double LeftShoulderDatumZ=0.,RightShoulderDatumZ=0.;
    TArray<double> NaturalGroundZ;
    /** Absolute top elevations in actor-local cm, no relief/clearance added. Explicit mode only. */
    TArray<double> AuthoredTopZ;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadMeshSection
{
    TArray<FVector> Vertices,Normals,Tangents;
    TArray<FVector2D> UV0,UV1;
    TArray<FLinearColor> Colors;
    TArray<int32> Triangles;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadFenceInstance
{
    FTransform Transform=FTransform::Identity;
    /** Posts own their lattice distance; rail panels own their interval midpoint. */
    double DistanceCm=0.;
    double StartDistanceCm=0.,EndDistanceCm=0.;
    int32 Side=0;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadPlan
{
    TArray<FHOERoadMeshSection> Strips; // surface, left shoulder, right shoulder; absent shoulder is empty
    TArray<FVector> CrownCenters,LeftOuterEdges,RightOuterEdges;
    TArray<double> DistancesCm;
    TArray<FHOERoadFenceInstance> Posts,Panels,Lamps;
    double LengthCm=0.;
    float MinWidthCm=0.,MaxWidthCm=0.,MaxAbsGradePct=0.,WorstBendRadiusCm=0.;
    int32 SampleCount=0;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadSectionPlan
{
    FVector SourceLocalOrigin=FVector::ZeroVector;
    double StartCm=0.,EndCm=0.;
    int32 FirstRow=0,LastRow=0;
    TArray<FHOERoadMeshSection> Strips;
    TArray<FHOERoadFenceInstance> Posts,Panels,Lamps;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadProfileMath
{
    static constexpr int32 MaxStations=2001;
    static constexpr int32 MaxFenceInstances=6000;
    static constexpr int32 MaxLampInstances=512;
    static constexpr int32 MaxLampLights=64;
    static void NaturalOffsets(const FHOERoadProfile& P,float WidthScale,TArray<double>& Offsets);
    static double NaturalRelief(const FHOERoadProfile& P,double Across,double Half);
    static bool ValidateProfile(const FHOERoadProfile& Profile,FString& Error);
    /** Pure interpolation of measured top elevations. Failure leaves Out unchanged. */
    static bool InterpolateExplicitCrossSection(const FHOERoadAuthoredCrossSection& A,const FHOERoadAuthoredCrossSection& B,
        int32 ExpectedColumns,double Alpha,TArray<double>& Out,FString& Error);
    /** Pure prevalidation and geometry. Failure does not overwrite prior output. */
    static bool Build(const TArray<FHOERoadStation>& Stations,const FHOERoadProfile& Profile,
        EHOERoadTerrainFit TerrainFit,double UVOriginCm,FHOERoadPlan& Out,FString& Error);
    /** Duplicate only boundary vertex rows; preserve full plan UV/tangent/normal and never duplicate fence ownership. */
    static bool Slice(const FHOERoadPlan& Full,double MaxLengthCm,TArray<FHOERoadSectionPlan>& Out,FString& Error);
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERoadTerrainStation
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float DistanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector CrownPosition=FVector::ZeroVector;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector LeftOuterPosition=FVector::ZeroVector;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FVector RightOuterPosition=FVector::ZeroVector;
    /** Bits 1 center, 2 left, 4 right; missing is not zero clearance. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 LandscapeMask=0;
    /** Positive = fill needed; negative = cut needed. */
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float CrownClearanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float LeftClearanceCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float RightClearanceCm=0.f;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERoadTerrainSurvey
{
    GENERATED_BODY()
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") bool bValid=false;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 LandscapeHits=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") int32 MissingSamples=0;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxCutCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") float MaxFillCm=0.f;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") TArray<FHOERoadTerrainStation> Stations;
    UPROPERTY(BlueprintReadOnly,Category="HOE|Survey") FString Status;
};

/** Independent authorable road ribbon: true physical width, optional separate shoulders and fence. No sculpting. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERoadProfileActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERoadProfileActor();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road") TObjectPtr<USplineComponent> PathSpline;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road") TObjectPtr<UProceduralMeshComponent> RoadMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> FencePosts;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> FencePanels;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Roadside") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> LampPosts;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Roadside") TArray<TObjectPtr<UPointLightComponent>> LampLightComponents;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Road") EHOERoadProfileKind Kind=EHOERoadProfileKind::CobbledIntercity;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Road",meta=(ShowOnlyInnerProperties)) FHOERoadProfile Profile;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Terrain") EHOERoadTerrainFit TerrainFit=EHOERoadTerrainFit::AuthoredDatum;
    /** One exact top row per spline control point, only used in ExplicitAuthoredCrossSections. The centre column must equal that point's actor-local Z. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Terrain")
    TArray<FHOERoadAuthoredCrossSection> AuthoredCrossSections;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Terrain",meta=(ClampMin="-100",ClampMax="500",Units="cm")) float GroundOffsetCm=5.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Terrain",meta=(ClampMin="10",ClampMax="100000",Units="cm")) float TraceReachCm=10000.f;
    /** Cumulative distance datum for adjoining authored road source actors; UV and fence phase. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Road",meta=(Units="cm")) double UVOriginCm=0.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials") TObjectPtr<UMaterialInterface> CarriagewayMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials") TObjectPtr<UMaterialInterface> LeftShoulderMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Materials") TObjectPtr<UMaterialInterface> RightShoulderMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Fence") TObjectPtr<UStaticMesh> FencePostMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Fence") TObjectPtr<UStaticMesh> FencePanelMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Roadside") TObjectPtr<UStaticMesh> RoadLampMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Road") bool bRoadCollision=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Fence") bool bFenceCollision=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Road") bool bRebuildOnConstruction=true;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") bool bLastBuildValid=false;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") FString GenerationStatus;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 LastValidSampleCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") float LastValidLengthCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") float LastValidMaxGradePct=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 LastValidFencePosts=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 LastValidFencePanels=0;
    UFUNCTION(BlueprintCallable,Category="HOE|Road") bool ApplyProfile(EHOERoadProfileKind NewKind);
    /** Explicit new roadside appearance; old profile defaults are not changed. */
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Roadside") bool ApplyNaturalRoadsidePreset();
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Road") void RebuildRoad();
    /** Default surveys authored geometry, even if fitted output would reject missing terrain. */
    UFUNCTION(BlueprintCallable,Category="HOE|Survey") FHOERoadTerrainSurvey SurveyRoad(bool bSurveyAuthoredDatum=true) const;
    static void InstallRoadsideLights(AActor* Owner,USceneComponent* Root,TArray<TObjectPtr<UPointLightComponent>>& Lights,const TArray<FHOERoadFenceInstance>& Plan,const FHOERoadProfile& Profile);
    bool BuildPlan(FHOERoadPlan& Plan,TArray<FHOERoadStation>& Stations,FString& Error,bool bIgnoreTerrainFit=false) const;
protected:
    virtual void OnConstruction(const FTransform& Transform)override;
private:
    bool Generate();
    bool TraceLandscape(const FVector& WorldPosition,double& GroundZ)const;
};
