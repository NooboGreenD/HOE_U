#include "Enemy/HoeShieldbearerEnemy.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/World.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeShield, Log, All);

AHoeShieldbearerEnemy::AHoeShieldbearerEnemy()
{
	PrimaryActorTick.bCanEverTick = false;
	ChaseSpeedCm = 250.0f;
}

void AHoeShieldbearerEnemy::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: подписка на атаки игрока только на сервере (там стреляет OnAttackPerformed).
	if (!HasAuthority())
	{
		return;
	}

	// Слушаем атаки всех резонаторов в сессии (Dedicated Server 2+ клиента): каждый хит сжирает стамину щита.
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		if (UHoeCombatComponent* Combat = It->FindComponentByClass<UHoeCombatComponent>())
		{
			Combat->OnAttackPerformed.AddUniqueDynamic(this, &AHoeShieldbearerEnemy::OnPlayerLightAttack);
		}
	}
}

void AHoeShieldbearerEnemy::AttackCycle()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	// Пока щит сломан — стоит без защиты и медленно восстанавливает стамину.
	if (!bShieldUp)
	{
		ShieldStamina = FMath::Min(ShieldStamina + 20.0f, 100.0f);
		if (ShieldStamina >= 60.0f)
		{
			bShieldUp = true;
			UE_LOG(LogHoeShield, Log, TEXT("[HOE] Shieldbearer %s: щит восстановлен"), *GetName());
		}
		return;
	}

	Super::AttackCycle();
}

void AHoeShieldbearerEnemy::ExecuteStrike()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	// Блок игрока против щитоносца ломается быстрее: двойной износ.
	if (const APawn* Player = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
	{
		if (UHoeCombatComponent* Combat = Player->FindComponentByClass<UHoeCombatComponent>())
		{
			if (Combat->IsBlocking())
			{
				for (int32 i = 0; i < 2; ++i)
				{
					Combat->NotifyIncomingHit(-GetActorForwardVector(), 0.0f); // 0 урона, но износ стамины
				}
				UE_LOG(LogHoeShield, Log, TEXT("[HOE] Shieldbearer %s: двойной износ блока игрока"), *GetName());
			}
		}
	}

	Super::ExecuteStrike();
}

void AHoeShieldbearerEnemy::OnPlayerLightAttack(bool bHeavy, int32 Hits)
{
	if (!bShieldUp || Hits <= 0)
	{
		return;
	}

	// Игрок бьёт щитоносца: стамина щита падает (тяжёлый ×2).
	const float Drain = bHeavy ? 40.0f : 20.0f;
	ShieldStamina = FMath::Max(ShieldStamina - Drain, 0.0f);

	if (ShieldStamina <= 0.0f)
	{
		bShieldUp = false;
		UE_LOG(LogHoeShield, Log, TEXT("[HOE] Shieldbearer %s: ЩИТ СЛОМАН! Окно 3-4 с — бей свободно"), *GetName());
		if (GEngine)
		{
			AHoeCharacter::PushLocalPlayerToast(GetWorld(), 110, 2.0f, FColor::Green, TEXT("Щит сломан — окно!"));
		}
#if ENABLE_DRAW_DEBUG
		DrawDebugBox(GetWorld(), GetActorLocation() + FVector(0.0f, 0.0f, 100.0f), FVector(40.0f, 40.0f, 40.0f), FQuat::Identity, FColor::Green, false, 2.0f, 0, 4.0f);
#endif
	}
}
