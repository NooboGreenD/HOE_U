#include "Components/HoeCombatComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Bestiary/HoeNodeGuardianBoss.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeSteamBarrel.h"
#include "PvP/HoeSupplyCaravan.h"
#include "Settings/HoeCombatSettings.h"
#include "Weather/HoeManifestationSite.h"
#include "Weather/HoeWeatherDirector.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "Engine/NetSerialization.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeCombat, Log, All);

namespace
{
	bool IsHeadWeakspotHit(const AActor* Target, const FVector& ImpactPoint)
	{
		const ACharacter* TargetChar = Cast<ACharacter>(Target);
		if (!TargetChar || ImpactPoint.IsNearlyZero())
		{
			return false;
		}
		const UCapsuleComponent* Cap = TargetChar->GetCapsuleComponent();
		const float HalfHeight = Cap ? Cap->GetScaledCapsuleHalfHeight() : 88.0f;
		return ImpactPoint.Z >= (TargetChar->GetActorLocation().Z + HalfHeight * 0.36f);
	}
}

UHoeCombatComponent::UHoeCombatComponent()
{
	// Тик включается только на время hit-stop (реальное время).
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetIsReplicatedByDefault(true);
}

void UHoeCombatComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UHoeCombatComponent, EquippedWeapon);
	DOREPLIFETIME(UHoeCombatComponent, RifleAmmo);
	DOREPLIFETIME(UHoeCombatComponent, bRifleReloading);
}

const TCHAR* UHoeCombatComponent::GetWeaponDisplayName(EHoeWeaponClass Weapon)
{
	switch (Weapon)
	{
		case EHoeWeaponClass::SwordAndShield: return TEXT("Клинок и щит");
		case EHoeWeaponClass::Polearm:        return TEXT("Алебарда");
		case EHoeWeaponClass::HeavyTwoHander: return TEXT("Двуручный колун");
		case EHoeWeaponClass::SteamRifle:     return TEXT("Пар-винтовка");
		case EHoeWeaponClass::ResonatorBlade: return TEXT("Клинок-резонатор");
		default:                              return TEXT("Оружие");
	}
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
		ResonanceTools = OwnerPawn->FindComponentByClass<UHoeResonanceToolComponent>();
		Mastery = OwnerPawn->FindComponentByClass<UHoeMasteryComponent>();
	}

	if (!Stamina.IsValid())
	{
		UE_LOG(LogHoeCombat, Warning, TEXT("[HOE] %s: стамина-компонента не найдена у владельца — траты игнорируются."), *GetNameSafe(GetOwner()));
	}
}

void UHoeCombatComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(StateTimerHandle);
		World->GetTimerManager().ClearTimer(ReloadTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void UHoeCombatComponent::OnRep_EquippedWeapon()
{
	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(GetOwner()))
	{
		HoeChar->RefreshBodyVisuals();
	}
}

void UHoeCombatComponent::RestoreEquippedWeapon(EHoeWeaponClass InWeapon)
{
	EquippedWeapon = InWeapon;
	OnRep_EquippedWeapon();
}

void UHoeCombatComponent::CycleWeaponClass()
{
	if (!IsServerPath())
	{
		ServerCycleWeaponClass();
		return;
	}
	ServerCycleWeaponClass_Implementation();
}

