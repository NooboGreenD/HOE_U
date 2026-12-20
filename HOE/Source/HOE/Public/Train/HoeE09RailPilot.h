#pragma once

#include "GameFramework/Actor.h"
#include "HoeE09RailPilot.generated.h"

class AHoeRailNetwork;
class AHoeStationHub;
class AHoeTrainCar;
class USplineComponent;

/** Two ordinary services on the existing E09 directed tracks. No western home station or story train. */
UCLASS()
class HOE_API AHoeE09RailPilot : public AActor
{
	GENERATED_BODY()

public:
	AHoeE09RailPilot();
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** The production continental dispatcher replaces these two short test services. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|E09")
	bool bEnabled = false;

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|E09")
	TObjectPtr<AHoeRailNetwork> RailNetwork;
	/** Gallery, lock, junction; these are the existing hubs, not spawned substitutes. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|E09")
	TArray<TObjectPtr<AHoeStationHub>> PassengerHubs;
	/** Car-centre stopping point on the junction's existing goods/bypass track. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|E09")
	FVector DeliveryRailPoint = FVector::ZeroVector;
	/** Static goods on the new raised pad, revealed only after delivery. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|E09")
	TObjectPtr<AActor> DeliveryVisual;

	UFUNCTION(BlueprintCallable, Category = "HOE|E09")
	FString PilotReport() const;
	UFUNCTION(BlueprintCallable, Category = "HOE|E09")
	FVector PassengerAnchor() const;
	UFUNCTION(BlueprintCallable, Category = "HOE|E09", meta = (DevelopmentOnly))
	void SetAuditRate(float Rate);

private:
	struct FService
	{
		USplineComponent* Path = nullptr;
		TArray<int32> Lines;
		TArray<double> Sections;
		TArray<double> Points;
		TArray<double> Offsets;
		TArray<TWeakObjectPtr<AHoeTrainCar>> Cars;
		double Distance = 0;
		double Speed = 0;
		double Length() const { return Points.IsEmpty() ? 0.0 : Points.Last(); }
	};

	UPROPERTY(VisibleAnywhere, Category = "HOE|E09")
	TObjectPtr<USplineComponent> PassengerPath;
	UPROPERTY(VisibleAnywhere, Category = "HOE|E09")
	TObjectPtr<USplineComponent> FreightPath;
	UPROPERTY(ReplicatedUsing = OnRep_Delivery)
	bool bDelivered = false;
	UFUNCTION()
	void OnRep_Delivery();

	bool Setup();
	bool SelectItinerary(FService& Run, bool bFreight, const TArray<int32>& Platforms);
	bool SpawnFleet(FService& Run, bool bFreight);
	void PoseFleet(FService& Run);
	bool Move(FService& Run, double Limit, double Cruise, double Dt);
	void Step(double Dt);
	void ChoosePoints(const FService& Run);
	void Arrive(int32 Stop);
	bool Fail(const FString& Message);
	double FindAlong(const FService& Run, const FVector& Target) const;
	double Wrapped(const FService& Run, double S) const;

	FService Passenger, Freight;
	TArray<double> StationDistances;
	int32 Visits[3] = { 0, 0, 0 };
	int32 NextStop = 0;
	int32 DockedAt = -1;
	int32 SwitchChanges = 0;
	int32 CompletedLoops = 0;
	double StopSeconds = 0;
	double FreightStart = 0;
	double FreightDestination = 0;
	double NorthDeparture = 0;
	double MinimumSidingSeparation = 0;
	double MaxJoinGap = 0;
	double MaxJoinAngle = 0;
	double MaximumDockError = 0;
	double AuditRate = 1;
	double StartupSeconds = 0;
	TArray<double> NormalTickUs;
	bool bReady = false;
	bool bCargoInMotion = false;
	bool bObservedTurn = false;
	FString Fault;
};
