#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxFortressStairStoneAuthoring.generated.h"
class UBlueprint;
class UStaticMesh;
/** Opt-in art-only role substitution on independently duplicated Detailed candidate.
 * Does not edit accepted Detailed/legacy assets, maps, stair/tower placement or collision geometry.
 */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxFortressStairStoneAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool ConfigureStairStoneVariant(UBlueprint* Variant, UStaticMesh* CurvedTread, UStaticMesh* StraightTread,
        UStaticMesh* RadialLanding, UStaticMesh* MiddlePlatform, UStaticMesh* FixedGate, bool bRestoreOriginal, FString& Report);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool InspectStairStoneVariant(UBlueprint* Variant, UStaticMesh* CurvedTread, UStaticMesh* StraightTread,
        UStaticMesh* RadialLanding, UStaticMesh* MiddlePlatform, UStaticMesh* FixedGate, bool bExpectCandidate, FString& Report);
};
