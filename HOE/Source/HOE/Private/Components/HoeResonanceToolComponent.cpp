#include "Components/HoeResonanceToolComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Bestiary/HoeEchoPilgrim.h"
#include "Bestiary/HoeNodeGuardianBoss.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Contracts/HoeSurveyBeacon.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeFrostPatch.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Interaction/HoeSteamBarrel.h"
#include "PvP/HoeLootSatchel.h"
#include "PvP/HoeSeamRiftZone.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Weather/HoeManifestationSite.h"
#include "World/HoeBiomeManager.h"
#include "Weather/HoeWeatherDirector.h"

#include "Camera/CameraComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace
{
	const TCHAR* CompassBearingFromDelta(const FVector& DeltaXY)
	{
		const float AngleDeg = FMath::RadiansToDegrees(FMath::Atan2(DeltaXY.Y, DeltaXY.X));
		// В мире UE +X = Север, +Y = Восток (компактный пеленг по 8 румбам).
		if (AngleDeg >= -22.5f && AngleDeg < 22.5f)   return TEXT("С");
		if (AngleDeg >= 22.5f  && AngleDeg < 67.5f)   return TEXT("СВ");
		if (AngleDeg >= 67.5f  && AngleDeg < 112.5f)  return TEXT("В");
		if (AngleDeg >= 112.5f && AngleDeg < 157.5f)  return TEXT("ЮВ");
		if (AngleDeg >= -67.5f && AngleDeg < -22.5f)  return TEXT("СЗ");
		if (AngleDeg >= -112.5f && AngleDeg < -67.5f) return TEXT("З");
		if (AngleDeg >= -157.5f && AngleDeg < -112.5f)return TEXT("ЮЗ");
		return TEXT("Ю");
	}
}

UHoeResonanceToolComponent::UHoeResonanceToolComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeResonanceToolComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UHoeResonanceToolComponent, ActiveTool);
	DOREPLIFETIME(UHoeResonanceToolComponent, HeatPct);
	DOREPLIFETIME(UHoeResonanceToolComponent, bOverheated);
	DOREPLIFETIME(UHoeResonanceToolComponent, bShieldMemoryArmed);
}

void UHoeResonanceToolComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(CoolingTimerHandle);
		World->GetTimerManager().ClearTimer(ShieldMemoryTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

const TCHAR* UHoeResonanceToolComponent::GetToolDisplayName(EHoeResonanceToolType Tool)
{
	switch (Tool)
	{
		case EHoeResonanceToolType::PullHook:     return TEXT("Тяга");
		case EHoeResonanceToolType::ShieldMemory: return TEXT("Память щита");
		case EHoeResonanceToolType::VeinSense:    return TEXT("Чутьё");
		case EHoeResonanceToolType::FrostPatch:   return TEXT("Стынь");
		default:                                  return TEXT("Инструмент");
	}
}

void UHoeResonanceToolComponent::RestoreSelectedTool(EHoeResonanceToolType InTool)
{
	ActiveTool = InTool;
}

void UHoeResonanceToolComponent::CycleActiveTool()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		ServerCycleActiveTool_Implementation();
	}
	else
	{
		ServerCycleActiveTool();
	}
}

void UHoeResonanceToolComponent::ServerCycleActiveTool_Implementation()
{
	const uint8 NextIdx = (static_cast<uint8>(ActiveTool) + 1) % 4;
	ActiveTool = static_cast<EHoeResonanceToolType>(NextIdx);

	const TCHAR* Desc = TEXT("");
	switch (ActiveTool)
	{
		case EHoeResonanceToolType::PullHook:
			Desc = TEXT("1/4 «Тяга» [СКМ / -]: рывок-крюк 18 м к уступу/врагу, срыв рогов и баррикад");
			break;
		case EHoeResonanceToolType::ShieldMemory:
			Desc = TEXT("2/4 «Память щита» [СКМ / -]: поглощает 1 удар и зеркально возвращает волну");
			break;
		case EHoeResonanceToolType::VeinSense:
			Desc = TEXT("3/4 «Чутьё» [СКМ / -]: радар-пульс 45 м по Жилам, тайникам, вехам и Паломникам");
			break;
		case EHoeResonanceToolType::FrostPatch:
		default:
			Desc = TEXT("4/4 «Стынь» [СКМ / -]: мороз-сочень (сковывает врагов, тушит огонь, студит перегрев)");
			break;
	}

	AHoeCharacter::NotifyActorToast(GetOwner(), 201, 4.2f, FColor::Cyan, FString::Printf(TEXT("[Инструмент «=»] %s"), Desc));
}

