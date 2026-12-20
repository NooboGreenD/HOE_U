#include "Train/HoeE09RailPilot.h"

#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/World.h"
#include "HAL/PlatformTime.h"
#include "Net/UnrealNetwork.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTrainCar.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeE09Pilot, Log, All);

namespace
{
	constexpr double CoachSpeed = 1550.0; // cm/s, independent of the western eternal train
	constexpr double GoodsSpeed = 1000.0;
	constexpr double PilotAccel = 65.0;
	constexpr double PilotBraking = 95.0;
	constexpr double EntryGuard = 12500.0;
	constexpr double TailClearance = 6500.0;
	constexpr double MinimumTrackSeparation = 620.0;
	constexpr double FrontOffset = 3800.0;
	constexpr double SwitchingApproach = 3500.0;
	constexpr int32 Sections[] = { 206, 207, 208, 209, 210, 211, 212, 213, 200, 201 };
}

AHoeE09RailPilot::AHoeE09RailPilot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	bReplicates = true;
	bAlwaysRelevant = true;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false; // two timetable states must survive visual cell unloads
#endif
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	PassengerPath = CreateDefaultSubobject<USplineComponent>(TEXT("PassengerRoute"));
	FreightPath = CreateDefaultSubobject<USplineComponent>(TEXT("FreightRoute"));
	PassengerPath->SetupAttachment(RootComponent);
	FreightPath->SetupAttachment(RootComponent);
}

void AHoeE09RailPilot::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeE09RailPilot, bDelivered);
}

void AHoeE09RailPilot::EndPlay(const EEndPlayReason::Type Reason)
{
	for (const FService* Run : { &Passenger, &Freight })
	{
		for (const TWeakObjectPtr<AHoeTrainCar>& Car : Run->Cars)
		{
			if (Car.IsValid()) Car->Destroy();
		}
	}
	Super::EndPlay(Reason);
}

bool AHoeE09RailPilot::Fail(const FString& Message)
{
	Fault = Message;
	Passenger.Speed = Freight.Speed = 0.0;
	UE_LOG(LogHoeE09Pilot, Error, TEXT("[E09-PILOT] %s"), *Message);
	return false;
}

double AHoeE09RailPilot::Wrapped(const FService& Run, double S) const
{
	const double R = FMath::Fmod(S, Run.Length());
	return R < 0.0 ? R + Run.Length() : R;
}

double AHoeE09RailPilot::FindAlong(const FService& Run, const FVector& Target) const
{
	const float Key = Run.Path->FindInputKeyClosestToWorldLocation(Target);
	const int32 I = FMath::Clamp(FMath::FloorToInt32(Key), 0, Run.Points.Num() - 2);
	return Run.Points[I] + AHoeRailNetwork::GetRouteSegmentLength(*Run.Path, I, FMath::Clamp(Key - I, 0.0f, 1.0f));
}

bool AHoeE09RailPilot::SelectItinerary(FService& Run, bool bFreight, const TArray<int32>& Platforms)
{
	for (int32 K = 0; K < UE_ARRAY_COUNT(Sections); ++K)
	{
		const int32 Section = Sections[K], Next = Sections[(K + 1) % UE_ARRAY_COUNT(Sections)];
		const int32 Platform = Section == 207 ? Platforms[0] : Section == 209 ? Platforms[1] : Section == 211 ? Platforms[2] : INDEX_NONE;
		int32 Found = INDEX_NONE;
		for (int32 I = 0; I < RailNetwork->Lines.Num(); ++I)
		{
			const FHoeRailLine& Line = RailNetwork->Lines[I];
			if (Line.Section != Section || Line.NextSection != Next) continue;
			if (Platform != INDEX_NONE && ((bFreight && Section != 207) ? I == Platform : I != Platform)) continue;
			if (Found != INDEX_NONE) return Fail(FString::Printf(TEXT("Ambiguous E09 edge %d -> %d"), Section, Next));
			Found = I;
		}
		if (Found == INDEX_NONE) return Fail(FString::Printf(TEXT("Missing E09 edge %d -> %d"), Section, Next));
		Run.Lines.Add(Found);
	}
	for (int32 K = 0; K < Run.Lines.Num(); ++K)
	{
		const TArray<FVector>& A = RailNetwork->Lines[Run.Lines[K]].Points;
		const TArray<FVector>& B = RailNetwork->Lines[Run.Lines[(K + 1) % Run.Lines.Num()]].Points;
		if (A.Num() < 2 || B.Num() < 2) return Fail(TEXT("An E09 edge has no usable track"));
		MaxJoinGap = FMath::Max(MaxJoinGap, FVector::Dist(A.Last(), B[0]));
		const double Dot = FVector::DotProduct((A.Last() - A[A.Num() - 2]).GetSafeNormal(), (B[1] - B[0]).GetSafeNormal());
		MaxJoinAngle = FMath::Max(MaxJoinAngle, FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1.0, 1.0))));
	}
	if (MaxJoinGap > 5.0 || MaxJoinAngle > 18.0) return Fail(TEXT("The saved E09 section joins are not usable"));
	RailNetwork->BuildClosedPath(Run.Lines, Run.Path, Run.Sections, Run.Points);
	return Run.Length() > 10000.0 || Fail(TEXT("Could not construct a closed E09 spline"));
}

