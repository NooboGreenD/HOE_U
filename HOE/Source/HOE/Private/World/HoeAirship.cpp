#include "World/HoeAirship.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Visual/HoeSmokeTrailComponent.h"
#include "World/HoeAirMast.h"
#include "World/HoeWorldClock.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeAirship, Log, All);

namespace
{
	constexpr double ServiceDay = 1440.0;
	constexpr double SecondShipMinutes = 720.0;
	constexpr double DawnShare = AHoeWorldClock::SunriseHour / 24.0;
	constexpr int32 AirToast = 233;

	// Размеры модели SM_Kit_Liner (tools/ue-editor/air_meshes.py), от оси оболочки, нос на +X.
	constexpr double LinerFloor = -1560.0;
	constexpr double LinerFore = 2100.0;
	constexpr double LinerRampX = 5235.0;
	constexpr double LinerRampZ = -770.0;
	constexpr double LinerGateHalf = 75.0;
	const FVector LinerProp(-3440.0, 0.0, -1310.0);
	const FVector LinerDeckSpot(1300.0, 0.0, LinerFloor);

	struct FLinerBench
	{
		double X, Y, Yaw;
	};
	const FLinerBench LinerBenches[] = {
		{ 450.0, -296.0, 90.0 }, { 450.0, 296.0, -90.0 }, { 720.0, -296.0, 90.0 }, { 720.0, 296.0, -90.0 }, { 990.0, -296.0, 90.0 }, { 990.0, 296.0, -90.0 }, { 60.0, 0.0, 0.0 },
		{ -1340.0, -296.0, 90.0 }, { -1340.0, 296.0, -90.0 }, { -1070.0, -296.0, 90.0 }, { -1070.0, 296.0, -90.0 }, { -820.0, 0.0, 180.0 }, { -2040.0, -150.0, 180.0 }, { -2040.0, 150.0, 180.0 } };
}

AHoeAirship::AHoeAirship()
{
	Hull = MakePart(TEXT("Hull"), FVector::ZeroVector);
	Propeller = MakePart(TEXT("Propeller"), LinerProp);
	Propeller->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Gate = MakePart(TEXT("Gate"), FVector(LinerRampX - 10.0, 0.0, LinerRampZ));
	Plank = MakePart(TEXT("Plank"), FVector(LinerRampX + 15.0, 0.0, LinerRampZ));
	for (const double X : { 1800.0, 900.0, 300.0, -1080.0 })
	{
		UPointLightComponent* Lamp = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Lamp%d"), Lamps.Num()));
		Lamp->SetupAttachment(RootComponent);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetRelativeLocation(FVector(X, 0.0, LinerFloor + 205.0));
		Lamp->SetIntensityUnits(ELightUnits::Candelas);
		Lamp->SetIntensity(14.0f);
		Lamp->SetAttenuationRadius(900.0f);
		Lamp->SetLightColor(FLinearColor(1.0f, 0.70f, 0.38f));
		Lamp->SetCastShadows(false);
		Lamp->MaxDrawDistance = 15000.0f;
		Lamp->MaxDistanceFadeRange = 3000.0f;
		Lamps.Add(Lamp);
	}
}

void AHoeAirship::BeginPlay()
{
	Super::BeginPlay();
	Hull->SetStaticMesh(LoadKit(TEXT("Liner")));
	Propeller->SetStaticMesh(LoadKit(TEXT("LinerProp")));
	Gate->SetStaticMesh(LoadKit(TEXT("LinerGate")));
	Plank->SetStaticMesh(LoadKit(TEXT("LinerPlank")));
	if (GetNetMode() != NM_DedicatedServer)
	{
		for (const double Side : { -1.0, 1.0 })
		{
			UHoeSmokeTrailComponent* Trail = NewObject<UHoeSmokeTrailComponent>(this, NAME_None, RF_Transient);
			Trail->SetupAttachment(RootComponent);
			Trail->SetRelativeLocation(FVector(-3160.0, Side * 532.0, -1080.0));
			Trail->SetPuffScale(0.7f);
			Trail->RegisterComponent();
			Smoke.Add(Trail);
		}
	}
	if (HasAuthority())
	{
		for (const FLinerBench& Spot : LinerBenches)
		{
			SpawnBench(FVector(Spot.X, Spot.Y, LinerFloor), Spot.Yaw);
		}
	}
}