void UHoeResonanceToolComponent::TryUseActiveTool()
{
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!OwnerPawn)
	{
		return;
	}

	FVector ViewOrigin = OwnerPawn->GetActorLocation() + FVector(0.0f, 0.0f, 65.0f);
	FVector ViewDir = OwnerPawn->GetBaseAimRotation().Vector();
	if (const UCameraComponent* Cam = OwnerPawn->FindComponentByClass<UCameraComponent>())
	{
		ViewOrigin = Cam->GetComponentLocation();
		ViewDir = Cam->GetForwardVector();
	}

	if (OwnerPawn->HasAuthority())
	{
		ServerUseActiveTool_Implementation(ViewOrigin, ViewDir.GetSafeNormal());
	}
	else
	{
		ServerUseActiveTool(ViewOrigin, ViewDir.GetSafeNormal());
	}
}

void UHoeResonanceToolComponent::ServerUseActiveTool_Implementation(FVector ViewOrigin, FVector ViewDir)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor)
	{
		return;
	}

	if (bOverheated)
	{
		UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::GuardBreak, EHoeTactileImpulse::HeavyStrike, 0.5f);
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			202,
			3.0f,
			FColor::Red,
			FString::Printf(TEXT("[ОТКАЗ КОНТУРА!] Перегрев %.0f%% — дождись охлаждения или встань в «Стынь»!"), HeatPct));
		return;
	}

	const FVector SafeDir = ViewDir.IsNearlyZero() ? OwnerActor->GetActorForwardVector() : ViewDir.GetSafeNormal();
	// Спринт 29 / F4.4: клиентская точка обзора дальше AimOriginMaxOffsetCm от пешки заменяется сервером.
	ViewOrigin = UHoeAntiCheatSubsystem::SanitizeAimOrigin(Cast<APawn>(OwnerActor), ViewOrigin, TEXT("ServerUseActiveTool"));

	switch (ActiveTool)
	{
		case EHoeResonanceToolType::PullHook:
			ExecutePullHook(ViewOrigin, SafeDir);
			if (UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
			{
				Mastery->GrantProfessionXp(EHoeProfessionId::RailEngineer, 6);
			}
			break;
		case EHoeResonanceToolType::ShieldMemory:
			ExecuteShieldMemory();
			if (UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
			{
				Mastery->GrantProfessionXp(EHoeProfessionId::VeinCarver, 6);
			}
			break;
		case EHoeResonanceToolType::VeinSense:
			ExecuteVeinSense();
			if (UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
			{
				Mastery->GrantProfessionXp(EHoeProfessionId::Pathfinder, 6);
			}
			break;
		case EHoeResonanceToolType::FrostPatch:
		default:
			ExecuteFrostPatch(ViewOrigin, SafeDir);
			if (UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
			{
				Mastery->GrantProfessionXp(EHoeProfessionId::VeinCarver, 6);
			}
			break;
	}
}

void UHoeResonanceToolComponent::ExecutePullHook(const FVector& ViewOrigin, const FVector& ViewDir)
{
	ACharacter* OwnerChar = Cast<ACharacter>(GetOwner());
	UWorld* World = GetWorld();
	if (!OwnerChar || !World)
	{
		return;
	}

	constexpr float MaxHookRangeCm = 1850.0f;
	const FVector TraceEnd = ViewOrigin + ViewDir * MaxHookRangeCm;

	FCollisionQueryParams Params(TEXT("HoePullHook"), false, OwnerChar);
	FHitResult Hit;
	const bool bHit = World->SweepSingleByChannel(
		Hit,
		ViewOrigin + ViewDir * 85.0f,
		TraceEnd,
		FQuat::Identity,
		ECC_Visibility,
		FCollisionShape::MakeSphere(32.0f),
		Params);

	if (!bHit)
	{
		// Дополнительная проверка по Pawn/WorldDynamic, если у цели отключён Visibility.
		FCollisionObjectQueryParams ObjParams;
		ObjParams.AddObjectTypesToQuery(ECC_Pawn);
		ObjParams.AddObjectTypesToQuery(ECC_WorldDynamic);
		ObjParams.AddObjectTypesToQuery(ECC_WorldStatic);
		if (!World->SweepSingleByObjectType(
				Hit,
				ViewOrigin + ViewDir * 85.0f,
				TraceEnd,
				FQuat::Identity,
				ObjParams,
				FCollisionShape::MakeSphere(36.0f),
				Params))
		{
			AddHeat(10.0f);
			AHoeCharacter::NotifyActorToast(OwnerChar, 202, 2.5f, FColor::Silver, TEXT("[Тяга] Крюк не нашёл опоры в пределах 18 м"));
			return;
		}
	}

	AddHeat(28.0f);
	AActor* HitActor = Hit.GetActor();

	// Системные реакции цели на рывок-крюк.
	if (AHoeGuardianConduitPylon* Pylon = Cast<AHoeGuardianConduitPylon>(HitActor))
	{
		Pylon->SeverConduit(OwnerChar, TEXT("крюком «Тяга»"));
	}
	else if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(HitActor))
	{
		Barricade->OnShovedOrRammed(OwnerChar);
	}
	else if (AHoeSteamBarrel* Barrel = Cast<AHoeSteamBarrel>(HitActor))
	{
		Barrel->OnWeaponHit(OwnerChar);
	}
	else if (AHoeDummyEnemy* Enemy = Cast<AHoeDummyEnemy>(HitActor))
	{
		Enemy->OnShovedByPlayer(OwnerChar);
		if (AHoeWalkerEnemy* Walker = Cast<AHoeWalkerEnemy>(Enemy))
		{
			Walker->SetAttacksPaused(1.25f);
		}
	}

	const FVector ToTarget = Hit.ImpactPoint - OwnerChar->GetActorLocation();
	const float Dist = ToTarget.Size();
	const FVector PullDir = ToTarget.GetSafeNormal();
	const float LaunchSpeed = FMath::Clamp(Dist * 1.45f, 680.0f, 1550.0f);
	FVector LaunchVel = PullDir * LaunchSpeed;
	LaunchVel.Z = FMath::Clamp(LaunchVel.Z + 290.0f, 220.0f, 680.0f);

	OwnerChar->LaunchCharacter(LaunchVel, true, true);

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::ParryClang,
		OwnerChar->GetActorLocation(),
		0.95f,
		EHoeTactileImpulse::HeavyStrike,
		420.0f);

	AHoeCharacter::NotifyActorToast(
		OwnerChar,
		202,
		2.8f,
		FColor::Cyan,
		FString::Printf(TEXT("[Тяга -> %.0f м] Зацеп сработал (нагрев %.0f%%)"), Dist / 100.0f, HeatPct));
}

void UHoeResonanceToolComponent::ExecuteShieldMemory()
{
	AActor* OwnerActor = GetOwner();
	UWorld* World = GetWorld();
	if (!OwnerActor || !World)
	{
		return;
	}

	AddHeat(34.0f);
	bShieldMemoryArmed = true;

	World->GetTimerManager().SetTimer(
		ShieldMemoryTimerHandle,
		this,
		&UHoeResonanceToolComponent::ExpireShieldMemory,
		6.0f,
		false);

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::BrassAntlerRing,
		OwnerActor->GetActorLocation(),
		0.95f,
		EHoeTactileImpulse::ParrySpark,
		320.0f);

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		202,
		4.0f,
		FColor::Cyan,
		FString::Printf(TEXT("[Память щита взведена · 6 с] Следующий удар поглотится и вернётся зеркально (нагрев %.0f%%)"), HeatPct));
}

