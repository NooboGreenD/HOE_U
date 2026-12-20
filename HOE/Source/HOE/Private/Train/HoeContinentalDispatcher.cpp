#include "Train/HoeContinentalDispatcher.h"

#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTrainCar.h"
#include "World/HoeWorldClock.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeContinental, Log, All);

namespace
{
	TMap<FString, FString> BlockOwners;
	// Distinct names are required by the project's unified (unity) C++ build.
	constexpr double ContinentalAccel = 65.0;
	constexpr double ContinentalBraking = 95.0;
	constexpr double BlockGap = 1800.0;
}

AHoeContinentalDispatcher::AHoeContinentalDispatcher()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	bReplicates = true;
	bAlwaysRelevant = true;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

AHoeContinentalDispatcher* AHoeContinentalDispatcher::Find(const UWorld* World)
{
	for (TActorIterator<AHoeContinentalDispatcher> It(World); It; ++It) return *It;
	return nullptr;
}

FString AHoeContinentalDispatcher::BlockKey(const AHoeRailNetwork* Network, int32 Line)
{
	if (!Network || !Network->Lines.IsValidIndex(Line)) return FString();
	const FHoeRailLine& Edge = Network->Lines[Line];
	const int32 A = FMath::Min(Edge.Section, Network->GetNextSection(Line));
	const int32 B = FMath::Max(Edge.Section, Network->GetNextSection(Line));
	return FString::Printf(TEXT("%s|%d|%d"), *Network->GetWorld()->GetPathName(), A, B);
}

bool AHoeContinentalDispatcher::ReserveBlock(const AHoeRailNetwork* Network, int32 Line, const FString& Owner)
{
	const FString Key = BlockKey(Network, Line);
	if (Key.IsEmpty()) return false;
	if (const FString* Old = BlockOwners.Find(Key); Old && *Old != Owner) return false;
	BlockOwners.Add(Key, Owner);
	return true;
}

void AHoeContinentalDispatcher::ReleaseBlocks(const UWorld* World, const FString& Owner)
{
	if (!World) return;
	const FString Prefix = World->GetPathName() + TEXT("|");
	for (auto It = BlockOwners.CreateIterator(); It; ++It)
	{
		if (It.Key().StartsWith(Prefix) && It.Value() == Owner) It.RemoveCurrent();
	}
}

void AHoeContinentalDispatcher::EndPlay(const EEndPlayReason::Type Reason)
{
	for (FService& Run : Services)
	{
		ReleaseBlocks(GetWorld(), Run.Id);
		for (const TWeakObjectPtr<AHoeTrainCar>& Car : Run.Cars) if (Car.IsValid()) Car->Destroy();
	}
	Super::EndPlay(Reason);
}

bool AHoeContinentalDispatcher::Load()
{
	if (!RailNetwork || RailNetwork->GetWorld() != GetWorld() || RailNetwork->Lines.Num() < 188)
	{
		Fault = TEXT("The verified eastern network with at least 188 lines is required");
		return false;
	}
	const FString File = FPaths::ProjectContentDir() / TimetableFile;
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		Fault = TEXT("Cannot read packaged continental timetable: ") + File;
		return false;
	}
	if (Root->GetStringField(TEXT("status")) != TEXT("passed")
		|| Root->GetIntegerField(TEXT("network_line_count")) != RailNetwork->Lines.Num())
	{
		Fault = TEXT("The timetable has not passed its offline gate");
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("routes"), Rows) || !Rows || Rows->Num() != 8)
	{
		Fault = TEXT("Expected eight ordinary services");
		return false;
	}
	for (int32 Index = 0; Index < Rows->Num(); ++Index)
	{
		USplineComponent* Path = NewObject<USplineComponent>(this, *FString::Printf(TEXT("Route%d"), Index), RF_Transient);
		Path->SetupAttachment(RootComponent);
		Path->RegisterComponent();
		Paths.Add(Path);
		FService Run;
		Run.Path = Path;
		if (!SetupService(Run, (*Rows)[Index]->AsObject(), Index)) return false;
		Services.Add(MoveTemp(Run));
	}
	for (FService& Run : Services) SpawnService(Run);
	bReady = true;
	UE_LOG(LogHoeContinental, Display, TEXT("[CONTINENTAL] Ready: %d services"), Services.Num());
	return true;
}

