#include "Components/HoeCombatComponent.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeSteamBarrel.h"
#include "Settings/HoeCombatSettings.h"
#include "Weather/HoeManifestationSite.h"

#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "Engine/NetSerialization.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeCombat, Log, All);

UHoeCombatComponent::UHoeCombatComponent()
{
	// Тик включается только на время hit-stop (реальное время).
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UHoeCombatComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (HitStopEndTimeReal > 0.0 && FPlatformTime::Seconds() >= HitStopEndTimeReal)
	{
		HitStopEndTimeReal = 0.0;
		if (UWorld* World = GetWorld())
		{
			UGameplayStatics::SetGlobalTimeDilation(World, 1.0f);
		}
		SetComponentTickEnabled(false);
		UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Hit-stop завершён (время 1.0)"));
	}
}

void UHoeCombatComponent::BeginPlay()
{
	Super::BeginPlay();

	OwnerPawn = Cast<APawn>(GetOwner());
	if (OwnerPawn.IsValid())
	{
		Stamina = OwnerPawn->FindComponentByClass<UHoeStaminaComponent>();
		Health = OwnerPawn->FindComponentByClass<UHoeHealthComponent>();
		Taint = OwnerPawn->FindComponentByClass<UHoeTaintComponent>();
		Inventory = OwnerPawn->FindComponentByClass<UHoeInventoryComponent>();
	}

	if (!Stamina.IsValid())
	{
		UE_LOG(LogHoeCombat, Warning, TEXT("[HOE] %s: стамина-компонента не найдена у владельца — траты игнорируются."), *GetNameSafe(GetOwner()));
	}
}

bool UHoeCombatComponent::IsServerPath() const
{
	const AActor* OwnerActor = GetOwner();
	return !OwnerActor || OwnerActor->HasAuthority();
}

bool UHoeCombatComponent::IsOwnerAlive() const
{
	return !Health.IsValid() || Health->IsAlive();
}

bool UHoeCombatComponent::SpendStamina(float Amount)
{
	return Stamina.IsValid() ? Stamina->TrySpend(Amount) : true;
}

void UHoeCombatComponent::ApplyHitStop(bool bHeavy)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const float Seconds = bHeavy ? S.HitStopSecondsHeavy : S.HitStopSeconds;

	// Сеть: клиенту владельца — RPC (в standalone выполнится локально, идемпотентно).
	ClientHitStop(Seconds);

	UGameplayStatics::SetGlobalTimeDilation(World, S.HitStopTimeScale);
	HitStopEndTimeReal = FPlatformTime::Seconds() + Seconds;
	SetComponentTickEnabled(true);
}

void UHoeCombatComponent::ScreenMsg(int32 Key, const FColor& Color, const FString& Text)
{
	AHoeCharacter::NotifyActorToast(GetOwner(), Key, 2.0f, Color, Text);
}

void UHoeCombatComponent::TryLightAttack()
{
	// Сеть: ввод клиента уходит серверу; FSM и урон живут на сервере (docs/05 §2).
	if (!IsServerPath())
	{
		ServerLightAttack();
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (!IsOwnerAlive() || State != EHoeCombatState::Idle)
	{
		return;
	}

	if (!SpendStamina(S.CostLightAttack))
	{
		return;
	}

	EnterWindUp(false);
}

void UHoeCombatComponent::ServerLightAttack_Implementation()
{
	TryLightAttack();
}

void UHoeCombatComponent::TryHeavyAttack()
{
	if (!IsServerPath())
	{
		ServerHeavyAttack();
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (!IsOwnerAlive() || State != EHoeCombatState::Idle)
	{
		return;
	}

	if (!SpendStamina(S.CostHeavyAttack))
	{
		return;
	}

	EnterWindUp(true);
}

void UHoeCombatComponent::ServerHeavyAttack_Implementation()
{
	TryHeavyAttack();
}

void UHoeCombatComponent::EnterWindUp(bool bHeavy)
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	bHeavyAttack = bHeavy;
	State = EHoeCombatState::WindUp;

	const float WindUp = bHeavy ? S.WindUpHeavy : S.WindUpLight;
	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::EnterActive), WindUp, false);
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] WindUp (%s) %.2f c"), bHeavy ? TEXT("тяжёлый") : TEXT("лёгкий"), WindUp);
}

