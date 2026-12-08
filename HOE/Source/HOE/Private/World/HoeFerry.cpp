#include "World/HoeFerry.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Interaction/HoeBench.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoeSmokeTrailComponent.h"
#include "Visual/HoePaletteHelper.h"
#include "World/HoeDistrictMap.h"
#include "World/HoeWorldClock.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Materials/MaterialInterface.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeFerry, Log, All);

namespace
{
	constexpr double MinutesInDay = 1440.0;
	constexpr int32 ToastKey = 232;
	constexpr float WatchEverySeconds = 0.25f;

	// Лист внутри рамы SM_Kit_FerryMap.
	constexpr double SheetWidthCm = 260.0;
	constexpr double SheetHeightCm = 146.0;
	constexpr double SheetCenterZ = 160.0;
	constexpr double SheetY = 9.0;

	// Размеры модели SM_Kit_Ferry (tools/ue-editor/pomor_meshes.py), от ватерлинии, нос на +X.
	constexpr double DeckZ = 330.0;
	constexpr double UpperZ = DeckZ + 277.0;
	constexpr double TopZ = UpperZ + 256.0;
	constexpr double GateX = 900.0;
	constexpr double GateY = 404.0;
	constexpr double QuayY = 790.0;
	const FVector WheelAt(-540.0, 576.0, 120.0);
	constexpr double WheelRadius = 330.0;
	const FVector DeckSpot(690.0, 0.0, DeckZ + 110.0);

	struct FBenchSpot
	{
		double X, Y, Z, Yaw;
	};
	const FBenchSpot Benches[] = {
		{ 60.0, -296.0, DeckZ, 90.0 }, { 300.0, -296.0, DeckZ, 90.0 }, { 60.0, 296.0, DeckZ, -90.0 }, { 300.0, 296.0, DeckZ, -90.0 }, { -195.0, 0.0, DeckZ, 0.0 },
		{ -1020.0, -296.0, DeckZ, 90.0 }, { -1020.0, 296.0, DeckZ, -90.0 }, { -895.0, 0.0, DeckZ, 180.0 },
		{ -40.0, -216.0, UpperZ, 90.0 }, { -40.0, 216.0, UpperZ, -90.0 }, { 187.0, -175.0, UpperZ, 0.0 }, { 187.0, 175.0, UpperZ, 0.0 },
		{ -545.0, -45.0, TopZ, -90.0 }, { -545.0, 45.0, TopZ, 90.0 }, { -915.0, 0.0, TopZ, 180.0 },
	};

	UStaticMeshComponent* MakePart(AActor* Owner, const FName Name, const FVector& At, double Yaw = 0.0)
	{
		UStaticMeshComponent* Part = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Owner->GetRootComponent());
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetRelativeLocationAndRotation(At, FRotator(0.0, Yaw, 0.0));
		Part->SetCollisionProfileName(TEXT("BlockAll"));
		Part->SetCanEverAffectNavigation(false);
		return Part;
	}

	void Dress(UStaticMeshComponent* Part, const TCHAR* Model)
	{
		if (Part && !Part->GetStaticMesh())
		{
			Part->SetStaticMesh(FHoeArtKit::Load(Part->GetWorld(), Model));
		}
	}

	double HalfHeight(const ACharacter& Char)
	{
		return Char.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
}

