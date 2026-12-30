#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxNaturalPanelAuthoring.generated.h"
class AHOERoadProfileActor;
class AHOERiverSplineActor;
/** Explicit editor-only conveniences shared by panel and isolated QA. Never changes legacy presets. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxNaturalPanelAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Natural")
    static bool ApplyNaturalRoad(AHOERoadProfileActor* Road,bool bPresetRoadside,FString& Status);
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Natural")
    static bool ApplyNaturalRiver(AHOERiverSplineActor* River,FString& Status);
    /** Test exactly one common selected endpoint cluster from actual fitted crowns. No interior-crossing scan. */
    UFUNCTION(BlueprintCallable, Category="HOE|Forgebox|Natural")
    static bool PreviewRoadJunction(const TArray<AHOERoadProfileActor*>& Roads,TArray<bool>& TrimStarts,FVector& Center,FString& Status);
};

