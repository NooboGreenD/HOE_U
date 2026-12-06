#include "Enemy/HoeWalkerEnemy.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeWalker, Log, All);

AHoeWalkerEnemy::AHoeWalkerEnemy()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AHoeWalkerEnemy::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: AI-цикл только на сервере (клиент видит реплицированные трансформы).
	if (!HasAuthority())
	{
		return;
	}

	StartLoop();
}

void AHoeWalkerEnemy::HandleDied()
{
	GetWorldTimerManager().ClearTimer(LoopTimerHandle);
	GetWorldTimerManager().ClearTimer(StrikeTimerHandle);
	UE_LOG(LogHoeWalker, Log, TEXT("[HOE] Walker %s уничтожен (таймеры сброшены)"), *GetName());
	Super::HandleDied();
}

void AHoeWalkerEnemy::StartLoop()
{
	GetWorldTimerManager().SetTimer(LoopTimerHandle, this, &AHoeWalkerEnemy::AttackCycle, UHoeCombatSettings::Get().WalkerAttackInterval, true, 1.0f);
}

void AHoeWalkerEnemy::SetAttacksPaused(float Seconds)
{
	bAttacksPaused = true;
	GetWorldTimerManager().SetTimer(BlindTimerHandle, FTimerDelegate::CreateWeakLambda(this, [this]() { bAttacksPaused = false; }), Seconds, false);
}

APawn* AHoeWalkerEnemy::FindNearestPlayerPawn() const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}

	APawn* Nearest = nullptr;
	float BestDistSq = TNumericLimits<float>::Max();
	const int32 NumPC = UGameplayStatics::GetNumPlayerControllers(World);
	for (int32 i = 0; i < NumPC; ++i)
	{
		const APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
		APawn* Candidate = PC ? PC->GetPawn() : nullptr;
		if (!Candidate)
		{
			continue;
		}
		if (const UHoeHealthComponent* CandHealth = Candidate->FindComponentByClass<UHoeHealthComponent>())
		{
			if (!CandHealth->IsAlive())
			{
				continue;
			}
		}
		const float DistSq = FVector::DistSquared(Candidate->GetActorLocation(), GetActorLocation());
		if (DistSq < BestDistSq)
		{
			BestDistSq = DistSq;
			Nearest = Candidate;
		}
	}

	return Nearest ? Nearest : UGameplayStatics::GetPlayerPawn(World, 0);
}

void AHoeWalkerEnemy::AttackCycle()
{
	if (bAttacksPaused)
	{
		UE_LOG(LogHoeWalker, Log, TEXT("[HOE] Walker %s: слеп (пар) — атака пропущена"), *GetName());
		return;
	}

	UWorld* World = GetWorld();
	if (!World || !Health->IsAlive())
	{
		return;
	}

	const APawn* Player = FindNearestPlayerPawn();
	if (!Player)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const FVector ToPlayer = Player->GetActorLocation() - GetActorLocation();

	if (FVector::Dist2D(ToPlayer, FVector::ZeroVector) > S.WalkerAttackRangeCm)
	{
		UE_LOG(LogHoeWalker, Log, TEXT("[HOE] Walker %s: игрок вне досягаемости (%.0f см)"), *GetName(), FVector::Dist2D(ToPlayer, FVector::ZeroVector));
		return;
	}

	// Повернуться к игроку и начать замах с телеграфом.
	SetActorRotation(FRotator(0.0f, ToPlayer.Rotation().Yaw, 0.0f));
	const FVector Forward = GetActorForwardVector();

	UE_LOG(LogHoeWalker, Log, TEXT("[HOE] Walker %s: ЗАМАХ %.1f с (телеграф красный куб)"), *GetName(), S.WalkerWindUpSeconds);
#if ENABLE_DRAW_DEBUG
	DrawDebugBox(World, GetActorLocation() + Forward * 80.0f, FVector(35.0f, 35.0f, 35.0f), GetActorRotation().Quaternion(), FColor::Red, false, S.WalkerWindUpSeconds, 0, 3.0f);
#endif

	GetWorldTimerManager().SetTimer(StrikeTimerHandle, this, &AHoeWalkerEnemy::ExecuteStrike, S.WalkerWindUpSeconds, false);
}

void AHoeWalkerEnemy::ExecuteStrike()
{
	UWorld* World = GetWorld();
	if (!World || !Health->IsAlive())
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const FVector Center = GetActorLocation() + GetActorForwardVector() * 100.0f;

	FCollisionShape Shape = FCollisionShape::MakeSphere(S.WalkerHitRadiusCm);
	FCollisionQueryParams Params(TEXT("HoeWalkerStrike"), false, this);

	TArray<FHitResult> Hits;
	if (World->SweepMultiByChannel(Hits, Center, Center, FQuat::Identity, ECC_Pawn, Shape, Params))
	{
		for (const FHitResult& Hit : Hits)
		{
			AActor* HitActor = Hit.GetActor();
			if (!HitActor || HitActor == this)
			{
				continue;
			}

			if (UHoeCombatComponent* PlayerCombat = HitActor->FindComponentByClass<UHoeCombatComponent>())
			{
				const FVector Direction = (HitActor->GetActorLocation() - GetActorLocation()).GetSafeNormal();
				PlayerCombat->NotifyIncomingHit(Direction, S.WalkerDamage);
				UE_LOG(LogHoeWalker, Log, TEXT("[HOE] Walker %s: удар по %s (%.0f урона)"), *GetName(), *HitActor->GetName(), S.WalkerDamage);
			}
			else
			{
				HitActor->TakeDamage(S.WalkerDamage, FDamageEvent(), nullptr, this);
			}
		}
	}

	// Замах врага/зверя надламывает или сносит баррикаду между ним и игроком (docs/04 §3, спринт 18).
	TArray<FHitResult> BarricadeHits;
	if (World->SweepMultiByChannel(BarricadeHits, Center, Center, FQuat::Identity, ECC_WorldDynamic, Shape, Params))
	{
		for (const FHitResult& BHit : BarricadeHits)
		{
			if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(BHit.GetActor()))
			{
				if (!Barricade->IsShattered())
				{
					Barricade->TakeDamage(S.WalkerDamage * 2.0f, FDamageEvent(), nullptr, this);
					break;
				}
			}
		}
	}
}