void UHoeResonanceToolComponent::ExpireShieldMemory()
{
	bShieldMemoryArmed = false;
}

bool UHoeResonanceToolComponent::TryAbsorbWithShieldMemory(const FVector& FromDirection, float IncomingDamage)
{
	if (!bShieldMemoryArmed)
	{
		return false;
	}

	bShieldMemoryArmed = false;
	UWorld* World = GetWorld();
	if (World)
	{
		World->GetTimerManager().ClearTimer(ShieldMemoryTimerHandle);
	}

	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!OwnerPawn || !World)
	{
		return true;
	}

	const float ReflectedDmg = FMath::Max(32.0f, IncomingDamage * 1.30f);
	const FVector Origin = OwnerPawn->GetActorLocation();
	AController* InstigatorCtrl = OwnerPawn->GetController();

	TArray<FHitResult> CounterHits;
	FCollisionQueryParams Params(TEXT("HoeShieldMemoryCounter"), false, OwnerPawn);
	int32 TargetsHit = 0;
	if (World->SweepMultiByChannel(
			CounterHits,
			Origin,
			Origin + OwnerPawn->GetActorForwardVector() * 220.0f,
			FQuat::Identity,
			ECC_Pawn,
			FCollisionShape::MakeSphere(300.0f),
			Params))
	{
		TSet<AActor*> HitSet;
		for (const FHitResult& Hit : CounterHits)
		{
			AActor* Target = Hit.GetActor();
			if (!Target || Target == OwnerPawn || HitSet.Contains(Target))
			{
				continue;
			}
			HitSet.Add(Target);
			++TargetsHit;
			Target->TakeDamage(ReflectedDmg, FDamageEvent(), InstigatorCtrl, OwnerPawn);
			if (AHoeWalkerEnemy* Walker = Cast<AHoeWalkerEnemy>(Target))
			{
				Walker->SetAttacksPaused(1.5f);
			}
		}
	}

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::BrassAntlerRing,
		Origin + FVector(0.0f, 0.0f, 60.0f),
		1.25f,
		EHoeTactileImpulse::ParrySpark,
		520.0f);

	AHoeCharacter::NotifyActorToast(
		OwnerPawn,
		202,
		3.8f,
		FColor::Green,
		FString::Printf(TEXT("[Память щита!] Удар %.0f ед. поглощён и зеркально возвращён (%d целям по %.0f урона)!"),
			IncomingDamage, TargetsHit, ReflectedDmg));
	return true;
}

