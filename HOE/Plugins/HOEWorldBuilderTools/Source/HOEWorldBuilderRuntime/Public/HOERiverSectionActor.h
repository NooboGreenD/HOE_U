#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERiverSplineActor.h"
#include "HOERiverSectionActor.generated.h"

class UProceduralMeshComponent;
class UMaterialInterface;

/** Exact slice of validated rows, shifted to an independent local origin. No spline resampling. */
struct HOEWORLDBUILDERRUNTIME_API FHOERiverSectionPlan
{
    FVector SourceLocalOrigin=FVector::ZeroVector;
    int32 FirstRow=0;
    int32 LastRow=0;
    double StartCm=0;
    double EndCm=0;
    TArray<FHOERiverMeshSection> Water;
    TArray<FHOERiverMeshSection> Channel;
};

struct HOEWORLDBUILDERRUNTIME_API FHOERiverSectionMath
{
    /** Duplicate a single boundary row at each split. Retain all original normal/tangent/color/UV data. */
    static bool Slice(const FHOERiverPlan& Source,const TArray<FHOERiverStation>& Stations,
        double MaxLengthCm,TArray<FHOERiverSectionPlan>& Out,FString& Error);
};

/** Independently serializable river output. No hard actor/source references and no OnConstruction regeneration. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERiverSectionActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERiverSectionActor();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") TObjectPtr<UProceduralMeshComponent> WaterMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") TObjectPtr<UProceduralMeshComponent> ChannelMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") FGuid SourceGuid;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") int32 SectionIndex=INDEX_NONE;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") double SourceStartCm=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") double SourceEndCm=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Section") int32 StationCount=0;
#if WITH_EDITORONLY_DATA
    // Original visibility flags preserved on section zero for explicit source restore; no actor reference.
    UPROPERTY() bool bSourceStateCaptured=false;
    UPROPERTY() bool bSourceEditorOnly=false;
    UPROPERTY() bool bSourceHidden=false;
    UPROPERTY() bool bSourceCollision=true;
    UPROPERTY() bool bSourceWaterVisible=true;
    UPROPERTY() bool bSourceChannelVisible=true;
#endif
    void Install(const FHOERiverSectionPlan& Plan,const TArray<UMaterialInterface*>& WaterMaterials,
        const TArray<UMaterialInterface*>& ChannelMaterials,bool bChannelCollision,bool bReverseFlow);
};
