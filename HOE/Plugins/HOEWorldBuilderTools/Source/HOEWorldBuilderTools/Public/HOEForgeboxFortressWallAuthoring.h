#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxFortressWallAuthoring.generated.h"

class AActor;
class UBlueprint;
class UStaticMesh;

/**
 * Opt-in wall kit. This helper intentionally accepts ONLY a separately duplicated
 * fortress BP in the Forgebox kit folder. It never writes to the original BP or
 * replaces existing level actors, and leaves gates/towers/interiors unchanged.
 */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxFortressWallAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Swap or restore the four exact wall art references on the separate variant. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool ConfigureWallVariant(UBlueprint* Variant, UStaticMesh* StraightCore, UStaticMesh* CurvedCore,
        UStaticMesh* StraightParapet, UStaticMesh* CurvedParapet, bool bRestorePrototype, FString& Report);

    /** Read literal/template references after Undo/Redo without writing to either BP. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool InspectWallVariant(UBlueprint* Variant, UStaticMesh* StraightCore, UStaticMesh* CurvedCore,
        UStaticMesh* StraightParapet, UStaticMesh* CurvedParapet, bool bExpectDetailed, FString& Report);

    /** Fixture-only construction entry for independent Python verification. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Fortress")
    static bool RebuildFixtureWall(AActor* Actor, FString& Report);

};
