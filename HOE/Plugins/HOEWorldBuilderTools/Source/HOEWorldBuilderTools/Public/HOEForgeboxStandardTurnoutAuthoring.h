#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEStandardRailTurnout.h"
#include "HOEForgeboxStandardTurnoutAuthoring.generated.h"

UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxStandardTurnoutAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    /** Append a measured right-hand switch, straight extension and parallel dead-end siding at a free level standard terminal. */
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Standard Rail")
    static AHOEStandardRailTurnout* AppendRightTurnout(AHOERailRouteNetwork* Network,int32 StemSegmentIndex,bool bAtEnd,float ContinuationLengthCm,FString& Error);
};