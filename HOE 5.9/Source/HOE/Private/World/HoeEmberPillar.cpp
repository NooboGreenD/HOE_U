#include "World/HoeEmberPillar.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Visual/HoeArtKit.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeEmber, Log, All);

namespace
{
	constexpr float BurnStepSeconds = 2.0f;
	/** Полный запас горит 50 минут в Покой, 12,5 в Тревогу и 6 в Явь. */
	constexpr float CalmBurnPctPerSecond = 100.0f / 3000.0f;
	constexpr float AlarmBurnMult = 4.0f;
	constexpr float ManifestBurnMult = 8.0f;
	/** Свечу ставят в огонь, который прогорел хотя бы до этой доли. */
	constexpr int32 RefillBelowPct = 70;
	/** Ниже этого Синод платит за заботу об огне: подкармливать полный огонь ради платы нельзя. */
	constexpr int32 RewardBelowPct = 35;
	constexpr int32 RewardWheels = 14;
	constexpr int32 RingTaintRelief = 15;
	constexpr float FlameHeightCm = 640.0f;

	/** Все огни мира: погода спрашивает о них часто, обход всех акторов был бы дорог. */
	TArray<TWeakObjectPtr<AHoeEmberPillar>> GEmberPillars;

	struct FEmberRing
	{
		FVector2D Center = FVector2D::ZeroVector;
		int32 Lit = 0;
		int32 Total = 0;
	};

	FEmberRing ReadRing(const UWorld* World)
	{
		FEmberRing Ring;
		for (const TWeakObjectPtr<AHoeEmberPillar>& Entry : GEmberPillars)
		{
			const AHoeEmberPillar* Pillar = Entry.Get();
			if (Pillar && Pillar->GetWorld() == World)
			{
				Ring.Center += FVector2D(Pillar->GetActorLocation());
				Ring.Lit += Pillar->IsLit() ? 1 : 0;
				++Ring.Total;
			}
		}
		Ring.Center /= FMath::Max(1, Ring.Total);
		return Ring;
	}
}

AHoeEmberPillar::AHoeEmberPillar()
{
	InteractableTag = TEXT("EmberPillar");
	bReplicates = true;
	// Покой на месте игрока клиент считает сам, поэтому знает все огни.
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(1.0f);

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	PillarBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PillarBody"));
	PillarBody->SetupAttachment(RootComponent);
	PillarBody->SetMobility(EComponentMobility::Movable);
	PillarBody->SetRelativeLocation(FVector(0.0f, 0.0f, 290.0f));
	PillarBody->SetRelativeScale3D(FVector(1.5f, 1.5f, 5.8f));
	PillarBody->SetCollisionProfileName(TEXT("BlockAll"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderMesh.Succeeded())
	{
		PillarBody->SetStaticMesh(CylinderMesh.Object);
	}

	FireLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FireLight"));
	FireLight->SetupAttachment(RootComponent);
	FireLight->SetRelativeLocation(FVector(0.0f, 0.0f, FlameHeightCm + 60.0f));
	FireLight->SetIntensityUnits(ELightUnits::Candelas);
	FireLight->SetIntensity(90.0f);
	FireLight->SetAttenuationRadius(2600.0f);
	FireLight->SetLightColor(FLinearColor(1.0f, 0.52f, 0.18f));
	FireLight->SetCastShadows(false);
	FireLight->MaxDrawDistance = 30000.0f;
	FireLight->MaxDistanceFadeRange = 6000.0f;
}

void AHoeEmberPillar::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeEmberPillar, FuelPct);
}

void AHoeEmberPillar::BeginPlay()
{
	Super::BeginPlay();
	GEmberPillars.AddUnique(this);

	Flame = FHoeArtKit::Dress(this, RootComponent, TEXT("SM_Kit_EmberFlame"), FTransform(FVector(0.0f, 0.0f, FlameHeightCm)), {});
	if (HasAuthority())
	{
		FuelPct = FMath::Clamp(StartFuelPct, 0, 100);
		GetWorldTimerManager().SetTimer(BurnTimer, this, &AHoeEmberPillar::Burn, BurnStepSeconds, true, FMath::FRandRange(0.5f, BurnStepSeconds));
	}
	RefreshFire();
}

void AHoeEmberPillar::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GEmberPillars.RemoveAll([this](const TWeakObjectPtr<AHoeEmberPillar>& Entry) { return !Entry.IsValid() || Entry.Get() == this; });
	GetWorldTimerManager().ClearTimer(BurnTimer);
	Super::EndPlay(EndPlayReason);
}

void AHoeEmberPillar::Burn()
{
	if (FuelPct <= 0)
	{
		return;
	}
	const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(this, AHoeWeatherDirector::StaticClass()));
	const EHoeResonanceState State = Weather ? Weather->GetState() : EHoeResonanceState::Calm;
	BurnDebt += BurnStepSeconds * CalmBurnPctPerSecond
		* (State == EHoeResonanceState::Alarm ? AlarmBurnMult : State == EHoeResonanceState::Manifest ? ManifestBurnMult : 1.0f);
	const int32 Whole = FMath::FloorToInt32(BurnDebt);
	if (Whole > 0)
	{
		BurnDebt -= Whole;
		SetFuelPct(FuelPct - Whole);
	}
}