bool AHoeContinentalDispatcher::SetupService(FService& Run, const TSharedPtr<FJsonObject>& Json, int32)
{
	if (!Json.IsValid()) return false;
	Run.Id = Json->GetStringField(TEXT("id"));
	Run.bFreight = Json->GetBoolField(TEXT("freight"));
	Run.Phase = Json->GetNumberField(TEXT("phase_game_min"));
	Run.Dwell = Json->GetNumberField(TEXT("dwell_seconds"));
	Run.Cruise = Json->GetNumberField(TEXT("cruise_cm_per_sec"));
	Run.Length = Json->GetNumberField(TEXT("length_cm"));
	for (const TSharedPtr<FJsonValue>& V : Json->GetArrayField(TEXT("roles"))) Run.Roles.Add(V->AsNumber());
	for (const TSharedPtr<FJsonValue>& V : Json->GetArrayField(TEXT("lines"))) Run.Lines.Add(V->AsNumber());
	for (const TSharedPtr<FJsonValue>& V : Json->GetArrayField(TEXT("edge_starts_cm"))) Run.Starts.Add(V->AsNumber());
	for (const TSharedPtr<FJsonValue>& V : Json->GetArrayField(TEXT("stops")))
	{
		TSharedPtr<FJsonObject> S = V->AsObject();
		FStop Stop;
		Stop.Title = S->GetStringField(TEXT("title"));
		Stop.Edge = S->GetIntegerField(TEXT("edge_index"));
		Stop.Distance = S->GetNumberField(TEXT("nominal_distance_cm"));
		Stop.Minute = S->GetNumberField(TEXT("nominal_offset_game_min"));
		Run.Stops.Add(Stop);
	}
	const int32 Cars = Run.Roles.Num();
	if (Run.Lines.Num() != Run.Starts.Num() || Run.Stops.IsEmpty() || (Run.bFreight ? Cars < 10 || Cars > 15 : Cars < 4 || Cars > 8))
	{
		Fault = Run.Id + TEXT(": invalid consist or route");
		return false;
	}
	double ExpectedStart = 0.0;
	for (int32 K = 0; K < Run.Lines.Num(); ++K)
	{
		const int32 Line = Run.Lines[K], Next = Run.Lines[(K + 1) % Run.Lines.Num()];
		if (!RailNetwork->Lines.IsValidIndex(Line) || !RailNetwork->Lines.IsValidIndex(Next)
			|| RailNetwork->GetNextSection(Line) != RailNetwork->Lines[Next].Section
			|| FVector::Dist(RailNetwork->Lines[Line].Points.Last(), RailNetwork->Lines[Next].Points[0]) > 5.0
			|| FMath::Abs(Run.Starts[K] - ExpectedStart) > 0.1)
		{
			Fault = Run.Id + TEXT(": broken directed join or stale timetable offsets");
			return false;
		}
		ExpectedStart += RailNetwork->GetLineLengthCm(Line);
	}
	if (FMath::Abs(ExpectedStart - Run.Length) > 0.1)
	{
		Fault = Run.Id + TEXT(": timetable length differs from the live network");
		return false;
	}
	TArray<double> Sections, Points;
	RailNetwork->BuildClosedPath(Run.Lines, Run.Path, Sections, Points);
	for (const FStop& Stop : Run.Stops)
	{
		if (!Run.Starts.IsValidIndex(Stop.Edge)) return false;
		const FVector OnRail = Run.Path->GetLocationAtDistanceAlongSpline(Stop.Distance, ESplineCoordinateSpace::World);
		const AHoeStationHub* Hub = nullptr;
		for (TActorIterator<AHoeStationHub> It(GetWorld()); It; ++It)
		{
			if (It->StationTitle == Stop.Title && FVector::Dist(It->GetDockLocation(), OnRail) < 300.0) { Hub = *It; break; }
		}
		if (!Hub)
		{
			Fault = Run.Id + TEXT(": stop does not project to its hub: ") + Stop.Title;
			return false;
		}
	}
	const FStop& Last = Run.Stops.Last();
	Run.Period = Last.Minute + Run.Dwell * 0.2 + (Run.Length - Last.Distance) / Run.Cruise * 0.2;
	if (Run.Period <= 1.0)
	{
		Fault = Run.Id + TEXT(": invalid schedule period");
		return false;
	}
	SetInitialScheduleState(Run);
	return true;
}

