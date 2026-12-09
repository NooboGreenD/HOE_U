#include "World/HoeVeinCut.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Visual/HoeArtKit.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeVeinCut, Log, All);

namespace
{
	/** Удар пульса спокойной жилы, с. Каждая ступень злости делает его короче. */
	constexpr double PulseSeconds = 3.2;
	constexpr double AngerSpeedup = 0.35;
	/** Запас на задержку сети: игрок нажал, когда жила у него ещё была тёмной. */
	constexpr double CutLagGraceSeconds = 0.15;
	constexpr float RegrowSeconds = 90.0f;
	constexpr int32 CleanYield = 2;
	constexpr int32 BrightTaint = 3;
	constexpr int32 BurstTaint = 8;
	constexpr int32 PoachTaint = 1;
	constexpr float ForgeryCaughtChance = 0.25f;
	constexpr int32 ForgeryFineWheels = 15;
}

AHoeVeinCut::AHoeVeinCut()
{
	InteractableTag = TEXT("VeinCut");
	bReplicates = true;
	SetNetUpdateFrequency(4.0f);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.05f;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	VeinBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VeinBody"));
	VeinBody->SetupAttachment(RootComponent);
	VeinBody->SetMobility(EComponentMobility::Movable);
	VeinBody->SetRelativeLocation(FVector(0.0f, 0.0f, 25.0f));
	VeinBody->SetRelativeScale3D(FVector(0.9f, 4.4f, 0.7f));
	VeinBody->SetCollisionProfileName(TEXT("BlockAll"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		VeinBody->SetStaticMesh(CubeMesh.Object);
	}

	PulseLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("PulseLight"));
	PulseLight->SetupAttachment(RootComponent);
	PulseLight->SetRelativeLocation(FVector(60.0f, 0.0f, 130.0f));
	PulseLight->SetIntensityUnits(ELightUnits::Candelas);
	PulseLight->SetIntensity(0.0f);
	PulseLight->SetAttenuationRadius(900.0f);
	PulseLight->SetLightColor(FLinearColor(0.10f, 0.90f, 0.95f));
	PulseLight->SetCastShadows(false);
	PulseLight->MaxDrawDistance = 9000.0f;
	PulseLight->MaxDistanceFadeRange = 2000.0f;
}

void AHoeVeinCut::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeVeinCut, CutsLeft);
	DOREPLIFETIME(AHoeVeinCut, Anger);
}

void AHoeVeinCut::BeginPlay()
{
	Super::BeginPlay();
	Core = FHoeArtKit::Dress(this, RootComponent, TEXT("SM_Kit_VeinCore"), FTransform::Identity, {});
	if (HasAuthority())
	{
		GetWorldTimerManager().SetTimer(RegrowTimer, this, &AHoeVeinCut::Regrow, RegrowSeconds, true);
	}
	// На выделенном сервере смотреть на пульс некому: его считают по времени в момент среза.
	SetActorTickEnabled(GetNetMode() != NM_DedicatedServer);
}

double AHoeVeinCut::PulseAt(double SecondsAgo) const
{
	if (CutsLeft <= 0)
	{
		return 0.0;
	}
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	const double Now = (GameState ? GameState->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0) - SecondsAgo;
	const double Period = PulseSeconds / (1.0 + AngerSpeedup * Anger);
	// Соседние жилы бьются не в такт: сдвиг берётся из места, он одинаков у всех.
	const double Shift = FMath::Frac((GetActorLocation().X + GetActorLocation().Y) * 0.000137);
	return 0.5 - 0.5 * FMath::Cos(UE_DOUBLE_TWO_PI * FMath::Frac(Now / Period + Shift));
}

void AHoeVeinCut::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Pulse = GetPulse();
	PulseLight->SetIntensity(Pulse < QuietBelow ? 0.0f : 28.0f * Pulse);
	if (Core)
	{
		Core->SetVisibility(Pulse >= QuietBelow);
	}
}

bool AHoeVeinCut::CanInteract(const APawn* Interactor) const
{
	return Super::CanInteract(Interactor) && CutsLeft > 0;
}

void AHoeVeinCut::Regrow()
{
	CutsLeft = FMath::Min(CutsLeft + 1, MaxCuts);
	Anger = FMath::Max(Anger - 1, 0);
}