void UHoeCombatComponent::ServerCycleWeaponClass_Implementation()
{
	if (!IsOwnerAlive())
	{
		return;
	}

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(StateTimerHandle);
		World->GetTimerManager().ClearTimer(ReloadTimerHandle);
	}
	bRifleReloading = false;
	bBlockHeld = false;
	State = EHoeCombatState::Idle;
	if (Stamina.IsValid())
	{
		Stamina->SetRegenPaused(false);
	}

	const uint8 NextIdx = (static_cast<uint8>(EquippedWeapon) + 1) % 5;
	EquippedWeapon = static_cast<EHoeWeaponClass>(NextIdx);
	OnRep_EquippedWeapon();

	const TCHAR* Spec = TEXT("");
	switch (EquippedWeapon)
	{
		case EHoeWeaponClass::SwordAndShield:
			Spec = TEXT("1/5 Клинок и щит: баланс, конус блока 120°, финт [F/Ctrl] в замахе");
			break;
		case EHoeWeaponClass::Polearm:
			Spec = TEXT("2/5 Алебарда забойщика: дальность +75% (контроль коридоров), урон ×1.15");
			break;
		case EHoeWeaponClass::HeavyTwoHander:
			Spec = TEXT("3/5 Двуручный колун: урон ×1.48, сносит щиты и проламывает переборки 1 ударом");
			break;
		case EHoeWeaponClass::SteamRifle:
			Spec = TEXT("4/5 Пар-винтовка Синода: [F] прицел ×2.2, [ЛКМ] выстрел 45 м (голова ×1.5), [ПКМ] перезарядка 4.5 с");
			break;
		case EHoeWeaponClass::ResonatorBlade:
		default:
			Spec = TEXT("5/5 Клинок-резонатор: быстрый замах, урон до ×1.45 в Яви и срыв латунных рогов");
			break;
	}

	UHoeAudioTactileSubsystem::NotifyActorFeedback(GetOwner(), EHoeSoundCue::ParryClang, EHoeTactileImpulse::None, 0.45f);
	AHoeCharacter::NotifyActorToast(GetOwner(), 198, 4.2f, FColor::Yellow, FString::Printf(TEXT("[Арсенал «Tab»] %s"), Spec));
}

float UHoeCombatComponent::GetWeaponWindUpMultiplier() const
{
	switch (EquippedWeapon)
	{
		case EHoeWeaponClass::Polearm:        return 1.12f;
		case EHoeWeaponClass::HeavyTwoHander: return 1.32f;
		case EHoeWeaponClass::ResonatorBlade: return 0.82f;
		default:                              return 1.0f;
	}
}

float UHoeCombatComponent::GetWeaponRangeMultiplier() const
{
	switch (EquippedWeapon)
	{
		case EHoeWeaponClass::Polearm:        return 1.75f;
		case EHoeWeaponClass::HeavyTwoHander: return 1.22f;
		case EHoeWeaponClass::ResonatorBlade: return 1.08f;
		default:                              return 1.0f;
	}
}

float UHoeCombatComponent::GetWeaponRadiusMultiplier() const
{
	switch (EquippedWeapon)
	{
		case EHoeWeaponClass::Polearm:        return 0.85f;
		case EHoeWeaponClass::HeavyTwoHander: return 1.38f;
		default:                              return 1.0f;
	}
}

