#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERiverAquaticSectionActor.generated.h"
class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;

USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERiverAquaticInstance
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") FTransform Transform=FTransform::Identity;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") double DistanceCm=0.;
    /** World-space normalized current tangent, visual speed 0–1, stable phase, stiffness. */
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") FVector2D FlowDirection=FVector2D(1.,0.);
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") float Speed01=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") float Phase=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") float Strength=.6f;
};
/** Independent streamed decorative actor. No collision, no authored-source reference, no runtime random rebuilding. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERiverAquaticSectionActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERiverAquaticSectionActor();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Plants;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") FGuid SourceGuid;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") int32 SectionIndex=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") int32 SpeciesIndex=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|River Plant") TArray<FHOERiverAquaticInstance> Instances;
    void Install(UStaticMesh* Mesh,const TArray<FHOERiverAquaticInstance>& Data);
    UFUNCTION(BlueprintCallable,Category="HOE|River Plant") bool ValidateInstalled()const;
};
