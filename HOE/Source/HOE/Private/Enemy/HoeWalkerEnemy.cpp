#include "Enemy/HoeWalkerEnemy.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeTrainCar.h"

#include "AIController.h"
#include "Navigation/PathFollowingComponent.h"

#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "TimerManager.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeWalker, Log, All);

AHoeWalkerEnemy::AHoeWalkerEnemy()
{
	PrimaryActorTick.bCanEverTick = false;

	// Контроллер нужен и заспавненным на ходу врагам: без него CharacterMovement стоит.
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;

	if (UCharacterMovementComponent* Move = GetCharacterMovement())
	{
		Move->bOrientRotationToMovement = true;
		Move->RotationRate = FRotator(0.0f, 420.0f, 0.0f);
		Move->bUseRVOAvoidance = true;
		Move->AvoidanceConsiderationRadius = 220.0f;
		Move->SetWalkableFloorAngle(46.0f);
	}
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

	HomeLocation = GetActorLocation();
	HomeRotation = GetActorRotation();
	LastSeenHealth = Health->GetCurrent();
	if (UHoeCombatSettings::Get().bEnemyChase)
	{
		// Навмеш строится только вокруг врагов (DefaultEngine.ini): площадь карты на его цену не влияет.
		UNavigationSystemV1::RegisterNavigationInvoker(*this, 2800.0f, 3600.0f);
		// Случайный сдвиг: враги одной точки не думают в одном кадре.
		GetWorldTimerManager().SetTimer(ChaseTimerHandle, this, &AHoeWalkerEnemy::TickChase, 0.3f, true, FMath::FRandRange(0.3f, 0.6f));
	}
}

void AHoeWalkerEnemy::HandleDied()
{
	GetWorldTimerManager().ClearTimer(LoopTimerHandle);
	GetWorldTimerManager().ClearTimer(StrikeTimerHandle);
	GetWorldTimerManager().ClearTimer(ChaseTimerHandle);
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

bool AHoeWalkerEnemy::IsValidTarget(const APawn* Pawn) const
{
	if (!IsValid(Pawn))
	{
		return false;
	}
	const UHoeHealthComponent* PawnHealth = Pawn->FindComponentByClass<UHoeHealthComponent>();
	// Пассажиров поезда не преследуем: навмеш за вагоном не едет.
	return (!PawnHealth || PawnHealth->IsAlive()) && !Cast<AHoeTrainCar>(APawn::GetMovementBaseActor(Pawn));
}

APawn* AHoeWalkerEnemy::FindVisiblePlayer() const
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const FVector Eyes = GetActorLocation() + FVector(0.0f, 0.0f, 60.0f);
	APawn* Best = nullptr;
	float BestDist = S.EnemySightCm;

	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		APawn* Pawn = It->IsValid() ? (*It)->GetPawn() : nullptr;
		if (!IsValidTarget(Pawn))
		{
			continue;
		}
		const float Dist = FVector::Dist(Pawn->GetActorLocation(), GetActorLocation());
		if (Dist >= BestDist)
		{
			continue;
		}
		if (Dist > S.EnemyHearingCm)
		{
			FCollisionQueryParams Params(TEXT("HoeEnemySight"), false, this);
			Params.AddIgnoredActor(Pawn);
			if (GetWorld()->LineTraceTestByObjectType(Eyes, Pawn->GetActorLocation() + FVector(0.0f, 0.0f, 50.0f), FCollisionObjectQueryParams(ECC_WorldStatic), Params))
			{
				continue;
			}
		}
		Best = Pawn;
		BestDist = Dist;
	}
	return Best;
}

void AHoeWalkerEnemy::AlertTo(APawn* Target)
{
	if (HasAuthority() && IsValidTarget(Target))
	{
		ChaseTarget = Target;
		bReturningHome = false;
		AlertUntil = GetWorld()->GetTimeSeconds() + UHoeCombatSettings::Get().EnemyAlertSeconds;
	}
}

void AHoeWalkerEnemy::StopChaseMove()
{
	if (AAIController* AI = Cast<AAIController>(GetController()))
	{
		AI->StopMovement();
	}
}

void AHoeWalkerEnemy::UpdateTickRate(bool bIdle)
{
	constexpr double FarCm = 10000.0;
	bool bFar = bIdle;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); bFar && It; ++It)
	{
		const APawn* Pawn = It->IsValid() ? (*It)->GetPawn() : nullptr;
		bFar = !Pawn || FVector::DistSquared(Pawn->GetActorLocation(), GetActorLocation()) > FMath::Square(FarCm);
	}

	const float Interval = bFar ? 0.25f : 0.0f;
	UCharacterMovementComponent* Move = GetCharacterMovement();
	if (Move && Move->GetComponentTickInterval() != Interval)
	{
		Move->SetComponentTickIntervalAndCooldown(Interval);
		GetMesh()->SetComponentTickIntervalAndCooldown(Interval);
		if (AController* AI = GetController())
		{
			AI->SetActorTickInterval(Interval);
		}
	}
}