float UHoeCombatComponent::GetWeaponDamageMultiplier() const
{
	switch (EquippedWeapon)
	{
		case EHoeWeaponClass::Polearm:        return 1.15f;
		case EHoeWeaponClass::HeavyTwoHander: return 1.48f;
		case EHoeWeaponClass::ResonatorBlade:
		{
			if (const UWorld* World = GetWorld())
			{
				if (const AHoeWeatherDirector* Dir = Cast<AHoeWeatherDirector>(
						UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
				{
					const EHoeResonanceState Weather = GetOwner() ? Dir->GetStateAt(GetOwner()->GetActorLocation()) : Dir->GetState();
					if (Weather == EHoeResonanceState::Manifest) return 1.45f;
					if (Weather == EHoeResonanceState::Alarm)    return 1.25f;
				}
			}
			return 1.02f;
		}
		default:
			return 1.0f;
	}
}

float UHoeCombatComponent::GetWeaponBlockHalfAngleDeg() const
{
	const float BaseHalf = UHoeCombatSettings::Get().BlockConeHalfAngleDeg;
	switch (EquippedWeapon)
	{
		case EHoeWeaponClass::Polearm:        return BaseHalf * 0.78f;
		case EHoeWeaponClass::HeavyTwoHander: return BaseHalf * 0.68f;
		case EHoeWeaponClass::ResonatorBlade: return BaseHalf * 0.85f;
		default:                              return BaseHalf;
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

void UHoeCombatComponent::GatherAimRay(FVector& OutOrigin, FVector& OutDir) const
{
	const APawn* Pawn = OwnerPawn.Get();
	if (!Pawn)
	{
		OutOrigin = FVector::ZeroVector;
		OutDir = FVector::ForwardVector;
		return;
	}
	OutOrigin = Pawn->GetActorLocation() + FVector(0.0f, 0.0f, 65.0f);
	OutDir = Pawn->GetBaseAimRotation().Vector();
	if (const UCameraComponent* Cam = Pawn->FindComponentByClass<UCameraComponent>())
	{
		OutOrigin = Cam->GetComponentLocation();
		OutDir = Cam->GetForwardVector();
	}
	OutDir = OutDir.IsNearlyZero() ? Pawn->GetActorForwardVector() : OutDir.GetSafeNormal();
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
	FVector AimOrigin, AimDir;
	GatherAimRay(AimOrigin, AimDir);

	if (!IsServerPath())
	{
		ServerLightAttack(AimOrigin, AimDir);
		return;
	}

	ExecuteLightAttackAuth(AimOrigin, AimDir);
}

void UHoeCombatComponent::ServerLightAttack_Implementation(FVector AimOrigin, FVector_NetQuantizeNormal AimDir)
{
	// Спринт 29 / F4.4: точка прицела — «мнение» клиента; дальше AimOriginMaxOffsetCm от пешки заменяется сервером.
	const FVector SafeOrigin = UHoeAntiCheatSubsystem::SanitizeAimOrigin(OwnerPawn.Get(), AimOrigin, TEXT("ServerLightAttack"));
	ExecuteLightAttackAuth(SafeOrigin, FVector(AimDir).GetSafeNormal());
}

void UHoeCombatComponent::ExecuteLightAttackAuth(const FVector& AimOrigin, const FVector& AimDir)
{
	if (!IsOwnerAlive())
	{
		return;
	}

	CachedAimOrigin = AimOrigin;
	CachedAimDir = AimDir.IsNearlyZero() ? (OwnerPawn.IsValid() ? OwnerPawn->GetActorForwardVector() : FVector::ForwardVector) : AimDir;

	if (EquippedWeapon == EHoeWeaponClass::SteamRifle)
	{
		FireSteamRifle(CachedAimOrigin, CachedAimDir);
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (State != EHoeCombatState::Idle)
	{
		return;
	}

	if (!SpendStamina(S.CostLightAttack))
	{
		return;
	}

	EnterWindUp(false);
}

void UHoeCombatComponent::FireSteamRifle(const FVector& AimOrigin, const FVector& AimDir)
{
	APawn* Pawn = OwnerPawn.Get();
	UWorld* World = GetWorld();
	if (!Pawn || !World)
	{
		return;
	}

	if (bRifleReloading)
	{
		ScreenMsg(101, FColor::Silver, TEXT("[Пар-винтовка] Затвор открыт — идёт перезарядка 4.5 с..."));
		return;
	}

	if (RifleAmmo <= 0)
	{
		StartRifleReload();
		return;
	}

	if (!SpendStamina(12.0f))
	{
		return;
	}

	--RifleAmmo;

	// Гром штуцера + облако порохового пара + отдача (docs/04 §2.1).
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::SteamBurst,
		Pawn->GetActorLocation() + Pawn->GetActorForwardVector() * 90.0f + FVector(0.0f, 0.0f, 55.0f),
		1.25f,
		EHoeTactileImpulse::GuardBreak,
		520.0f);

	constexpr float RifleRangeCm = 4500.0f;
	const FVector TraceStart = AimOrigin + AimDir * 60.0f;
	const FVector TraceEnd = AimOrigin + AimDir * RifleRangeCm;

	FCollisionQueryParams Params(TEXT("HoeSteamRifleShot"), false, Pawn);
	FHitResult Hit;
	bool bHitAnything = World->SweepSingleByChannel(
		Hit,
		TraceStart,
		TraceEnd,
		FQuat::Identity,
		ECC_Pawn,
		FCollisionShape::MakeSphere(18.0f),
		Params);

	if (!bHitAnything)
	{
		bHitAnything = World->LineTraceSingleByChannel(Hit, TraceStart, TraceEnd, ECC_Visibility, Params);
	}

#if ENABLE_DRAW_DEBUG
	DrawDebugLine(World, TraceStart, bHitAnything ? Hit.ImpactPoint : TraceEnd, FColor::Yellow, false, 0.8f, 0, 1.8f);
#endif

	int32 HitCount = 0;
	if (bHitAnything && Hit.GetActor() && Hit.GetActor() != Pawn)
	{
		AActor* Target = Hit.GetActor();
		float ShotDamage = 62.0f;
		if (UHoeTaintComponent* TaintComp = Taint.Get())
		{
			ShotDamage *= TaintComp->GetDamageMultiplier();
		}
		if (UHoeInventoryComponent* InvComp = Inventory.Get())
		{
			ShotDamage *= 1.0f + InvComp->GetTotalDamageBonusPct() / 100.0f;
		}

		const bool bHeadshot = IsHeadWeakspotHit(Target, Hit.ImpactPoint);
		if (bHeadshot)
		{
			const bool bExecEdge = Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::ExecutionerEdge);
			ShotDamage *= bExecEdge ? 1.8f : 1.5f;
		}
		if (Target->IsA<AHoeDummyEnemy>() && Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::MercyTracker))
		{
			ShotDamage *= 1.15f;
		}

		if (AHoeSteamBarrel* Barrel = Cast<AHoeSteamBarrel>(Target))
		{
			Barrel->OnWeaponHit(Pawn);
			++HitCount;
		}
		else if (AHoeSupplyCaravan* Caravan = Cast<AHoeSupplyCaravan>(Target))
		{
			Caravan->OnWeaponHit(Pawn, true);
			++HitCount;
		}
		else if (AHoeGuardianConduitPylon* Pylon = Cast<AHoeGuardianConduitPylon>(Target))
		{
			Pylon->SeverConduit(Pawn, TEXT("выстрелом штуцера"));
			++HitCount;
		}
		else if (AHoeManifestationSite* Site = Cast<AHoeManifestationSite>(Target))
		{
			Site->OnWeaponHit(Pawn);
			++HitCount;
		}
		else if (AHoeResourceNode* Node = Cast<AHoeResourceNode>(Target))
		{
			Node->OnWeaponHit(Pawn);
			++HitCount;
		}
		else
		{
			Target->TakeDamage(ShotDamage, FDamageEvent(), Pawn->GetController(), Pawn);
			++HitCount;
		}

		ScreenMsg(
			101,
			bHeadshot ? FColor::Yellow : FColor::Orange,
			bHeadshot
				? FString::Printf(TEXT("[Штуцер: В ГОЛОВУ ×1.5!] %.0f урона · патронов %d/%d"), ShotDamage, RifleAmmo, MaxRifleAmmo)
				: FString::Printf(TEXT("[Штуцер: попадание] %.0f урона · патронов %d/%d"), ShotDamage, RifleAmmo, MaxRifleAmmo));
	}
	else
	{
		ScreenMsg(101, FColor::Silver, FString::Printf(TEXT("[Штуцер: промах · дым] Патронов %d/%d"), RifleAmmo, MaxRifleAmmo));
	}

	if (UHoeMetricsLogger* Metrics = Pawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogAttackPerformed(true, HitCount);
	}
	if (Mastery.IsValid())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::Gunsmith, HitCount > 0 ? 8 : 3);
	}
	OnAttackPerformed.Broadcast(true, HitCount);

	if (RifleAmmo <= 0)
	{
		StartRifleReload();
	}
}