void AHoeEmberPillar::SetFuelPct(int32 NewPct)
{
	if (!HasAuthority())
	{
		return;
	}
	const bool bWasLit = IsLit();
	FuelPct = FMath::Clamp(NewPct, 0, 100);
	if (bWasLit != IsLit())
	{
		UE_LOG(LogHoeEmber, Log, TEXT("[HOE] Огонь %s %s"), *GetName(), IsLit() ? TEXT("зажжён") : TEXT("погас"));
		RefreshFire();
	}
}

void AHoeEmberPillar::OnRep_FuelPct()
{
	RefreshFire();
}

void AHoeEmberPillar::RefreshFire()
{
	FireLight->SetVisibility(IsLit());
	if (Flame)
	{
		Flame->SetVisibility(IsLit());
	}
}

void AHoeEmberPillar::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	if (!Inventory)
	{
		return;
	}

	const FEmberRing Before = ReadRing(GetWorld());
	if (FuelPct >= RefillBelowPct)
	{
		AHoeCharacter::NotifyActorToast(Interactor, 226, 4.0f, FColor::Silver,
			FString::Printf(TEXT("Огонь горит ровно: запас %d%%. Вокруг него держится Покой. В кольце горит %d из %d"), FuelPct, Before.Lit, Before.Total));
		return;
	}
	if (!Inventory->TryConsume(CandleId(), 1))
	{
		AHoeCharacter::NotifyActorToast(Interactor, 226, 4.5f, FColor::Orange,
			FString::Printf(TEXT("%s Нужна свеча Синода: её продают на Свечном торге"), IsLit() ? TEXT("Огонь слабеет.") : TEXT("Огонь погас.")));
		return;
	}

	const bool bPaid = FuelPct < RewardBelowPct;
	SetFuelPct(100);
	BurnDebt = 0.0f;
	const FEmberRing After = ReadRing(GetWorld());
	const bool bClosed = After.Lit == After.Total && Before.Lit < Before.Total;

	if (bPaid)
	{
		if (UHoeSocialEconomyComponent* Economy = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			Economy->AddWheels(RewardWheels, TEXT("EmberPillar"));
		}
		if (UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>())
		{
			Factions->AddRep(UHoeFactionComponent::SynodFactionId, bClosed ? 5 : 1);
		}
	}
	if (bClosed)
	{
		if (UHoeTaintComponent* Taint = Interactor->FindComponentByClass<UHoeTaintComponent>())
		{
			Taint->ReduceTaint(RingTaintRelief);
		}
	}

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.9f, EHoeTactileImpulse::ParrySpark, 600.0f);
	const FString Pay = bPaid ? FString::Printf(TEXT(" Синод платит %d колёс."), RewardWheels) : FString();
	AHoeCharacter::NotifyActorToast(Interactor, 226, 6.0f, FColor::Yellow, bClosed
		? FString::Printf(TEXT("Кольцо огней замкнуто: Покой накрыл всё озеро.%s Тлен -%d"), *Pay, RingTaintRelief)
		: FString::Printf(TEXT("Огонь зажжён: вокруг него Покой.%s В кольце горит %d из %d"), *Pay, After.Lit, After.Total));
}

bool AHoeEmberPillar::IsCalmAt(const UObject* WorldContext, const FVector& Location)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World || GEmberPillars.IsEmpty())
	{
		return false;
	}

	const FVector2D Place(Location);
	for (const TWeakObjectPtr<AHoeEmberPillar>& Entry : GEmberPillars)
	{
		const AHoeEmberPillar* Pillar = Entry.Get();
		if (Pillar && Pillar->GetWorld() == World && Pillar->IsLit()
			&& FVector2D::DistSquared(Place, FVector2D(Pillar->GetActorLocation())) <= FMath::Square(static_cast<double>(Pillar->CalmRadiusCm)))
		{
			return true;
		}
	}

	// Замкнутое кольцо: внутри озера. Берег неровный, поэтому сравниваем с огнём в той же стороне от середины.
	const FEmberRing Ring = ReadRing(World);
	if (Ring.Total < 3 || Ring.Lit < Ring.Total)
	{
		return false;
	}
	const FVector2D Side = (Place - Ring.Center).GetSafeNormal();
	double BestDot = -2.0;
	double Reach = 0.0;
	for (const TWeakObjectPtr<AHoeEmberPillar>& Entry : GEmberPillars)
	{
		const AHoeEmberPillar* Pillar = Entry.Get();
		if (!Pillar || Pillar->GetWorld() != World)
		{
			continue;
		}
		const FVector2D Offset = FVector2D(Pillar->GetActorLocation()) - Ring.Center;
		const double Dot = FVector2D::DotProduct(Offset.GetSafeNormal(), Side);
		if (Dot > BestDot)
		{
			BestDot = Dot;
			Reach = Offset.Size();
		}
	}
	return FVector2D::Distance(Place, Ring.Center) <= Reach;
}

void AHoeEmberPillar::CountRing(const UObject* WorldContext, int32& OutLit, int32& OutTotal)
{
	const FEmberRing Ring = ReadRing(GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr);
	OutLit = Ring.Lit;
	OutTotal = Ring.Total;
}
