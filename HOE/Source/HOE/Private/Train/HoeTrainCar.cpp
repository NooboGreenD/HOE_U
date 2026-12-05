#include "Train/HoeTrainCar.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeTrainCar::AHoeTrainCar()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	// Трансформ вагона плавно обновляется по сплайну в AHoeTrainSegment::Tick (без 20 Гц рывков ReplicatedMovement).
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

	// Пол вагона 8.0 x 3.2 м: верх ровно на +36 см (вровень с перроном «Бор-Пассаж»).
	FloorMesh = CreateCarMesh(TEXT("FloorMesh"), FVector(0.0f, 0.0f, 24.0f), FVector(8.0f, 3.2f, 0.24f), true);

	// Переходная площадка-суфле к следующему вагону сзади (1.4 x 1.6 м, верх на +36 см).
	GangwayMesh = CreateCarMesh(TEXT("GangwayMesh"), FVector(-460.0f, 0.0f, 26.0f), FVector(1.4f, 1.6f, 0.20f), true);

	// Глухой дальний борт (+Y), вдоль которого стоят интерактивы вагона.
	FarWallMesh = CreateCarMesh(TEXT("FarWallMesh"), FVector(0.0f, 152.0f, 101.0f), FVector(8.0f, 0.16f, 1.30f), true);

	// Перронный борт (-Y) с широким центральным дверным проёмом 3.2 м (-160..+160 см).
	DoorFrontWallMesh = CreateCarMesh(TEXT("DoorFrontWallMesh"), FVector(280.0f, -152.0f, 101.0f), FVector(2.4f, 0.16f, 1.30f), true);
	DoorRearWallMesh = CreateCarMesh(TEXT("DoorRearWallMesh"), FVector(-280.0f, -152.0f, 101.0f), FVector(2.4f, 0.16f, 1.30f), true);

	// Торцевые поручни носа (только Вагон 0) и хвоста (только Вагон 2) — между вагонами сквозной проход!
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
}

void AHoeTrainCar::InitCarRole(int32 InRoleIndex)
{
	CarRoleIndex = FMath::Clamp(InRoleIndex, 0, 2);
	ApplyCarRoleConfig();
}

void AHoeTrainCar::BeginPlay()
{
	Super::BeginPlay();
	ApplyCarRoleConfig();
}

void AHoeTrainCar::OnRep_CarRoleIndex()
{
	ApplyCarRoleConfig();
}

void AHoeTrainCar::ApplyCarRoleConfig()
{
	auto SetPartActive = [](UStaticMeshComponent* Comp, bool bEnable)
	{
		if (!Comp)
		{
			return;
		}
		Comp->SetVisibility(bEnable);
		Comp->SetCollisionEnabled(bEnable ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	};

	// Носовой поручень только у головного вагона (0), хвостовой — только у последнего (2), переход — у 0 и 1.
	SetPartActive(FrontGuardMesh, CarRoleIndex == 0);
	SetPartActive(RearGuardMesh, CarRoleIndex == 2);
	SetPartActive(GangwayMesh, CarRoleIndex < 2);
}