void UHoeCombatComponent::StartRifleReload()
{
	UWorld* World = GetWorld();
	if (!World || bRifleReloading || RifleAmmo >= MaxRifleAmmo)
	{
		return;
	}

	bRifleReloading = true;
	const bool bQuickBreech = Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::QuickBreech);
	const float ActualReloadSec = bQuickBreech ? 3.0f : RifleReloadSeconds;
	UHoeAudioTactileSubsystem::NotifyActorFeedback(GetOwner(), EHoeSoundCue::TimberCreak, EHoeTactileImpulse::None, 0.55f);
	ScreenMsg(101, FColor::Cyan, FString::Printf(TEXT("[Пар-винтовка] Перезарядка каморы %.1f с..."), ActualReloadSec));
	World->GetTimerManager().SetTimer(ReloadTimerHandle, this, &UHoeCombatComponent::FinishRifleReload, ActualReloadSec, false);
}

void UHoeCombatComponent::FinishRifleReload()
{
	bRifleReloading = false;
	RifleAmmo = MaxRifleAmmo;
	UHoeAudioTactileSubsystem::NotifyActorFeedback(GetOwner(), EHoeSoundCue::ParryClang, EHoeTactileImpulse::None, 0.55f);
	ScreenMsg(101, FColor::Green, FString::Printf(TEXT("[Пар-винтовка заряжена] Камора %d/%d готова к бою"), RifleAmmo, MaxRifleAmmo));
}