AHoeFerry::AHoeFerry()
{
	// Место считают обе стороны сами; репликация нужна только скамьям, которые к нему прикреплены.
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(false);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Hull = MakePart(this, TEXT("Hull"), FVector::ZeroVector);
	Gangway = MakePart(this, TEXT("Gangway"), FVector(GateX, 385.0, DeckZ + 35.0), 90.0);
	for (const double Side : { -1.0, 1.0 })
	{
		const TCHAR* Suffix = Side < 0.0 ? TEXT("Left") : TEXT("Right");
		Gates.Add(MakePart(this, *FString::Printf(TEXT("Gate%s"), Suffix), FVector(GateX, Side * GateY, DeckZ + 5.0)));
		UStaticMeshComponent* Wheel = MakePart(this, *FString::Printf(TEXT("Wheel%s"), Suffix), WheelAt * FVector(1.0, Side, 1.0));
		Wheel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Wheels.Add(Wheel);
	}
	const FVector LampSpots[] = { FVector(130.0, 0.0, DeckZ + 215.0), FVector(-1180.0, 0.0, DeckZ + 215.0), FVector(-40.0, 0.0, UpperZ + 200.0), FVector(760.0, 0.0, DeckZ + 330.0) };
	for (int32 i = 0; i < UE_ARRAY_COUNT(LampSpots); ++i)
	{
		UPointLightComponent* Lamp = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Lamp%d"), i));
		Lamp->SetupAttachment(RootComponent);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetRelativeLocation(LampSpots[i]);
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

void AHoeFerry::BeginPlay()
{
	Super::BeginPlay();
	Dress(Hull, TEXT("SM_Kit_Ferry"));
	Dress(Gangway, TEXT("SM_Kit_FerryGangway"));
	for (UStaticMeshComponent* Gate : Gates)
	{
		Dress(Gate, TEXT("SM_Kit_FerryGate"));
	}
	for (UStaticMeshComponent* Wheel : Wheels)
	{
		Dress(Wheel, TEXT("SM_Kit_FerryWheel"));
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		for (const double X : { -760.0, -330.0 })
		{
			UHoeSmokeTrailComponent* Trail = NewObject<UHoeSmokeTrailComponent>(this, NAME_None, RF_Transient);
			Trail->SetupAttachment(RootComponent);
			Trail->SetRelativeLocation(FVector(X, 0.0, 1700.0));
			Trail->RegisterComponent();
			Smoke.Add(Trail);
		}
	}
	if (HasAuthority())
	{
		SpawnBenches();
	}
}

void AHoeFerry::SpawnBenches()
{
	for (const FBenchSpot& Spot : Benches)
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AHoeBench* Bench = GetWorld()->SpawnActor<AHoeBench>(GetActorLocation(), FRotator::ZeroRotator, Params))
		{
			Bench->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Bench->SetActorRelativeLocation(FVector(Spot.X, Spot.Y, Spot.Z));
			Bench->SetActorRelativeRotation(FRotator(0.0, Spot.Yaw, 0.0));
		}
	}
}

// ------------------------------------------------------------------ расписание

int64 AHoeFerry::GetSlot(double WorldDays) const
{
	return FMath::FloorToInt64((WorldDays - GetSlotStart(0)) * MinutesInDay / GetSlotMinutes(Line));
}

double AHoeFerry::GetSlotStart(int64 Slot) const
{
	// Вторая пара сдвинута на полрейса назад, чтобы номер рейса не бывал меньше нуля.
	return (Slot - (ShipIndex >= 2 ? 0.5 : 0.0)) * GetSlotMinutes(Line) / MinutesInDay;
}

bool AHoeFerry::IsEmptyRun(int64 Slot) const
{
	return AHoeWorldClock::GetScheduledResonance(GetSlotStart(Slot) + 0.001) == EHoeResonanceState::Manifest;
}

AHoeFerry::FState AHoeFerry::StateAt(double WorldDays) const
{
	FState State;
	const int64 Slot = GetSlot(WorldDays);
	State.Minute = (WorldDays - GetSlotStart(Slot)) * MinutesInDay;
	State.bEast = IsEastbound(Slot);
	if (State.Minute >= SailMinutes)
	{
		State.Stop = GetEnd(State.bEast);
	}
	return State;
}

FTransform AHoeFerry::PoseAt(const FState& State) const
{
	const TArray<FVector>& Keys = State.bEast ? Eastbound : Westbound;
	if (Keys.Num() < 2)
	{
		return GetActorTransform();
	}
	const double At = FMath::Clamp(State.Minute / KeyMinutes, 0.0, static_cast<double>(Keys.Num() - 1));
	const int32 i = FMath::Min(FMath::FloorToInt32(At), Keys.Num() - 2);
	const FVector& A = Keys[i];
	const FVector& B = Keys[i + 1];
	const FVector InTangent = (B - Keys[FMath::Max(i - 1, 0)]) * 0.5;
	const FVector OutTangent = (Keys[FMath::Min(i + 2, Keys.Num() - 1)] - A) * 0.5;
	const FVector Key = FMath::CubicInterp(A, InTangent, B, OutTangent, At - i);
	return FTransform(FRotator(0.0, Key.Z, 0.0), FVector(Key.X, Key.Y, GetActorLocation().Z));
}