void UHoeResonanceToolComponent::ExecuteVeinSense()
{
	AActor* OwnerActor = GetOwner();
	UWorld* World = GetWorld();
	if (!OwnerActor || !World)
	{
		return;
	}

	AddHeat(22.0f);
	const FVector Origin = OwnerActor->GetActorLocation();
	const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>();
	const bool bDeepEcho = Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::DeepEchoSense);
	const double SenseRadiusCm = bDeepEcho ? 8500.0 : 5500.0;
	const double MaxSq = FMath::Square(SenseRadiusCm);

	struct FSensePing
	{
		double DistCm = 0.0;
		FString Label;
	};
	TArray<FSensePing> Pings;

	for (TActorIterator<AHoeSeamRiftZone> It(World); It; ++It)
	{
		const FVector Delta = It->GetActorLocation() - Origin;
		if (Delta.SizeSquared() <= MaxSq * 2.5)
		{
			Pings.Add({ Delta.Size(), FString::Printf(TEXT("Разлом ШВА [%s %.0fм]"),
				CompassBearingFromDelta(Delta), Delta.Size() / 100.0) });
		}
	}

	for (TActorIterator<AHoeNodeGuardianBoss> It(World); It; ++It)
	{
		if (!It->IsActorBeingDestroyed())
		{
			const FVector Delta = It->GetActorLocation() - Origin;
			if (Delta.SizeSquared() <= MaxSq * 2.0)
			{
				Pings.Add({ Delta.Size(), FString::Printf(TEXT("УЗЕЛ-ХРАНИТЕЛЬ IV (%d конт.) [%s %.0fм]"),
					It->GetActiveConduitCount(), CompassBearingFromDelta(Delta), Delta.Size() / 100.0) });
			}
		}
	}

	for (TActorIterator<AHoeLootSatchel> It(World); It; ++It)
	{
		if (It->IsActive())
		{
			const FVector Delta = It->GetActorLocation() - Origin;
			if (Delta.SizeSquared() <= MaxSq)
			{
				Pings.Add({ Delta.Size(), FString::Printf(TEXT("Походный тюк [%s %.0fм]"),
					CompassBearingFromDelta(Delta), Delta.Size() / 100.0) });
			}
		}
	}

	for (TActorIterator<AHoeManifestationSite> It(World); It; ++It)
	{
		if (!It->IsResolved())
		{
			const FVector Delta = It->GetActorLocation() - Origin;
			if (Delta.SizeSquared() <= MaxSq * 2.2f)
			{
				Pings.Add({ Delta.Size(), FString::Printf(TEXT("Явление «%s» [%s %.0fм]"),
					AHoeManifestationSite::GetTypeName(It->GetManifestationType()),
					CompassBearingFromDelta(Delta),
					Delta.Size() / 100.0f) });
			}
		}
	}

	for (TActorIterator<AHoeResourceNodeVein> It(World); It; ++It)
	{
		if (!It->IsActorBeingDestroyed())
		{
			const FVector Delta = It->GetActorLocation() - Origin;
			if (Delta.SizeSquared() <= MaxSq)
			{
				Pings.Add({ Delta.Size(), FString::Printf(TEXT("Живая Жила [%s %.0fм]"),
					CompassBearingFromDelta(Delta), Delta.Size() / 100.0f) });
			}
		}
	}

	for (TActorIterator<AHoeBreakableBarricade> It(World); It; ++It)
	{
		if (!It->IsShattered())
		{
			const FVector Delta = It->GetActorLocation() - Origin;
			if (Delta.SizeSquared() <= MaxSq)
			{
				Pings.Add({ Delta.Size(), FString::Printf(TEXT("Тайник за переборкой [%s %.0fм]"),
					CompassBearingFromDelta(Delta), Delta.Size() / 100.0f) });
			}
		}
	}

	for (TActorIterator<AHoeEchoPilgrim> It(World); It; ++It)
	{
		const FVector Delta = It->GetActorLocation() - Origin;
		if (Delta.SizeSquared() <= MaxSq)
		{
			Pings.Add({ Delta.Size(), FString::Printf(TEXT("След Паломника-Эхо [%s %.0fм]"),
				CompassBearingFromDelta(Delta), Delta.Size() / 100.0f) });
		}
	}

	for (TActorIterator<AHoeSurveyBeacon> It(World); It; ++It)
	{
		const FVector Delta = It->GetActorLocation() - Origin;
		if (Delta.SizeSquared() <= MaxSq)
		{
			Pings.Add({ Delta.Size(), FString::Printf(TEXT("Межевая веха [%s %.0fм]"),
				CompassBearingFromDelta(Delta), Delta.Size() / 100.0f) });
		}
	}

	Pings.Sort([](const FSensePing& A, const FSensePing& B) { return A.DistCm < B.DistCm; });

	FString Summary;
	const int32 ShowCount = FMath::Min(bDeepEcho ? 5 : 3, Pings.Num());
	for (int32 i = 0; i < ShowCount; ++i)
	{
		if (i > 0) Summary += TEXT(" · ");
		Summary += Pings[i].Label;
	}
	if (Summary.IsEmpty())
	{
		Summary = FString::Printf(TEXT("в радиусе %.0f м активных Жил и следов не обнаружено"), SenseRadiusCm / 100.0);
	}

	UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::EchoMercyChime, EHoeTactileImpulse::ParrySpark, 0.7f);
	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		203,
		5.5f,
		FColor::Cyan,
		FString::Printf(TEXT("[Чутьё · эхо Жил] %s"), *Summary));
}

