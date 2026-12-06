#include "Train/HoeStationSignal.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Train/HoeTrainSegment.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeStationSignal::AHoeStationSignal()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("StationSignal");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	PostMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PostMesh"));
	PostMesh->SetupAttachment(RootComponent);
	PostMesh->SetMobility(EComponentMobility::Movable);
	PostMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 50.0f));
	PostMesh->SetRelativeScale3D(FVector(0.22f, 0.22f, 2.20f));
	PostMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PostMesh->SetCollisionObjectType(ECC_WorldDynamic);
	PostMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	PostMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	ArmMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ArmMesh"));
	ArmMesh->SetupAttachment(RootComponent);
	ArmMesh->SetMobility(EComponentMobility::Movable);
	ArmMesh->SetRelativeLocation(FVector(0.0f, 35.0f, 145.0f));
	ArmMesh->SetRelativeScale3D(FVector(0.16f, 0.90f, 0.20f));
	ArmMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	if (CubeMesh.Succeeded())
	{
		PostMesh->SetStaticMesh(CubeMesh.Object);
		ArmMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeStationSignal::SetTrainSegment(AHoeTrainSegment* InTrain)
{
	TrainSegment = InTrain;
}

void AHoeStationSignal::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		GetWorld(),
		EHoeSoundCue::StationBell,
		GetActorLocation() + FVector(0.0f, 0.0f, 145.0f),
		1.05f);

	if (AHoeTrainSegment* Train = TrainSegment.Get())
	{
		Train->RequestDepartOrToggleStop();
	}
}
