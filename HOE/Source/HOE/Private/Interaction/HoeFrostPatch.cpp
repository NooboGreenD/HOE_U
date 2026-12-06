#include "Interaction/HoeFrostPatch.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeFireCell.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AHoeFrostPatch::AHoeFrostPatch()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));

	FrostDiscMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrostDiscMesh"));
	FrostDiscMesh->SetupAttachment(RootComponent);
	FrostDiscMesh->SetMobility(EComponentMobility::Movable);
	FrostDiscMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FrostDiscMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 4.0f));
	FrostDiscMesh->SetRelativeScale3D(FVector(6.2f, 6.2f, 0.06f));
	if (CylinderMesh.Succeeded())
	{
		FrostDiscMesh->SetStaticMesh(CylinderMesh.Object);
	}

	FrostSpireMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrostSpireMesh"));
	FrostSpireMesh->SetupAttachment(RootComponent);
	FrostSpireMesh->SetMobility(EComponentMobility::Movable);
	FrostSpireMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FrostSpireMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 38.0f));
	FrostSpireMesh->SetRelativeRotation(FRotator(8.0f, 20.0f, -6.0f));
	FrostSpireMesh->SetRelativeScale3D(FVector(0.55f, 0.55f, 0.78f));
	if (ConeMesh.Succeeded())
	{
		FrostSpireMesh->SetStaticMesh(ConeMesh.Object);
	}
}

void AHoeFrostPatch::BeginPlay()
{
	Super::BeginPlay();

	FHoePaletteHelper::ApplyCustomColor(FrostDiscMesh, FLinearColor(0.18f, 0.68f, 0.88f, 1.0f), 0.16f);
	FHoePaletteHelper::ApplySwatch(FrostSpireMesh, EHoePaletteSwatch::ColdVeinPulse);

	if (HasAuthority())
	{
		SetLifeSpan(8.0f);
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			GetWorld(),
			EHoeSoundCue::SteamBurst,
			GetActorLocation(),
			0.9f,
			EHoeTactileImpulse::ResonanceTremor,
			420.0f);

		FrostPulseTick();
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(FrostTimerHandle, this, &AHoeFrostPatch::FrostPulseTick, 0.40f, true);
		}
	}
}

void AHoeFrostPatch::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(FrostTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeFrostPatch::FrostPulseTick()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority())
	{
		return;
	}

	const FVector Origin = GetActorLocation();
	const float RadSq = FMath::Square(RadiusCm);

	// 1. Системное гашение клеток огня (docs/04 §3.3: Стынь гасит пламя).
	TArray<AHoeFireCell*> ExtinguishedCells;
	for (TActorIterator<AHoeFireCell> It(World); It; ++It)
	{
		AHoeFireCell* Cell = *It;
		if (Cell && FVector::DistSquared2D(Cell->GetActorLocation(), Origin) <= FMath::Square(RadiusCm + 60.0f))
		{
			ExtinguishedCells.Add(Cell);
		}
	}
	for (AHoeFireCell* Cell : ExtinguishedCells)
	{
		Cell->Destroy();
	}

	// 2. Сковывание врагов/зверей и ускоренное охлаждение контуров резонаторов.
	TArray<FHitResult> PawnHits;
	FCollisionQueryParams Params(TEXT("HoeFrostPulse"), false, this);
	if (World->SweepMultiByChannel(
			PawnHits,
			Origin,
			Origin + FVector(0.0f, 0.0f, 140.0f),
			FQuat::Identity,
			ECC_Pawn,
			FCollisionShape::MakeSphere(RadiusCm),
			Params))
	{
		for (const FHitResult& Hit : PawnHits)
		{
			AActor* HitActor = Hit.GetActor();
			if (!HitActor || FVector::DistSquared2D(HitActor->GetActorLocation(), Origin) > RadSq)
			{
				continue;
			}

			if (AHoeWalkerEnemy* Enemy = Cast<AHoeWalkerEnemy>(HitActor))
			{
				// 2.2 с паузы также гасит споровую ярость AHoeMycoBearEnemy.
				Enemy->SetAttacksPaused(2.2f);
			}
			else if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(HitActor))
			{
				if (UHoeResonanceToolComponent* Tools = HoeChar->FindComponentByClass<UHoeResonanceToolComponent>())
				{
					Tools->VentHeat(6.5f);
				}
			}
		}
	}
}
