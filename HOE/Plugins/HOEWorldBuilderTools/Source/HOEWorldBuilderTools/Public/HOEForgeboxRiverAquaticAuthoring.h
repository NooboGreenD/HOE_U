#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEForgeboxRiverAquaticAuthoring.generated.h"
class AHOERiverSplineActor;
class AHOERiverAquaticSectionActor;
class UStaticMesh;
/** Explicit optional bed-anchored plant dressing. No Landscape or water edits, no automatic foam from plants. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxRiverAquaticAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|River Plants")
    static TArray<AHOERiverAquaticSectionActor*> BuildAquaticPlants(AHOERiverSplineActor* Source,const TArray<UStaticMesh*>& Species,
        float SectionLengthCm,int32 Seed,float Density,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|River Plants")
    static bool RemoveAquaticPlants(AHOERiverSplineActor* Source,FString& Status);
};
