#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeTrainCar::AHoeTrainCar()
{
	// NB: bCanEverTick = true обязателен — MovementBaseUtility::AddTickDependency цепляет CMC к тику владельца базы!
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicateMovement(false);

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* MeshAsset = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;

	auto CreateCarMesh = [this, MeshAsset](const TCHAR* Name, const FVector& Loc, const FVector& Scale, bool bBlocking) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetRelativeLocation(Loc);
		Comp->SetRelativeScale3D(Scale);
		if (MeshAsset)
		{
			Comp->SetStaticMesh(MeshAsset);
		}
		if (bBlocking)
		{
			Comp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			Comp->SetCollisionObjectType(ECC_WorldStatic);
			Comp->SetCollisionResponseToAllChannels(ECR_Block);
			Comp->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		}
		else
		{
			Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		return Comp;
	};

	// Пол вагона 8.0 x 3.2 м: верх ровно на +36 см.
	FloorMesh = CreateCarMesh(TEXT("FloorMesh"), FVector(0.0f, 0.0f, 24.0f), FVector(8.0f, 3.2f, 0.24f), true);

	// Переходная площадка-суфле строго в зазоре 120 см (-519..-401 см) без компланарного нахлёста с FloorMesh.
	GangwayMesh = CreateCarMesh(TEXT("GangwayMesh"), FVector(-460.0f, 0.0f, 24.0f), FVector(1.18f, 1.60f, 0.24f), true);

	// Путейский скотосбрасыватель в носу головного вагона (визуал; физический снос ведёт SweepAndClearTrackObstacles).
	CowcatcherMesh = CreateCarMesh(TEXT("CowcatcherMesh"), FVector(435.0f, 0.0f, 38.0f), FVector(0.70f, 3.20f, 0.52f), false);

	// Глухой дальний борт (+Y), вдоль которого стоят интерактивы вагона.
	FarWallMesh = CreateCarMesh(TEXT("FarWallMesh"), FVector(0.0f, 152.0f, 101.0f), FVector(8.0f, 0.16f, 1.30f), true);

	// Перронный борт (-Y) с широким центральным дверным проёмом 3.2 м (-160..+160 см).
	DoorFrontWallMesh = CreateCarMesh(TEXT("DoorFrontWallMesh"), FVector(280.0f, -152.0f, 101.0f), FVector(2.4f, 0.16f, 1.30f), true);
	DoorRearWallMesh = CreateCarMesh(TEXT("DoorRearWallMesh"), FVector(-280.0f, -152.0f, 101.0f), FVector(2.4f, 0.16f, 1.30f), true);

	// Торцевые поручни носа (Вагон 0) и хвоста (Вагон 2).
	FrontGuardMesh = CreateCarMesh(TEXT("FrontGuardMesh"), FVector(392.0f, 0.0f, 96.0f), FVector(0.16f, 3.2f, 1.20f), true);
	RearGuardMesh = CreateCarMesh(TEXT("RearGuardMesh"), FVector(-392.0f, 0.0f, 96.0f), FVector(0.16f, 3.2f, 1.20f), true);

	// Крыша и 4 угловые стойки (NoCollision — обзор 3PP камеры не перекрывается).
	RoofMesh = CreateCarMesh(TEXT("RoofMesh"), FVector(0.0f, 0.0f, 310.0f), FVector(8.0f, 3.2f, 0.14f), false);
	PostFL = CreateCarMesh(TEXT("PostFL"), FVector(380.0f, -148.0f, 173.0f), FVector(0.14f, 0.14f, 2.74f), false);
	PostFR = CreateCarMesh(TEXT("PostFR"), FVector(380.0f, 148.0f, 173.0f), FVector(0.14f, 0.14f, 2.74f), false);
	PostRL = CreateCarMesh(TEXT("PostRL"), FVector(-380.0f, -148.0f, 173.0f), FVector(0.14f, 0.14f, 2.74f), false);
	PostRR = CreateCarMesh(TEXT("PostRR"), FVector(-380.0f, 148.0f, 173.0f), FVector(0.14f, 0.14f, 2.74f), false);
}

void AHoeTrainCar::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeTrainCar, CarRoleIndex);
	DOREPLIFETIME(AHoeTrainCar, OwningSegment);
}

void AHoeTrainCar::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
}

void AHoeTrainCar::InitCarRole(int32 InRoleIndex)
{
	CarRoleIndex = FMath::Clamp(InRoleIndex, 0, 2);
	ApplyCarRoleConfig();
}

void AHoeTrainCar::SetOwningSegment(AHoeTrainSegment* InSegment)
{
	OwningSegment = InSegment;
	RefreshTickDependency();
}

void AHoeTrainCar::MoveCarAlongTrack(const FVector& WorldLoc, const FRotator& WorldRot, const FVector& WorldVelocity)
{
	if (RootComponent)
	{
		RootComponent->ComponentVelocity = WorldVelocity;
	}
	if (FloorMesh)
	{
		FloorMesh->ComponentVelocity = WorldVelocity;
	}
	if (GangwayMesh)
	{
		GangwayMesh->ComponentVelocity = WorldVelocity;
	}

	SetActorLocationAndRotation(WorldLoc, WorldRot, false, nullptr, ETeleportType::None);
}

void AHoeTrainCar::BeginPlay()
{
	Super::BeginPlay();
	ApplyCarRoleConfig();
	RefreshTickDependency();
}

void AHoeTrainCar::OnRep_CarRoleIndex()
{
	ApplyCarRoleConfig();
}

void AHoeTrainCar::OnRep_OwningSegment()
{
	RefreshTickDependency();
}

void AHoeTrainCar::RefreshTickDependency()
{
	if (OwningSegment)
	{
		// Цепочка тиков: AHoeTrainSegment -> AHoeTrainCar -> UCharacterMovementComponent.
		AddTickPrerequisiteActor(OwningSegment);
	}
}

void AHoeTrainCar::ApplyCarRoleConfig()
{
	auto SetPartActive = [](UStaticMeshComponent* Comp, bool bEnable, bool bHasCollision)
	{
		if (!Comp)
		{
			return;
		}
		Comp->SetVisibility(bEnable);
		Comp->SetCollisionEnabled((bEnable && bHasCollision) ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	};

	SetPartActive(FrontGuardMesh, CarRoleIndex == 0, true);
	SetPartActive(CowcatcherMesh, CarRoleIndex == 0, false);
	SetPartActive(RearGuardMesh, CarRoleIndex == 2, true);
	SetPartActive(GangwayMesh, CarRoleIndex < 2, true);
}
