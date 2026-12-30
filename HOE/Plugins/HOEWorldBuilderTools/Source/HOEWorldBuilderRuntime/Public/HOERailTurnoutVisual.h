#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOERailTurnoutVisual.generated.h"

class AHOERailRouteNetwork;
class UStaticMeshComponent;
class UTextRenderComponent;
class UPointLightComponent;
class ACharacter;

/** Local mesh pivot in the straight and diverging pose; render-only. */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOERailTurnoutPartPose
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FVector StraightLocation=FVector::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FVector DivergingLocation=FVector::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FRotator StraightRotation=FRotator::ZeroRotator;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rail") FRotator DivergingRotation=FRotator::ZeroRotator;
    FTransform Sample(float Alpha) const;
};

/** A local visual for an always-loaded authoritative junction. No client RPC.
 *  Level/player interaction code must validate permission, range and ownership.
 */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOERailTurnoutVisual : public AActor
{
    GENERATED_BODY()
public:
    AHOERailTurnoutVisual();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") TObjectPtr<AHOERailRouteNetwork> RouteNetwork;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") FName JunctionNode;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") FName StraightBranch;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail") FName DivergingBranch;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rail",meta=(ClampMin="0.1",ClampMax="30")) float ThrowSeconds=1.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Authoring",meta=(ClampMin="0",ClampMax="1")) float PreviewAlpha=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") float VisualAlpha=0.f;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> Fixed;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> BladeStraight;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> BladeBranch;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> Crossing;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> ClassicFrog;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> Lever;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|Rail") TObjectPtr<UStaticMeshComponent> Stretcher;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FHOERailTurnoutPartPose BladeStraightPose;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FHOERailTurnoutPartPose BladeBranchPose;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FHOERailTurnoutPartPose CrossingPose;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FHOERailTurnoutPartPose LeverPose;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Rig") FHOERailTurnoutPartPose StretcherPose;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Rail") bool RequestSwitch(bool bDiverging);
    UFUNCTION(BlueprintPure,Category="HOE|Rail") bool CanUseLever(ACharacter* Player)const;
    UFUNCTION(BlueprintPure,Category="HOE|Rail") FName GetLeverStatus()const;
    UFUNCTION(BlueprintCallable,BlueprintAuthorityOnly,Category="HOE|Rail") bool RequestPlayerSwitch(ACharacter* Player);
    static AHOERailTurnoutVisual* FindNearbyLever(ACharacter* Player);
    UFUNCTION(BlueprintCallable,Category="HOE|Authoring",CallInEditor) void RefreshPreview();
    virtual void Tick(float DeltaSeconds) override;
    virtual void OnConstruction(const FTransform& Transform) override;
private:
    bool HasValidBinding() const;
    void ApplyAlpha(float Alpha);
    void RefreshProtectionSignals(bool bReposition);
    UPROPERTY() TArray<TObjectPtr<UTextRenderComponent>> ProtectionSigns;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ProtectionPosts;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ProtectionBoards;
    UPROPERTY() TArray<TObjectPtr<UTextRenderComponent>> ProtectionLenses;
    UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> ProtectionLights;
    TArray<FString> LastProtectionLabels;
};