void UHoeCombatComponent::EnterActive()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	State = EHoeCombatState::Active;

	const float Damage = bHeavyAttack ? S.DamageHeavy : S.DamageLight;
	PerformHitSweep(Damage);

	const float Active = bHeavyAttack ? S.ActiveHeavy : S.ActiveLight;
	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::EnterRecovery), Active, false);
}

void UHoeCombatComponent::EnterRecovery()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	State = EHoeCombatState::Recovery;

	const float Recovery = bHeavyAttack ? S.RecoveryHeavy : S.RecoveryLight;
	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::FinishToIdle), Recovery, false);
}

void UHoeCombatComponent::FinishToIdle()
{
	State = EHoeCombatState::Idle;

	// Блок, зажатый во время рекавери, продолжает держаться.
	if (bBlockHeld)
	{
		State = EHoeCombatState::Blocking;
	}
}

void UHoeCombatComponent::PerformHitSweep(float Damage)
{
	APawn* Pawn = OwnerPawn.Get();
	UWorld* World = GetWorld();
	if (!Pawn || !World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	// Спринт 8: Тлен и импланты влияют на билд (docs/07 §2).
	float EffectiveDamage = Damage;
	if (UHoeTaintComponent* TaintComp = Taint.Get())
	{
		EffectiveDamage *= TaintComp->GetDamageMultiplier();
	}
	if (UHoeInventoryComponent* InvComp = Inventory.Get())
	{
		EffectiveDamage *= 1.0f + InvComp->GetTotalDamageBonusPct() / 100.0f;
	}

	const FVector Forward = Pawn->GetActorForwardVector();
	const FVector Start = Pawn->GetActorLocation() + Forward * S.AttackStartOffsetCm;
	const FVector End = Start + Forward * S.AttackRangeCm;

	FCollisionShape Shape = FCollisionShape::MakeSphere(S.AttackRadiusCm);
	FCollisionQueryParams Params(TEXT("HoeAttackSweep"), false, Pawn);

	TArray<FHitResult> Hits;
	int32 HitCount = 0;
	if (World->SweepMultiByChannel(Hits, Start, End, FQuat::Identity, ECC_Pawn, Shape, Params))
	{
		AController* InstigatorController = Pawn->GetController();
		for (const FHitResult& Hit : Hits)
		{
			AActor* Target = Hit.GetActor();
			if (Target && Target != Pawn)
			{
				++HitCount;
				Target->TakeDamage(EffectiveDamage, FDamageEvent(), InstigatorController, Pawn);
				UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Хит: %s за %.1f урона"), *Target->GetName(), EffectiveDamage);
			}
		}
	}

	// Сбить котёл / добыть ресурс / проломить переборку: удар оружием взводит интерактивы (docs/10 §5, спринт 8, 18).
	TArray<FHitResult> BarrelHits;
	if (World->SweepMultiByChannel(BarrelHits, Start, End, FQuat::Identity, ECC_WorldDynamic, Shape, Params))
	{
		AController* InstigatorController = Pawn->GetController();
		TSet<AActor*> ProcessedDynamicActors;
		for (const FHitResult& Hit : BarrelHits)
		{
			AActor* DynActor = Hit.GetActor();
			if (!DynActor || ProcessedDynamicActors.Contains(DynActor))
			{
				continue;
			}
			ProcessedDynamicActors.Add(DynActor);

			if (AHoeSteamBarrel* Barrel = Cast<AHoeSteamBarrel>(DynActor))
			{
				Barrel->OnWeaponHit(Pawn);
			}
			else if (AHoeResourceNode* Node = Cast<AHoeResourceNode>(DynActor))
			{
				Node->OnWeaponHit(Pawn);
			}
			else if (AHoeManifestationSite* Site = Cast<AHoeManifestationSite>(DynActor))
			{
				Site->OnWeaponHit(Pawn);
			}
			else if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(DynActor))
			{
				if (!Barricade->IsShattered())
				{
					Barricade->TakeDamage(EffectiveDamage, FDamageEvent(), InstigatorController, Pawn);
					++HitCount;
				}
			}
		}
	}

#if ENABLE_DRAW_DEBUG
	DrawDebugSphere(World, End, S.AttackRadiusCm, 12, FColor::Orange, false, 0.5f, 0, 1.0f);
#endif

	if (HitCount > 0)
	{
		ApplyHitStop(bHeavyAttack);
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::HeavyImpact,
			End,
			bHeavyAttack ? 1.05f : 0.72f,
			bHeavyAttack ? EHoeTactileImpulse::HeavyStrike : EHoeTactileImpulse::None,
			380.0f);
		ScreenMsg(101, FColor::Orange, FString::Printf(TEXT("Хитов: %d — hit-stop %.0f мс"), HitCount, (bHeavyAttack ? S.HitStopSecondsHeavy : S.HitStopSeconds) * 1000.0f));

		if (APawn* PawnPtr = OwnerPawn.Get())
		{
			if (UHoeMetricsLogger* Metrics = PawnPtr->FindComponentByClass<UHoeMetricsLogger>())
			{
				Metrics->LogAttackPerformed(bHeavyAttack, HitCount);
			}
		}
	}

	OnAttackPerformed.Broadcast(bHeavyAttack, HitCount);
}

