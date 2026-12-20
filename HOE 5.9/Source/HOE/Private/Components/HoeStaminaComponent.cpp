#include "Components/HoeStaminaComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "World/HoeBiomeManager.h"
#include "Weather/HoeWeatherDirector.h"

#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

UHoeStaminaComponent::UHoeStaminaComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
	SetIsReplicatedByDefault(true);
}

void UHoeStaminaComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeStaminaComponent, Current);
}

void UHoeStaminaComponent::BeginPlay()
{
	Super::BeginPlay();

	const AActor* OwnerActor = GetOwner();
	if (OwnerActor)
	{
		Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>();
		Inventory = OwnerActor->FindComponentByClass<UHoeInventoryComponent>();
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	Max = S.StaminaMax;
	Current = Max;
	Broadcast();
}

void UHoeStaminaComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Сеть (спринт 4): регенерация только на сервере; клиент видит реплицированное значение.
	const AActor* OwnerActor = GetOwner();
	if (OwnerActor && !OwnerActor->HasAuthority())
	{
		return;
	}

	if (bRegenPaused || Current >= Max)
	{
		return;
	}

	const UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (World->GetTimeSeconds() - LastSpendTime < S.StaminaRegenDelay)
	{
		return;
	}

	// Спринт 8: множители билда — Тлен (излом: -50%) и импланты (+/- % регена).
	float Multiplier = 1.0f;
	if (const UHoeTaintComponent* TaintComp = Taint.Get())
	{
		Multiplier *= TaintComp->GetRegenMultiplier();
	}
	if (const UHoeInventoryComponent* InvComp = Inventory.Get())
	{
		float ImplantRegenPct = InvComp->GetTotalRegenBonusPct();
		// В Тревогу/Явь при Тлене ≥25 живые швы сбоят (docs/04 §8: «отказы имплантов»): бонус регена имплантов урезается вдвое.
		if (ImplantRegenPct > 0.0f && Taint.IsValid() && Taint->GetTaint() >= 25)
		{
			if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
					UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
			{
				if ((OwnerActor ? Weather->GetStateAt(OwnerActor->GetActorLocation()) : Weather->GetState()) != EHoeResonanceState::Calm)
				{
					ImplantRegenPct *= 0.5f;
				}
			}
		}
		Multiplier *= 1.0f + ImplantRegenPct / 100.0f;
	}
	if (OwnerActor)
	{
		if (const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
		{
			if (Mastery->HasActiveTechnique(EHoeMasteryTechnique::SporeFilter))
			{
				Multiplier *= 1.20f;
			}
		}
		if (const UHoePvpTerritoryComponent* Pvp = OwnerActor->FindComponentByClass<UHoePvpTerritoryComponent>())
		{
			if (Pvp->HasDefeatTremor())
			{
				Multiplier *= 0.80f;
			}
		}
		if (const UHoeVwsCompartmentComponent* VwsComp = OwnerActor->FindComponentByClass<UHoeVwsCompartmentComponent>())
		{
			Multiplier *= VwsComp->GetCompartmentStaminaRegenMult();
		}
		Multiplier *= AHoeBiomeManager::FindActiveProfile(World).StaminaRegenMult;
	}

	Current = FMath::Min(Current + S.StaminaRegenPerSecond * Multiplier * DeltaTime, Max);
	Broadcast();
}

bool UHoeStaminaComponent::TrySpend(float Amount)
{
	if (Amount <= 0.0f)
	{
		return true;
	}

	if (Current < Amount)
	{
		return false;
	}

	Current -= Amount;
	LastSpendTime = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	Broadcast();
	return true;
}

void UHoeStaminaComponent::SetRegenPaused(bool bPaused)
{
	bRegenPaused = bPaused;
}

void UHoeStaminaComponent::RestoreFull()
{
	const AActor* OwnerActor = GetOwner();
	if (OwnerActor && !OwnerActor->HasAuthority())
	{
		return;
	}

	Current = Max;
	Broadcast();
}

void UHoeStaminaComponent::OnRep_Current()
{
	Broadcast();
}

void UHoeStaminaComponent::Broadcast()
{
	OnStaminaChanged.Broadcast(Current, Max);
}
