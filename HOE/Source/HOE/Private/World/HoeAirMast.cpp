#include "World/HoeAirMast.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Transport/HoeMount.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeAirship.h"
#include "World/HoeVessel.h"
#include "World/HoeWorldClock.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

// Размеры из tools/ue-editor/air_meshes.py.
const double AHoeAirMast::Levels[LevelCount] = { 0.0, 2000.0, 4300.0 };
const FVector AHoeAirMast::Pad(-1500.0, 0.0, 2000.0);

const FName AHoeFlyerDesk::LicenceOp = TEXT("Licence");
const FName AHoeFlyerDesk::BuildOp = TEXT("Build");
const FName AHoeFlyerDesk::TakeOp = TEXT("Take");
const FName AHoeFlyerDesk::StoreOp = TEXT("Store");
const FName AHoeFlyerDesk::FeedOp = TEXT("Feed");
const FName AHoeFlyerDesk::HaulOp = TEXT("Haul");

namespace
{
	constexpr int32 MastToast = 234;
	constexpr double ShaftDoorX = 150.0;
	/** Пол кабины чуть выше порога: плоскости не мерцают. */
	constexpr double CabinLift = 2.0;
	constexpr double LiftSpeedCm = 420.0;
	constexpr double LiftPauseSeconds = 4.0;
	constexpr int32 TierLevel = 1;
	constexpr int32 GalleryLevel = 2;

	double GetLiftClock(const UWorld* World)
	{
		const AGameStateBase* State = World ? World->GetGameState() : nullptr;
		return State ? State->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0;
	}

	UStaticMeshComponent* MakeSolid(AActor& Owner, const FName Name, const FVector& At)
	{
		UStaticMeshComponent* Part = Owner.CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Owner.GetRootComponent());
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetRelativeLocation(At);
		Part->SetCollisionProfileName(TEXT("BlockAll"));
		Part->SetCanEverAffectNavigation(false);
		return Part;
	}

	void OpenGate(UStaticMeshComponent* Part, bool bOpen)
	{
		if (Part->IsVisible() == bOpen)
		{
			Part->SetVisibility(!bOpen);
			Part->SetCollisionEnabled(bOpen ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
		}
	}

	template <class T>
	T* SpawnAtMast(AHoeAirMast& Mast, const FVector& At, double Yaw)
	{
		const FTransform Place = FTransform(FRotator(0.0, Yaw, 0.0), At) * Mast.GetActorTransform();
		T* Actor = Mast.GetWorld()->SpawnActorDeferred<T>(T::StaticClass(), Place, &Mast, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (Actor)
		{
			Actor->SetFlags(RF_Transient);
			Actor->Mast = &Mast;
			Actor->FinishSpawning(Place);
		}
		return Actor;
	}
}

// ------------------------------------------------------------------ мачта

AHoeAirMast::AHoeAirMast()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;             // к мачтам привязаны рейсы и хранение по всему миру
#endif
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetMobility(EComponentMobility::Static);
	Body->SetCollisionProfileName(TEXT("BlockAll"));
	for (int32 Level = 0; Level < LevelCount; ++Level)
	{
		Doors.Add(MakeSolid(*this, *FString::Printf(TEXT("Door%d"), Level), FVector(ShaftDoorX, 0.0, Levels[Level])));
	}
	Gate = MakeSolid(*this, TEXT("Gate"), FVector(596.0, 0.0, Levels[GalleryLevel]));
}

void AHoeAirMast::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Dress();
}

void AHoeAirMast::Dress()
{
	Body->SetStaticMesh(AHoeVessel::LoadKit(TEXT("AirMast") + StaticEnum<EHoeMastLook>()->GetNameStringByValue(static_cast<int64>(Look))));
	for (UStaticMeshComponent* Door : Doors)
	{
		Door->SetStaticMesh(AHoeVessel::LoadKit(TEXT("AirGate")));
	}
	Gate->SetStaticMesh(AHoeVessel::LoadKit(TEXT("LinerGate")));
}