double AHoeFerry::GetNextDeparture(EHoeFerryStop From, double WorldDays) const
{
	int64 Slot = GetSlot(WorldDays) + 1;
	while (IsEmptyRun(Slot) || GetEnd(!IsEastbound(Slot)) != From)
	{
		++Slot;
	}
	return GetSlotStart(Slot);
}

FVector AHoeFerry::GetLanding(EHoeFerryStop At) const
{
	const int32 Index = static_cast<int32>(At) - Line;
	return Landings.IsValidIndex(Index) ? Landings[Index] : FVector::ZeroVector;
}

const TCHAR* AHoeFerry::GetStopTitle(EHoeFerryStop Stop)
{
	switch (Stop)
	{
		case EHoeFerryStop::West: return TEXT("Полукружье");
		case EHoeFerryStop::Isle: return TEXT("Таможенный остров");
		case EHoeFerryStop::East: return TEXT("Мглистая Пристань");
		default:                  return TEXT("Пролив Пепла");
	}
}

FString AHoeFerry::GetBoardText() const
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (!Clock)
	{
		return FString();
	}
	const double Now = Clock->GetWorldDays();
	const FState State = StateAt(Now);
	if (State.Stop == EHoeFerryStop::AtSea)
	{
		return FString::Printf(TEXT("Паром «%s»: %s в %s"), *ShipName, GetStopTitle(GetEnd(State.bEast)),
			*AHoeWorldClock::FormatTimeOf(Now + (SailMinutes - State.Minute) / MinutesInDay));
	}
	if (IsEmptyRun(GetSlot(Now) + 1))
	{
		return FString::Printf(TEXT("Паром «%s»: %s, в Явь пассажиров не берёт"), *ShipName, GetStopTitle(State.Stop));
	}
	return FString::Printf(TEXT("Паром «%s»: %s, отход в %s"), *ShipName, GetStopTitle(State.Stop), *AHoeWorldClock::FormatTimeOf(GetNextDeparture(State.Stop, Now)));
}

// ------------------------------------------------------------------ ход

void AHoeFerry::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (!Clock || Eastbound.Num() < 2 || Westbound.Num() < 2)
	{
		return;
	}
	const double Now = Clock->GetWorldDays();
	const FState State = StateAt(Now);
	if (bPlaced && State.Stop != Stop && HasAuthority() && Stop != EHoeFerryStop::AtSea)
	{
		Depart(Stop, IsEmptyRun(GetSlot(Now)));           // до сдвига: кто остаётся, сходит на причал
	}
	const FTransform Old = GetActorTransform();
	const FTransform New = PoseAt(State);
	const double Step = FVector::Dist(Old.GetLocation(), New.GetLocation());
	if (!New.Equals(Old, 0.001))
	{
		SetActorTransform(New, false, nullptr, ETeleportType::TeleportPhysics);
		if (bPlaced)
		{
			Carry(Old, New);
		}
	}
	SpeedCm = bPlaced && DeltaSeconds > UE_SMALL_NUMBER ? static_cast<float>(FMath::Min(Step / DeltaSeconds, 20000.0)) : 0.0f;

	if (State.Stop != Stop || !bPlaced)
	{
		Stop = State.Stop;
		ShowDock();
		if (bPlaced && HasAuthority() && Stop != EHoeFerryStop::AtSea)
		{
			Arrive();
		}
		bPlaced = true;
	}
	if (HasAuthority() && (WatchIn -= DeltaSeconds) <= 0.0f)
	{
		WatchIn = WatchEverySeconds;
		WatchPassengers();
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		// Колёса крутятся не быстрее, чем глаз успевает за плицами.
		WheelAngle = FMath::Fmod(WheelAngle + FMath::RadiansToDegrees(FMath::Min(SpeedCm, 900.0f) / WheelRadius) * DeltaSeconds, 360.0);
		for (UStaticMeshComponent* Wheel : Wheels)
		{
			Wheel->SetRelativeRotation(FRotator(-WheelAngle, 0.0, 0.0));
		}
		for (UHoeSmokeTrailComponent* Trail : Smoke)
		{
			Trail->SetPower(0.15f + SpeedCm / 2000.0f);
		}
	}
}

