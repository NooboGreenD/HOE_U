#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxFortressDecorAuthoring.generated.h"

class AActor;

/** Explicit, reversible, showcase-only wall dressing proof. Does not change the
 * detailed Blueprint, source walls, or any generated structural mesh component.
 * Re-run after structural spline edits; no hidden automatic scatter/migration.
 */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxFortressDecorAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool ApplyShowcaseScuppers(AActor* Wall, bool bEnable, FString& Report);
};