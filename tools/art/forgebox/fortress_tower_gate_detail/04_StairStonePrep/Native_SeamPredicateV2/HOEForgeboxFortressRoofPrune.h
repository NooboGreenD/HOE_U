#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxFortressRoofPrune.generated.h"
class AActor;
/** Candidate-only runtime-safe function for a future explicit construction-script hook.
 * Refuses removal until actual generated roof collision supports all duplicate tread samples.
 * The accepted original and StairStone checkpoint classes are never eligible.
 */
UCLASS()
class HOEWORLDBUILDERRUNTIME_API UHOEForgeboxFortressRoofPrune : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress", meta=(DefaultToSelf="Wall"))
    static bool PruneVerifiedRoofTreads(AActor* Wall,bool bApply,FString& Report);
};
