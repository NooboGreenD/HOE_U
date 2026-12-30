#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOERailRouteNetwork.h"
#include "HOEForgeboxRailAuthoring.generated.h"

class AHOERailVehiclePrototype;
class AHOERailWagonPrototype;
class APlayerController;

UENUM(BlueprintType)
enum class EHOEForgeboxWagonKind : uint8
{
    Ore, Water, Timber, Freight, Passenger
};

/** Editor-only, explicit and undoable authoring of R479 measurement kits.
 * The runtime follows the same route-space math; no gameplay coupling or collision is implied.
 */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxRailAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static AHOERailVehiclePrototype* CreateLocomotive(AHOERailRouteNetwork* Network, FHOERailCursor Cursor, FString& Error);
    /** Opt-in visual-only swap of the verified R479 PBR kit, or restore the original measurement meshes. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static bool SetLocomotiveArt(AHOERailVehiclePrototype* Lead, bool bDetailed, FString& Error);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static AHOERailWagonPrototype* AppendWagon(AHOERailVehiclePrototype* Lead, EHOEForgeboxWagonKind Kind, FString& Error);
    /** Independent parked wagon; no locomotive ownership and no new route geometry. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Rail")
    static AHOERailWagonPrototype* CreateParkedWagon(AHOERailRouteNetwork* Network,FHOERailCursor Cursor,EHOEForgeboxWagonKind Kind,FString& Error);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static bool RefitConsist(AHOERailVehiclePrototype* Lead, FString& Error);
    /** Materialize a measured right-hand R479 turnout template on a unit-scale, level TargetPoint. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static AHOERailRouteNetwork* CreateTurnoutAssembly(AActor* PlacementAnchor, FString& Error);
    /** Materialize a measured indexed four-port turntable template on a unit-scale, level TargetPoint. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static AHOERailRouteNetwork* CreateTurntableAssembly(AActor* PlacementAnchor, FString& Error);
    /** Create and attach only a new assembly, keeping the existing network and actor bindings. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Rail")
    static AHOERailRouteNetwork* AttachNewRailAssembly(AHOERailRouteNetwork* Target,AActor* PlacementAnchor,bool bTurntable,FString& Error);
    /** PIE-only regression helper; routes only navigation keys to a focused rail console, never the desktop. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Tests")
    static bool TestFocusedRailConsoleKey(FName KeyName);
    /** PIE-only inject into the possessed local character's existing narrow-rail EnhancedInput action. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Tests")
    static bool TestInjectRailAction(APlayerController* Controller,FName ActionName,float Axis=1.f); 

};
