#pragma once

#include "CoreMinimal.h"
#include "MedievalVillageLayout.h"

class ALandscape;
class ALandscapeProxy;
class UPCGPolyLineData;
class USplineComponent;
class UWorld;

namespace MedievalVillage::Terrain
{
    MEDIEVALVILLAGE_API Layout::FPath ReadSpline(USplineComponent* Spline, const FTransform& SourceTransform, float SampleStep);
    MEDIEVALVILLAGE_API Layout::FPath ReadPolyline(const UPCGPolyLineData* Polyline, const FTransform& SourceTransform, float SampleStep);
    MEDIEVALVILLAGE_API bool SampleLandscapeHeight(const TArray<TWeakObjectPtr<ALandscapeProxy>>& Landscapes, const FVector& World, float& Height);
    MEDIEVALVILLAGE_API bool SampleLayoutHeight(const TArray<TWeakObjectPtr<ALandscapeProxy>>& Landscapes, const FTransform& SourceTransform, float X, float Y, float& Height);
    MEDIEVALVILLAGE_API void FindLandscapes(UWorld* World, TArray<TWeakObjectPtr<ALandscapeProxy>>& OutLandscapes);

#if WITH_EDITOR
    MEDIEVALVILLAGE_API bool ApplyDeformation(ALandscape* Landscape, FGuid& LayerGuid, const FName& LayerName, const Layout::FSettings& Settings, const std::vector<Layout::FItem>& Items, const FTransform& SourceTransform, UObject* Owner, FString& Error);
#endif
}