void UHoeCombatComponent::PressBlock()
{
	if (!IsServerPath())
	{
		ServerPressBlock();
		return;
	}

	if (!IsOwnerAlive() || State == EHoeCombatState::Blocking)
	{
		return;
	}

	if (State == EHoeCombatState::Idle || State == EHoeCombatState::Recovery)
	{
		GetWorld()->GetTimerManager().ClearTimer(StateTimerHandle);
		bBlockHeld = true;
		State = EHoeCombatState::Blocking;

		const UHoeCombatSettings& S = UHoeCombatSettings::Get();
		if (Stamina.IsValid() && S.bPauseRegenWhileBlocking)
		{
			Stamina->SetRegenPaused(true);
		}
		UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Блок: конус %.0f°"), S.BlockConeHalfAngleDeg * 2.0f);
	}
}

void UHoeCombatComponent::ServerPressBlock_Implementation()
{
	PressBlock();
}

void UHoeCombatComponent::ReleaseBlock()
{
	if (!IsServerPath())
	{
		ServerReleaseBlock();
		return;
	}

	bBlockHeld = false;

	if (State == EHoeCombatState::Blocking)
	{
		State = EHoeCombatState::Idle;
		if (Stamina.IsValid())
		{
			Stamina->SetRegenPaused(false);
		}
	}
}

void UHoeCombatComponent::ServerReleaseBlock_Implementation()
{
	ReleaseBlock();
}

void UHoeCombatComponent::BreakBlock()
{
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Блок пробит!"));
	bBlockHeld = false;
	State = EHoeCombatState::Idle;
	if (Stamina.IsValid())
	{
		Stamina->SetRegenPaused(false);
	}
}

void UHoeCombatComponent::TryParry()
{
	if (!IsServerPath())
	{
		ServerParry();
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (!IsOwnerAlive() || (State != EHoeCombatState::Idle && State != EHoeCombatState::Blocking))
	{
		return;
	}

	if (!SpendStamina(S.CostParryAttempt))
	{
		return;
	}

	if (State == EHoeCombatState::Blocking && Stamina.IsValid())
	{
		Stamina->SetRegenPaused(false);
	}

	EnterParry();
}

void UHoeCombatComponent::ServerParry_Implementation()
{
	TryParry();
}

void UHoeCombatComponent::EnterParry()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	State = EHoeCombatState::Parrying;
	OnParryWindowOpened.Broadcast();

	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::EndParry), S.ParryWindowSeconds, false);
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Окно парирования открыто (%.2f с)"), S.ParryWindowSeconds);
}

void UHoeCombatComponent::EndParry()
{
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Парирование не удалось"));
	if (APawn* PawnPtr = OwnerPawn.Get())
	{
		if (UHoeMetricsLogger* Metrics = PawnPtr->FindComponentByClass<UHoeMetricsLogger>())
		{
			Metrics->LogParryAttempt(false);
		}
	}
	OnParryResult.Broadcast(false);
	FinishToIdle();
}

