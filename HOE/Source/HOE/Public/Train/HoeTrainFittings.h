#pragma once
#include "Interaction/HoeInteractable.h"
#include "HoeTrainFittings.generated.h"

class ACharacter;
class UHoeSmokeTrailComponent;
class UStaticMeshComponent;

UCLASS()
class HOE_API AHoeLibraryLadder : public AHoeInteractable
{
    GENERATED_BODY()
public:
    AHoeLibraryLadder();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual bool CanInteract(const APawn* User) const override;
    virtual void Interact(APawn* User) override;
    virtual void Tick(float Dt) override;
    FString Prompt() const;

private:
    UPROPERTY(ReplicatedUsing=OnRep_Climber)
    TObjectPtr<ACharacter> Climber;

    UFUNCTION()
    void OnRep_Climber(ACharacter* Previous);
    void Release();
    bool Clear(const FVector& Point,const ACharacter* Ignore) const;
    double PushTarget(const APawn* User) const;
    double StartX=0., GoalX=0., Stroke=0., Duration=0., Height=0.;
    bool bReturning=false;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Frame;
    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> Rollers;
};

UCLASS()
class HOE_API AHoeBlowdownValve : public AHoeInteractable
{
    GENERATED_BODY()
public:
    AHoeBlowdownValve();
    virtual void BeginPlay() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    virtual bool CanInteract(const APawn* User) const override;
    virtual void Interact(APawn* User) override;
    virtual void Tick(float Dt) override;
    FString Prompt() const;
private:
    UPROPERTY(Replicated)
    bool bOpen=false;
    float Turn=0.f;
    float Hold=0.f;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Wheel;
    UPROPERTY()
    TObjectPtr<UHoeSmokeTrailComponent> Steam;
};