bool AHoeE09RailPilot::SpawnFleet(FService& Run, bool bFreight)
{
	const int32 Roles[] = { bFreight ? AHoeTrainCar::LocalFreightRole : AHoeTrainCar::LocalCoachRole,
		AHoeTrainCar::TenderRole, AHoeTrainCar::LocomotiveRole };
	double Offset = 0;
	for (int32 I = 0; I < UE_ARRAY_COUNT(Roles); ++I)
	{
		if (I > 0) Offset += AHoeTrainCar::GetHalfLengthCm(Roles[I - 1]) + AHoeTrainCar::CarGapCm + AHoeTrainCar::GetHalfLengthCm(Roles[I]);
		const FTransform Where = Run.Path->GetTransformAtDistanceAlongSpline(Wrapped(Run, Run.Distance + Offset), ESplineCoordinateSpace::World, false);
		AHoeTrainCar* Car = GetWorld()->SpawnActorDeferred<AHoeTrainCar>(AHoeTrainCar::StaticClass(), Where, this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!Car) return Fail(TEXT("Could not spawn ordinary rolling stock"));
		Car->SetFlags(RF_Transient);
		Car->Tags.Add(TEXT("E09PilotRollingStock"));
		Car->bAlwaysRelevant = false;
		Car->SetNetCullDistanceSquared(100000.0f * 100000.0f);
		Car->SetNetUpdateFrequency(12.0f);
		Car->SetReplicateMovement(true);
		Car->AddTickPrerequisiteActor(this);
		Car->InitCarRole(Roles[I]);
		if (Roles[I] == AHoeTrainCar::LocalFreightRole) Car->SetLocalFreightLoaded(true);
		Car->FinishSpawning(Where);
		Run.Offsets.Add(Offset);
		Run.Cars.Add(Car);
	}
	return true;
}

