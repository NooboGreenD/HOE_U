#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxRiverSectionAuthoring.generated.h"
class AHOERiverSplineActor;
class AHOERiverSectionActor;

/** Optional editor-only authoring. Generated actors carry persistent, independent runtime meshes. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxRiverSectionAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** bDisableSourceOutput is mandatory explicit opt-in. The source spline/profile are retained unchanged, preview/collision are suppressed. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|River",meta=(CPP_Default_MaxSectionLengthCm="20000.0",CPP_Default_bDisableSourceOutput="false"))
    static TArray<AHOERiverSectionActor*> BuildRiverSections(AHOERiverSplineActor* Source,float MaxSectionLengthCm,bool bDisableSourceOutput,FString& Status);
    /** Remove this source's generated output and restore its original display/collision flags. No landscape edits. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|River")
    static bool RestoreRiverSource(AHOERiverSplineActor* Source,FString& Status);
    /** Inspect actual installed meshes, including identical shared row values and nonoverlapping triangle intervals. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|River")
    static bool ValidateRiverSections(AHOERiverSplineActor* Source,FString& Status);
};
