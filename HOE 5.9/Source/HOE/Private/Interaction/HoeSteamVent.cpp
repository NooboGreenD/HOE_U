#include "Interaction/HoeSteamVent.h"
#include "Character/HoeCharacter.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Story/HoeStoryComponent.h"
#include "Visual/HoeSmokeTrailComponent.h"
#include "Components/HoeCombatComponent.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeVent, Log, All);

namespace
{
	/** Частота тика пара внутри окна открытия. */
	constexpr float SteamTickInterval = 0.25f;
	/** Пауза атак врагов в паре («слепота»), с. */
	constexpr float EnemyBlindSeconds = 2.5f;
}

AHoeSteamVent::AHoeSteamVent()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("SteamVent");

	// Сеть (спринт 4): интерактивы реплицируются с сервера.
	bReplicates = true;

	ValveMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ValveMesh"));
	ValveMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ValveMesh->SetRelativeScale3D(FVector(0.6f, 0.6f, 0.4f));
	RootComponent = ValveMesh;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		ValveMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeSteamVent::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (bVentOpen)
	{
		return;
	}

	bVentOpen = true;
	if (const AHoeCharacter* Turner = Cast<AHoeCharacter>(Interactor); Turner && Turner->Story && HasAuthority())
	{
		Turner->Story->NoteVent();
	}
	if (WarmupSeconds > 0.0f)
	{
		// Сначала шипит, потом бьёт: игрок успевает отойти.
		AHoeCharacter::NotifyActorToast(Interactor, 141, WarmupSeconds, FColor::White, TEXT("Клапан шипит. Отойдите!"));
		GetWorldTimerManager().SetTimer(OpenTimerHandle, this, &AHoeSteamVent::OpenVent, WarmupSeconds, false);
		return;
	}
	OpenVent();
}

void AHoeSteamVent::BeginPlay()
{
	Super::BeginPlay();
	if (GetNetMode() != NM_DedicatedServer)
	{
		Steam = NewObject<UHoeSmokeTrailComponent>(this, TEXT("Steam"));
		Steam->SetupAttachment(RootComponent);
		Steam->SetRelativeLocation(FVector(0.0, 0.0, 60.0));
		Steam->SetPuffScale(0.5f);
		Steam->SetTint(FLinearColor(0.92f, 0.92f, 0.9f));
		Steam->SetEmitting(false);
		Steam->RegisterComponent();
	}
}

void AHoeSteamVent::MulticastSteam_Implementation(bool bOn)
{
	if (Steam)
	{
		Steam->SetPower(bOn ? 1.0f : 0.0f);
		Steam->SetEmitting(bOn);
	}
}

void AHoeSteamVent::OpenVent()
{
	MulticastSteam(true);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		GetWorld(),
		EHoeSoundCue::SteamBurst,
		GetActorLocation() + FVector(0.0f, 0.0f, 80.0f),
		1.0f,
		EHoeTactileImpulse::ResonanceTremor,
		500.0f);
	UE_LOG(LogHoeVent, Log, TEXT("[HOE] Шлюз открыт: пар %.1f с (урон %.0f/с, слепота AI %.1f с)"),
		UHoeCombatSettings::Get().VentDurationSeconds, UHoeCombatSettings::Get().VentDamagePerSecond, EnemyBlindSeconds);
	if (GEngine)
	{
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 141, 1.5f, FColor::White, TEXT("Пар!"));
	}

	GetWorldTimerManager().SetTimer(OpenTimerHandle, this, &AHoeSteamVent::CloseVent, UHoeCombatSettings::Get().VentDurationSeconds, false);
	GetWorldTimerManager().SetTimer(SteamTickTimerHandle, this, &AHoeSteamVent::SteamTick, SteamTickInterval, true);
}

void AHoeSteamVent::CloseVent()
{
	bVentOpen = false;
	MulticastSteam(false);
	GetWorldTimerManager().ClearTimer(SteamTickTimerHandle);
	UE_LOG(LogHoeVent, Log, TEXT("[HOE] Шлюз закрыт"));
}

void AHoeSteamVent::SteamTick()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const FVector Base = GetActorLocation();
	const float ColumnTop = 300.0f;
	const float DamagePerTick = S.VentDamagePerSecond * SteamTickInterval;

#if ENABLE_DRAW_DEBUG
	DrawDebugCylinder(World, Base, Base + FVector(0.0f, 0.0f, ColumnTop), S.VentRadiusCm, 12, FColor::White, false, SteamTickInterval + 0.1f, 0, 2.0f);
#endif

	// Столб пара: свип сферой от основания к вершине.
	TArray<FHitResult> Hits;
	FCollisionQueryParams Params(TEXT("HoeVentSteam"), false, this);
	if (World->SweepMultiByChannel(Hits, Base, Base + FVector(0.0f, 0.0f, ColumnTop), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(S.VentRadiusCm), Params))
	{
		for (const FHitResult& Hit : Hits)
		{
			AActor* HitActor = Hit.GetActor();
			if (!HitActor)
			{
				continue;
			}

			// Урон игроку (через боевую компоненту — уважает i-frames).
			if (UHoeCombatComponent* Combat = HitActor->FindComponentByClass<UHoeCombatComponent>())
			{
				Combat->NotifyIncomingHit(FVector::UpVector, DamagePerTick);
			}

			// «Слепота» AI: пауза цикла атак врагов в паре.
			if (AHoeWalkerEnemy* Enemy = Cast<AHoeWalkerEnemy>(HitActor))
			{
				Enemy->SetAttacksPaused(EnemyBlindSeconds);
			}
			else if (!HitActor->FindComponentByClass<UHoeCombatComponent>())
			{
				HitActor->TakeDamage(DamagePerTick, FDamageEvent(), nullptr, this);
			}
		}
	}
}
