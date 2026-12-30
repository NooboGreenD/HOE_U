#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEStandardRailVehicles.h"
#include "HOEForgeboxStandardRailAuthoring.generated.h"

UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxStandardRailAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Standard Rail")
    static AHOEStandardRailVehicle* CreateLocomotive(AHOERailRouteNetwork* Network,FHOERailCursor Cursor,FString& Error);
    /** Select a standard lead to append; choose any supported type repeatedly. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Standard Rail")
    static AHOEStandardRailWagon* AppendWagon(AHOEStandardRailVehicle* Lead,FName Kind,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Standard Rail")
    static AHOEStandardRailWagon* CreateParkedWagon(AHOERailRouteNetwork* Network,FHOERailCursor Cursor,FName Kind,FString& Error);
};
