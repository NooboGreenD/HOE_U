#include "Components/HoeHealthComponent.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeTaintComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Enemy/HoeDummyEnemy.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Story/HoeStoryComponent.h"

#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeHealth, Log, All);

UHoeHealthComponent::UHoeHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeHealthComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeHealthComponent, Current);
	DOREPLIFETIME(UHoeHealthComponent, bDead);
}

void UHoeHealthComponent::BeginPlay()
{
	Super::BeginPlay();

	// NB: GetOwner() не const — OnTakeAnyDamage это мутабельный sparse-delegate владельца.
	AActor* OwnerActor = GetOwner();
	if (OwnerActor)
	{
		OwnerActor->OnTakeAnyDamage.AddDynamic(this, &UHoeHealthComponent::HandleAnyDamage);
	}

	Max = UHoeCombatSettings::Get().HealthMax;
	Current = Max;
	Broadcast();
}

void UHoeHealthComponent::RecordAttacker(APawn* AttackerPawn)
{
	if (AttackerPawn && AttackerPawn->IsA<AHoeCharacter>())
	{
		LastAttackerPawn = AttackerPawn;
	}
}

void UHoeHealthComponent::HandleAnyDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser)
{
	// TakeDamage обрабатывается движком только на сервере — сюда клиент не попадает.
	if (bDead || Damage <= 0.0f)
	{
		return;
	}

	APawn* AttackerPawn = nullptr;
	if (InstigatedBy)
	{
		AttackerPawn = InstigatedBy->GetPawn();
	}
	if (!AttackerPawn)
	{
		AttackerPawn = Cast<APawn>(DamageCauser);
	}

	// Территориальная фильтрация PvP (docs/04 §10, спринт 21): Покровительство / Флаг / Кровяные / Шов.
	AHoeCharacter* DamagedChar = Cast<AHoeCharacter>(DamagedActor);
	AHoeCharacter* AttackerChar = Cast<AHoeCharacter>(AttackerPawn);
	if (DamagedChar && AttackerChar && DamagedChar != AttackerChar)
	{
		if (UHoePvpTerritoryComponent* VictimPvp = DamagedChar->FindComponentByClass<UHoePvpTerritoryComponent>())
		{
			if (!VictimPvp->AllowIncomingPlayerDamage(AttackerChar))
			{
				return;
			}
		}
		if (UHoeInventoryComponent* VictimItems = DamagedChar->FindComponentByClass<UHoeInventoryComponent>())
		{
			Damage *= 1.0f - VictimItems->GetArmourPct() / 100.0f;
			VictimItems->WearRandomArmour();
		}
	}

	if (AttackerPawn)
	{
		RecordAttacker(AttackerPawn);
	}

	if (FirstHitRealTime <= 0.0)
	{
		FirstHitRealTime = FPlatformTime::Seconds();
	}

	AHoeDummyEnemy* DummyOwner = Cast<AHoeDummyEnemy>(DamagedActor);
	if (DummyOwner)
	{
		Damage = DummyOwner->ModifyIncomingDamage(Damage, InstigatedBy, DamageCauser);
		if (Damage <= 0.0f)
		{
			return;
		}
	}

	Current = FMath::Clamp(Current - Damage, 0.0f, Max);

	if (Current <= 0.0f && DummyOwner && DummyOwner->InterceptLethalBlow(LastAttackerPawn.Get()))
	{
		Broadcast();
		return;
	}

	Broadcast();

	if (Current <= 0.0f)
	{
		bDead = true;
		UE_LOG(LogHoeHealth, Log, TEXT("[HOE] %s погиб (источник: %s)"), *GetNameSafe(DamagedActor), *GetNameSafe(DamageCauser));

		// Kill-контракты, трофеи бестиария и правило пощады «Пепельного бора» (спринты 14, 17).
		if (DummyOwner)
		{
			APawn* KillerPawn = LastAttackerPawn.Get();
			if (!KillerPawn)
			{
				if (UWorld* World = GetWorld())
				{
					float BestDistSq = 2500.0f * 2500.0f;
					for (int32 i = 0; i < UGameplayStatics::GetNumPlayerControllers(World); ++i)
					{
						APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
						APawn* Candidate = PC ? PC->GetPawn() : nullptr;
						if (Candidate && Candidate->IsA<AHoeCharacter>())
						{
							const float DistSq = FVector::DistSquared(Candidate->GetActorLocation(), DamagedActor->GetActorLocation());
							if (DistSq <= BestDistSq)
							{
								BestDistSq = DistSq;
								KillerPawn = Candidate;
							}
						}
					}
				}
			}

			if (KillerPawn)
			{
				if (UHoeMetricsLogger* KillerMetrics = KillerPawn->FindComponentByClass<UHoeMetricsLogger>())
				{
					const float ActualTtk = FirstHitRealTime > 0.0
						? static_cast<float>(FMath::Max(0.05, FPlatformTime::Seconds() - FirstHitRealTime))
						: 0.1f;
					KillerMetrics->LogEnemyKilled(ActualTtk);
				}

				if (UHoeSocialEconomyComponent* Econ = KillerPawn->FindComponentByClass<UHoeSocialEconomyComponent>())
				{
					Econ->NotifyEnemyKilled(DamagedActor);
				}
				if (UHoeMasteryComponent* KillerMastery = KillerPawn->FindComponentByClass<UHoeMasteryComponent>())
				{
					KillerMastery->GrantProfessionXp(EHoeProfessionId::BeastHunter, 10);
				}

				DummyOwner->GrantBestiaryDrops(KillerPawn);
				if (const AHoeCharacter* KillerHero = Cast<AHoeCharacter>(KillerPawn); KillerHero && KillerHero->Story)
				{
					KillerHero->Story->NoteKill(DamagedActor);
				}

				if (DamagedActor->Tags.Contains(TEXT("EchoPilgrim")))
				{
					if (UHoeTaintComponent* Taint = KillerPawn->FindComponentByClass<UHoeTaintComponent>())
					{
						Taint->AddTaint(2);
						AHoeCharacter::NotifyActorToast(
							KillerPawn,
							179,
							4.0f,
							FColor::Orange,
							TEXT("Добит сломленный Паломник-Эхо вместо пощады [E]: Тлен +2 («тварь не виновата»)"));
					}
				}
			}
		}

		OnDied.Broadcast();
	}
	else
	{
		UE_LOG(LogHoeHealth, Log, TEXT("[HOE] %s: HP %.0f/%.0f (-%.0f)"), *GetNameSafe(DamagedActor), Current, Max, Damage);
	}
}

void UHoeHealthComponent::OnRep_Current()
{
	Broadcast();
}

void UHoeHealthComponent::ResetHealth()
{
	if (const AActor* OwnerActor = GetOwner())
	{
		if (!OwnerActor->HasAuthority())
		{
			return;
		}
	}

	bDead = false;
	FirstHitRealTime = 0.0;
	Current = Max;
	Broadcast();
}

void UHoeHealthComponent::SetCustomMaxHealth(float NewMax)
{
	if (const AActor* OwnerActor = GetOwner())
	{
		if (!OwnerActor->HasAuthority())
		{
			return;
		}
	}
	Max = FMath::Max(10.0f, NewMax);
	Current = Max;
	bDead = false;
	Broadcast();
}

void UHoeHealthComponent::RestoreCurrentHealth(float NewCurrent)
{
	if (const AActor* OwnerActor = GetOwner())
	{
		if (!OwnerActor->HasAuthority())
		{
			return;
		}
	}
	bDead = false;
	Current = FMath::Clamp(NewCurrent, 1.0f, Max);
	Broadcast();
}

void UHoeHealthComponent::Broadcast()
{
	OnHealthChanged.Broadcast(Current, Max);
}
