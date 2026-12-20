#pragma once

#include "GameFramework/Actor.h"
#include "HoeContinentalDispatcher.generated.h"

class AHoeRailNetwork;
class AHoeTrainCar;
class USplineComponent;
class FJsonObject;

/** Ordinary passenger and freight services on the eastern directed network. */
UCLASS()
class HOE_API AHoeContinentalDispatcher : public AActor
{
	GENERATED_BODY()
public:
	AHoeContinentalDispatcher();
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|Continental")
	TObjectPtr<AHoeRailNetwork> RailNetwork;
	/** Packaged JSON produced by tools/world/continental_timetable.py. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "HOE|Continental")
	FString TimetableFile = TEXT("HOE/World/ContinentalTimetable.json");

	UFUNCTION(BlueprintCallable, Category = "HOE|Continental")
	FString GetTimetableText(const FString& From, const FString& To) const;
	UFUNCTION(BlueprintCallable, Category = "HOE|Continental")
	FString GetNextTrainText(const FString& From, const FString& To) const;
	UFUNCTION(BlueprintCallable, Category = "HOE|Continental")
	FString DispatchReport() const;
	UFUNCTION(BlueprintCallable, Category = "HOE|Continental", meta = (DevelopmentOnly))
	void SetAuditRate(float Rate);
	static AHoeContinentalDispatcher* Find(const UWorld* World);

	/** One reservation for reversed duplicates and platform/bypass variants. */
	static bool ReserveBlock(const AHoeRailNetwork* Network, int32 Line, const FString& Owner);
	static void ReleaseBlocks(const UWorld* World, const FString& Owner);

private:
	struct FStop
	{
		FString Title;
		int32 Edge = 0;
		double Distance = 0.0;
		double Minute = 0.0;
	};
	struct FService
	{
		FString Id;
		bool bFreight = false;
		double Phase = 0.0;
		double Dwell = 32.0;
		double Cruise = 1200.0;
		double Period = 0.0;
		double Length = 0.0;
		double Distance = 0.0;
		double Speed = 0.0;
		double StopLeft = 0.0;
		int32 NextStop = 0;
		int32 Visits = 0;
		int32 Loops = 0;
		int32 BlockWaits = 0;
		TArray<int32> Roles;
		TArray<int32> Lines;
		TArray<double> Starts;
		TArray<FStop> Stops;
		TArray<double> Offsets;
		TArray<TWeakObjectPtr<AHoeTrainCar>> Cars;
		USplineComponent* Path = nullptr;
		TSet<int32> Reserved;
	};
	bool Load();
	bool SetupService(FService& Service, const TSharedPtr<FJsonObject>& Json, int32 Index);
	void SpawnService(FService& Service);
	void StepService(FService& Service, double Dt);
	void PoseService(FService& Service);
	int32 EdgeAt(const FService& Service, double Distance) const;
	double Wrap(const FService& Service, double Distance) const;
	bool ReserveExtent(FService& Service);
	double BlockLimit(const FService& Service) const;
	double ScheduleMinute() const;
	void SetInitialScheduleState(FService& Service);
	static FString BlockKey(const AHoeRailNetwork* Network, int32 Line);

	TArray<FService> Services;
	TArray<TObjectPtr<USplineComponent>> Paths;
	double Startup = 0.0;
	double AuditRate = 1.0;
	bool bReady = false;
	FString Fault;
};