void UHoeCombatComponent::TryHeavyAttack()
{
	if (!IsServerPath())
	{
		ServerHeavyAttack();
		return;
	}

	if (!IsOwnerAlive())
	{
		return;
	}

	if (EquippedWeapon == EHoeWeaponClass::SteamRifle)
	{
		if (RifleAmmo < MaxRifleAmmo)
		{
			StartRifleReload();
		}
		else
		{
			ScreenMsg(101, FColor::Silver, TEXT("[Пар-винтовка] Камора полна (2/2) — [F] прицел, [ЛКМ] выстрел"));
		}
		return;
	}

	GatherAimRay(CachedAimOrigin, CachedAimDir);

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (State != EHoeCombatState::Idle)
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

	const float WindUp = (bHeavy ? S.WindUpHeavy : S.WindUpLight) * GetWeaponWindUpMultiplier();
	GetWorld()->GetTimerManager().SetTimer(StateTimerHandle, FTimerDelegate::CreateUObject(this, &UHoeCombatComponent::EnterActive), WindUp, false);
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] WindUp (%s, %s) %.2f c"),
		GetWeaponDisplayName(EquippedWeapon),
		bHeavy ? TEXT("тяжёлый") : TEXT("лёгкий"),
		WindUp);
}

void UHoeCombatComponent::EnterActive()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	State = EHoeCombatState::Active;

	const float Damage = (bHeavyAttack ? S.DamageHeavy : S.DamageLight) * GetWeaponDamageMultiplier();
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

	if (bBlockHeld && EquippedWeapon != EHoeWeaponClass::SteamRifle)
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

	float EffectiveDamage = Damage;
	if (UHoeTaintComponent* TaintComp = Taint.Get())
	{
		EffectiveDamage *= TaintComp->GetDamageMultiplier();
	}
	if (UHoeInventoryComponent* InvComp = Inventory.Get())
	{
		EffectiveDamage *= 1.0f + InvComp->GetTotalDamageBonusPct() / 100.0f;
	}
	if (Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::TemperedSpring))
	{
		EffectiveDamage *= 1.12f;
	}

	const FVector Forward = Pawn->GetActorForwardVector();
	const float RangeCm = S.AttackRangeCm * GetWeaponRangeMultiplier();
	const float RadiusCm = S.AttackRadiusCm * GetWeaponRadiusMultiplier();
	const FVector Start = Pawn->GetActorLocation() + Forward * S.AttackStartOffsetCm + FVector(0.0f, 0.0f, CachedAimDir.Z * 35.0f);
	const FVector End = Start + Forward * RangeCm;

	FCollisionShape Shape = FCollisionShape::MakeSphere(RadiusCm);
	FCollisionQueryParams Params(TEXT("HoeAttackSweep"), false, Pawn);

	TArray<FHitResult> Hits;
	int32 HitCount = 0;
	bool bAnyWeakspot = false;
	if (World->SweepMultiByChannel(Hits, Start, End, FQuat::Identity, ECC_Pawn, Shape, Params))
	{
		AController* InstigatorController = Pawn->GetController();
		TSet<AActor*> ProcessedTargets;
		for (const FHitResult& Hit : Hits)
		{
			AActor* Target = Hit.GetActor();
			if (Target && Target != Pawn && !ProcessedTargets.Contains(Target))
			{
				ProcessedTargets.Add(Target);
				++HitCount;

				float FinalTargetDmg = EffectiveDamage;
				if (IsHeadWeakspotHit(Target, Hit.ImpactPoint))
				{
					const bool bExecEdge = Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::ExecutionerEdge);
					FinalTargetDmg *= bExecEdge ? 1.8f : 1.5f;
					bAnyWeakspot = true;
				}
				if (Target->IsA<AHoeDummyEnemy>() && Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::MercyTracker))
				{
					FinalTargetDmg *= 1.15f;
				}

				if (EquippedWeapon == EHoeWeaponClass::ResonatorBlade)
				{
					if (AHoeDummyEnemy* Dummy = Cast<AHoeDummyEnemy>(Target))
					{
						Dummy->OnShovedByPlayer(Pawn);
					}
				}

				Target->TakeDamage(FinalTargetDmg, FDamageEvent(), InstigatorController, Pawn);
				UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Хит (%s): %s за %.1f урона"),
					GetWeaponDisplayName(EquippedWeapon), *Target->GetName(), FinalTargetDmg);
			}
		}
	}

	// Интерактивы мира: котлы, жилы, очаги «Явлений» и переборки (колун ломает с 1 удара!).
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
			else if (AHoeSupplyCaravan* Caravan = Cast<AHoeSupplyCaravan>(DynActor))
			{
				Caravan->OnWeaponHit(Pawn, bHeavyAttack || EquippedWeapon == EHoeWeaponClass::HeavyTwoHander);
				++HitCount;
			}
			else if (AHoeGuardianConduitPylon* Pylon = Cast<AHoeGuardianConduitPylon>(DynActor))
			{
				if (!Pylon->IsSevered())
				{
					Pylon->SeverConduit(Pawn, TEXT("ударом оружия"));
					++HitCount;
				}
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
					if (EquippedWeapon == EHoeWeaponClass::HeavyTwoHander)
					{
						Barricade->OnShovedOrRammed(Pawn);
					}
					else
					{
						Barricade->TakeDamage(EffectiveDamage, FDamageEvent(), InstigatorController, Pawn);
					}
					++HitCount;
				}
			}
		}
	}

