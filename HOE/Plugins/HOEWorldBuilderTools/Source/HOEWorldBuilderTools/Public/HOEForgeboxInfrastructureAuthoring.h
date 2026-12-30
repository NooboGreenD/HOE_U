#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxInfrastructureAuthoring.generated.h"
class AHOEWorldSplineActor;
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxInfrastructureAuthoring:public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Replace only selected steam pipe visual layers with approved authored modules; spline is untouched. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Infrastructure")
    static bool ApplyDetailedSteamPipe(AHOEWorldSplineActor* Actor,FString& Error);
    /** Wall base/top datum and optional quay walkway; route and terrain unchanged. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Infrastructure")
    static bool ApplyDetailedRetainingQuay(AHOEWorldSplineActor* Actor,float WallHeightCm,FString& Error);
};