void AHoeAirMast::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() != NM_Client)
	{
		SpawnAtMast<AHoeAirLift>(*this, FVector(0.0, 0.0, CabinLift), 0.0);
		SpawnAtMast<AHoeAirStop>(*this, FVector(640.0, 430.0, 0.0), 0.0);
		SpawnAtMast<AHoeFlyerDesk>(*this, FVector(-640.0, 620.0, Levels[TierLevel]), -90.0);
	}
}

void AHoeAirMast::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Lift.IsValid())
	{
		for (TActorIterator<AHoeAirLift> It(GetWorld()); It; ++It)
		{
			if (It->Mast == this)
			{
				Lift = *It;
			}
		}
	}
	for (int32 Level = 0; Level < Doors.Num(); ++Level)
	{
		OpenGate(Doors[Level], Lift.IsValid() && Lift->GetStopLevel() == Level);
	}
	bool bShip = false;
	for (TActorIterator<AHoeAirship> It(GetWorld()); It; ++It)
	{
		bShip |= It->GetDockedAt() == Code;
	}
	OpenGate(Gate, bShip);
}

AHoeAirMast* AHoeAirMast::FindByCode(const UWorld* World, FName InCode)
{
	for (TActorIterator<AHoeAirMast> It(World); It; ++It)
	{
		if (It->Code == InCode)
		{
			return *It;
		}
	}
	return nullptr;
}

FString AHoeAirMast::GetTitleOf(const UWorld* World, FName InCode)
{
	const AHoeAirMast* Mast = FindByCode(World, InCode);
	return Mast ? Mast->Title : InCode.ToString();
}

AHoeAirMast* AHoeAirMast::FindNear(const UWorld* World, const FVector& Place, double ReachCm)
{
	for (TActorIterator<AHoeAirMast> It(World); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), Place) < ReachCm)
		{
			return *It;
		}
	}
	return nullptr;
}

FString AHoeAirMast::GetClosedText(const UWorld* World, const FVector& Place)
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(World);
	if (Clock && AHoeWorldClock::IsMillDayAt(Clock->GetWorldDays()))
	{
		return TEXT("День Мельницы, нелётный до рассвета");
	}
	const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()));
	return Director && Director->GetStateAt(Place) == EHoeResonanceState::Manifest ? TEXT("Явь, галерея закрыта") : TEXT("");
}

FVector AHoeAirMast::GetGalleryPlace() const
{
	return GetActorTransform().TransformPosition(FVector(380.0, 330.0, Levels[GalleryLevel]));
}

// ------------------------------------------------------------------ подъёмник

AHoeAirLift::AHoeAirLift()
{
	InteractableTag = TEXT("AirLift");
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Cabin = MakeSolid(*this, TEXT("Cabin"), FVector::ZeroVector);
	Door = MakeSolid(*this, TEXT("Door"), FVector(118.0, 0.0, 0.0));
}

void AHoeAirLift::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeAirLift, Mast);
	DOREPLIFETIME(AHoeAirLift, From);
	DOREPLIFETIME(AHoeAirLift, To);
	DOREPLIFETIME(AHoeAirLift, StartAt);
}

void AHoeAirLift::BeginPlay()
{
	Super::BeginPlay();
	Cabin->SetStaticMesh(AHoeVessel::LoadKit(TEXT("AirLift")));
	Door->SetStaticMesh(AHoeVessel::LoadKit(TEXT("AirGate")));
}

double AHoeAirLift::GetTravelSeconds() const
{
	// Плавный ход в середине в полтора раза быстрее среднего.
	return FMath::Abs(AHoeAirMast::Levels[To] - AHoeAirMast::Levels[From]) / LiftSpeedCm * 1.5;
}

bool AHoeAirLift::IsMoving() const
{
	return GetLiftClock(GetWorld()) < StartAt + GetTravelSeconds();
}

bool AHoeAirLift::Contains(const FVector& Place) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(Place);
	return FMath::Abs(Local.X) < 125.0 && FMath::Abs(Local.Y) < 125.0 && Local.Z > 0.0 && Local.Z < 250.0;
}

