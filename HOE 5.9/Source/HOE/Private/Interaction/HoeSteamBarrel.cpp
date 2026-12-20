#include "Interaction/HoeSteamBarrel.h"
#include "Character/HoeCharacter.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Components/HoeCombatComponent.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "UObject/ConstructorHelpers.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeBarrel, Log, All);

AHoeSteamBarrel::AHoeSteamBarrel()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("SteamBarrel");

	// Сеть (спринт 4): интерактивы реплицируются с сервера.
	bReplicates = true;

	BlastSphere = CreateDefaultSubobject<USphereComponent>(TEXT("BlastSphere"));
	BlastSphere->InitSphereRadius(40.0f);
	BlastSphere->SetCollisionObjectType(ECC_WorldDynamic);
	BlastSphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	RootComponent = BlastSphere;

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(BlastSphere);
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetRelativeScale3D(FVector(0.8f, 0.8f, 1.2f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
	}
}

bool AHoeSteamBarrel::CanInteract(const APawn* Interactor) const
{
	return Super::CanInteract(Interactor) && !bExploded;
}

void AHoeSteamBarrel::OnWeaponHit(APawn* InstigatorPawn)
{
	UE_LOG(LogHoeBarrel, Log, TEXT("[HOE] Бочка сбита ударом: %s"), *GetNameSafe(InstigatorPawn));
	Explode(InstigatorPawn);
}

void AHoeSteamBarrel::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	Explode(Interactor);
}

void AHoeSteamBarrel::Explode(APawn* TriggerPawn)
{
	if (bExploded)
	{
		return;
	}
	bExploded = true;

	UWorld* World = GetWorld();
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const FVector Center = GetActorLocation();

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::SteamBurst,
		Center,
		1.25f,
		EHoeTactileImpulse::ResonanceTremor,
		S.BarrelExplodeRadiusCm * 1.4f);

	UE_LOG(LogHoeBarrel, Log, TEXT("[HOE] ВЗРЫВ бочки %s (радиус %.0f см, %.0f урона)"), *GetName(), S.BarrelExplodeRadiusCm, S.BarrelDamage);
#if ENABLE_DRAW_DEBUG
	DrawDebugSphere(World, Center, S.BarrelExplodeRadiusCm, 16, FColor::Orange, false, 1.5f, 0, 4.0f);
#endif
	if (GEngine)
	{
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 140, 1.5f, FColor::Orange, TEXT("ВЗРЫВ!"));
	}

	// Урон и отброс всем пешкам в радиусе.
	TArray<FHitResult> Hits;
	FCollisionQueryParams Params(TEXT("HoeBarrelBlast"), false, this);
	if (World->SweepMultiByChannel(Hits, Center, Center, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(S.BarrelExplodeRadiusCm), Params))
	{
		for (const FHitResult& Hit : Hits)
		{
			AActor* HitActor = Hit.GetActor();
			if (!HitActor)
			{
				continue;
			}

			const FVector Direction = (HitActor->GetActorLocation() - Center).GetSafeNormal2D();
			if (UHoeCombatComponent* Combat = HitActor->FindComponentByClass<UHoeCombatComponent>())
			{
				Combat->NotifyIncomingHit(-Direction, S.BarrelDamage);
			}
			else
			{
				HitActor->TakeDamage(S.BarrelDamage, FDamageEvent(), nullptr, TriggerPawn);
			}

			if (ACharacter* Character = Cast<ACharacter>(HitActor))
			{
				Character->LaunchCharacter(Direction * 500.0f + FVector(0.0f, 0.0f, 200.0f), true, false);
			}
		}
	}

	// Цепные взрывы соседних бочек.
	TArray<FHitResult> BarrelHits;
	FCollisionQueryParams BarrelParams(TEXT("HoeBarrelChain"), false, this);
	if (World->SweepMultiByChannel(BarrelHits, Center, Center, FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeSphere(S.BarrelExplodeRadiusCm + 50.0f), BarrelParams))
	{
		for (const FHitResult& Hit : BarrelHits)
		{
			AHoeSteamBarrel* Other = Cast<AHoeSteamBarrel>(Hit.GetActor());
			if (Other && Other != this && !Other->bExploded)
			{
				Other->GetWorldTimerManager().SetTimer(Other->ChainTimerHandle, Other, &AHoeSteamBarrel::ExplodeChainDelayed, S.BarrelChainDelaySeconds, false);
			}
			else if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(Hit.GetActor()))
			{
				Barricade->TakeDamage(S.BarrelDamage, FDamageEvent(), nullptr, this);
			}
		}
	}

	// Убраться из реестра до уничтожения.
	bActive = false;
	SetLifeSpan(0.2f);
}

void AHoeSteamBarrel::ExplodeChainDelayed()
{
	Detonate();
}

void AHoeSteamBarrel::Detonate()
{
	Explode(nullptr);
}