TArray<ACharacter*> AHoeFerry::GetPlayers() const
{
	TArray<ACharacter*> Players;
	if (const AGameStateBase* GameState = GetWorld()->GetGameState())
	{
		for (const APlayerState* Player : GameState->PlayerArray)
		{
			if (ACharacter* Char = Player ? Cast<ACharacter>(Player->GetPawn()) : nullptr)
			{
				Players.Add(Char);
			}
		}
	}
	return Players;
}

bool AHoeFerry::IsAboard(const FVector& Location) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(Location);
	return FMath::Abs(Local.X) < 2330.0 && FMath::Abs(Local.Y) < 480.0 && Local.Z > DeckZ && Local.Z < 1800.0;
}

AHoeFerry* AHoeFerry::FindUnder(const AActor* Character)
{
	if (Character)
	{
		for (TActorIterator<AHoeFerry> It(Character->GetWorld()); It; ++It)
		{
			if (It->IsAboard(Character->GetActorLocation()))
			{
				return *It;
			}
		}
	}
	return nullptr;
}

void AHoeFerry::Carry(const FTransform& Old, const FTransform& New)
{
	const double Turn = FMath::FindDeltaAngleDegrees(Old.Rotator().Yaw, New.Rotator().Yaw);
	for (ACharacter* Char : GetPlayers())
	{
		// Сидящего уже сдвинула скамья, стоящего и прыгающего переносит паром: без проверки столкновений, все едут вместе.
		const bool bSeated = Char->GetAttachParentActor() && Char->GetAttachParentActor()->GetAttachParentActor() == this;
		const FVector Local = Old.InverseTransformPosition(Char->GetActorLocation());
		const bool bStands = !Char->GetAttachParentActor() && FMath::Abs(Local.X) < 2330.0 && FMath::Abs(Local.Y) < 480.0 && Local.Z > DeckZ && Local.Z < 1800.0;
		if (!bSeated && !bStands)
		{
			continue;
		}
		if (bStands)
		{
			Char->SetActorLocationAndRotation(New.TransformPosition(Local), Char->GetActorRotation() + FRotator(0.0, Turn, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
			if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
			{
				Move->Velocity = FRotator(0.0, Turn, 0.0).RotateVector(Move->Velocity);
				Move->SaveBaseLocation();       // иначе движок перенёс бы ещё раз
			}
		}
		if (APlayerController* Player = Cast<APlayerController>(Char->GetController()); Player && Player->IsLocalController())
		{
			Player->SetControlRotation(Player->GetControlRotation() + FRotator(0.0, Turn, 0.0));
		}
	}
}

void AHoeFerry::ShowDock()
{
	// Сторона причала: та, где касса.
	const double Side = Stop == EHoeFerryStop::AtSea ? 0.0 : FMath::Sign(GetActorTransform().InverseTransformPosition(GetLanding(Stop)).Y);
	for (int32 i = 0; i < Gates.Num(); ++i)
	{
		const bool bOpen = Side == (i == 0 ? -1.0 : 1.0);
		Gates[i]->SetVisibility(!bOpen);
		Gates[i]->SetCollisionEnabled(bOpen ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	}
	Gangway->SetVisibility(Side != 0.0);
	Gangway->SetCollisionEnabled(Side != 0.0 ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (Side != 0.0)
	{
		Gangway->SetRelativeLocationAndRotation(FVector(GateX, Side * 385.0, DeckZ + 35.0), FRotator(0.0, Side * 90.0, 0.0));
	}
}

// ------------------------------------------------------------------ пассажиры, только сервер

void AHoeFerry::PutAshore(ACharacter& Char, EHoeFerryStop At, const FColor& Color, const FString& Text) const
{
	const FVector Landing = GetLanding(At);
	if (Landing.IsZero())
	{
		return;
	}
	if (AHoeBench* Bench = AHoeBench::FindUnder(&Char))
	{
		Bench->Interact(&Char);
	}
	if (UCharacterMovementComponent* Move = Char.GetCharacterMovement())
	{
		Move->StopMovementImmediately();
	}
	Char.SetActorLocation(Landing + FVector(0.0, 0.0, HalfHeight(Char) + 5.0), false, nullptr, ETeleportType::TeleportPhysics);
	UHoeAntiCheatSubsystem::NotifyLegalTeleport(&Char, TEXT("Ferry"));
	AHoeCharacter::NotifyActorToast(&Char, ToastKey, 5.0f, Color, Text);
}

void AHoeFerry::Depart(EHoeFerryStop From, bool bEmptyRun)
{
	Paid.Reset();
	int32 Aboard = 0;
	for (ACharacter* Char : GetPlayers())
	{
		UHoeInventoryComponent* Inventory = Char->FindComponentByClass<UHoeInventoryComponent>();
		const FVector Local = GetActorTransform().InverseTransformPosition(Char->GetActorLocation());
		if (!IsAboard(Char->GetActorLocation()))
		{
			if (FMath::Abs(Local.X - GateX) < 130.0 && FMath::Abs(Local.Y) < 870.0 && Local.Z > 0.0 && Local.Z < 700.0)
			{
				PutAshore(*Char, From, FColor::Silver, TEXT("Трап убран: паром отходит"));
			}
			continue;
		}
		if (bEmptyRun)
		{
			PutAshore(*Char, From, FColor::Orange, TEXT("В Явь паром уходит без пассажиров. Билет остался у вас, ждите следующего рейса"));
			continue;
		}
		// С острова сначала уходит талон: он больше нигде не годится.
		if (!Inventory || !((From == EHoeFerryStop::Isle && Inventory->TryConsume(TransferId(), 1)) || Inventory->TryConsume(TicketId(), 1)))
		{
			PutAshore(*Char, From, FColor::Orange, TEXT("Без билета паром не берёт"));
			continue;
		}
		Paid.Add(Char);
		++Aboard;
		AHoeCharacter::NotifyActorToast(Char, ToastKey, 6.0f, FColor::Yellow, TEXT("Билет погашен. Приятного пути: салон внизу, смотровая площадка наверху"));
	}
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::TrainDepart, GetActorLocation(), 0.8f);
	UE_LOG(LogHoeFerry, Log, TEXT("[HOE] Паром «%s» отошёл: %s, пассажиров %d"), *ShipName, GetStopTitle(From), Aboard);
}

void AHoeFerry::Arrive()
{
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 1.0f);
	for (ACharacter* Char : GetPlayers())
	{
		if (!IsAboard(Char->GetActorLocation()))
		{
			continue;
		}
		UHoeInventoryComponent* Inventory = Char->FindComponentByClass<UHoeInventoryComponent>();
		const bool bTransfer = Stop == EHoeFerryStop::Isle && Paid.Contains(Char) && Inventory;
		if (bTransfer && !Inventory->HasAtLeast(TransferId(), 1))
		{
			Inventory->AddItem(TransferId(), 1);
		}
		AHoeCharacter::NotifyActorToast(Char, ToastKey, 8.0f, FColor::Cyan, bTransfer
			? FString(TEXT("Таможенный остров: досмотр пройден, вот талон на пересадку. Второй паром стоит рядом, у соседней кассы"))
			: FString::Printf(TEXT("%s: паром у причала, трап на баке"), GetStopTitle(Stop)));
	}
	UE_LOG(LogHoeFerry, Log, TEXT("[HOE] Паром «%s» пришёл: %s"), *ShipName, GetStopTitle(Stop));
}

void AHoeFerry::WatchPassengers()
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
		const FVector At = Char->GetActorLocation();
		const UHoeHealthComponent* Health = Char->FindComponentByClass<UHoeHealthComponent>();
		if (Health && !Health->IsAlive())
		{
			continue;
		}
		const bool bAboard = IsAboard(At);
		const FVector Local = GetActorTransform().InverseTransformPosition(At);
		if (Stop == EHoeFerryStop::AtSea)
		{
			if (bAboard)
			{
				UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("Ferry"));
			}
			else if (Paid.Contains(Char))
			{
				// Упал за борт: матросы вытащат. Кого унесло далеко, тот уже не пассажир.
				if (Local.Size2D() > 30000.0)
				{
					Paid.Remove(Char);
					continue;
				}
				if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
				{
					Move->StopMovementImmediately();
				}
				Char->SetActorLocation(GetActorTransform().TransformPosition(DeckSpot), false, nullptr, ETeleportType::TeleportPhysics);
				UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("Ferry"));
				AHoeCharacter::NotifyActorToast(Char, ToastKey, 4.0f, FColor::Orange, TEXT("Человек за бортом! Матросы вытащили вас на палубу"));
			}
			continue;
		}
		if (bAboard)
		{
			const UHoeInventoryComponent* Inventory = Char->FindComponentByClass<UHoeInventoryComponent>();
			const bool bFare = Inventory && (Inventory->HasAtLeast(TicketId(), 1) || (Stop == EHoeFerryStop::Isle && Inventory->HasAtLeast(TransferId(), 1)));
			if (!Paid.Contains(Char) && !bFare)
			{
				PutAshore(*Char, Stop, FColor::Orange, FString::Printf(TEXT("На борт только с билетом. Касса здесь, на причале: %d колёс"), TicketWheels));
			}
			continue;
		}
		Paid.Remove(Char);              // сошёл на причал: рейс окончен
		if (FMath::Abs(Local.X) < 2500.0 && FMath::Abs(Local.Y) < QuayY && Local.Z < 150.0 && Local.Z > -1500.0)
		{
			PutAshore(*Char, Stop, FColor::Silver, TEXT("Вас вытащили из воды на причал"));
		}
	}
}

