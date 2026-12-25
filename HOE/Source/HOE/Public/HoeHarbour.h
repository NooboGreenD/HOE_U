#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HoeHarbour.generated.h"

class AStaticMeshActor;
class ACharacter;
class AHoeSeaVolume;

UCLASS()
class HOE_API AHoeHarbour : public AActor
{
    GENERATED_BODY()
public:
    AHoeHarbour();
    virtual void BeginPlay() override;
    UFUNCTION(BlueprintCallable, Category="Boats")
    void RegisterSkiff(AStaticMeshActor* Boat);
    UPROPERTY(EditInstanceOnly) TArray<TObjectPtr<AStaticMeshActor>> Skiffs;
    UPROPERTY(EditInstanceOnly) TArray<FVector> Landings;
    UPROPERTY(EditInstanceOnly) TArray<TObjectPtr<AStaticMeshActor>> Ships;
    UPROPERTY(EditInstanceOnly) TArray<float> FreightKg;
    virtual void Tick(float Dt) override;
    virtual void CalcCamera(float Dt, FMinimalViewInfo& View) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
#if WITH_EDITOR
    UFUNCTION(BlueprintCallable,CallInEditor) int32 TestHarbour();
    UFUNCTION(BlueprintCallable) float TestSkiffRun(int32 Index, float Seconds, float Power, float Rudder);
    UFUNCTION(BlueprintCallable) void TestHelmKey(bool Pressed);
    UFUNCTION(BlueprintCallable) void TestPier(int32 Pier);
    UFUNCTION(BlueprintCallable) int32 TestWestPassage();
    UFUNCTION(BlueprintCallable) int32 HelmIndex() const { return Active; }
#endif
private:
    TWeakObjectPtr<ACharacter> Rider;
    TWeakObjectPtr<APlayerController> Helm;
    int32 Active = INDEX_NONE;
    float Speed = 0;
    FVector Departure;
    double Waterline=0.;
    FDelegateHandle SpawnHandle;
    void LevelLoaded(ULevel* Level,UWorld* World);
    void ActorSpawned(AActor* Actor);
    TMap<FString,TWeakObjectPtr<AStaticMeshActor>> StreamedBoats;
    void Board(ACharacter* Player, int32 Index);
    void Leave(const FVector& Point);
    void Sail(float Dt, float Power, float Rudder);
    TWeakObjectPtr<AHoeSeaVolume> Sea;
    bool Clear(const FVector& Start, const FVector& Point, const FRotator& Yaw, double TurnPadding) const;
    bool SwimExit(FVector& Point) const;
};