void AHoeAirLift::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Mast)
	{
		return;
	}
	const double Travel = GetTravelSeconds();
	const double Share = Travel > 0.0 ? FMath::Clamp((GetLiftClock(GetWorld()) - StartAt) / Travel, 0.0, 1.0) : 1.0;
	const double Z = FMath::Lerp(AHoeAirMast::Levels[From], AHoeAirMast::Levels[To], Share * Share * (3.0 - 2.0 * Share));
	const FVector Place = Mast->GetActorTransform().TransformPosition(FVector(0.0, 0.0, Z + CabinLift));
	if (!Place.Equals(GetActorLocation(), 0.01))
	{
		SetActorLocation(Place);
	}
	OpenGate(Door, Share >= 1.0);
	if (HasAuthority() && (WatchIn -= DeltaSeconds) <= 0.0f)
	{
		WatchIn = 0.25f;
		TickServer();
	}
}

void AHoeAirLift::Go(int32 Level, int32 InGoal)
{
	From = To;
	To = static_cast<int8>(Level);
	Goal = InGoal;
	StartAt = GetLiftClock(GetWorld());
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.3f);
	ForceNetUpdate();
}

void AHoeAirLift::TickServer()
{
	const double Rest = GetLiftClock(GetWorld()) - StartAt - GetTravelSeconds();
	if (Rest < LiftPauseSeconds)
	{
		return;
	}
	if (Goal != To)
	{
		Go(Goal, Goal);
		return;
	}
	const AGameStateBase* State = GetWorld()->GetGameState();
	int32 Call = INDEX_NONE;
	for (const APlayerState* Player : State ? State->PlayerArray : TArray<TObjectPtr<APlayerState>>())
	{
		const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
		if (!Pawn)
		{
			continue;
		}
		if (Contains(Pawn->GetActorLocation()))
		{
			return;
		}
		// Ждут у решётки: на каждом уровне она с одной стороны.
		const FVector Local = Mast->GetActorTransform().InverseTransformPosition(Pawn->GetActorLocation());
		if (Local.X < 120.0 || Local.X > 420.0 || FMath::Abs(Local.Y) > 200.0)
		{
			continue;
		}
		for (int32 Level = 0; Level < AHoeAirMast::LevelCount; ++Level)
		{
			if (Local.Z > AHoeAirMast::Levels[Level] && Local.Z < AHoeAirMast::Levels[Level] + 220.0)
			{
				if (Level == To)
				{
					return;
				}
				Call = Level;
			}
		}
	}
	if (Call != INDEX_NONE)
	{
		Go(Call, Call);
	}
}

int32 AHoeAirLift::ChooseLevel(const APawn& Passenger) const
{
	if (To != TierLevel)
	{
		return To == GalleryLevel ? 0 : GalleryLevel;
	}
	// С яруса можно в обе стороны: решает взгляд.
	return FRotator::NormalizeAxis(Passenger.GetBaseAimRotation().Pitch) > 5.0 ? GalleryLevel : 0;
}

bool AHoeAirLift::CanInteract(const APawn* Interactor) const
{
	return Super::CanInteract(Interactor) && Interactor && Mast && Contains(Interactor->GetActorLocation());
}

FString AHoeAirLift::GetPromptText() const
{
	const APlayerController* Player = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (IsMoving() || !Pawn || !Mast)
	{
		return TEXT("Подъёмник идёт");
	}
	const int32 Level = ChooseLevel(*Pawn);
	const FString Closed = Level == GalleryLevel ? AHoeAirMast::GetClosedText(GetWorld(), Mast->GetActorLocation()) : FString();
	if (To == TierLevel)
	{
		return Level == 0 ? FString(TEXT("Вниз, к кассе. Смотрите вверх, чтобы ехать на галерею")) : Closed.IsEmpty() ? FString(TEXT("Наверх, на галерею лайнера")) : Closed;
	}
	return To == GalleryLevel ? FString(TEXT("Вниз, с остановкой на ярусе жилолётов"))
		: Closed.IsEmpty() ? FString(TEXT("Наверх: ярус жилолётов, потом галерея лайнера")) : FString(TEXT("Наверх, только до яруса жилолётов. ")) + Closed;
}

