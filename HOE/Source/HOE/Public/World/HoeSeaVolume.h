#pragma once

#include "GameFramework/PhysicsVolume.h"
#include "HoeSeaVolume.generated.h"

/** The brush sets sea level and depth. Its horizontal cutouts are the shoreline
 * of the visible sea mesh, independent of streamed landscape proxies. */
UCLASS()
class HOE_API AHoeSeaVolume : public APhysicsVolume
{
    GENERATED_BODY()
public:
    virtual bool IsOverlapInVolume(const USceneComponent& TestComponent) const override;
    virtual void PostLoad() override;
    virtual void PostInitializeComponents() override;

    UFUNCTION(BlueprintPure, Category="Sea")
    bool ContainsWater(FVector Point) const;
    double SurfaceZ() const;
    bool FitsHull(const FVector& Center, const FVector& Forward, double HalfLength, double HalfBeam) const;

#if WITH_EDITOR
    UFUNCTION(BlueprintCallable, CallInEditor, Category="Sea")
    bool SetCoastlines(const TArray<FVector2D>& Pairs);
#endif

private:
    UPROPERTY()
    TArray<FVector2D> Edges;
    TMap<int32,TArray<int32>> Strips;
    void IndexCoast();
};
