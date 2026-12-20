#include "Enemy/HoeEnemySpawnPoint.h"
#include "Components/HoeHealthComponent.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Settings/HoeCombatSettings.h"
#include "Weather/HoeWeatherDirector.h"

#include "CollisionQueryParams.h"
#include "Components/ArrowComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeSpawnPoint, Log, All);

AHoeEnemySpawnPoint::AHoeEnemySpawnPoint()
{
	PrimaryActorTick.bCanEverTick = false;
	// Клиентам точка не нужна: реплицируются сами враги.
	bReplicates = false;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	Arrow = CreateDefaultSubobject<UArrowComponent>(TEXT("Arrow"));
	Arrow->SetupAttachment(RootComponent);
	Arrow->SetRelativeLocation(FVector(0.0f, 0.0f, 60.0f));
	Arrow->ArrowColor = FColor(230, 60, 40);
	Arrow->bIsScreenSizeScaled = true;

	RadiusPreview = CreateDefaultSubobject<USphereComponent>(TEXT("RadiusPreview"));
	RadiusPreview->SetupAttachment(RootComponent);
	RadiusPreview->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RadiusPreview->SetCanEverAffectNavigation(false);
	RadiusPreview->SetHiddenInGame(true);
	RadiusPreview->InitSphereRadius(SpawnRadiusCm);

	EnemyClass = AHoeWalkerEnemy::StaticClass();
}

#if WITH_EDITOR
void AHoeEnemySpawnPoint::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	const bool bEnemies = (Kind == EHoeSpawnPointKind::Enemies);
	RadiusPreview->SetSphereRadius(bEnemies ? FMath::Max(SpawnRadiusCm, 40.0f) : 300.0f);
	RadiusPreview->ShapeColor = bEnemies ? FColor(230, 60, 40) : FColor(40, 210, 220);
	Arrow->SetArrowColor(RadiusPreview->ShapeColor);
}
#endif

void AHoeEnemySpawnPoint::BeginPlay()
{
	Super::BeginPlay();

	if (GetNetMode() == NM_Client || Kind != EHoeSpawnPointKind::Enemies)
	{
		return;
	}

	Slots.SetNum(FMath::Max(1, MaxAlive));
	GetWorldTimerManager().SetTimer(SpawnTimerHandle, this, &AHoeEnemySpawnPoint::TickSpawn, 1.0f, true, FMath::FRandRange(0.2f, 1.0f));
}

void AHoeEnemySpawnPoint::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(SpawnTimerHandle);
	Super::EndPlay(EndPlayReason);
}

int32 AHoeEnemySpawnPoint::GetAliveCount() const
{
	int32 Alive = 0;
	for (const FSlot& Slot : Slots)
	{
		const AHoeDummyEnemy* Enemy = Slot.Enemy.Get();
		Alive += (Enemy && Enemy->Health && Enemy->Health->IsAlive()) ? 1 : 0;
	}
	return Alive;
}

void AHoeEnemySpawnPoint::TickSpawn()
{
	const double Now = GetWorld()->GetTimeSeconds();

	// Освободить места погибших.
	for (FSlot& Slot : Slots)
	{
		if (Slot.bOccupied && !Slot.Enemy.IsValid())
		{
			Slot.bOccupied = false;
			Slot.ReadyTime = (RespawnSeconds > 0.0f) ? Now + RespawnSeconds : TNumericLimits<double>::Max();
		}
	}

	FSlot* FreeSlot = Slots.FindByPredicate([Now](const FSlot& Slot) { return !Slot.bOccupied && Now >= Slot.ReadyTime; });
	if (!FreeSlot || !bSpawnEnabled || !IsActiveInCurrentPhase() || IsPlayerTooClose())
	{
		return;
	}

	// По одному за тик: группа собирается за несколько секунд.
	if (AHoeDummyEnemy* Enemy = SpawnOne())
	{
		FreeSlot->Enemy = Enemy;
		FreeSlot->bOccupied = true;
		UE_LOG(LogHoeSpawnPoint, Log, TEXT("[HOE] Точка %s: вышел %s (%d/%d)"), *GetName(), *Enemy->GetName(), GetAliveCount(), Slots.Num());
	}
}