void UHoeCombatComponent::TryDodge(const FVector& Direction)
{
	if (!IsServerPath())
	{
		ServerDodge(Direction.GetSafeNormal2D());
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (!IsOwnerAlive() || (State != EHoeCombatState::Idle && State != EHoeCombatState::Recovery))
	{
		return;
	}

	if (!SpendStamina(S.CostDodge))
	{
		return;
	}

	EnterDodge(Direction);
}

void UHoeCombatComponent::ServerDodge_Implementation(FVector_NetQuantizeNormal Direction)
{
	TryDodge(Direction);
}

void UHoeCombatComponent::TryShove(const FVector& Direction)
{
	if (!IsServerPath())
	{
		ServerShove(Direction.GetSafeNormal2D());
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	APawn* Pawn = OwnerPawn.Get();
	UWorld* World = GetWorld();
	if (!Pawn || !World || !IsOwnerAlive() || State != EHoeCombatState::Idle)
	{
		return;
	}

	if (!SpendStamina(S.CostShove))
	{
		return;
	}

	const FVector Forward = Direction.GetSafeNormal2D();
	const FVector Start = Pawn->GetActorLocation() + Forward * S.ShoveStartOffsetCm;
	const FVector End = Start + Forward * S.ShoveRangeCm;

	TArray<FHitResult> Hits;
	FCollisionQueryParams Params(TEXT("HoeShove"), false, Pawn);
	if (World->SweepMultiByChannel(Hits, Start, End, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(S.ShoveRadiusCm), Params))
	{
		for (const FHitResult& Hit : Hits)
		{
			ACharacter* Target = Cast<ACharacter>(Hit.GetActor());
			if (Target && Target != Pawn)
			{
				if (UHoeHealthComponent* TargetHealth = Target->FindComponentByClass<UHoeHealthComponent>())
				{
					TargetHealth->RecordAttacker(Pawn);
				}
				if (AHoeDummyEnemy* DummyTarget = Cast<AHoeDummyEnemy>(Target))
				{
					DummyTarget->OnShovedByPlayer(Pawn);
				}
				Target->LaunchCharacter(Forward * S.ShoveLaunchHorizontal + FVector(0.0f, 0.0f, S.ShoveLaunchVertical), true, false);
				UHoeAudioTactileSubsystem::NotifyActorFeedback(Pawn, EHoeSoundCue::HeavyImpact, EHoeTactileImpulse::HeavyStrike, 0.75f);
				UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Толчок: %s (фатален у обрыва)"), *Target->GetName());
				ScreenMsg(131, FColor::Turquoise, TEXT("Толчок!"));
				break;
			}
		}
	}

	// Системный пролом смолёной переборки плечевым толчком [G] (docs/04 §3, спринт 18).
	TArray<FHitResult> DynamicShoveHits;
	if (World->SweepMultiByChannel(DynamicShoveHits, Start, End, FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeSphere(S.ShoveRadiusCm), Params))
	{
		for (const FHitResult& Hit : DynamicShoveHits)
		{
			if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(Hit.GetActor()))
			{
				if (!Barricade->IsShattered())
				{
					Barricade->OnShovedOrRammed(Pawn);
					break;
				}
			}
		}
	}
}

void UHoeCombatComponent::ServerShove_Implementation(FVector_NetQuantizeNormal Direction)
{
	TryShove(Direction);
}

void UHoeCombatComponent::ClientParryFeedback_Implementation()
{
	ScreenMsg(103, FColor::Yellow, TEXT("ПАРИРОВАНИЕ!"));
}

void UHoeCombatComponent::ClientHitStop_Implementation(float Seconds)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	UGameplayStatics::SetGlobalTimeDilation(World, S.HitStopTimeScale);
	HitStopEndTimeReal = FPlatformTime::Seconds() + Seconds;
	SetComponentTickEnabled(true);
}

void UHoeCombatComponent::EnterDodge(const FVector& Direction)
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	ACharacter* Character = Cast<ACharacter>(OwnerPawn.Get());

	FVector Dir = Direction.GetSafeNormal2D();
	if (Character)
	{
		if (Dir.IsNearlyZero())
		{
			Dir = Character->GetLastMovementInputVector().GetSafeNormal2D();
		}
		if (Dir.IsNearlyZero())
		{
			Dir = Character->GetActorForwardVector().GetSafeNormal2D();
		}

		Character->LaunchCharacter(Dir * S.DodgeLaunchSpeed, true, false);
	}

	GetWorld()->GetTimerManager().ClearTimer(StateTimerHandle);
	State = EHoeCombatState::Dodging;
	bInvulnerable = true;

	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::EndInvulnerable), S.DodgeInvulnerableSeconds, false);
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Рывок (i-frames %.2f с, восстановление %.2f с)"), S.DodgeInvulnerableSeconds, S.DodgeRecoverySeconds);
}

