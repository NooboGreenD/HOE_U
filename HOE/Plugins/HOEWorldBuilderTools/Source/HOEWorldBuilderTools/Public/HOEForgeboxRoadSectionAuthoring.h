#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOERoadProfileActor.h"
#include "HOEForgeboxRoadSectionAuthoring.generated.h"
class AHOERoadProfileActor;
class AHOERoadSectionActor;

/** Optional road split tooling; no legacy family or accepted map modifications. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxRoadSectionAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Same explicit profile creation backend used by the Forgebox panel; creates only new authored-datum road, never sculpts Landscape. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road") static AHOERoadProfileActor* CreateRoadProfile(EHOERoadProfileKind Kind,FVector Location,FString& Status);
    /** Explicit true required to suppress source road/fences/collision. Original spline/profile remain editable. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road",meta=(CPP_Default_MaxSectionLengthCm="20000.0",CPP_Default_bDisableSourceOutput="false"))
    static TArray<AHOERoadSectionActor*> BuildRoadSections(AHOERoadProfileActor* Source,float MaxSectionLengthCm,bool bDisableSourceOutput,FString& Status);
    /** Check actual installed row attributes, exact seams, unique fence ownership and up-to-date source datum. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road") static bool ValidateRoadSections(AHOERoadProfileActor* Source,FString& Status);
    /** Remove this source's generated output and restore its previous mesh/collision/editor-only flags. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Road") static bool RestoreRoadSource(AHOERoadProfileActor* Source,FString& Status);
};

