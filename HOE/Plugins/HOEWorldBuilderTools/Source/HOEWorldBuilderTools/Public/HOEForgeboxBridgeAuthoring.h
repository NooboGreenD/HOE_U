#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOERigidBridgeActor.h"
#include "HOEStairActor.h"
#include "HOEBridgeModuleKit.h"
#include "HOEForgeboxBridgeAuthoring.generated.h"
class AHOERopeBridgeActor;
class AHOEWorldSplineActor;

/** Editor-only construction from two explicitly selected markers; does not modify either marker or terrain. */
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxBridgeAuthoring : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Bridge")
    static AHOERopeBridgeActor* CreateRopeBridge(AActor* StartMarker,AActor* EndMarker,float SagCm,float WidthCm,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Bridge")
    static AHOERopeBridgeActor* CreateDetailedRopeBridge(AActor* StartMarker,AActor* EndMarker,float SagCm,float WidthCm,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Bridge")
    static AHOERigidBridgeActor* CreateRigidBridge(AActor* StartMarker,AActor* EndMarker,EHOERigidBridgeStyle Style,float MaxSpanCm,float WidthCm,float FoundationDepthCm,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Stair")
    static AHOEStairActor* CreateStair(AActor* MarkerA,AActor* MarkerB,float MaxRiserCm,float LandingLengthCm,int32 MaxStepsPerFlight,float WidthCm,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Stair")
    static AHOEStairActor* CreateDetailedStair(AActor* MarkerA,AActor* MarkerB,float MaxRiserCm,float LandingLengthCm,int32 MaxStepsPerFlight,float WidthCm,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Bridge")
    static AHOEBridgeKitActor* CreateExactKitBridge(AActor* StartMarker,AActor* EndMarker,UHOEBridgeModuleKit* Kit,FString& Error);
    UFUNCTION(BlueprintCallable,Category="HOE|Forgebox|Bridge")
    static AHOEBridgeKitActor* CreateExactKitBridgeFromSpline(AHOEWorldSplineActor* Spline,UHOEBridgeModuleKit* Kit,FString& Error);
};
