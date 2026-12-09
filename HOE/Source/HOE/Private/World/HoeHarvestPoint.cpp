#include "World/HoeHarvestPoint.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Visual/HoeArtKit.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeWorldClock.h"

#include "Components/BoxComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeHarvest, Log, All);

namespace
{
	constexpr int32 SporeTaint = 2;
	constexpr int32 HarvestXp = 5;
}

AHoeHarvestPoint::AHoeHarvestPoint()
{
	InteractableTag = TEXT("HarvestPoint");
	bReplicates = true;
	SetNetUpdateFrequency(2.0f);
	PrimaryActorTick.bCanEverTick = false;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	Body = CreateDefaultSubobject<UBoxComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetBoxExtent(FVector(45.0f, 45.0f, 70.0f));
	Body->SetRelativeLocation(FVector(0.0f, 0.0f, 70.0f));
	Body->SetCollisionProfileName(TEXT("BlockAll"));
}

void AHoeHarvestPoint::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeHarvestPoint, RawId);
	DOREPLIFETIME(AHoeHarvestPoint, ChargesLeft);
}

void AHoeHarvestPoint::BeginPlay()
{
	Super::BeginPlay();
	const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(RawId);
	if (!Raw)
	{
		UE_LOG(LogHoeHarvest, Warning, TEXT("[HOE] %s: сырья «%s» нет в списке"), *GetName(), *RawId.ToString());
		return;
	}
	Body->SetBoxExtent(Raw->Body);
	Body->SetRelativeLocation(FVector(0.0f, 0.0f, Raw->Body.Z));
	const FString Model = TEXT("SM_Kit_Raw") + RawId.ToString();
	FHoeArtKit::Dress(this, RootComponent, Model, FTransform::Identity, {});
	Full = FHoeArtKit::Dress(this, RootComponent, Model + TEXT("Full"), FTransform::Identity, {});
	if (HasAuthority())
	{
		ChargesLeft = Raw->Charges;
		GetWorldTimerManager().SetTimer(RegrowTimer, this, &AHoeHarvestPoint::Regrow, Raw->RegrowSeconds, true);
	}
	OnRep_ChargesLeft();
}

void AHoeHarvestPoint::OnRep_ChargesLeft()
{
	if (Full)
	{
		Full->SetVisibility(ChargesLeft != 0);
	}
}

void AHoeHarvestPoint::Regrow()
{
	const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(RawId);
	if (Raw && ChargesLeft < Raw->Charges)
	{
		++ChargesLeft;
		OnRep_ChargesLeft();
	}
}

bool AHoeHarvestPoint::IsRightHour(const FHoeRawMaterial& Raw) const
{
	const AHoeWorldClock* Clock = Raw.Rule == EHoeHarvestRule::Daylight ? AHoeWorldClock::Find(GetWorld()) : nullptr;
	return !Clock || Clock->GetDayPart() != EHoeDayPart::Night;
}

FString AHoeHarvestPoint::GetPromptText() const
{
	const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(RawId);
	if (!Raw)
	{
		return FString();
	}
	return ChargesLeft == 0 ? FString(Raw->Waiting)
		: !IsRightHour(*Raw) ? FString::Printf(TEXT("%s: только днём"), Raw->Name)
		: FString(Raw->Verb);
}

void AHoeHarvestPoint::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(RawId);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	if (Raw && Inventory && (ChargesLeft <= 0 || !IsRightHour(*Raw)))
	{
		AHoeCharacter::NotifyActorToast(Interactor, 230, 2.5f, FColor::Silver, GetPromptText());
		return;
	}
	if (!Raw || !Inventory || !UHoeAntiCheatSubsystem::AdmitHarvest(Interactor, this))
	{
		return;
	}
	--ChargesLeft;
	OnRep_ChargesLeft();

	int32 Yield = 1;
	int32 TaintGain = 0;
	FString Note;
	const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld());
	const EHoeDayPart Part = Clock ? Clock->GetDayPart() : EHoeDayPart::Day;
	if (Raw->Rule == EHoeHarvestRule::Twilight && (Part == EHoeDayPart::Dawn || Part == EHoeDayPart::Dusk))
	{
		Yield = 2;
		Note = TEXT(" Час клёва.");
	}

	const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(this, AHoeWeatherDirector::StaticClass()));
	const EHoeResonanceState State = Weather ? Weather->GetStateAt(GetActorLocation()) : EHoeResonanceState::Calm;
	if (State == EHoeResonanceState::Manifest)
	{
		Yield *= 3;
		Note += TEXT(" Явь ×3.");
	}
	if (Raw->Rule == EHoeHarvestRule::Spores && State != EHoeResonanceState::Calm)
	{
		Yield += State == EHoeResonanceState::Alarm ? 1 : 0;
		TaintGain = SporeTaint;
		Note += FString::Printf(TEXT(" Споры пылят, Тлен +%d."), TaintGain);
	}
	const UHoePvpTerritoryComponent* Pvp = Interactor->FindComponentByClass<UHoePvpTerritoryComponent>();
	if (Pvp && Pvp->IsPvpFlagged() && FMath::FRand() < 0.2f)        // +20 % за флаг (docs/04)
	{
		++Yield;
		Note += TEXT(" Флаг +1.");
	}

	Inventory->AddItem(Raw->Id, Yield);
	if (UHoeTaintComponent* Taint = TaintGain > 0 ? Interactor->FindComponentByClass<UHoeTaintComponent>() : nullptr)
	{
		Taint->AddTaint(TaintGain);
	}
	if (UHoeMasteryComponent* Mastery = Interactor->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(Raw->Profession, HarvestXp);
	}
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.25f, EHoeTactileImpulse::ParrySpark, 300.0f);
	UE_LOG(LogHoeHarvest, Log, TEXT("[HOE] Добыча %s: %s +%d, Тлен +%d, осталось %d"), *GetName(), *Raw->Id.ToString(), Yield, TaintGain, ChargesLeft);
	AHoeCharacter::NotifyActorToast(Interactor, 230, 3.0f, TaintGain > 0 ? FColor::Orange : Yield > 1 ? FColor::Cyan : FColor::Green,
		FString::Printf(TEXT("%s +%d, в сумке %d.%s"), Raw->Name, Yield, Inventory->CountOf(Raw->Id), *Note));
}
