#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "HOEDistrictBlockActor.h"
#include "HOEForgeboxDistrictAuthoring.generated.h"
UCLASS()
class HOEWORLDBUILDERTOOLS_API UHOEForgeboxDistrictAuthoring:public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable,Category="HOE|District") static AHOEDistrictBlockActor* CreateDistrictSource(FVector Location,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|District") static bool MeasureHouseMesh(UStaticMesh* Mesh,double EntryLocalX,double EntryWidthCm,bool bFrontPositiveY,FHOEDistrictHouse& House,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|District") static TArray<FHOEDistrictLot> PreviewDistrict(AHOEDistrictBlockActor* Source,const TArray<AActor*>& GroundActors,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|District") static bool CommitDistrict(AHOEDistrictBlockActor* Source,const TArray<AActor*>& GroundActors,const TArray<FHOEDistrictLot>& ApprovedPreview,bool bExplicitCommit,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|District") static bool ValidateDistrict(AHOEDistrictBlockActor* Source,FString& Status);
    UFUNCTION(BlueprintCallable,Category="HOE|District") static bool RestoreDistrict(AHOEDistrictBlockActor* Source,FString& Status);
};