void AHoeAirLift::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	if (!HasAuthority() || !CanInteract(Interactor) || IsMoving())
	{
		return;
	}
	int32 Level = ChooseLevel(*Interactor);
	if (Level == GalleryLevel)
	{
		const FString Closed = AHoeAirMast::GetClosedText(GetWorld(), Mast->GetActorLocation());
		if (!Closed.IsEmpty())
		{
			AHoeCharacter::NotifyActorToast(Interactor, MastToast, 4.0f, FColor::Orange, Closed);
			if (To == TierLevel)
			{
				return;
			}
			Level = TierLevel;
		}
	}
	// Между крайними уровнями кабина останавливается на ярусе.
	Go(To == TierLevel ? Level : TierLevel, Level);
}

// ------------------------------------------------------------------ касса

AHoeAirStop::AHoeAirStop()
{
	InteractableTag = TEXT("AirStop");
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Booth = MakeSolid(*this, TEXT("Booth"), FVector::ZeroVector);
}

void AHoeAirStop::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeAirStop, Mast);
}

void AHoeAirStop::BeginPlay()
{
	Super::BeginPlay();
	Booth->SetStaticMesh(AHoeVessel::LoadKit(TEXT("AirBooth")));
}

FString AHoeAirStop::GetTimes() const
{
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	if (!Clock || !Mast)
	{
		return FString();
	}
	TArray<AHoeAirship::FDeparture> Departures;
	for (TActorIterator<AHoeAirship> It(GetWorld()); It; ++It)
	{
		It->AddDepartures(Mast->Code, Clock->GetWorldDays(), Departures);
	}
	Departures.Sort([](const AHoeAirship::FDeparture& A, const AHoeAirship::FDeparture& B) { return A.WorldDays < B.WorldDays; });
	const bool bMill = AHoeWorldClock::IsMillDayAt(Clock->GetWorldDays());
	TArray<FString> Parts;
	for (const AHoeAirship::FDeparture& Departure : Departures)
	{
		const FString When = AHoeWorldClock::FormatTimeOf(Departure.WorldDays);
		const bool bLater = !bMill && Departure.WorldDays - Clock->GetWorldDays() > 1.0;
		Parts.Add(FString::Printf(TEXT("%s в %s%s"), *AHoeAirMast::GetTitleOf(GetWorld(), Departure.To), *When, bLater ? TEXT(" после нелётного дня") : TEXT("")));
	}
	return Parts.IsEmpty() ? FString(TEXT("рейсов нет")) : (bMill ? TEXT("Нелётный день, с рассвета: ") : TEXT("")) + FString::Join(Parts, TEXT(", "));
}

FString AHoeAirStop::GetPromptText() const
{
	return FString::Printf(TEXT("Билет на лайнер, %d колёс. %s"), AHoeAirship::TicketWheels, *GetTimes());
}

void AHoeAirStop::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	UHoeSocialEconomyComponent* Economy = Inventory ? Interactor->FindComponentByClass<UHoeSocialEconomyComponent>() : nullptr;
	if (!Economy)
	{
		return;
	}
	if (Inventory->HasAtLeast(AHoeAirship::TicketId(), 1))
	{
		AHoeCharacter::NotifyActorToast(Interactor, MastToast, 5.0f, FColor::Silver, FString::Printf(TEXT("Билет у вас уже есть. %s"), *GetTimes()));
		return;
	}
	if (!Economy->TrySpendWheels(AHoeAirship::TicketWheels, TEXT("AirTicket")))
	{
		AHoeCharacter::NotifyActorToast(Interactor, MastToast, 4.0f, FColor::Orange, FString::Printf(TEXT("Билет на лайнер стоит %d колёс"), AHoeAirship::TicketWheels));
		return;
	}
	Inventory->AddItem(AHoeAirship::TicketId(), 1);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.5f);
	AHoeCharacter::NotifyActorToast(Interactor, MastToast, 8.0f, FColor::Yellow, FString::Printf(TEXT("Билет куплен, посадка с галереи наверху. %s"), *GetTimes()));
}