// ------------------------------------------------------------------ расписание

double AHoeAirship::GetMinute(double WorldDays) const
{
	// Нелётный день: все стоят там, где их застал рассвет.
	const double Passed = AHoeWorldClock::IsMillDayAt(WorldDays) ? 0.0 : (WorldDays - DawnShare - FMath::FloorToDouble(WorldDays - DawnShare)) * ServiceDay;
	return FMath::Fmod(Passed + ShipIndex * SecondShipMinutes, ServiceDay);
}

int32 AHoeAirship::FindCall(double Minute) const
{
	for (int32 Index = 0; Index < Calls.Num(); ++Index)
	{
		if (Minute >= Calls[Index].FromMinute && Minute < Calls[Index].ToMinute)
		{
			return Index == Calls.Num() - 1 ? 0 : Index;
		}
	}
	return INDEX_NONE;
}

FTransform AHoeAirship::PoseAt(double Minute) const
{
	const int32 Last = Keys.Num() - 1;
	const int32 i = FMath::Clamp(FMath::FloorToInt32(Minute), 0, Last - 1);
	// У мачты судно стоит ровно: касательная там нулевая.
	const auto Tangent = [this, Last](int32 k)
	{
		const bool bStill = k <= 0 || k >= Last || Keys[k] == Keys[k - 1] || Keys[k] == Keys[k + 1];
		return bStill ? FVector4(0.0, 0.0, 0.0, 0.0) : (Keys[k + 1] - Keys[k - 1]) * 0.5;
	};
	const FVector4 Key = FMath::CubicInterp(Keys[i], Tangent(i), Keys[i + 1], Tangent(i + 1), Minute - i);
	return FTransform(FRotator(0.0, Key.W, 0.0), FVector(Key.X, Key.Y, Key.Z));
}

void AHoeAirship::AddDepartures(FName Mast, double WorldDays, TArray<FDeparture>& Out) const
{
	const int64 Today = FMath::FloorToInt64(WorldDays - DawnShare);
	for (int32 Index = 0; Index + 1 < Calls.Num(); ++Index)
	{
		if (Calls[Index].Mast != Mast)
		{
			continue;
		}
		const double Share = FMath::Fmod(Calls[Index].ToMinute - ShipIndex * SecondShipMinutes + ServiceDay, ServiceDay) / ServiceDay;
		for (int64 Day = Today; Day < Today + 4; ++Day)
		{
			const double At = DawnShare + Day + Share;
			if (At <= WorldDays || AHoeWorldClock::IsMillDayAt(At))
			{
				continue;
			}
			const FName To = Calls[Index + 1].Mast;
			FDeparture* Known = Out.FindByPredicate([To](const FDeparture& Other) { return Other.To == To; });
			if (!Known)
			{
				Out.Add({ At, To });
			}
			else if (At < Known->WorldDays)
			{
				Known->WorldDays = At;
			}
			break;
		}
	}
}

