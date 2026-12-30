#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "HOEBridgeModuleKit.generated.h"
class UStaticMesh;
UENUM(BlueprintType)
enum class EHOEBridgeKitAnchor:uint8
{
    SpanCenter, InteriorBoundary, AllBoundaries, Start, End
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEBridgeKitVisual
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") EHOEBridgeKitAnchor Anchor=EHOEBridgeKitAnchor::SpanCenter;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") TObjectPtr<UStaticMesh> Mesh;
    /** Part pivot relative to its anchor; always unit scale. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") FTransform LocalTransform;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEBridgeKitCollision
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") EHOEBridgeKitAnchor Anchor=EHOEBridgeKitAnchor::SpanCenter;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") FVector SizeCm=FVector(600,640,25);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") FTransform LocalTransform;
};
/** Authored exact dimensions and placements; static visual modules retain their scale and material slots. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API UHOEBridgeModuleKit : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") float SpanLengthCm=600.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") float ClearWidthCm=600.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") float FoundationDepthCm=602.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") TArray<FHOEBridgeKitVisual> VisualParts;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") TArray<FHOEBridgeKitCollision> CollisionParts;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Kit") TObjectPtr<UStaticMesh> CollisionBoxMesh;
    UFUNCTION(BlueprintPure,Category="HOE|Bridge Kit") bool ValidateKit(FString& Error)const;
};
struct HOEWORLDBUILDERRUNTIME_API FHOEBridgeKitMath
{
    static bool Plan(FVector EndLocal,float Pitch,int32& Count,FString& Error);
    static bool ValidateStraightSamples(const TArray<FVector>& LocalSamples,double SplineLengthCm,float Pitch,int32& Count,FString& Error);
    static TArray<double> Anchors(EHOEBridgeKitAnchor Role,int32 Count,double Pitch);
};
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEBridgeKitActor:public AActor
{
    GENERATED_BODY()
public:
    AHOEBridgeKitActor();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge Kit") TObjectPtr<UHOEBridgeModuleKit> Kit;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge Kit") FVector EndLocal=FVector(1800,0,0);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Bridge Kit") FName BridgeId;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 SpanCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 VisualPartCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 CollisionBoxCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") FString GenerationStatus;
    UFUNCTION(BlueprintPure,Category="HOE|Bridge Kit") FVector SampleDeck(float Alpha)const;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Bridge Kit") void RebuildBridge();
protected:
    virtual void OnConstruction(const FTransform& Transform)override;
private:
    void Generate();
    void ClearGenerated();
};