void UHoeResonanceToolComponent::ExecuteFrostPatch(const FVector& ViewOrigin, const FVector& ViewDir)
{
	AActor* OwnerActor = GetOwner();
	UWorld* World = GetWorld();
	if (!OwnerActor || !World)
	{
		return;
	}

	AddHeat(38.0f);

	FVector TargetPos = OwnerActor->GetActorLocation() + OwnerActor->GetActorForwardVector() * 420.0f;
	FHitResult AimHit;
	FCollisionQueryParams Params(TEXT("HoeFrostThrow"), false, OwnerActor);
	if (World->LineTraceSingleByChannel(AimHit, ViewOrigin, ViewOrigin + ViewDir * 950.0f, ECC_Visibility, Params))
	{
		TargetPos = AimHit.ImpactPoint;
	}

	FHitResult GroundHit;
	if (World->LineTraceSingleByChannel(
			GroundHit,
			TargetPos + FVector(0.0f, 0.0f, 250.0f),
			TargetPos - FVector(0.0f, 0.0f, 700.0f),
			ECC_WorldStatic,
			Params))
	{
		TargetPos = GroundHit.ImpactPoint;
	}
	else
	{
		TargetPos.Z = OwnerActor->GetActorLocation().Z - 88.0f;
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParams.ObjectFlags |= RF_Transient;

	if (World->SpawnActor<AHoeFrostPatch>(TargetPos, FRotator::ZeroRotator, SpawnParams))
	{
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			202,
			4.0f,
			FColor::Cyan,
			FString::Printf(TEXT("[Стынь · 8 с] Раскрыт мороз-сочень: сковывает врагов, гасит огонь, ×3 охлаждение (нагрев %.0f%%)"), HeatPct));
	}
}

