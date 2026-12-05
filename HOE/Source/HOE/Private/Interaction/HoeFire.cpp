#include "Interaction/HoeFireCell.h"
#include "Interaction/HoeFireGrid.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SphereComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

#if ENABLE_DRAW_DEBUG
#include "DrawDebugHelpers.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogHoeFire, Log, All);

// --- AHoeFireCell -----------------------------------------------------------

AHoeFireCell::AHoeFireCell()
{
	PrimaryActorTick.bCanEverTick = false;

	// Сеть (спринт 4): клетки огня спавнит сервер, клиентам реплицируются.
	bReplicates = true;

	ZoneSphere = CreateDefaultSubobject<USphereComponent>(TEXT("ZoneSphere"));
	ZoneSphere->InitSphereRadius(120.0f);
	ZoneSphere->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RootComponent = ZoneSphere;

	FlameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FlameMesh"));
	FlameMesh->SetupAttachment(ZoneSphere);
	FlameMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	FlameMesh->SetRelativeScale3D(FVector(0.8f, 0.8f, 1.2f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereMesh.Succeeded())
	{
		FlameMesh->SetStaticMesh(SphereMesh.Object);
	}
}

void AHoeFireCell::BeginPlay()
{
	Super::BeginPlay();

	// Урон раз в секунду (5/с) и ограниченный срок жизни клетки.
	GetWorldTimerManager().SetTimer(BurnTimerHandle, this, &AHoeFireCell::BurnTick, 1.0f, true);
	SetLifeSpan(UHoeCombatSettings::Get().FireCellLifetimeSeconds);
}

void AHoeFireCell::BurnTick()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const FVector Center = GetActorLocation();

#if ENABLE_DRAW_DEBUG
	DrawDebugSphere(World, Center, S.FireCellRadiusCm, 10, FColor::Orange, false, 1.0f, 0, 2.0f);
#endif

	// Огонь игнорирует контур защиты (блок бесполезен) — прямой урон всем пешкам.
	TArray<FHitResult> Hits;
	FCollisionQueryParams Params(TEXT("HoeFireBurn"), false, this);
	if (World->SweepMultiByChannel(Hits, Center, Center, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(S.FireCellRadiusCm), Params))
	{
		for (const FHitResult& Hit : Hits)
		{
			AActor* HitActor = Hit.GetActor();
			if (HitActor)
			{
				HitActor->TakeDamage(S.FireDamagePerSecond, FDamageEvent(), nullptr, this);
			}
		}
	}
}

// --- AHoeFireGrid -----------------------------------------------------------

AHoeFireGrid::AHoeFireGrid()
{
	PrimaryActorTick.bCanEverTick = false;

	// Root обязателен для реплицируемого актора (IsNetRelevantFor).
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	bReplicates = true;
}

void AHoeFireGrid::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: распространение огня — только на сервере (клетки реплицируются).
	if (!HasAuthority())
	{
		return;
	}

	SpawnCell(GetActorLocation());
	GetWorldTimerManager().SetTimer(SpreadTimerHandle, this, &AHoeFireGrid::SpreadStep, UHoeCombatSettings::Get().FireSpreadIntervalSeconds, true);
}

void AHoeFireGrid::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(SpreadTimerHandle);
	Super::EndPlay(EndPlayReason);
}

void AHoeFireGrid::SpawnCell(const FVector& Location)
{
	if (Cells.Num() >= UHoeCombatSettings::Get().FireMaxCells)
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	AHoeFireCell* Cell = World->SpawnActor<AHoeFireCell>(Location, FRotator::ZeroRotator, Params);
	if (Cell)
	{
		Cells.Add(Cell);
		UE_LOG(LogHoeFire, Log, TEXT("[HOE] Клетка огня +%s (всего %d/%d)"), *Location.ToString(), Cells.Num(), UHoeCombatSettings::Get().FireMaxCells);
	}
}

void AHoeFireGrid::SpreadStep()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	Cells.RemoveAll([](const TWeakObjectPtr<AHoeFireCell>& Cell) { return !Cell.IsValid(); });

	if (Cells.IsEmpty() || Cells.Num() >= S.FireMaxCells)
	{
		return;
	}

	// Распространение: от случайной живой клетки в случайную из 4 сторон (клетка 2 м).
	const int32 SourceIndex = FMath::RandRange(0, Cells.Num() - 1);
	const AHoeFireCell* Source = Cells[SourceIndex].Get();
	if (!Source)
	{
		return;
	}

	static const FVector Directions[4] = {
		FVector(200.0f, 0.0f, 0.0f), FVector(-200.0f, 0.0f, 0.0f),
		FVector(0.0f, 200.0f, 0.0f), FVector(0.0f, -200.0f, 0.0f)
	};
	const FVector NewLocation = Source->GetActorLocation() + Directions[FMath::RandRange(0, 3)];
	SpawnCell(NewLocation);
}
