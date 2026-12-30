#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERoadProfileActor.h"
#include "HOERoadSectionActor.generated.h"

class UProceduralMeshComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;
class UPointLightComponent;

/** Independent, serialized static road output: no authoring actor hard reference or runtime spline rebuild. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERoadSectionActor : public AActor
{
    GENERATED_BODY()
public:
    AHOERoadSectionActor();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") TObjectPtr<UProceduralMeshComponent> RoadMesh;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> FencePosts;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> FencePanels;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Roadside") TObjectPtr<UHierarchicalInstancedStaticMeshComponent> LampPosts;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Roadside") TArray<TObjectPtr<UPointLightComponent>> LampLightComponents;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") FGuid SourceGuid;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") int32 SectionIndex=INDEX_NONE;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") double SourceStartCm=0.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") double SourceEndCm=0.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") double MaxSectionLengthCm=20000.;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Road Section") int32 StationCount=0;
#if WITH_EDITORONLY_DATA
    UPROPERTY() bool bSourceStateCaptured=false;
    UPROPERTY() bool bSourceEditorOnly=false;
    UPROPERTY() bool bSourceHidden=false;
    UPROPERTY() bool bSourceCollision=true;
    UPROPERTY() bool bSourceRoadVisible=true;
    UPROPERTY() bool bSourcePostsVisible=true;
    UPROPERTY() bool bSourcePanelsVisible=true;
    UPROPERTY() bool bSourceLampsVisible=true;
    UPROPERTY() TArray<bool> SourceLightVisibility;
#endif
    void Install(const FHOERoadSectionPlan& Plan,const TArray<UMaterialInterface*>& Materials,UStaticMesh* PostMesh,UStaticMesh* PanelMesh,bool bRoadCollision,bool bFenceCollision,UStaticMesh* LampMesh,const FHOERoadProfile& Profile);
};
