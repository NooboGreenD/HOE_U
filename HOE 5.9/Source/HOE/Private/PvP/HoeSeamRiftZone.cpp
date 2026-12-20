#include "PvP/HoeSeamRiftZone.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeTaintComponent.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AHoeSeamRiftZone::AHoeSeamRiftZone()
{
	ZoneName = TEXT("SeamRift");
	ZoneRadiusCm = 1100.0f;
	SecurityRule = EHoeZoneSecurityRule::SeamFullLoot;
	bAlwaysRelevant = true;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	RiftRingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RiftRingMesh"));
	RiftRingMesh->SetupAttachment(RootComponent);
	RiftRingMesh->SetMobility(EComponentMobility::Movable);
	RiftRingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RiftRingMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 3.0f));
	RiftRingMesh->SetRelativeScale3D(FVector(21.5f, 21.5f, 0.04f));
	if (CylinderMesh.Succeeded())
	{
		RiftRingMesh->SetStaticMesh(CylinderMesh.Object);
	}

	MonolithAMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MonolithAMesh"));
	MonolithAMesh->SetupAttachment(RootComponent);
	MonolithAMesh->SetMobility(EComponentMobility::Movable);
	MonolithAMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MonolithAMesh->SetRelativeLocation(FVector(360.0f, -260.0f, 180.0f));
	MonolithAMesh->SetRelativeRotation(FRotator(12.0f, 25.0f, -8.0f));
	MonolithAMesh->SetRelativeScale3D(FVector(0.65f, 0.45f, 4.2f));
	if (CubeMesh.Succeeded())
	{
		MonolithAMesh->SetStaticMesh(CubeMesh.Object);
	}

	MonolithBMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("MonolithBMesh"));
	MonolithBMesh->SetupAttachment(RootComponent);
	MonolithBMesh->SetMobility(EComponentMobility::Movable);
	MonolithBMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MonolithBMesh->SetRelativeLocation(FVector(-340.0f, 290.0f, 165.0f));
	MonolithBMesh->SetRelativeRotation(FRotator(-10.0f, -40.0f, 9.0f));
	MonolithBMesh->SetRelativeScale3D(FVector(0.60f, 0.42f, 3.8f));
	if (CubeMesh.Succeeded())
	{
		MonolithBMesh->SetStaticMesh(CubeMesh.Object);
	}

	CoreVeinSpireMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoreVeinSpireMesh"));
	CoreVeinSpireMesh->SetupAttachment(RootComponent);
	CoreVeinSpireMesh->SetMobility(EComponentMobility::Movable);
	CoreVeinSpireMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CoreVeinSpireMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 130.0f));
	CoreVeinSpireMesh->SetRelativeScale3D(FVector(1.25f, 1.25f, 2.7f));
	if (ConeMesh.Succeeded())
	{
		CoreVeinSpireMesh->SetStaticMesh(ConeMesh.Object);
	}
}

void AHoeSeamRiftZone::BeginPlay()
{
	Super::BeginPlay();

	// Скрываем сплошную грейбокс-сферу базовой зоны, оставляя чёткий наземный контур Шва и обелиски Ковчега.
	if (VisualMesh)
	{
		VisualMesh->SetVisibility(false);
	}

	FHoePaletteHelper::ApplyCustomColor(RiftRingMesh, FLinearColor(0.22f, 0.04f, 0.34f, 1.0f), 0.28f);
	FHoePaletteHelper::ApplySwatch(MonolithAMesh, EHoePaletteSwatch::ShrineBlackMetal);
	FHoePaletteHelper::ApplySwatch(MonolithBMesh, EHoePaletteSwatch::ShrineBlackMetal);
	FHoePaletteHelper::ApplySwatch(CoreVeinSpireMesh, EHoePaletteSwatch::ColdVeinPulse);

	if (HasAuthority())
	{
		if (UWorld* World = GetWorld())
		{
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
			SpawnParams.ObjectFlags |= RF_Transient;

			const FVector Base = GetActorLocation();
			World->SpawnActor<AHoeResourceNodeVein>(Base + FVector(210.0f, 160.0f, 35.0f), FRotator::ZeroRotator, SpawnParams);
			World->SpawnActor<AHoeResourceNodeVein>(Base + FVector(-220.0f, -150.0f, 35.0f), FRotator::ZeroRotator, SpawnParams);

			World->GetTimerManager().SetTimer(SeamPulseTimerHandle, this, &AHoeSeamRiftZone::SeamPulseTick, 8.0f, true);
		}
	}
}

void AHoeSeamRiftZone::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(SeamPulseTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeSeamRiftZone::SeamPulseTick()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority())
	{
		return;
	}

	const FVector Center = GetActorLocation();
	const double RadSq = FMath::Square(static_cast<double>(ZoneRadiusCm));

	for (TActorIterator<AHoeCharacter> It(World); It; ++It)
	{
		AHoeCharacter* Char = *It;
		if (Char && FVector::DistSquared2D(Char->GetActorLocation(), Center) <= RadSq)
		{
			if (UHoeTaintComponent* Taint = Char->FindComponentByClass<UHoeTaintComponent>())
			{
				Taint->AddTaint(1);
			}
		}
	}
}