// ------------------------------------------------------------------ касса

AHoeFerryStop::AHoeFerryStop()
{
	InteractableTag = TEXT("FerryStop");
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	BoothBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoothBody"));
	BoothBody->SetupAttachment(RootComponent);
	BoothBody->SetMobility(EComponentMobility::Movable);
	BoothBody->SetRelativeLocation(FVector(-60.0f, 0.0f, 118.0f));
	BoothBody->SetRelativeScale3D(FVector(1.5f, 1.9f, 2.36f));
	BoothBody->SetCollisionProfileName(TEXT("BlockAll"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BoothBody->SetStaticMesh(CubeMesh.Object);
	}
}

FString AHoeFerryStop::GetTimes() const
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	const EHoeFerryStop From = static_cast<EHoeFerryStop>(Line + (bEastEnd ? 1 : 0));
	double Next = TNumericLimits<double>::Max();
	for (TActorIterator<AHoeFerry> It(GetWorld()); It && Clock; ++It)
	{
		if (It->Line == Line)
		{
			Next = FMath::Min(Next, It->GetNextDeparture(From, Clock->GetWorldDays()));
		}
	}
	if (Next == TNumericLimits<double>::Max())
	{
		return TEXT("рейсов нет");
	}
	const EHoeFerryStop To = static_cast<EHoeFerryStop>(Line + (bEastEnd ? 0 : 1));
	return FString::Printf(TEXT("%s, отход в %s"), AHoeFerry::GetStopTitle(To), *AHoeWorldClock::FormatTimeOf(Next));
}