void AHoeWalkerEnemy::TickChase()
{
	AAIController* AI = Cast<AAIController>(GetController());
	UCharacterMovementComponent* Move = GetCharacterMovement();
	if (!AI || !Move || !Health->IsAlive())
	{
		return;
	}

	// Удар с любого расстояния выдаёт нападавшего.
	const float CurrentHealth = Health->GetCurrent();
	if (CurrentHealth < LastSeenHealth)
	{
		AlertTo(Health->GetLastAttackerPawn());
	}
	LastSeenHealth = CurrentHealth;
	UpdateTickRate(!ChaseTarget.IsValid() && !bReturningHome && !bAttacksPaused && !Move->IsFalling()
		&& AI->GetMoveStatus() != EPathFollowingStatus::Moving);

	// Ослеплён паром, сбит толчком или занёс удар: стоит на месте.
	if (bAttacksPaused || GetWorldTimerManager().IsTimerActive(StrikeTimerHandle) || Move->IsFalling())
	{
		StopChaseMove();
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const bool bAlerted = GetWorld()->GetTimeSeconds() < AlertUntil;
	const float HomeDist = FVector::Dist2D(GetActorLocation(), HomeLocation);

	APawn* Target = ChaseTarget.Get();
	if (Target && (!WantsToChase() || !IsValidTarget(Target)
		|| (!bAlerted && (HomeDist > S.EnemyLeashCm || FVector::Dist2D(Target->GetActorLocation(), GetActorLocation()) > S.EnemyLoseTargetCm))))
	{
		Target = nullptr;
		bReturningHome = true;
	}
	if (bReturningHome && HomeDist < 500.0f)
	{
		bReturningHome = false;
	}
	if (!Target && !bReturningHome && WantsToChase())
	{
		Target = FindVisiblePlayer();
		if (Target)
		{
			UE_LOG(LogHoeWalker, Log, TEXT("[HOE] %s заметил игрока %s"), *GetName(), *Target->GetName());
		}
	}
	ChaseTarget = Target;

	if (!Target)
	{
		Move->MaxWalkSpeed = ChaseSpeedCm * 0.6f;
		if (HomeDist > 150.0f)
		{
			if (AI->GetMoveStatus() != EPathFollowingStatus::Moving || !bReturningHome)
			{
				bReturningHome = HomeDist >= 500.0f;
				AI->MoveToLocation(HomeLocation, 60.0f);
			}
		}
		else if (AI->GetMoveStatus() != EPathFollowingStatus::Moving)
		{
			SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), HomeRotation, 0.3f, 120.0f));
		}
		return;
	}

	Move->MaxWalkSpeed = ChaseSpeedCm;
	const FVector ToTarget = Target->GetActorLocation() - GetActorLocation();
	const float Dist = ToTarget.Size2D();

	if (HoldDistanceCm > 0.0f)
	{
		// В толпе без токена атаки: обходит цель по дуге на своём расстоянии.
		const float Side = (GetUniqueID() % 2) ? 25.0f : -25.0f;
		const FVector Ring = (-ToTarget.GetSafeNormal2D()).RotateAngleAxis(Side, FVector::UpVector) * HoldDistanceCm;
		AI->MoveToLocation(Target->GetActorLocation() + Ring, 40.0f);
		return;
	}

	// Удар достаёт примерно на 175 см, поэтому подходит ближе.
	constexpr float StrikeStopCm = 135.0f;
	if (Dist > StrikeStopCm)
	{
		if (AI->MoveToActor(Target, 40.0f, true, true, false) == EPathFollowingRequestResult::Failed)
		{
			// Цель вне навмеша (перрон, крыша): идём напрямую, насколько пустят стены.
			AI->MoveToLocation(Target->GetActorLocation(), 60.0f, true, false);
		}
	}
	else
	{
		StopChaseMove();
		SetActorRotation(FRotator(0.0f, ToTarget.Rotation().Yaw, 0.0f));
	}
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

	if (HoldDistanceCm > 0.0f)
	{
		return; // Ждёт своей очереди в толпе.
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
		UE_LOG(LogHoeWalker, Verbose, TEXT("[HOE] Walker %s: игрок вне досягаемости (%.0f см)"), *GetName(), FVector::Dist2D(ToPlayer, FVector::ZeroVector));
		return;
	}

	// Повернуться к игроку и начать замах с телеграфом.
	StopChaseMove();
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