bool AHoeE09RailPilot::Setup()
{
	if (!RailNetwork || RailNetwork->GetWorld() != GetWorld() || PassengerHubs.Num() != 3 || !DeliveryVisual || DeliveryRailPoint.IsNearlyZero())
		return Fail(TEXT("E09 pilot is missing its existing network, three hubs or yard"));
	TArray<int32> Platforms;
	const int32 StationSections[] = {207, 209, 211};
	for (int32 I = 0; I < 3; ++I)
	{
		if (!PassengerHubs[I]) return Fail(TEXT("Missing existing E09 hub"));
		const FHoeRailStop* Stop = RailNetwork->GetStops().FindByPredicate([&](const FHoeRailStop& S)
		{
			return S.Title == PassengerHubs[I]->StationTitle && RailNetwork->Lines.IsValidIndex(S.Line)
				&& RailNetwork->Lines[S.Line].Section == StationSections[I];
		});
		if (!Stop) return Fail(FString::Printf(TEXT("No physical platform for %s"), *PassengerHubs[I]->StationTitle));
		Platforms.Add(Stop->Line);
	}
	Passenger.Path = PassengerPath;
	Freight.Path = FreightPath;
	if (!SelectItinerary(Passenger, false, Platforms) || !SelectItinerary(Freight, true, Platforms)) return false;
	for (int32 I = 0; I < 3; ++I)
	{
		const FVector Dock = PassengerHubs[I]->GetDockLocation();
		const double S = FindAlong(Passenger, Dock);
		const FVector OnRail = Passenger.Path->GetLocationAtDistanceAlongSpline(S, ESplineCoordinateSpace::World);
		MaximumDockError = FMath::Max(MaximumDockError, FVector::Dist(Dock, OnRail));
		if (S < Passenger.Sections[StationSections[I]] || S >= Passenger.Sections[StationSections[I] + 1] || MaximumDockError > 250.0
			|| (!StationDistances.IsEmpty() && StationDistances.Last() >= S)) return Fail(TEXT("A passenger berth does not project to its platform track"));
		StationDistances.Add(S);
	}
	FreightStart = FindAlong(Freight, PassengerHubs[1]->GetDockLocation());
	FreightDestination = FindAlong(Freight, DeliveryRailPoint);
	if (FreightStart < Freight.Sections[209] + 10000.0 || FreightStart + FrontOffset >= Freight.Sections[210] - 10000.0
		|| FreightDestination < Freight.Sections[211] + 10000.0 || FreightDestination + FrontOffset >= Freight.Sections[212] - 10000.0
		|| FreightDestination <= FreightStart || FVector::Dist(DeliveryRailPoint, Freight.Path->GetLocationAtDistanceAlongSpline(FreightDestination, ESplineCoordinateSpace::World)) > 150.0)
		return Fail(TEXT("The goods berths are outside the clear interior of the bypasses"));
	MinimumSidingSeparation = TNumericLimits<double>::Max();
	for (double S : { FreightStart, FreightDestination })
	{
		for (double O = -800.0; O <= FrontOffset; O += 400.0)
		{
			const FVector P = Freight.Path->GetLocationAtDistanceAlongSpline(S + O, ESplineCoordinateSpace::World);
			const FVector Other = Passenger.Path->FindLocationClosestToWorldLocation(P, ESplineCoordinateSpace::World);
			MinimumSidingSeparation = FMath::Min(MinimumSidingSeparation, FVector::Dist2D(P, Other));
		}
	}
	if (MinimumSidingSeparation < MinimumTrackSeparation) return Fail(TEXT("Parked goods train would foul the passenger track"));
	Passenger.Distance = StationDistances[0];
	Freight.Distance = FreightStart;
	NorthDeparture = Passenger.Sections[200];
	if (!SpawnFleet(Passenger, false) || !SpawnFleet(Freight, true)) return false;
	OnRep_Delivery();
	Arrive(0);
	UE_LOG(LogHoeE09Pilot, Display, TEXT("[E09-PILOT] Ready: passenger loop %.1f m; loaded trip %.1f m; clear siding %.1f cm; joins %.3f cm/%.2f deg"),
		Passenger.Length() / 100.0, (FreightDestination - FreightStart) / 100.0, MinimumSidingSeparation, MaxJoinGap, MaxJoinAngle);
	return true;
}

void AHoeE09RailPilot::Arrive(int32 Stop)
{
	++Visits[Stop];
	if (Stop == 0 && Visits[0] > 1) ++CompletedLoops;
	DockedAt = Stop;
	NextStop = (Stop + 1) % 3;
	StopSeconds = 32.0;
	UE_LOG(LogHoeE09Pilot, Display, TEXT("[E09-PASSENGER] %s stop=%d visit=%d loop=%d"), *PassengerHubs[Stop]->StationTitle, Stop, Visits[Stop], CompletedLoops);
}

bool AHoeE09RailPilot::Move(FService& Run, double Limit, double Cruise, double Dt)
{
	const double Remaining = FMath::Max(0.0, Limit - Run.Distance);
	const double Target = FMath::Min(Cruise, FMath::Sqrt(2.0 * PilotBraking * Remaining));
	const double Old = Run.Speed;
	Run.Speed = FMath::Clamp(Target, FMath::Max(0.0, Old - PilotBraking * Dt), Old + PilotAccel * Dt);
	const double StepCm = (Old + Run.Speed) * 0.5 * Dt;
	if (StepCm >= Remaining - 0.01)
	{
		Run.Distance = Limit;
		Run.Speed = 0;
		return true;
	}
	Run.Distance += StepCm;
	return false;
}