// ------------------------------------------------------------------ стойка смотрителя

AHoeFlyerDesk::AHoeFlyerDesk()
{
	InteractableTag = TEXT("FlyerDesk");
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Desk = MakeSolid(*this, TEXT("Desk"), FVector::ZeroVector);
}

void AHoeFlyerDesk::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeFlyerDesk, Mast);
}

void AHoeFlyerDesk::BeginPlay()
{
	Super::BeginPlay();
	Desk->SetStaticMesh(AHoeVessel::LoadKit(TEXT("FlyerDesk")));
}

FName AHoeFlyerDesk::GetStubMast(FName ItemId)
{
	FString Text = ItemId.ToString();
	return Text.RemoveFromStart(TEXT("FlyerStub-")) ? FName(*Text) : FName();
}

FName AHoeFlyerDesk::FindStored(const AHoeCharacter& Client)
{
	for (const FHoeItemStack& Stack : Client.Inventory->GetItemsSnapshot())
	{
		const FName Code = GetStubMast(Stack.Id);
		if (!Code.IsNone() && Client.Inventory->CountOf(Stack.Id) > 0)
		{
			return Code;
		}
	}
	return FName();
}

bool AHoeFlyerDesk::IsNear(const AHoeMount& Flyer) const
{
	return FVector::Dist(Flyer.GetActorLocation(), GetActorLocation()) < ReachCm;
}

FString AHoeFlyerDesk::GetBlocked(const AHoeCharacter& Client, FName Op) const
{
	const AHoeMount* Flyer = AHoeMount::FindFlyer(&Client);
	const FName Stored = FindStored(Client);
	const UHoeInventoryComponent& Bag = *Client.Inventory;
	const int32 Wheels = Client.Economy->GetWheels();
	if (!Mast)
	{
		return TEXT("Смотрителя нет");
	}
	if (Op == LicenceOp)
	{
		return Bag.HasAtLeast(LicenceId(), 1) ? TEXT("Лицензия у вас уже есть")
			: Client.Factions->GetRep(UHoeFactionComponent::SynodFactionId) < MinSynodRep ? TEXT("Синод вам не доверяет")
			: Wheels < LicenceWheels ? TEXT("Не хватает колёс") : TEXT("");
	}
	if (Op == BuildOp)
	{
		return Flyer || !Stored.IsNone() ? TEXT("Один жилолёт у вас уже есть")
			: !Bag.HasAtLeast(KitId(), 1) ? TEXT("Нужен набор жилолёта, его делают на верстаке")
			: !Bag.HasAtLeast(LicenceId(), 1) ? TEXT("Без лицензии Синода ячейки не ставят") : TEXT("");
	}
	if (Op == TakeOp)
	{
		return Stored.IsNone() ? FString(TEXT("На хранении ничего нет"))
			: Stored != Mast->Code ? FString::Printf(TEXT("Ваш жилолёт стоит у мачты: %s"), *AHoeAirMast::GetTitleOf(GetWorld(), Stored))
			: Wheels < TakeWheels ? FString(TEXT("Не хватает колёс"))
			: !Bag.HasAtLeast(FeedId(), AHoeMount::FullFeedOre) ? FString::Printf(TEXT("Нужна живая руда на корм: %d"), AHoeMount::FullFeedOre) : FString();
	}
	if (!Flyer)
	{
		return TEXT("Жилолёта рядом нет");
	}
	if (Flyer->GetRider())
	{
		return TEXT("Сначала сойдите с него");
	}
	if (Op == HaulOp)
	{
		return IsNear(*Flyer) ? TEXT("Он и так здесь") : Wheels < HaulWheels ? TEXT("Не хватает колёс") : TEXT("");
	}
	if (!IsNear(*Flyer))
	{
		return TEXT("Посадите его на площадку яруса");
	}
	if (Op == FeedOp)
	{
		return Flyer->GetOreNeeded() <= 0 ? FString(TEXT("Ячейки сыты"))
			: !Bag.HasAtLeast(FeedId(), Flyer->GetOreNeeded()) ? FString::Printf(TEXT("Нужна живая руда: %d"), Flyer->GetOreNeeded()) : FString();
	}
	return Op == StoreOp ? FString() : FString(TEXT("Такой услуги нет"));
}