FString AHoeFerryStop::GetPromptText() const
{
	return FString::Printf(TEXT("Билет на паром, %d колёс. %s"), AHoeFerry::TicketWheels, *GetTimes());
}

void AHoeFerryStop::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	UHoeSocialEconomyComponent* Economy = Inventory ? Interactor->FindComponentByClass<UHoeSocialEconomyComponent>() : nullptr;
	if (!Economy)
	{
		return;
	}
	const bool bIsle = Line + (bEastEnd ? 1 : 0) == static_cast<int32>(EHoeFerryStop::Isle);
	if (Inventory->HasAtLeast(AHoeFerry::TicketId(), 1) || (bIsle && Inventory->HasAtLeast(AHoeFerry::TransferId(), 1)))
	{
		AHoeCharacter::NotifyActorToast(Interactor, ToastKey, 5.0f, FColor::Silver, FString::Printf(TEXT("Билет у вас уже есть. %s"), *GetTimes()));
		return;
	}
	if (!Economy->TrySpendWheels(AHoeFerry::TicketWheels, TEXT("FerryTicket")))
	{
		AHoeCharacter::NotifyActorToast(Interactor, ToastKey, 4.0f, FColor::Orange, FString::Printf(TEXT("Палубный билет стоит %d колёс"), AHoeFerry::TicketWheels));
		return;
	}
	Inventory->AddItem(AHoeFerry::TicketId(), 1);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.5f);
	AHoeCharacter::NotifyActorToast(Interactor, ToastKey, 6.0f, FColor::Yellow, FString::Printf(TEXT("Палубный билет куплен. %s"), *GetTimes()));
}

