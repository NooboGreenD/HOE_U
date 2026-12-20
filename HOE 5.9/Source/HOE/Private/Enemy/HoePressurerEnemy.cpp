#include "Enemy/HoePressurerEnemy.h"
#include "Components/HoeHealthComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "TimerManager.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoePressurer, Log, All);

AHoePressurerEnemy::AHoePressurerEnemy()
{
	PrimaryActorTick.bCanEverTick = false;
	ChaseSpeedCm = 390.0f;
}

void AHoePressurerEnemy::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: AI только на сервере.
	if (!HasAuthority())
	{
		return;
	}

	// Каждый 4-й цикл (25%) — финт. Объектно-привязанный таймер (безопасен при смерти актора).
	GetWorldTimerManager().SetTimer(FakeTimerHandle, this, &AHoePressurerEnemy::ArmFakeCycle, UHoeCombatSettings::Get().WalkerAttackInterval * 3.0f, true);
}

void AHoePressurerEnemy::ArmFakeCycle()
{
	bNextCycleIsFake = true;
}

void AHoePressurerEnemy::ExecuteStrike()
{
	if (!Health->IsAlive())
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	if (bNextCycleIsFake)
	{
		// Финт: полный замах, но удара нет — проверка отмен игрока.
		bNextCycleIsFake = false;
		UE_LOG(LogHoePressurer, Log, TEXT("[HOE] Pressurer %s: ФИНТ (замах без удара — проверка отмен)"), *GetName());
#if ENABLE_DRAW_DEBUG
		DrawDebugBox(GetWorld(), GetActorLocation() + GetActorForwardVector() * 80.0f, FVector(35.0f, 35.0f, 35.0f),
			GetActorRotation().Quaternion(), FColor::Yellow, false, S.WalkerWindUpSeconds, 0, 3.0f);
#endif
		return;
	}

	Super::ExecuteStrike();

	// Цепочка: второй удар через короткую паузу (0.35 с после первого).
	if (!bAwaitingSecondStrike)
	{
		bAwaitingSecondStrike = true;
		GetWorldTimerManager().SetTimer(ChainTimerHandle, this, &AHoePressurerEnemy::ChainSecondStrike, 0.35f, false);
	}
	else
	{
		bAwaitingSecondStrike = false;
	}
}

void AHoePressurerEnemy::ChainSecondStrike()
{
	if (!Health->IsAlive())
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	UE_LOG(LogHoePressurer, Log, TEXT("[HOE] Pressurer %s: второй удар цепочки"), *GetName());

	const FVector Center = GetActorLocation() + GetActorForwardVector() * 100.0f;
	FCollisionShape Shape = FCollisionShape::MakeSphere(S.WalkerHitRadiusCm);
	FCollisionQueryParams Params(TEXT("HoePressurerChain"), false, this);

	TArray<FHitResult> Hits;
	if (GetWorld()->SweepMultiByChannel(Hits, Center, Center, FQuat::Identity, ECC_Pawn, Shape, Params))
	{
		for (const FHitResult& Hit : Hits)
		{
			AActor* HitActor = Hit.GetActor();
			if (HitActor && HitActor != this)
			{
				HitActor->TakeDamage(S.WalkerDamage * 0.8f, FDamageEvent(), nullptr, this);
			}
		}
	}
}
