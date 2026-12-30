#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HOEDistrictBlockActor.generated.h"
class USplineComponent;
class UStaticMesh;

/** A whole authored building, never rescaled. Local X runs along facade, local -Y faces street. */
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEDistrictHouse
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite) TObjectPtr<UStaticMesh> Mesh=nullptr;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector LocalMin=FVector(-400,-350,0);
    UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector LocalMax=FVector(400,350,800);
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double EntryLocalX=0.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double EntryWidthCm=120.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bFrontPositiveY=false;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEDistrictFootprint
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector2D Center=FVector2D::ZeroVector;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) FVector2D HalfSize=FVector2D(100,100);
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double YawDegrees=0.;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEDistrictSettings
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double StreetHalfWidthCm=300.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double FrontSetbackCm=150.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double SideClearanceCm=100.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double RearCourtyardCm=350.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double CornerBreakCm=1000.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double PassageIntervalCm=3500.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double PassageWidthCm=310.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) double MaxGroundVariationCm=35.;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) int32 Seed=1947;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bLeft=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite) bool bRight=true;
};
USTRUCT(BlueprintType)
struct HOEWORLDBUILDERRUNTIME_API FHOEDistrictLot
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) int32 CatalogIndex=INDEX_NONE;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) int32 SegmentIndex=INDEX_NONE;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) int32 Side=0;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) FTransform Transform=FTransform::Identity;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) FHOEDistrictFootprint House;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) FHOEDistrictFootprint Courtyard;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) FHOEDistrictFootprint Entry;
};
struct HOEWORLDBUILDERRUNTIME_API FHOEDistrictMath
{
    static bool Overlap(const FHOEDistrictFootprint& A,const FHOEDistrictFootprint& B,double Clearance=0.);
    static bool Pack(const TArray<FVector>& Frontage,const TArray<FHOEDistrictHouse>& Catalog,const FHOEDistrictSettings& Settings,const TArray<FHOEDistrictFootprint>& Protected,TArray<FHOEDistrictLot>& Out,FString& Status);
};
/** Authoring source only; generated whole building actors have independent identities. */
UCLASS(BlueprintType)
class HOEWORLDBUILDERRUNTIME_API AHOEDistrictBlockActor:public AActor
{
    GENERATED_BODY()
public:
    AHOEDistrictBlockActor();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|District") TObjectPtr<USplineComponent> Frontage;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|District") TArray<FHOEDistrictHouse> Catalog;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|District") FHOEDistrictSettings Settings;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="HOE|District") TArray<FHOEDistrictFootprint> ProtectedFootprints;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|District") FGuid OwnershipGuid;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|District") TArray<FGuid> OutputActorGuids;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly,Category="HOE|District") TArray<FHOEDistrictLot> InstalledLots;
};