void AHoeContinentalDispatcher::SetInitialScheduleState(FService& Run)
{
	double Local = FMath::Fmod(ScheduleMinute() - Run.Phase, Run.Period);
	if (Local < 0.0) Local += Run.Period;
	const double DwellMin = Run.Dwell * 0.2;
	for (int32 I = 0; I < Run.Stops.Num(); ++I)
	{
		const FStop& Stop = Run.Stops[I];
		if (Local >= Stop.Minute && Local < Stop.Minute + DwellMin)
		{
			Run.Distance = Stop.Distance;
			Run.StopLeft = (Stop.Minute + DwellMin - Local) / 0.2;
			Run.NextStop = (I + 1) % Run.Stops.Num();
			return;
		}
		if (Local < Stop.Minute)
		{
			const int32 Prev = (I + Run.Stops.Num() - 1) % Run.Stops.Num();
			const double StartMinute = Run.Stops[Prev].Minute + DwellMin - (Prev > I ? Run.Period : 0.0);
			const double StartDistance = Run.Stops[Prev].Distance - (Prev > I ? Run.Length : 0.0);
			Run.Distance = FMath::Lerp(StartDistance, Stop.Distance, FMath::Clamp((Local - StartMinute) / (Stop.Minute - StartMinute), 0.0, 1.0));
			if (Run.Distance < 0.0) Run.Distance += Run.Length;
			Run.Speed = Run.Cruise;
			Run.NextStop = I;
			return;
		}
	}
	const FStop& Last = Run.Stops.Last();
	const FStop& First = Run.Stops[0];
	const double Start = Last.Minute + DwellMin;
	Run.Distance = FMath::Lerp(Last.Distance, Run.Length + First.Distance, FMath::Clamp((Local - Start) / (Run.Period + First.Minute - Start), 0.0, 1.0));
	Run.Speed = Run.Cruise;
	Run.NextStop = 0;
}

void AHoeContinentalDispatcher::SpawnService(FService& Run)
{
	TArray<int32> Roles = Run.Roles;
	Roles.Add(AHoeTrainCar::TenderRole);
	Roles.Add(AHoeTrainCar::LocomotiveRole);
	double Offset = 0.0;
	for (int32 I = 0; I < Roles.Num(); ++I)
	{
		if (I > 0) Offset -= AHoeTrainCar::GetHalfLengthCm(Roles[I - 1]) + AHoeTrainCar::CarGapCm + AHoeTrainCar::GetHalfLengthCm(Roles[I]);
		const FTransform Where = Run.Path->GetTransformAtDistanceAlongSpline(Wrap(Run, Run.Distance + Offset), ESplineCoordinateSpace::World, false);
		AHoeTrainCar* Car = GetWorld()->SpawnActorDeferred<AHoeTrainCar>(AHoeTrainCar::StaticClass(), Where, this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!Car) { Fault = Run.Id + TEXT(": cannot spawn rolling stock"); return; }
		Car->SetFlags(RF_Transient);
		Car->Tags.Add(TEXT("ContinentalRollingStock"));
		Car->Tags.Add(FName(Run.Id));
		Car->bAlwaysRelevant = false;
		Car->SetNetCullDistanceSquared(100000.0 * 100000.0);
		Car->SetNetUpdateFrequency(12.0f);
		Car->SetReplicateMovement(true);
		Car->AddTickPrerequisiteActor(this);
		Car->InitCarRole(Roles[I]);
		Car->FinishSpawning(Where);
		Run.Offsets.Add(Offset);
		Run.Cars.Add(Car);
	}
	PoseService(Run);
}

double AHoeContinentalDispatcher::Wrap(const FService& Run, double Distance) const
{
	double Value = FMath::Fmod(Distance, Run.Length);
	return Value < 0.0 ? Value + Run.Length : Value;
}

int32 AHoeContinentalDispatcher::EdgeAt(const FService& Run, double Distance) const
{
	const double Local = Wrap(Run, Distance);
	for (int32 I = Run.Lines.Num() - 1; I >= 0; --I) if (Local >= Run.Starts[I]) return I;
	return 0;
}

