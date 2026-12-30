#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxFortressTowerGateAuthoring.generated.h"

class UBlueprint;
class UStaticMesh;

/** Optional tower/gate art swap on the separately duplicated detailed wall BP.
 * Never writes a source BP, modifies an existing map, or changes the generator's
 * scales, doors, stairs, gate slots, spacing, roof landings, or original assets.
 */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxFortressTowerGateAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool ConfigureTowerGateVariant(UBlueprint* Variant, UStaticMesh* ShellSector, UStaticMesh* DoorSector,
        UStaticMesh* ObservationRoof, UStaticMesh* FixedGate, bool bRestorePrototype, FString& Report);

    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool InspectTowerGateVariant(UBlueprint* Variant, UStaticMesh* ShellSector, UStaticMesh* DoorSector,
        UStaticMesh* ObservationRoof, UStaticMesh* FixedGate, bool bExpectDetailed, FString& Report);
};