bool AHoeEnemySpawnPoint::IsActiveInCurrentPhase()
{
	if (!Director.IsValid())
	{
		Director = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(this, AHoeWeatherDirector::StaticClass()));
	}

	const EHoeResonanceState Phase = Director.IsValid() ? Director->GetStateAt(GetActorLocation()) : EHoeResonanceState::Calm;
	switch (Phase)
	{
		case EHoeResonanceState::Alarm:
			// bSpawnEnemyOnAlarm = false выключает подкрепления Тревоги, но не постоянных обитателей.
			return bActiveInAlarm && (bActiveInCalm || UHoeCombatSettings::Get().bSpawnEnemyOnAlarm);
		case EHoeResonanceState::Manifest:
			return bActiveInManifest;
		default:
			return bActiveInCalm;
	}
}

bool AHoeEnemySpawnPoint::IsPlayerTooClose() const
{
	const UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}

	const float MinDistSq = FMath::Square(MinPlayerDistanceCm);
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		const APlayerController* PC = It->Get();
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		if (!Pawn)
		{
			continue;
		}
		const UHoeHealthComponent* PawnHealth = Pawn->FindComponentByClass<UHoeHealthComponent>();
		if ((!PawnHealth || PawnHealth->IsAlive()) && FVector::DistSquared2D(Pawn->GetActorLocation(), GetActorLocation()) < MinDistSq)
		{
			return true;
		}
	}
	return false;
}

FVector AHoeEnemySpawnPoint::GetGroundLocation(const FVector& Offset) const
{
	const FVector Desired = GetActorLocation() + FVector(Offset.X, Offset.Y, 0.0f);
	FHitResult Hit;
	const FCollisionQueryParams Params(TEXT("HoeSpawnPointGround"), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Desired + FVector(0.0f, 0.0f, 250.0f), Desired - FVector(0.0f, 0.0f, 1200.0f), ECC_WorldStatic, Params))
	{
		return Hit.ImpactPoint;
	}
	return Desired;
}

AHoeDummyEnemy* AHoeEnemySpawnPoint::SpawnOne()
{
	if (!EnemyClass)
	{
		return nullptr;
	}

	const float Angle = FMath::FRandRange(0.0f, UE_TWO_PI);
	const float Radius = SpawnRadiusCm * FMath::Sqrt(FMath::FRand());
	const AHoeDummyEnemy* Defaults = EnemyClass->GetDefaultObject<AHoeDummyEnemy>();
	const float HalfHeight = Defaults->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();

	FVector Location = GetGroundLocation(FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0f) * Radius);
	// Ближайшее место навмеша: не в стволе и не за забором.
	if (const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()))
	{
		FNavLocation NavLocation;
		if (Nav->ProjectPointToNavigation(Location, NavLocation, FVector(250.0f, 250.0f, 200.0f)))
		{
			Location = NavLocation.Location;
		}
	}
	Location.Z += HalfHeight + 2.0f;

	FActorSpawnParameters Params;
	// Место занято — попробуем другое в следующий тик, а не выталкиваем врага в стену.
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
	Params.ObjectFlags |= RF_Transient;
	return GetWorld()->SpawnActor<AHoeDummyEnemy>(EnemyClass, Location, FRotator(0.0f, GetActorRotation().Yaw, 0.0f), Params);
}

bool AHoeEnemySpawnPoint::HasAny(const UWorld* World, EHoeSpawnPointKind InKind)
{
	for (TActorIterator<AHoeEnemySpawnPoint> It(World); It; ++It)
	{
		if (It->Kind == InKind && It->bSpawnEnabled)
		{
			return true;
		}
	}
	return false;
}

AHoeEnemySpawnPoint* AHoeEnemySpawnPoint::PickFree(const UWorld* World, EHoeSpawnPointKind InKind)
{
	TArray<AHoeEnemySpawnPoint*> Free;
	for (TActorIterator<AHoeEnemySpawnPoint> It(World); It; ++It)
	{
		if (It->Kind == InKind && It->bSpawnEnabled && !It->IsPlayerTooClose())
		{
			Free.Add(*It);
		}
	}
	return Free.IsEmpty() ? nullptr : Free[FMath::RandHelper(Free.Num())];
}

AHoeEnemySpawnPoint* AHoeEnemySpawnPoint::FindNearestFree(const UWorld* World, EHoeSpawnPointKind InKind, const FVector& From)
{
	AHoeEnemySpawnPoint* Best = nullptr;
	double BestDistSq = TNumericLimits<double>::Max();
	for (TActorIterator<AHoeEnemySpawnPoint> It(World); It; ++It)
	{
		const double DistSq = FVector::DistSquared2D(It->GetActorLocation(), From);
		if (It->Kind == InKind && It->bSpawnEnabled && DistSq < BestDistSq && !It->IsPlayerTooClose())
		{
			Best = *It;
			BestDistSq = DistSq;
		}
	}
	return Best;
}