void AHoeE09RailPilot::ChoosePoints(const FService& Run)
{
	const double Front = Wrapped(Run, Run.Distance + FrontOffset);
	const double End = Front + SwitchingApproach;
	for (int32 Line : Run.Lines)
	{
		const int32 Section = RailNetwork->Lines[Line].Section;
		const double Point = Run.Sections[Section];
		if ((Point >= Front && Point <= End) || (End >= Run.Length() && Point <= End - Run.Length()))
		{
			const TArray<uint8>& Switches = RailNetwork->GetSwitches();
			const int32 Current = RailNetwork->GetLineIndex(Section, Switches.IsValidIndex(Section) ? Switches[Section] : 0);
			if (Current != Line && RailNetwork->SelectServiceLine(Line))
			{
				++SwitchChanges;
				UE_LOG(LogHoeE09Pilot, Display, TEXT("[E09-SWITCH] %d -> %s"), Section, *RailNetwork->Lines[Line].Title);
			}
		}
	}
}

void AHoeE09RailPilot::Step(double Dt)
{
	const double P = Wrapped(Passenger, Passenger.Distance);
	const double LapStart = Passenger.Distance - P;
	if (!bDelivered && !bCargoInMotion && P > NorthDeparture + TailClearance && P < Passenger.Length() - 2 * EntryGuard)
	{
		bCargoInMotion = true; // the complete passenger consist is off the shared west arm
		UE_LOG(LogHoeE09Pilot, Display, TEXT("[E09-FREIGHT] released after passenger tail, departure Riazhevyi bypass"));
	}
	if (!bObservedTurn && P > NorthDeparture && P < Passenger.Sections[201])
	{
		const FVector In = Passenger.Path->GetDirectionAtDistanceAlongSpline(NorthDeparture, ESplineCoordinateSpace::World);
		const FVector Now = Passenger.Path->GetDirectionAtDistanceAlongSpline(P, ESplineCoordinateSpace::World);
		bObservedTurn = FVector::DotProduct(In, Now) < -0.75; // heading actually reverses on the existing continuous balloon loop
	}
	if (StopSeconds > 0.0)
	{
		StopSeconds -= Dt;
	}
	else
	{
		DockedAt = -1;
		double ToStop = LapStart + StationDistances[NextStop];
		if (ToStop <= Passenger.Distance + 0.001) ToStop += Passenger.Length();
		double Limit = ToStop;
		if (bCargoInMotion && P >= NorthDeparture)
		{
			Limit = FMath::Min(Limit, LapStart + Passenger.Length() - EntryGuard);
		}
		ChoosePoints(Passenger);
		if (Move(Passenger, Limit, CoachSpeed, Dt) && Limit == ToStop) Arrive(NextStop);
	}
	if (bCargoInMotion)
	{
		if (Wrapped(Passenger, Passenger.Distance) < NorthDeparture)
		{
			Fail(TEXT("Block overlap: passenger entered the protected arm"));
			bCargoInMotion = false;
			return;
		}
		ChoosePoints(Freight);
		if (Move(Freight, FreightDestination, GoodsSpeed, Dt))
		{
			bCargoInMotion = false;
			bDelivered = true;
			if (Freight.Cars.Num() && Freight.Cars[0].IsValid()) Freight.Cars[0]->SetLocalFreightLoaded(false);
			OnRep_Delivery();
			ForceNetUpdate();
			UE_LOG(LogHoeE09Pilot, Display, TEXT("[E09-FREIGHT] delivered on Strelka bypass; shared arm released"));
		}
	}
}