FString AHoeAirship::GetBoardText() const
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (!Clock || Calls.Num() < 2)
	{
		return FString();
	}
	const double Now = Clock->GetWorldDays();
	const double Minute = GetMinute(Now);
	const int32 Call = FindCall(Minute);
	if (Call == INDEX_NONE)
	{
		const FHoeAirCall* Next = Calls.FindByPredicate([Minute](const FHoeAirCall& Other) { return Other.FromMinute > Minute; });
		return Next ? FString::Printf(TEXT("Лайнер «%s»: %s в %s"), *ShipName, *AHoeAirMast::GetTitleOf(GetWorld(), Next->Mast),
			*AHoeWorldClock::FormatTimeOf(Now + (Next->FromMinute - Minute) / ServiceDay)) : FString();
	}
	const FString Here = AHoeAirMast::GetTitleOf(GetWorld(), Calls[Call].Mast);
	if (AHoeWorldClock::IsMillDayAt(Now))
	{
		return FString::Printf(TEXT("Лайнер «%s»: %s, нелётный день Мельницы"), *ShipName, *Here);
	}
	// Стоянка, разрезанная рассветом, кончается уже после него.
	const double Wait = Minute < Calls[Call].ToMinute ? Calls[Call].ToMinute - Minute : ServiceDay - Minute + Calls[Call].ToMinute;
	return FString::Printf(TEXT("Лайнер «%s»: %s, отход в %s, дальше %s"), *ShipName, *Here, *AHoeWorldClock::FormatTimeOf(Now + Wait / ServiceDay),
		*AHoeAirMast::GetTitleOf(GetWorld(), Calls[Call + 1].Mast));
}

// ------------------------------------------------------------------ ход

void AHoeAirship::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (!Clock || Keys.Num() < 3 || Calls.Num() < 2)
	{
		return;
	}
	const double Minute = GetMinute(Clock->GetWorldDays());
	const int32 Call = FindCall(Minute);
	if (bPlaced && HasAuthority() && Call != Docked && Docked != INDEX_NONE)
	{
		Depart(Calls[Docked].Mast);             // до сдвига: кто остаётся, сходит на галерею
	}
	MoveTo(PoseAt(Minute), bPlaced, DeltaSeconds);
	if (Call != Docked || !bPlaced)
	{
		Docked = Call;
		ShowDock();
		if (bPlaced && HasAuthority() && Docked != INDEX_NONE)
		{
			Arrive();
		}
		bPlaced = true;
	}
	if (HasAuthority() && (WatchIn -= DeltaSeconds) <= 0.0f)
	{
		WatchIn = 0.25f;
		WatchPassengers();
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		const float Power = Docked != INDEX_NONE ? 0.0f : 0.35f + FMath::Min(GetSpeedCm() / 2400.0f, 1.0f) * 0.65f;
		PropAngle = FMath::Fmod(PropAngle + 420.0 * Power * DeltaSeconds, 360.0);
		Propeller->SetRelativeRotation(FRotator(0.0, 0.0, PropAngle));
		for (UHoeSmokeTrailComponent* Trail : Smoke)
		{
			Trail->SetPower(FMath::Max(Power, 0.08f));
		}
	}
}

bool AHoeAirship::Holds(const FVector& Local) const
{
	if (Local.X > LinerFore)
	{
		// Носовой мостик поднимается от гондолы к мачте.
		const double Deck = FMath::Lerp(LinerFloor, LinerRampZ, (Local.X - LinerFore) / (LinerRampX - LinerFore));
		return Local.X < LinerRampX + 10.0 && FMath::Abs(Local.Y) < LinerGateHalf + 15.0 && Local.Z > Deck && Local.Z < Deck + 330.0;
	}
	return Local.X > -2130.0 && FMath::Abs(Local.Y) < 350.0 && Local.Z > LinerFloor && Local.Z < LinerFloor + 330.0;
}

