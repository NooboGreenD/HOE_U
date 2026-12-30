#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxRoadJunctionAuthoring.generated.h"
class AHOERoadProfileActor;
class AHOERoadJunctionActor;
class UMaterialInterface;
/** Explicit independent T/X/Y or mixed-profile connection. No automatic crossing scan or terrain editing. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxRoadJunctionAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Select exactly two to four original source actors, endpoints specified by TrimStarts. Requires explicit suppression opt-in. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road Junction")
    static AHOERoadJunctionActor* BuildRoadJunction(const TArray<AHOERoadProfileActor*>& Sources,const TArray<bool>& TrimStarts,FVector WorldCenter,
        float TrimLengthCm,float MaxSectionLengthCm,UMaterialInterface* JunctionMaterial,bool bRequireLandscapeSupport,bool bDisableOriginals,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road Junction")
    static bool ValidateRoadJunction(AHOERoadJunctionActor* Node,FString& Status);
    /** Remove this node's own patch/outputs only and re-enable unchanged source actors. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road Junction")
    static bool RestoreRoadJunction(AHOERoadJunctionActor* Node,FString& Status);
};
