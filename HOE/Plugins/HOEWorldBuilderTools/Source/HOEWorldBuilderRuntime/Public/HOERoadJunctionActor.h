#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERoadProfileActor.h"
#include "HOERoadJunctionActor.generated.h"

class UProceduralMeshComponent;
class UMaterialInterface;

/** Pure editor-plan input; source plan is in its own exact local frame. Junction point is world-space. */
struct HOEWORLDBUILDERRUNTIME_API FHOERoadJunctionArmInput
{
    FHOERoadPlan Source;
    FTransform SourceToWorld=FTransform::Identity;
    bool bTrimStart=true;
    double RequestedTrimCm=750.;
    double RoadsideClearanceCm=200.;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadJunctionArmPlan
{
    FHOERoadPlan Trimmed;
    TArray<FVector> ExactTerminalWorld;
    int32 SourceRow=INDEX_NONE;
    bool bTrimStart=true;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadJunctionPlan
{
    FVector WorldCenter=FVector::ZeroVector;
    FHOERoadMeshSection Patch; // positions relative to world center
    TArray<FHOERoadJunctionArmPlan> Arms;
};
struct HOEWORLDBUILDERRUNTIME_API FHOERoadJunctionMath
{
    /** Explicit 2–4 arms, exact sampled trim rows, star-shaped fan only. No overlaps in patch, reject acute/fold/grade-separated. */
    static bool Build(const TArray<FHOERoadJunctionArmInput>& Arms,const FVector& WorldCenter,float MaxGradePct,FHOERoadJunctionPlan& Out,FString& Error);
};

USTRUCT()
struct HOEWORLDBUILDERRUNTIME_API FHOERoadJunctionSourceState
{
    GENERATED_BODY()
    UPROPERTY() FGuid SourceGuid;
    UPROPERTY() bool bEditorOnly=false;
    UPROPERTY() bool bHidden=false;
    UPROPERTY() bool bCollision=true;
    UPROPERTY() bool bRoadVisible=true;
    UPROPERTY() bool bPostsVisible=true;
    UPROPERTY() bool bPanelsVisible=true;
    UPROPERTY() bool bLampsVisible=true;
    UPROPERTY() TArray<bool> LightVisibility;
    UPROPERTY() bool bTrimStart=true;
};
/** Independent serialized runtime patch; no hard authoring-source reference and no runtime rebuild. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERoadJunctionActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERoadJunctionActor();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") TObjectPtr<UProceduralMeshComponent> JunctionMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") FGuid JunctionGuid;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") int32 ArmCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") double TrimLengthCm=0.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") double MaxSectionLengthCm=20000.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") int32 OutputCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Junction") bool bRequireLandscapeSupport=true;
#if WITH_EDITORONLY_DATA
    UPROPERTY() TArray<FHOERoadJunctionSourceState> SourceStates;
#endif
    void Install(const FHOERoadJunctionPlan& Plan,UMaterialInterface* Material);
};