#if ENABLE_DRAW_DEBUG
	DrawDebugSphere(World, End, RadiusCm, 12, FColor::Orange, false, 0.5f, 0, 1.0f);
#endif

	const bool bCountsHeavyForShield = bHeavyAttack || (EquippedWeapon == EHoeWeaponClass::HeavyTwoHander);

	if (HitCount > 0)
	{
		ApplyHitStop(bCountsHeavyForShield);
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EquippedWeapon == EHoeWeaponClass::ResonatorBlade ? EHoeSoundCue::BrassAntlerRing : EHoeSoundCue::HeavyImpact,
			End,
			bCountsHeavyForShield ? 1.08f : 0.74f,
			bCountsHeavyForShield ? EHoeTactileImpulse::HeavyStrike : EHoeTactileImpulse::None,
			380.0f);
		ScreenMsg(
			101,
			bAnyWeakspot ? FColor::Yellow : FColor::Orange,
			bAnyWeakspot
				? FString::Printf(TEXT("[%s: В ГОЛОВУ ×1.5!] Хитов: %d"), GetWeaponDisplayName(EquippedWeapon), HitCount)
				: FString::Printf(TEXT("[%s] Хитов: %d — hit-stop %.0f мс"),
					GetWeaponDisplayName(EquippedWeapon),
					HitCount,
					(bCountsHeavyForShield ? S.HitStopSecondsHeavy : S.HitStopSeconds) * 1000.0f));

		if (APawn* PawnPtr = OwnerPawn.Get())
		{
			if (UHoeMetricsLogger* Metrics = PawnPtr->FindComponentByClass<UHoeMetricsLogger>())
			{
				Metrics->LogAttackPerformed(bCountsHeavyForShield, HitCount);
			}
		}
		if (Mastery.IsValid())
		{
			Mastery->GrantProfessionXp(EHoeProfessionId::Duelist, bAnyWeakspot ? 8 : 5);
		}
	}

	OnAttackPerformed.Broadcast(bCountsHeavyForShield, HitCount);
}