void UHoeCombatComponent::EndInvulnerable()
{
	bInvulnerable = false;

	// Рывок продолжается до конца восстановления.
	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::EndDodge),
		FMath::Max(UHoeCombatSettings::Get().DodgeRecoverySeconds - UHoeCombatSettings::Get().DodgeInvulnerableSeconds, 0.0f), false);
}

void UHoeCombatComponent::EndDodge()
{
	FinishToIdle();
}

void UHoeCombatComponent::NotifyIncomingHit(const FVector& FromDirection, float Damage)
{
	APawn* Pawn = OwnerPawn.Get();
	if (!Pawn)
	{
		return;
	}

	// 1) i-frames уклонения — полный промах.
	if (bInvulnerable)
	{
		UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Атака пропущена: i-frames"));
		ScreenMsg(102, FColor::Cyan, TEXT("Уклонение: атака пропущена"));
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	// 2) Окно парирования — успех.
	if (State == EHoeCombatState::Parrying)
	{
		UE_LOG(LogHoeCombat, Log, TEXT("[HOE] ПАРИРОВАНИЕ! Оглушение цели 1 с, доступен рипост"));
		ClientParryFeedback(); // клиенту владельца (в standalone — локально)
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			GetWorld(),
			EHoeSoundCue::ParryClang,
			Pawn->GetActorLocation() + FVector(0.0f, 0.0f, 55.0f),
			1.10f,
			EHoeTactileImpulse::ParrySpark,
			420.0f);
		if (APawn* PawnPtr = OwnerPawn.Get())
		{
			if (UHoeMetricsLogger* Metrics = PawnPtr->FindComponentByClass<UHoeMetricsLogger>())
			{
				Metrics->LogParryAttempt(true);
			}
		}
		OnParryResult.Broadcast(true);
		GetWorld()->GetTimerManager().ClearTimer(StateTimerHandle);
		FinishToIdle();
		return;
	}

	// 3) Блок в конусе 120°.
	if (State == EHoeCombatState::Blocking)
	{
		const FVector Forward = Pawn->GetActorForwardVector().GetSafeNormal2D();
		const FVector ToAttacker = (-FromDirection).GetSafeNormal2D();
		const float Dot = FVector::DotProduct(Forward, ToAttacker);
		if (Dot >= FMath::Cos(FMath::DegreesToRadians(S.BlockConeHalfAngleDeg)))
		{
			if (!SpendStamina(S.CostBlockHit))
			{
				BreakBlock();
				UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
					GetWorld(),
					EHoeSoundCue::GuardBreak,
					Pawn->GetActorLocation(),
					1.15f,
					EHoeTactileImpulse::GuardBreak,
					360.0f);
				ScreenMsg(102, FColor::Red, TEXT("Блок ПРОБИТ!"));
				Pawn->TakeDamage(Damage, FDamageEvent(), nullptr, nullptr);
				return;
			}
			UHoeAudioTactileSubsystem::NotifyActorFeedback(Pawn, EHoeSoundCue::ParryClang, EHoeTactileImpulse::HeavyStrike, 0.55f);
			UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Атака заблокирована (-%.0f стамины)"), S.CostBlockHit);
			ScreenMsg(102, FColor::Silver, FString::Printf(TEXT("Блок: -%.0f стамины"), S.CostBlockHit));
			return;
		}
	}

	// 4) Чистый урон (проходит в пул здоровья владельца).
	UHoeAudioTactileSubsystem::NotifyActorFeedback(
		Pawn,
		EHoeSoundCue::HeavyImpact,
		Damage >= 18.0f ? EHoeTactileImpulse::GuardBreak : EHoeTactileImpulse::HeavyStrike,
		FMath::Clamp(Damage / 25.0f, 0.55f, 1.25f));
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Урон получен: %.1f"), Damage);
	ScreenMsg(102, FColor::Red, FString::Printf(TEXT("Урон: %.0f"), Damage));
	Pawn->TakeDamage(Damage, FDamageEvent(), nullptr, nullptr);
}