void AHoeE09RailPilot::PoseFleet(FService& Run)
{
	for (int32 I = 0; I < Run.Cars.Num(); ++I)
	{
		if (!Run.Cars[I].IsValid()) continue;
		const double S = Wrapped(Run, Run.Distance + Run.Offsets[I]);
		const FVector Pos = Run.Path->GetLocationAtDistanceAlongSpline(S, ESplineCoordinateSpace::World);
		const FRotator Facing = Run.Path->GetRotationAtDistanceAlongSpline(S, ESplineCoordinateSpace::World);
		Run.Cars[I]->MoveCarAlongTrack(Pos, Facing, Facing.Vector() * Run.Speed);
	}
}

void AHoeE09RailPilot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority() || !bEnabled || !Fault.IsEmpty()) return;
	if (!bReady)
	{
		StartupSeconds += DeltaSeconds;
		if (StartupSeconds < 1.0) return;
		bReady = Setup();
		if (!bReady) return;
	}
	if (AuditRate <= 0.0) return;
	const double Begin = FPlatformTime::Seconds();
	double Remaining = FMath::Min<double>(DeltaSeconds, 0.2) * AuditRate;
	while (Remaining > 0.00001 && Fault.IsEmpty())
	{
		const double Dt = FMath::Min(Remaining, 0.2);
		Step(Dt);
		Remaining -= Dt;
	}
	PoseFleet(Passenger);
	PoseFleet(Freight);
	if (AuditRate == 1.0 && NormalTickUs.Num() < 480)
	{
		NormalTickUs.Add((FPlatformTime::Seconds() - Begin) * 1.0e6);
	}
}

void AHoeE09RailPilot::OnRep_Delivery()
{
	if (DeliveryVisual) DeliveryVisual->SetActorHiddenInGame(!bDelivered);
}

void AHoeE09RailPilot::SetAuditRate(float Rate)
{
#if WITH_EDITOR && !UE_BUILD_SHIPPING
	if (GetWorld() && GetWorld()->WorldType == EWorldType::PIE) AuditRate = FMath::Clamp<double>(Rate, 0.0, 220.0);
#endif
}

FVector AHoeE09RailPilot::PassengerAnchor() const
{
	return Passenger.Cars.Num() && Passenger.Cars[0].IsValid() ? Passenger.Cars[0]->GetActorLocation() : GetActorLocation();
}

FString AHoeE09RailPilot::PilotReport() const
{
	TArray<double> Times = NormalTickUs;
	Times.Sort();
	const double P95 = Times.IsEmpty() ? 0.0 : Times[FMath::FloorToInt(0.95 * (Times.Num() - 1))];
	const bool bPass = bReady && Fault.IsEmpty() && bDelivered && bObservedTurn && CompletedLoops >= 1 && Visits[2] >= 2 && SwitchChanges > 0;
	return FString::Printf(TEXT("{\"world_type\":%d,\"ready\":%s,\"failed\":%s,\"pass\":%s,\"delivered\":%s,\"freight_moving\":%s,\"turn\":%s,\"visits\":[%d,%d,%d],\"docked_at\":%d,\"loops\":%d,\"switch_changes\":%d,\"cars\":%d,\"max_join_cm\":%.3f,\"max_join_angle_deg\":%.2f,\"max_dock_error_cm\":%.2f,\"clear_siding_cm\":%.2f,\"loaded_trip_m\":%.2f,\"passenger_loop_m\":%.2f,\"tick_p95_us\":%.2f,\"normal_tick_samples\":%d}"),
		GetWorld() ? static_cast<int32>(GetWorld()->WorldType) : -1, bReady ? TEXT("true") : TEXT("false"),
		Fault.IsEmpty() ? TEXT("false") : TEXT("true"), bPass ? TEXT("true") : TEXT("false"), bDelivered ? TEXT("true") : TEXT("false"), bCargoInMotion ? TEXT("true") : TEXT("false"), bObservedTurn ? TEXT("true") : TEXT("false"),
		Visits[0], Visits[1], Visits[2], DockedAt, CompletedLoops, SwitchChanges, Passenger.Cars.Num() + Freight.Cars.Num(),
		MaxJoinGap, MaxJoinAngle, MaximumDockError, MinimumSidingSeparation, (FreightDestination - FreightStart) / 100.0, Passenger.Length() / 100.0, P95, Times.Num());
}
