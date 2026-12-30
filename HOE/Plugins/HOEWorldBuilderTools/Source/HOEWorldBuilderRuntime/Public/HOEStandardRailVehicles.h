#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "HOERailVehiclePrototype.h"
#include "HOEStandardRailVehicles.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

UENUM(BlueprintType)
enum class EHOEStandardRailRenderRole : uint8
{
    Fixed, Wheelset, Bogie, SideRod, ConnectingRod
};

/** Imported, measured X-forward rigid part. Pivot and dimensions are cm from running head. */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEStandardRailRenderPart
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TObjectPtr<UStaticMesh> Mesh;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") EHOEStandardRailRenderRole Role=EHOEStandardRailRenderRole::Fixed;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") FVector Pivot=FVector::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") float WheelRadiusCm=50.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") FVector CrankBase=FVector(24,0,0);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") FVector Crosshead=FVector::ZeroVector;
};

/** Editable measured asset recipe. Native editor buttons load only the standard family definitions. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API UHOEStandardRailDefinition : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") bool bLocomotive=false;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TObjectPtr<UStaticMesh> Body;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TObjectPtr<UStaticMesh> FrontWheel;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TObjectPtr<UStaticMesh> RearWheel;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TObjectPtr<UStaticMesh> FrontCoupler;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TObjectPtr<UStaticMesh> RearCoupler;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Rig") TArray<FHOEStandardRailRenderPart> Parts;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float GaugeCm=143.5f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float AxleLoadTonnes=16.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float FrontPinCm=400.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float RearPinCm=400.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float FrontKingpinCm=245.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float RearKingpinCm=245.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Profile") float WheelRadiusCm=50.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Driver") FVector Seat=FVector(-523,-82,262);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Driver") FVector Entry=FVector(-708,-186,90);
};
UENUM(BlueprintType)
enum class EHOEStandardHeadlampMode : uint8 { Auto, ForceOn, ForceOff };

USTRUCT()
struct HOEWORLDBUILDERRUNTIME_API FHOEStandardBufferRuntime
{
    GENERATED_BODY()
    UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Heads;
    UPROPERTY(Transient) TArray<FVector> Pivots;
    UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Saddle;
    bool bReady=false;
};
void InitStandardBufferRig(AActor* Owner,UStaticMeshComponent* Body,FHOEStandardBufferRuntime& Rig,bool bLocomotive);
void UpdateStandardBufferRig(AActor* Owner,FHOEStandardBufferRuntime& Rig);
/** Full-size family only. Existing R479 actor has no dependency on this rendering rig. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEStandardRailVehicle : public AHOERailVehiclePrototype
{
    GENERATED_BODY()
public:
    AHOEStandardRailVehicle();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rig") TArray<FHOEStandardRailRenderPart> StandardParts;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Transient,Category="HOE|Standard Rig") TArray<TObjectPtr<UStaticMeshComponent>> StandardComponents;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Standard Rig") void RebuildStandardRig();
    UFUNCTION(BlueprintPure,Category="HOE|Standard Rig") bool ValidateStandardRig()const;
    virtual void OnConstruction(const FTransform& Transform)override;
    virtual void Tick(float DeltaSeconds)override;
    virtual bool RequestDriverLantern(ACharacter* Candidate)override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const override;
    UPROPERTY(Replicated,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rail") EHOEStandardHeadlampMode HeadlampMode=EHOEStandardHeadlampMode::Auto;
    void UpdateHeadlampFromWorldHour(double Hour);
    static bool AutoHeadlampAtHour(double Hour,bool bWasOn,bool bKnown);
protected:
    virtual void BeginPlay()override;
private:
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> StandardLampMaterial;
    UPROPERTY(Transient) FHOEStandardBufferRuntime BufferRig;
    bool bLampApplied=false,bLastLampOn=false;
    bool bClockKnown=false,bAutoLamp=false;
    double LastClockHour=12.;
    void ApplyHeadlampMode();
    bool bRigPoseValid=false;
    double LastRigTravel=0.;
    FTransform LastRigPose=FTransform::Identity;
};

/** Full-size coach/freight art with independently articulating bogies and wheelsets.
 * The existing follower math still places the long body by its two kingpins.
 */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEStandardRailWagon : public AHOERailWagonPrototype
{
    GENERATED_BODY()
public:
    AHOEStandardRailWagon();
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rig") TObjectPtr<AHOERailRouteNetwork> RenderNetwork;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|Standard Rig") TArray<FHOEStandardRailRenderPart> StandardParts;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Transient,Category="HOE|Standard Rig") TArray<TObjectPtr<UStaticMeshComponent>> StandardComponents;
    UFUNCTION(BlueprintCallable,CallInEditor,Category="HOE|Standard Rig") void RebuildStandardRig();
    UFUNCTION(BlueprintPure,Category="HOE|Standard Rig") bool ValidateStandardRig()const;
    virtual void OnConstruction(const FTransform& Transform)override;
    virtual void Tick(float DeltaSeconds)override;
    virtual bool FindAccessAction(ACharacter* Player,uint8& Action,FVector& Location)const override;
    virtual bool RequestAccessAction(ACharacter* Player,uint8 Action)override;
    virtual FString AccessActionLabel(uint8 Action)const override;
    virtual bool CanSecureForTravel()const override;
    virtual void SecureForTravel()override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const override;
    UPROPERTY(ReplicatedUsing=OnRep_StandardDoors,VisibleAnywhere,BlueprintReadOnly,Category="HOE|Standard Rig") TArray<uint8> StandardDoorStates;
protected:
    virtual void BeginPlay()override;
private:
    UPROPERTY(Transient) FHOEStandardBufferRuntime BufferRig;
    UFUNCTION() void OnRep_StandardDoors();
    void ApplyStandardDoors();
    bool GetDoorPoses(int32 Index,FTransform& Open,FTransform& Closed,FVector& Target)const;
    bool StandardDoorClear(int32 Index)const;

    bool bRigPoseValid=false;
    double LastRigTravel=0.;
    FTransform LastRigPose=FTransform::Identity;
};
