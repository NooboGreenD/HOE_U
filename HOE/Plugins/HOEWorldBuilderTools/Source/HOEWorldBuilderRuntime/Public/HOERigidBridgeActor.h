#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERigidBridgeActor.generated.h"

class UStaticMesh;
class UMaterialInterface;

UENUM(BlueprintType)
enum class EHOERigidBridgeStyle:uint8 { StoneArch, Timber, Industrial };

struct HOEWORLDBUILDERRUNTIME_API FHOERigidBridgePlan
{
    int32 SpanCount=0;
    float HorizontalLength=0.f;
    float SpanHorizontalCm=0.f;
    float SpanSlopedCm=0.f;
    float GradePercent=0.f;
    float FoundationZ=0.f;
};

/** Bounded, repeatable straight bridge plan; foundation is an explicit authoring datum, not a landscape edit. */
struct HOEWORLDBUILDERRUNTIME_API FHOERigidBridgeMath
{
    static bool Plan(FVector EndLocal,float MaxSpanCm,float WidthCm,float FoundationDepthCm,FHOERigidBridgePlan& Out,FString& Error);
};

/** Modular static bridge preview with replaceable visual kits and independent simple collision. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERigidBridgeActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERigidBridgeActor();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge") EHOERigidBridgeStyle Style=EHOERigidBridgeStyle::StoneArch;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge") FVector EndLocal=FVector(1800,0,0);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="300",ClampMax="1200")) float MaxSpanCm=600.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="180",ClampMax="800")) float DeckWidthCm=400.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge",meta=(ClampMin="150",ClampMax="3000")) float FoundationDepthCm=400.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge") FName BridgeId;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> DeckMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> PierMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> AbutmentMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> ParapetMesh;
    /** Decorative open arch or truss module, only if supplied, fitted within each authored span envelope. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> SpanMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> BraceMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> CollisionBoxMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> DeckMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> StructureMaterial;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 SpanCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 PierCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 AbutmentCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") float ActualSpanCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") FString GenerationStatus;
    UFUNCTION(BlueprintPure,Category="HOE|Bridge") FVector SampleDeck(float Alpha)const;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Bridge") void RebuildBridge();
protected:
    virtual void OnConstruction(const FTransform& Transform)override;
private:
    void Generate();
    void ClearGenerated();
};