// ------------------------------------------------------------------ карта у кассы

AHoeFerryMap::AHoeFerryMap()
{
	InteractableTag = TEXT("FerryMap");
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Board = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Board"));
	Board->SetupAttachment(RootComponent);
	Board->SetMobility(EComponentMobility::Movable);
	Board->SetRelativeLocation(FVector(0.0f, 3.0f, 125.0f));
	Board->SetRelativeScale3D(FVector(2.9f, 0.1f, 2.5f));
	Board->SetCollisionProfileName(TEXT("BlockAll"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		Board->SetStaticMesh(CubeMesh.Object);
	}
}

bool AHoeFerryMap::CanInteract(const APawn* Interactor) const
{
	return Super::CanInteract(Interactor) && AHoeDistrictMap::FindSea(GetWorld());
}

void AHoeFerryMap::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() != NM_DedicatedServer)
	{
		BuildSheet();
		UpdatePins();
		GetWorldTimerManager().SetTimer(PinTimer, this, &AHoeFerryMap::UpdatePins, 1.0f, true);
	}
}

void AHoeFerryMap::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Клетка мира выгружается без удаления актора: часы игры звали бы его без мира, а возврат собрал бы лист второй раз.
	GetWorldTimerManager().ClearTimer(PinTimer);
	if (Sheet)
	{
		Sheet->DestroyComponent();
		Sheet = nullptr;
	}
	for (UStaticMeshComponent* Pin : Pins)
	{
		Pin->DestroyComponent();
	}
	Pins.Reset();
	Super::EndPlay(EndPlayReason);
}

void AHoeFerryMap::BuildSheet()
{
	const auto Make = [this](const TCHAR* MeshPath)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, MeshPath));
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCastShadow(false);
		Part->SetupAttachment(RootComponent);
		Part->RegisterComponent();
		return Part;
	};
	if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Kit/Materials/M_Kit_MapSea.M_Kit_MapSea")))
	{
		Sheet = Make(TEXT("/Engine/BasicShapes/Plane.Plane"));
		Sheet->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXY(FVector::XAxisVector, -FVector::ZAxisVector).ToQuat(),
			FVector(0.0, SheetY - 1.0, SheetCenterZ), FVector(SheetWidthCm / 100.0, SheetHeightCm / 100.0, 1.0)));
		Sheet->SetMaterial(0, Paint);
	}
	for (TActorIterator<AHoeFerry> It(GetWorld()); It; ++It)
	{
		UStaticMeshComponent* Pin = Make(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		Pin->SetRelativeScale3D(FVector(0.075));
		FHoePaletteHelper::ApplySwatch(Pin, It->Line == 0 ? EHoePaletteSwatch::WarmLanternGlow : EHoePaletteSwatch::ColdVeinPulse);
		Pins.Add(Pin);
	}
}

void AHoeFerryMap::UpdatePins()
{
	const AHoeDistrictMap* Map = AHoeDistrictMap::FindSea(GetWorld());
	int32 Index = 0;
	for (TActorIterator<AHoeFerry> It(GetWorld()); It && Map && Pins.IsValidIndex(Index); ++It, ++Index)
	{
		const FVector2D Part = (FVector2D(It->GetActorLocation()) - Map->MapOrigin) / Map->MapSize;
		Pins[Index]->SetRelativeLocation(FVector((Part.X - 0.5) * SheetWidthCm, SheetY + 1.0, SheetCenterZ + (0.5 - Part.Y) * SheetHeightCm));
	}
}
