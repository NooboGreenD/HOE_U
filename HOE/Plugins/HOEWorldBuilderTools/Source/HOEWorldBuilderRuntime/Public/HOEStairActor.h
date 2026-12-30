#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOEStairActor.generated.h"
class UStaticMesh;
class UMaterialInterface;

struct HOEWORLDBUILDERRUNTIME_API FHOEStairTile
{
    float Start=0.f,Length=0.f,Height=0.f;
    bool bLanding=false;
};
struct HOEWORLDBUILDERRUNTIME_API FHOEStairPlan
{
    int32 Steps=0,Flights=0;
    float Riser=0.f,Tread=0.f;
    TArray<FHOEStairTile> Tiles;
};
struct HOEWORLDBUILDERRUNTIME_API FHOEStairMath
{
    static bool Plan(FVector EndLocal,float MaxRiser,float LandingLength,int32 MaxStepsPerFlight,float Width,FHOEStairPlan& Out,FString& Error);
    static float HeightAt(const FHOEStairPlan& Plan,float DistanceCm);
};
/** Fixed stair flights with intermediate landings, modular visual parts and simple independent collision. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEStairActor : public AActor
{
    GENERATED_BODY()
public:
    AHOEStairActor();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair") FVector EndLocal=FVector(1100,0,340);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair",meta=(ClampMin="12",ClampMax="20")) float MaxRiserCm=17.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair",meta=(ClampMin="90",ClampMax="200")) float LandingLengthCm=100.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair",meta=(ClampMin="4",ClampMax="16")) int32 MaxStepsPerFlight=12;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair",meta=(ClampMin="90",ClampMax="600")) float ClearWidthCm=250.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair",meta=(ClampMin="20",ClampMax="1000")) float FoundationDepthCm=20.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair") bool bGuardSides=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Stair") FName StairId;
    /** Opt-in authored kit; legacy greybox generation remains unchanged. */
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") bool bDetailedVisualKit=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> TreadMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> LandingMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> RiserMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> LandingCapMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> TerminalMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> BodyMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> CapMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> PostMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> RailMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UStaticMesh> CollisionBoxMesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> TreadMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> BodyMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Assets") TObjectPtr<UMaterialInterface> RailMaterial;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 StepCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 FlightCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 LandingCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 PostCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") int32 RailCount=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") float ActualRiserCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") float ActualTreadCm=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Validation") FString GenerationStatus;
    UFUNCTION(BlueprintPure,Category="HOE|Stair") FVector SampleSurface(float DistanceCm)const;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Stair") void RebuildStair();
protected:
    virtual void OnConstruction(const FTransform& Transform)override;
private:
    FHOEStairPlan CurrentPlan;
    void Generate();
    void ClearGenerated();
};