bool AHoeFlyerDesk::FindPad(FTransform& Out) const
{
	const FCollisionQueryParams Query(TEXT("HoeFlyerPad"), false);
	for (const FVector& Shift : { FVector::ZeroVector, FVector(-450.0, 0.0, 0.0), FVector(450.0, 0.0, 0.0) })
	{
		// Носом от мачты.
		Out = FTransform(FRotator(0.0, 180.0, 0.0), AHoeAirMast::Pad + Shift + FVector(0.0, 0.0, 2.0)) * Mast->GetActorTransform();
		if (!GetWorld()->OverlapBlockingTestByChannel(Out.GetLocation() + FVector(0.0, 0.0, 125.0), Out.GetRotation(), ECC_Pawn, FCollisionShape::MakeBox(FVector(150.0, 110.0, 80.0)), Query))
		{
			return true;
		}
	}
	return false;
}

void AHoeFlyerDesk::Serve(AHoeCharacter& Client, FName Op)
{
	const auto Say = [&Client](const FColor& Color, const FString& Text) { AHoeCharacter::NotifyActorToast(&Client, MastToast, 6.0f, Color, Text); };
	const FString Blocked = GetBlocked(Client, Op);
	if (!Blocked.IsEmpty())
	{
		Say(FColor::Orange, Blocked);
		return;
	}
	UHoeInventoryComponent& Bag = *Client.Inventory;
	AHoeMount* Flyer = AHoeMount::FindFlyer(&Client);
	if (Op == LicenceOp)
	{
		if (Client.Economy->TrySpendWheels(LicenceWheels, TEXT("Лицензия на жильные ячейки")))
		{
			Bag.AddItem(LicenceId(), 1);
			Say(FColor::Yellow, TEXT("Лицензия Синода на жильные ячейки ваша, бессрочно"));
		}
	}
	else if (Op == BuildOp || Op == TakeOp)
	{
		FTransform Place;
		if (!FindPad(Place))
		{
			Say(FColor::Orange, TEXT("Площадка занята"));
			return;
		}
		if (Op == BuildOp)
		{
			if (!Bag.TryConsume(KitId(), 1))
			{
				return;
			}
		}
		else if (!Client.Economy->TrySpendWheels(TakeWheels, TEXT("Хранение жилолёта")) || !Bag.TryConsume(FeedId(), AHoeMount::FullFeedOre) || !Bag.TryConsume(GetStubId(Mast->Code), 1))
		{
			return;
		}
		AHoeMount::SpawnFlyer(Client, 1.0f, &Place);
		Say(FColor::Green, TEXT("Жилолёт на площадке, ячейки накормлены. В городах садитесь только на площадки мачт, иначе штраф"));
	}
	else if (Op == FeedOp)
	{
		if (Bag.TryConsume(FeedId(), Flyer->GetOreNeeded()))
		{
			Flyer->FeedFull();
			Say(FColor::Green, TEXT("Ячейки накормлены, хватит на 25 км"));
		}
	}
	else if (Op == StoreOp || (Op == HaulOp && Client.Economy->TrySpendWheels(HaulWheels, TEXT("Перевозка жилолёта"))))
	{
		Bag.AddItem(GetStubId(Mast->Code), 1);
		Flyer->Destroy();
		Say(FColor::Green, Op == StoreOp ? TEXT("Жилолёт принят на хранение, квитанция у вас") : TEXT("Жилолёт привезли и поставили на хранение, квитанция у вас"));
	}
}