void AHoeVeinCut::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	if (!Inventory || CutsLeft <= 0 || !UHoeAntiCheatSubsystem::AdmitHarvest(Interactor, this))
	{
		return;
	}
	UHoeTaintComponent* Taint = Interactor->FindComponentByClass<UHoeTaintComponent>();
	UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>();
	const bool bClean = PulseAt(0.0) < QuietBelow || PulseAt(CutLagGraceSeconds) < QuietBelow;

	--CutsLeft;
	int32 Yield = bClean ? CleanYield : 1;
	int32 TaintGain = bClean ? 0 : BrightTaint;
	FString Note;

	// Чья отметка: настоящая, поддельная или никакой.
	if (Inventory->TryConsume(LicenceId(), 1))
	{
		Note = FString::Printf(TEXT("Отметок лицензии осталось %d."), Inventory->CountOf(LicenceId()));
		if (Factions && bClean)
		{
			Factions->AddRep(UHoeFactionComponent::SynodFactionId, 1);
		}
	}
	else if (Inventory->TryConsume(ForgedLicenceId(), 1))
	{
		if (FMath::FRand() < ForgeryCaughtChance)
		{
			const int32 Forged = Inventory->CountOf(ForgedLicenceId());
			if (Forged > 0)
			{
				Inventory->TryConsume(ForgedLicenceId(), Forged);
			}
			UHoeSocialEconomyComponent* Economy = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
			const bool bFined = Economy && Economy->TrySpendWheels(ForgeryFineWheels, TEXT("ForgedLicence"));
			if (Factions)
			{
				Factions->AddRep(UHoeFactionComponent::SynodFactionId, -4);
			}
			Note = bFined
				? FString::Printf(TEXT("Подделку узнали: отметки отобраны, штраф %d колёс, Синод недоволен."), ForgeryFineWheels)
				: FString(TEXT("Подделку узнали: отметки отобраны, Синод недоволен."));
		}
		else
		{
			Note = FString::Printf(TEXT("Поддельная отметка сошла за настоящую, осталось %d."), Inventory->CountOf(ForgedLicenceId()));
		}
	}
	else
	{
		TaintGain += PoachTaint;
		if (Factions)
		{
			Factions->AddRep(UHoeFactionComponent::SynodFactionId, -2);
			Factions->AddRep(UHoeFactionComponent::CarversFactionId, 1);
		}
		Note = TEXT("Срез без лицензии: Синод это запомнит.");
	}

	const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(this, AHoeWeatherDirector::StaticClass()));
	const EHoeResonanceState State = Weather ? Weather->GetStateAt(GetActorLocation()) : EHoeResonanceState::Calm;
	if (State != EHoeResonanceState::Calm)
	{
		Yield += State == EHoeResonanceState::Manifest ? Yield : 1;
		TaintGain += State == EHoeResonanceState::Manifest ? 1 : 0;
	}

	bool bBurst = false;
	if (!bClean && ++Anger >= MaxAnger)
	{
		bBurst = true;
		Anger = 0;
		CutsLeft = 0;
		Yield = 0;
		TaintGain += BurstTaint;
	}

	if (Yield > 0)
	{
		Inventory->AddItem(FHoeCraftLibrary::VeinId(), Yield);
	}
	if (Taint && TaintGain > 0)
	{
		Taint->AddTaint(TaintGain);
	}
	if (UHoeMasteryComponent* Mastery = Interactor->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::VeinCarver, bClean ? 8 : 3);
	}

	UE_LOG(LogHoeVeinCut, Log, TEXT("[HOE] Срез %s: %s, жила +%d, Тлен +%d, злость %d, осталось %d"), *GetName(),
		bBurst ? TEXT("лопнула") : bClean ? TEXT("чисто") : TEXT("по свету"), Yield, TaintGain, Anger, CutsLeft);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), bClean ? 0.4f : 0.9f, EHoeTactileImpulse::ParrySpark, 500.0f);

	const FString TaintText = TaintGain > 0 ? FString::Printf(TEXT(", Тлен +%d"), TaintGain) : FString();
	AHoeCharacter::NotifyActorToast(Interactor, 228, 5.0f, bBurst ? FColor::Red : bClean ? FColor::Cyan : FColor::Orange,
		bBurst ? FString::Printf(TEXT("Жила лопнула: добычи нет%s. Она зарастёт через несколько минут. %s"), *TaintText, *Note)
		: FString::Printf(TEXT("%s: живая жила +%d%s. %s"), bClean ? TEXT("Чистый срез") : TEXT("Срез по свету, жила злится"), Yield, *TaintText, *Note));
}
