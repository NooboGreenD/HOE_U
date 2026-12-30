#pragma once

#include "CoreMinimal.h"
#include "Interaction/HoeInteractable.h"
#include "HoeQuarryHoist.generated.h"

class ACharacter;
class UStaticMeshComponent;

UENUM()
enum class EHoePitCycle : uint8
{
    Rim, Lowering, Landing, Sending, Filling, Returning, Raising
};

USTRUCT()
struct FHoePitTrip
{
    GENERATED_BODY()

    UPROPERTY() EHoePitCycle Phase = EHoePitCycle::Rim;
    UPROPERTY() double Began = 0;
    UPROPERTY() double NextLoad = 0;
    UPROPERTY() bool bFull = false;
    UPROPERTY() uint32 Revision = 1;
    UPROPERTY() double PublicAt = 0;
    UPROPERTY() TArray<int32> Claimants;
    UPROPERTY() TArray<FString> Volunteers;
};

/** One independent incline and its captive ore truck. Local X runs into the adit. */
UCLASS()
class HOE_API AHoeQuarryHoist : public AActor
{
    GENERATED_BODY()

public:
    AHoeQuarryHoist();
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mine") TObjectPtr<UStaticMeshComponent> Deck;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mine") TObjectPtr<UStaticMeshComponent> Truck;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mine") TObjectPtr<UStaticMeshComponent> Ore;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mine") TObjectPtr<UStaticMeshComponent> FrontAxle;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mine") TObjectPtr<UStaticMeshComponent> RearAxle;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Mine") TObjectPtr<UStaticMeshComponent> Drum;
    UPROPERTY(EditInstanceOnly, Category="Mine") FVector UpperOffset = FVector(0,0,2000);
    UPROPERTY(EditInstanceOnly, Category="Mine") double TrackCm = 2400;
    UPROPERTY(EditInstanceOnly, Category="Mine") int32 Tier = 1;

    UFUNCTION(BlueprintPure, Category="Mine") FString CycleName() const;
    FString Prompt(bool bUpper, bool bLoader) const;
    uint32 Revision() const { return Trip.Revision; }
    void Operate(APawn* Pawn, bool bUpper, bool bLoader, uint8 Mode);
    bool CanClaim(const APawn* Pawn) const;

private:
    UPROPERTY(ReplicatedUsing=OnRep_Trip) FHoePitTrip Trip;
    UFUNCTION() void OnRep_Trip();
    TArray<TWeakObjectPtr<ACharacter>> Riders;
    TArray<TWeakObjectPtr<APlayerState>> Crew;
    TArray<FString> ClaimIds;
    friend class FHoeQuarryTest;
    friend class FHoeQuarryNetProbe;
    bool bPaying = false;
    TWeakObjectPtr<AActor> SortingBench;
    double Clock() const;
    double Duration() const;
    void Animate(double Fraction);
    void Start(EHoePitCycle Phase);
    bool OnDeck(const ACharacter* Person) const;
    void Board();
    void Release();
};

UCLASS()
class HOE_API AHoeQuarryControl : public AHoeInteractable
{
    GENERATED_BODY()

public:
    AHoeQuarryControl();
    UPROPERTY(EditInstanceOnly, Category="Mine") TObjectPtr<AHoeQuarryHoist> Hoist;
    UPROPERTY(EditInstanceOnly, Category="Mine") bool bUpper = false;
    UPROPERTY(EditInstanceOnly, Category="Mine") bool bLoader = false;
    virtual bool CanInteract(const APawn* Interactor) const override;
    virtual void Interact(APawn* Interactor) override;
    virtual bool IsSorter() const { return false; }
    uint32 Revision() const;
    void Request(APawn* Pawn, uint32 Expected, uint8 Mode);
    virtual void ApplyGreyboxPalette() override {}
    UFUNCTION(BlueprintPure, Category="Mine") FString GetPromptText() const;
};

/** Upper landing I. Spawned by its hoist, no new world partition packages. */
UCLASS()
class HOE_API AHoeQuarrySorter : public AHoeQuarryControl
{
    GENERATED_BODY()
public:
    AHoeQuarrySorter();
    virtual bool IsSorter() const override { return true; }
    virtual void BeginPlay() override;
};