void UHoeCombatComponent::PressBlock()
{
	if (!IsServerPath())
	{
		ServerPressBlock();
		return;
	}

	if (!IsOwnerAlive() || State == EHoeCombatState::Blocking || EquippedWeapon == EHoeWeaponClass::SteamRifle)
	{
		return;
	}

	// Финт (docs/04 §2.2): отмена замаха блоком.
	const bool bFeintFromWindUp = (State == EHoeCombatState::WindUp);
	if (State == EHoeCombatState::Idle || State == EHoeCombatState::Recovery || bFeintFromWindUp)
	{
		if (bFeintFromWindUp && !SpendStamina(5.0f))
		{
			return;
		}

		GetWorld()->GetTimerManager().ClearTimer(StateTimerHandle);
		bBlockHeld = true;
		State = EHoeCombatState::Blocking;

		const UHoeCombatSettings& S = UHoeCombatSettings::Get();
		if (Stamina.IsValid() && S.bPauseRegenWhileBlocking)
		{
			Stamina->SetRegenPaused(true);
		}
		if (bFeintFromWindUp)
		{
			ScreenMsg(101, FColor::Cyan, TEXT("[Финт!] Замах отменён в стойку блока"));
		}
		UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Блок: конус %.0f°"), GetWeaponBlockHalfAngleDeg() * 2.0f);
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
	if (!IsOwnerAlive() || (State != EHoeCombatState::Idle && State != EHoeCombatState::Blocking && State != EHoeCombatState::WindUp))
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
	GetWorld()->GetTimerManager().ClearTimer(StateTimerHandle);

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
	const bool bFeintFromWindUp = (State == EHoeCombatState::WindUp);
	if (!IsOwnerAlive() || (State != EHoeCombatState::Idle && State != EHoeCombatState::Recovery && !bFeintFromWindUp))
	{
		return;
	}

	const bool bIronShoulder = Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::IronShoulder);
	if (!SpendStamina(S.CostDodge * (bIronShoulder ? 0.75f : 1.0f)))
	{
		return;
	}

	if (bFeintFromWindUp)
	{
		ScreenMsg(101, FColor::Cyan, TEXT("[Финт!] Замах сброшен рывком"));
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

	// 1.5) Резонанс-инструмент «Память щита» (docs/04 §2.4): поглощает 1 удар и зеркально возвращает волну.
	if (Damage > 0.0f && ResonanceTools.IsValid() && ResonanceTools->TryAbsorbWithShieldMemory(FromDirection, Damage))
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	// 2) Окно парирования — успех.
	if (State == EHoeCombatState::Parrying)
	{
		UE_LOG(LogHoeCombat, Log, TEXT("[HOE] ПАРИРОВАНИЕ! Оглушение цели 1 с, доступен рипост"));
		ClientParryFeedback();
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
		if (Mastery.IsValid())
		{
			Mastery->GrantProfessionXp(EHoeProfessionId::Shieldbreaker, 12);
		}
		GetWorld()->GetTimerManager().ClearTimer(StateTimerHandle);
		FinishToIdle();
		return;
	}

	// 3) Блок в конусе выбранного оружия.
	if (State == EHoeCombatState::Blocking)
	{
		const FVector Forward = Pawn->GetActorForwardVector().GetSafeNormal2D();
		const FVector ToAttacker = (-FromDirection).GetSafeNormal2D();
		const float Dot = FVector::DotProduct(Forward, ToAttacker);
		if (Dot >= FMath::Cos(FMath::DegreesToRadians(GetWeaponBlockHalfAngleDeg())))
		{
			const bool bIronShoulder = Mastery.IsValid() && Mastery->HasActiveTechnique(EHoeMasteryTechnique::IronShoulder);
			const float BlockCost = S.CostBlockHit * (bIronShoulder ? 0.75f : 1.0f);
			if (!SpendStamina(BlockCost))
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

	// 4) Чистый урон.
	UHoeAudioTactileSubsystem::NotifyActorFeedback(
		Pawn,
		EHoeSoundCue::HeavyImpact,
		Damage >= 18.0f ? EHoeTactileImpulse::GuardBreak : EHoeTactileImpulse::HeavyStrike,
		FMath::Clamp(Damage / 25.0f, 0.55f, 1.25f));
	UE_LOG(LogHoeCombat, Log, TEXT("[HOE] Урон получен: %.1f"), Damage);
	ScreenMsg(102, FColor::Red, FString::Printf(TEXT("Урон: %.0f"), Damage));
	Pawn->TakeDamage(Damage, FDamageEvent(), nullptr, nullptr);
}
