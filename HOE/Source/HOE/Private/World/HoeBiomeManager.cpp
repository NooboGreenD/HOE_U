#include "World/HoeBiomeManager.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeStationHub.h"
#include "Visual/HoeAshwoodAtmosphere.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeBiome, Log, All);

AHoeBiomeManager::AHoeBiomeManager()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeBiomeManager::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeBiomeManager, ActiveBiome);
}

const FHoeBiomeProfile& AHoeBiomeManager::GetActiveProfile() const
{
	return FHoeBiomeLibrary::GetProfile(ActiveBiome);
}

EHoeBiomeId AHoeBiomeManager::FindActiveBiome(const UWorld* World)
{
	if (!World)
	{
		return EHoeBiomeId::Ashwood;
	}
	for (TActorIterator<AHoeBiomeManager> It(const_cast<UWorld*>(World)); It; ++It)
	{
		if (const AHoeBiomeManager* Mgr = *It)
		{
			return Mgr->GetActiveBiome();
		}
	}
	return EHoeBiomeId::Ashwood;
}

const FHoeBiomeProfile& AHoeBiomeManager::FindActiveProfile(const UWorld* World)
{
	return FHoeBiomeLibrary::GetProfile(FindActiveBiome(World));
}

AHoeBiomeManager* AHoeBiomeManager::GetOrSpawn(UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	if (AHoeBiomeManager* Existing = Cast<AHoeBiomeManager>(
			UGameplayStatics::GetActorOfClass(World, AHoeBiomeManager::StaticClass())))
	{
		return Existing;
	}
	if (World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	return World->SpawnActor<AHoeBiomeManager>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
}

void AHoeBiomeManager::BeginPlay()
{
	Super::BeginPlay();

	ApplyBiomeVisualsLocal();

	if (HasAuthority())
	{
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(
				AmbientPulseTimerHandle,
				this,
				&AHoeBiomeManager::BiomeAmbientPulseTick,
				10.0f,
				true);
		}
	}
}

void AHoeBiomeManager::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(AmbientPulseTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeBiomeManager::OnRep_ActiveBiome()
{
	ApplyBiomeVisualsLocal();
}

void AHoeBiomeManager::CycleToNextBiome(APawn* InstigatorPawn)
{
	if (!HasAuthority())
	{
		return;
	}
	const int32 NextIdx = (static_cast<int32>(ActiveBiome) + 1) % FHoeBiomeLibrary::BiomeCount;
	SetActiveBiome(static_cast<EHoeBiomeId>(NextIdx), true);
}

void AHoeBiomeManager::SetActiveBiome(EHoeBiomeId NewBiome, bool bNotifyPlayers)
{
	if (!HasAuthority())
	{
		return;
	}

	ActiveBiome = NewBiome;
	EnforceBiomeResonanceRulesServer();
	ApplyBiomeVisualsLocal();

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const FHoeBiomeProfile& Prof = GetActiveProfile();
	UE_LOG(LogHoeBiome, Log, TEXT("[HOE] Провинция переключена -> %s (станция «%s», %s, %s)"),
		*Prof.BiomeTitle.ToString(), *Prof.StationTitle.ToString(), *Prof.ContinentLabel, *Prof.TierLabel);

	if (bNotifyPlayers)
	{
		for (TActorIterator<AHoeCharacter> It(World); It; ++It)
		{
			AHoeCharacter* Char = *It;
			if (!Char)
			{
				continue;
			}
			if (Prof.bAutoForcePvpFlag)
			{
				if (UHoePvpTerritoryComponent* Pvp = Char->FindComponentByClass<UHoePvpTerritoryComponent>())
				{
					if (!Pvp->IsPvpFlagged())
					{
						Pvp->TogglePvpFlag();
					}
				}
			}

			AHoeCharacter::NotifyActorToast(
				Char,
				240,
				5.5f,
				Prof.BaseSecurityRule == EHoeZoneSecurityRule::SeamFullLoot ? FColor::Red : FColor::Cyan,
				FString::Printf(TEXT("[ПРОВИНЦИЯ %d/9: %s · ст. «%s» · %s] %s"),
					static_cast<int32>(ActiveBiome) + 1,
					*Prof.BiomeTitle.ToString(),
					*Prof.StationTitle.ToString(),
					*Prof.TierLabel,
					*Prof.GameplaySummary));
		}

		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::StationBell,
			FVector::ZeroVector,
			1.0f,
			EHoeTactileImpulse::None,
			0.0f);

		if (UHoeCombatSettings::Get().bEnableAutoPersistence)
		{
			if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persist->SaveAllActiveSnapshots(TEXT("BiomeSwitch"));
			}
		}
	}
}

void AHoeBiomeManager::ApplyBiomeVisualsLocal()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	AHoeStationHub::RefreshWorldStationSkins(World, ActiveBiome);
	AHoeAshwoodAtmosphere::RefreshWorldAtmosphere(World);
}

void AHoeBiomeManager::EnforceBiomeResonanceRulesServer()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority())
	{
		return;
	}

	AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
		UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()));
	if (!Weather)
	{
		return;
	}

	const FHoeBiomeProfile& Prof = GetActiveProfile();
	if (Prof.bSuppressResonanceToCalm && Weather->GetState() != EHoeResonanceState::Calm)
	{
		Weather->ForceSetState(EHoeResonanceState::Calm);
	}
	else if (Prof.MinimumResonanceState == EHoeResonanceState::Manifest && Weather->GetState() != EHoeResonanceState::Manifest)
	{
		Weather->ForceSetState(EHoeResonanceState::Manifest);
	}
	else if (Prof.MinimumResonanceState == EHoeResonanceState::Alarm && Weather->GetState() == EHoeResonanceState::Calm)
	{
		Weather->ForceSetState(EHoeResonanceState::Alarm);
	}
}

void AHoeBiomeManager::BiomeAmbientPulseTick()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority())
	{
		return;
	}

	EnforceBiomeResonanceRulesServer();
	const FHoeBiomeProfile& Prof = GetActiveProfile();
	if (Prof.AmbientTaintDeltaPerPulse == 0 && !Prof.bAutoForcePvpFlag)
	{
		return;
	}

	for (TActorIterator<AHoeCharacter> It(World); It; ++It)
	{
		AHoeCharacter* Char = *It;
		if (!Char)
		{
			continue;
		}
		if (Prof.bAutoForcePvpFlag)
		{
			if (UHoePvpTerritoryComponent* Pvp = Char->FindComponentByClass<UHoePvpTerritoryComponent>())
			{
				if (!Pvp->IsPvpFlagged())
				{
					Pvp->TogglePvpFlag();
				}
			}
		}

		UHoeTaintComponent* Taint = Char->FindComponentByClass<UHoeTaintComponent>();
		if (!Taint || Prof.AmbientTaintDeltaPerPulse == 0)
		{
			continue;
		}

		if (Prof.AmbientTaintDeltaPerPulse < 0 && Taint->GetTaint() > 0 && !Taint->IsEchoPathActive())
		{
			Taint->ReduceTaint(-Prof.AmbientTaintDeltaPerPulse);
		}
		else if (Prof.AmbientTaintDeltaPerPulse > 0 && !Taint->IsEchoPathActive())
		{
			const UHoeMasteryComponent* Mastery = Char->FindComponentByClass<UHoeMasteryComponent>();
			if (!Mastery || !Mastery->HasActiveTechnique(EHoeMasteryTechnique::SporeFilter))
			{
				Taint->AddTaint(Prof.AmbientTaintDeltaPerPulse);
			}
		}
	}
}