bool AHoeContinentalDispatcher::ReserveExtent(FService& Run)
{
	ReleaseBlocks(GetWorld(), Run.Id);
	Run.Reserved.Reset();
	// Roles are followed by tender and locomotive, so the final (most negative)
	// offset is the locomotive tail. The service distance itself is the front.
	const double Tail = Run.Distance + (Run.Offsets.IsEmpty() ? 0.0 : Run.Offsets.Last()) - 900.0;
	const double Head = Run.Distance + 1100.0;
	const double Guard = FMath::Max(6500.0, Run.Speed * Run.Speed / (2.0 * ContinentalBraking) + 3500.0);
	bool bFree = true;
	for (int32 I = 0; I < Run.Lines.Num(); ++I)
	{
		const double Begin = Run.Starts[I], End = I + 1 < Run.Starts.Num() ? Run.Starts[I + 1] : Run.Length;
		for (int32 Lap = -1; Lap <= 1; ++Lap)
		{
			const double Shift = Lap * Run.Length;
			if (End + Shift >= Tail && Begin + Shift <= Head + Guard)
			{
				const int32 Line = Run.Lines[I];
				if (ReserveBlock(RailNetwork, Line, Run.Id)) Run.Reserved.Add(Line);
				else bFree = false;
			}
		}
	}
	return bFree;
}

double AHoeContinentalDispatcher::BlockLimit(const FService& Run) const
{
	const double HeadOffset = 1100.0;
	double Limit = TNumericLimits<double>::Max();
	for (int32 I = 0; I < Run.Lines.Num(); ++I)
	{
		if (Run.Reserved.Contains(Run.Lines[I])) continue;
		for (int32 Lap = 0; Lap <= 1; ++Lap)
		{
			const double Boundary = Run.Starts[I] + Lap * Run.Length - HeadOffset - BlockGap;
			if (Boundary >= Run.Distance - 100.0) Limit = FMath::Min(Limit, FMath::Max(Run.Distance, Boundary));
		}
	}
	return Limit;
}

void AHoeContinentalDispatcher::StepService(FService& Run, double Dt)
{
	if (Run.StopLeft > 0.0)
	{
		Run.StopLeft = FMath::Max(0.0, Run.StopLeft - Dt);
		Run.Speed = 0.0;
		return;
	}
	double Target = Run.Stops[Run.NextStop].Distance;
	while (Target <= Run.Distance + 0.01) Target += Run.Length;
	const bool bFree = ReserveExtent(Run);
	double Limit = bFree ? Target : FMath::Min(Target, BlockLimit(Run));
	if (!bFree && Limit <= Run.Distance + 1.0)
	{
		Run.Speed = 0.0;
		++Run.BlockWaits;
		return;
	}
	const double Remaining = FMath::Max(0.0, Limit - Run.Distance);
	const double Wanted = FMath::Min(Run.Cruise, FMath::Sqrt(2.0 * ContinentalBraking * Remaining));
	const double Old = Run.Speed;
	Run.Speed = FMath::Clamp(Wanted, FMath::Max(0.0, Old - ContinentalBraking * Dt), Old + ContinentalAccel * Dt);
	const double Step = FMath::Min(Remaining, (Old + Run.Speed) * 0.5 * Dt);
	Run.Distance += Step;
	if (Limit == Target && Target - Run.Distance <= 0.1)
	{
		Run.Distance = Target;
		Run.Speed = 0.0;
		Run.StopLeft = Run.Dwell;
		++Run.Visits;
		if (Run.NextStop == 0 && Target > Run.Length) ++Run.Loops;
		Run.NextStop = (Run.NextStop + 1) % Run.Stops.Num();
		RailNetwork->SelectServiceLine(Run.Lines[Run.Stops[Run.NextStop].Edge]);
	}
}

void AHoeContinentalDispatcher::PoseService(FService& Run)
{
	for (int32 I = 0; I < Run.Cars.Num(); ++I)
	{
		if (!Run.Cars[I].IsValid()) continue;
		const double S = Wrap(Run, Run.Distance + Run.Offsets[I]);
		const FTransform Pose = Run.Path->GetTransformAtDistanceAlongSpline(S, ESplineCoordinateSpace::World, false);
		Run.Cars[I]->MoveCarAlongTrack(Pose.GetLocation(), Pose.Rotator(), Pose.Rotator().Vector() * Run.Speed);
	}
}

void AHoeContinentalDispatcher::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority() || !Fault.IsEmpty()) return;
	if (!bReady)
	{
		Startup += DeltaSeconds;
		if (Startup < 1.0) return;
		if (!Load()) UE_LOG(LogHoeContinental, Error, TEXT("[CONTINENTAL] %s"), *Fault);
		return;
	}
	if (AuditRate <= 0.0) return;
	double Left = FMath::Min<double>(DeltaSeconds, 0.2) * AuditRate;
	while (Left > 0.0001)
	{
		const double Dt = FMath::Min(Left, 0.2);
		for (FService& Run : Services) StepService(Run, Dt);
		Left -= Dt;
	}
	for (FService& Run : Services) PoseService(Run);
}