void UHoeResonanceToolComponent::AddHeat(float DeltaPct)
{
	UWorld* World = GetWorld();
	float WeatherHeatMult = 1.0f;
	bool bHighResonance = false;
	if (World)
	{
		WeatherHeatMult *= AHoeBiomeManager::FindActiveProfile(World).ToolHeatMult;
		if (const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
				UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
		{
			if ((GetOwner() ? Director->GetStateAt(GetOwner()->GetActorLocation()) : Director->GetState()) != EHoeResonanceState::Calm)
			{
				WeatherHeatMult *= 1.2f;
				bHighResonance = true;
			}
		}
	}

	AActor* OwnerActor = GetOwner();
	if (OwnerActor)
	{
		if (const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
		{
			if (Mastery->HasActiveTechnique(EHoeMasteryTechnique::CoolManifold))
			{
				WeatherHeatMult *= 0.75f;
			}
		}
		if (const UHoeVwsCompartmentComponent* VwsComp = OwnerActor->FindComponentByClass<UHoeVwsCompartmentComponent>())
		{
			WeatherHeatMult *= VwsComp->GetCompartmentToolHeatMult();
		}
	}

	HeatPct = FMath::Clamp(HeatPct + DeltaPct * WeatherHeatMult, 0.0f, 100.0f);
	if (HeatPct >= 100.0f && !bOverheated)
	{
		bOverheated = true;
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::SteamBurst,
			OwnerActor ? OwnerActor->GetActorLocation() : FVector::ZeroVector,
			1.15f,
			EHoeTactileImpulse::GuardBreak,
			400.0f);

		UHoeTaintComponent* Taint = OwnerActor ? OwnerActor->FindComponentByClass<UHoeTaintComponent>() : nullptr;
		const bool bEchoImmune = Taint && Taint->IsEchoPathActive();
		if (bHighResonance && Taint && !bEchoImmune)
		{
			Taint->AddTaint(1);
		}

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			202,
			4.5f,
			FColor::Red,
			(bHighResonance && !bEchoImmune)
				? TEXT("[ПЕРЕГРЕВ ЖИЛЫ В ТРЕВОГЕ!] Клапан сорван (Тлен +1) — охлаждение до 35%!")
				: TEXT("[ПЕРЕГРЕВ КОНТУРА!] Клапан сбросил пар — дождись охлаждения до 35%!"));
	}

	if (World && !World->GetTimerManager().IsTimerActive(CoolingTimerHandle))
	{
		World->GetTimerManager().SetTimer(CoolingTimerHandle, this, &UHoeResonanceToolComponent::CoolTick, 0.25f, true);
	}
}

void UHoeResonanceToolComponent::VentHeat(float AmountPct)
{
	if (HeatPct <= 0.0f)
	{
		return;
	}
	HeatPct = FMath::Max(0.0f, HeatPct - AmountPct);
	if (bOverheated && HeatPct <= 35.0f)
	{
		bOverheated = false;
		AHoeCharacter::NotifyActorToast(GetOwner(), 202, 2.5f, FColor::Green, TEXT("[Контур остыл] Резонанс-инструменты снова в строю"));
	}
}

void UHoeResonanceToolComponent::CoolTick()
{
	if (HeatPct <= 0.0f)
	{
		HeatPct = 0.0f;
		bOverheated = false;
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().ClearTimer(CoolingTimerHandle);
		}
		return;
	}

	VentHeat(2.0f); // 8%/с пассивного охлаждения на воздухе.
}
