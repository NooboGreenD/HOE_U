#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxFortressGateSeamAuthoring.generated.h"
class UBlueprint;
class UStaticMesh;
class AActor;
/** Opt-in exact 3cm gate side parapet seam trim on a further duplicate only. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxFortressGateSeamAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool ConfigureGateSeamVariant(UBlueprint* Variant, UStaticMesh* Gate, bool bRestoreOriginal, FString& Report);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool InspectGateSeamVariant(UBlueprint* Variant, UStaticMesh* Gate, bool bExpectCandidate, FString& Report);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool InspectConstructionGraph(UBlueprint* Variant,FString& Report);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool ApplyRoofPruneTransaction(AActor* Wall,bool bApply,FString& Report);
};