double AHoeContinentalDispatcher::ScheduleMinute() const
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	return Clock ? Clock->GetWorldDays() * 1440.0 : 0.0;
}

FString AHoeContinentalDispatcher::GetTimetableText(const FString& From, const FString& To) const
{
	TArray<FString> Rows;
	for (const FService& Run : Services)
	{
		if (Run.bFreight) continue;
		for (int32 I = 0; I < Run.Stops.Num(); ++I)
		{
			if (Run.Stops[I].Title != From) continue;
			for (int32 J = 0; J < Run.Stops.Num(); ++J)
			{
				if (J == I || Run.Stops[J].Title != To) continue;
				const double Arrival = Run.Phase + Run.Stops[J].Minute + (J <= I ? Run.Period : 0.0);
				Rows.Add(FString::Printf(TEXT("%s | отправление %s | прибытие %s | вагонов %d"), *Run.Id,
					*AHoeWorldClock::FormatTimeOf((Run.Phase + Run.Stops[I].Minute + Run.Dwell * 0.2) / 1440.0),
					*AHoeWorldClock::FormatTimeOf(Arrival / 1440.0), Run.Roles.Num()));
			}
		}
	}
	return Rows.IsEmpty() ? TEXT("Прямого пассажирского рейса нет") : FString::Join(Rows, TEXT("\n"));
}

FString AHoeContinentalDispatcher::GetNextTrainText(const FString& From, const FString& To) const
{
	const double Now = ScheduleMinute();
	double BestArrival = TNumericLimits<double>::Max();
	double BestDeparture = TNumericLimits<double>::Max();
	FString BestRoute;
	for (const FService& Run : Services)
	{
		if (Run.bFreight) continue;
		for (int32 I = 0; I < Run.Stops.Num(); ++I)
		{
			if (Run.Stops[I].Title != From) continue;
			for (int32 J = 0; J < Run.Stops.Num(); ++J)
			{
				if (J == I || Run.Stops[J].Title != To) continue;
				const double ScheduledDeparture = Run.Phase + Run.Stops[I].Minute + Run.Dwell * 0.2;
				const double ScheduledArrival = Run.Phase + Run.Stops[J].Minute + (J <= I ? Run.Period : 0.0);
				// Advance the departure and its linked arrival by the same whole number
				// of service periods; never realign them independently.
				const double Cycle = FMath::CeilToDouble((Now - ScheduledDeparture) / Run.Period);
				const double ActualDeparture = ScheduledDeparture + Cycle * Run.Period;
				const double ActualArrival = ScheduledArrival + Cycle * Run.Period;
				if (ActualArrival < BestArrival)
				{
					BestArrival = ActualArrival;
					BestDeparture = ActualDeparture;
					BestRoute = Run.Id;
				}
			}
		}
	}
	if (BestRoute.IsEmpty()) return TEXT("Нет прямого рейса");
	return FString::Printf(TEXT("%s | отправление со станции в %s | прибытие в «%s»: %s | в пути %.0f мин. мира"), *BestRoute,
		*AHoeWorldClock::FormatTimeOf(BestDeparture / 1440.0), *To, *AHoeWorldClock::FormatTimeOf(BestArrival / 1440.0),
		FMath::Max(0.0, BestArrival - BestDeparture));
}

FString AHoeContinentalDispatcher::DispatchReport() const
{
	TArray<FString> Rows;
	for (const FService& Run : Services)
	{
		Rows.Add(FString::Printf(TEXT("%s:%s,cars=%d,stops=%d,loops=%d,waits=%d,speed=%.1f"), *Run.Id,
			Run.StopLeft > 0.0 ? TEXT("docked") : TEXT("moving"), Run.Cars.Num(), Run.Visits, Run.Loops, Run.BlockWaits, Run.Speed));
	}
	return FString::Printf(TEXT("world_type=%d ready=%s fault=%s\n%s"), GetWorld() ? (int32)GetWorld()->WorldType : -1,
		bReady ? TEXT("true") : TEXT("false"), *Fault, *FString::Join(Rows, TEXT("\n")));
}

void AHoeContinentalDispatcher::SetAuditRate(float Rate)
{
#if WITH_EDITOR && !UE_BUILD_SHIPPING
	if (GetWorld() && GetWorld()->WorldType == EWorldType::PIE) AuditRate = FMath::Clamp<double>(Rate, 0.0, 220.0);
#endif
}
