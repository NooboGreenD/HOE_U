#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERopeBridgeActor.generated.h"

class UStaticMesh;
class UMaterialInterface;
class USplineMeshComponent;
class UHierarchicalInstancedStaticMeshComponent;

struct HOEWORLDBUILDERRUNTIME_API FHOERopeBridgePlan
{
    float ArcLength=0.f;
    float Pitch=0.f;
    TArray<float> Centers;
    TArray<float> ArcTable;
};

/** Local arc-length plan. Both endpoints exact; sag is measured vertically below their chord. */
struct HOEWORLDBUILDERRUNTIME_API FHOERopeBridgeMath
{
    static FVector At(const FVector& End,float Sag,float T);
    static FVector Tangent(const FVector& End,float Sag,float T);
    static bool Plan(const FVector& End,float Sag,float TargetPitch,float Gap,FHOERopeBridgePlan& Out,FString& Error);
    static float AtDistance(const FHOERopeBridgePlan& Plan,float DistanceCm);
};

/** Preview modular footbridge. Static authoritative deck/rail collision; local cosmetic rope flex only. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERopeBridgeActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERopeBridgeActor();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge") FVector EndLocal=FVector(1200,0,0);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="0",Units="cm")) float SagCm=55.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="80",ClampMax="300",Units="cm")) float DeckWidthCm=160.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="20",ClampMax="80",Units="cm")) float TargetPlankPitchCm=40.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="0",ClampMax="5",Units="cm")) float PlankGapCm=2.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="5",ClampMax="20",Units="cm")) float PlankThicknessCm=10.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="75",ClampMax="130",Units="cm")) float HandrailHeightCm=100.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="2",ClampMax="12",Units="cm")) float RopeDiameterCm=6.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge") FName BridgeId;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") bool bDetailedVisualKit=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> PlankMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> LashingMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> CrossTieMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> AnchorMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> PostMesh;
    /** Cylinder-like rope mesh, longitudinal axis Z. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> RopeMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> CollisionBoxMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> WoodMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> RopeMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Visual",meta=(ClampMin="0",ClampMax="5",Units="cm")) float RopeSwayCm=1.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Visual",meta=(ClampMin="100",ClampMax="5000",Units="cm")) float VisualRangeCm=2500.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 PlankCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 RopeSegments=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") float ArcLengthCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") FString GenerationStatus;
    UFUNCTION(BlueprintPure,Category="HOE|Bridge") FVector SampleDeck(float Alpha)const;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Bridge") void RebuildBridge();
    /** Cosmetic only; no collision or actor movement. Phase in radians. */
    UFUNCTION(BlueprintCallable,Category="HOE|Visual") void EvaluateRopeSway(float Phase);
    virtual void Tick(float DeltaSeconds) override;
protected:
    virtual void OnConstruction(const FTransform& Transform)override;
    virtual void BeginPlay()override;
private:
    struct FCablePiece {TWeakObjectPtr<USplineMeshComponent> Mesh;float T0=0.f,T1=0.f,Side=0.f,Height=0.f;};
    TArray<FCablePiece> Cables;
    bool bWasSwaying=false;
    void Generate();
    void ClearGenerated();
    void UpdateRopes(float Phase,float Amplitude);
};