void AHoeAirship::ShowDock()
{
	const bool bOpen = Docked != INDEX_NONE;
	Gate->SetVisibility(!bOpen);
	Gate->SetCollisionEnabled(bOpen ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	Plank->SetVisibility(bOpen);
	Plank->SetCollisionEnabled(bOpen ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

// ------------------------------------------------------------------ пассажиры, только сервер

void AHoeAirship::PutOff(ACharacter& Char, FName At, const FColor& Color, const FString& Text) const
{
	if (const AHoeAirMast* Mast = AHoeAirMast::FindByCode(GetWorld(), At))
	{
		Place(Char, Mast->GetGalleryPlace(), TEXT("Airship"));
		AHoeCharacter::NotifyActorToast(&Char, AirToast, 6.0f, Color, Text);
	}
}

void AHoeAirship::Depart(FName From)
{
	int32 Aboard = 0;
	for (ACharacter* Char : GetPlayers())
	{
		if (!IsAboard(Char->GetActorLocation()))
		{
			// Кто стоит на сходне, остаётся на галерее.
			const FVector Local = GetActorTransform().InverseTransformPosition(Char->GetActorLocation());
			if (FMath::Abs(Local.X - LinerRampX - 15.0) < 40.0 && FMath::Abs(Local.Y) < 110.0 && Local.Z > LinerRampZ && Local.Z < LinerRampZ + 300.0)
			{
				PutOff(*Char, From, FColor::Silver, TEXT("Сходня убрана: лайнер отходит"));
			}
			continue;
		}
		if (!Paid.Contains(Char))
		{
			UHoeInventoryComponent* Inventory = Char->FindComponentByClass<UHoeInventoryComponent>();
			if (!Inventory || !Inventory->TryConsume(TicketId(), 1))
			{
				PutOff(*Char, From, FColor::Orange, TEXT("Без билета лайнер не берёт"));
				continue;
			}
			Paid.Add(Char);
			AHoeCharacter::NotifyActorToast(Char, AirToast, 7.0f, FColor::Yellow, TEXT("Билет погашен, он годен до любой мачты линии. Смотровая площадка на корме"));
		}
		++Aboard;
	}
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::TrainDepart, GetActorLocation(), 0.8f);
	UE_LOG(LogHoeAirship, Log, TEXT("[HOE] Лайнер «%s» отошёл: %s, пассажиров %d"), *ShipName, *From.ToString(), Aboard);
}

void AHoeAirship::Arrive()
{
	const FString Here = AHoeAirMast::GetTitleOf(GetWorld(), GetDockedAt());
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 1.0f);
	for (ACharacter* Char : GetPlayers())
	{
		if (IsAboard(Char->GetActorLocation()))
		{
			AHoeCharacter::NotifyActorToast(Char, AirToast, 8.0f, FColor::Cyan, FString::Printf(TEXT("%s: лайнер у мачты. Выход по носовому мостику, дальше можно лететь по тому же билету"), *Here));
		}
	}
	UE_LOG(LogHoeAirship, Log, TEXT("[HOE] Лайнер «%s» пришёл: %s"), *ShipName, *GetDockedAt().ToString());
}

void AHoeAirship::WatchPassengers()
{
	for (auto It = Paid.CreateIterator(); It; ++It)
	{
		if (!It->IsValid())
		{
			It.RemoveCurrent();
		}
	}
	for (ACharacter* Char : GetPlayers())
	{
		const UHoeHealthComponent* Health = Char->FindComponentByClass<UHoeHealthComponent>();
		if (Health && !Health->IsAlive())
		{
			Paid.Remove(Char);
			continue;
		}
		const bool bAboard = IsAboard(Char->GetActorLocation());
		if (Docked == INDEX_NONE)
		{
			if (bAboard)
			{
				UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("Airship"));
			}
			else if (Paid.Contains(Char))
			{
				// Сорвался: страховочный конец. Кого унесло далеко, тот уже не пассажир.
				if (FVector::Dist(Char->GetActorLocation(), GetActorLocation()) > 40000.0)
				{
					Paid.Remove(Char);
					continue;
				}
				Place(*Char, GetActorTransform().TransformPosition(LinerDeckSpot), TEXT("Airship"));
				AHoeCharacter::NotifyActorToast(Char, AirToast, 5.0f, FColor::Orange, TEXT("Страховочный конец выдержал, вас втянули в салон"));
			}
		}
		else if (!bAboard)
		{
			Paid.Remove(Char);              // сошёл: билет кончился
		}
		else if (!Paid.Contains(Char))
		{
			const UHoeInventoryComponent* Inventory = Char->FindComponentByClass<UHoeInventoryComponent>();
			if (!Inventory || !Inventory->HasAtLeast(TicketId(), 1))
			{
				PutOff(*Char, GetDockedAt(), FColor::Orange, FString::Printf(TEXT("На борт только с билетом. Касса внизу, у подножия мачты: %d колёс"), TicketWheels));
			}
		}
	}
}
