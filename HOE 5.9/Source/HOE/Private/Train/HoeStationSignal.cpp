#include "Train/HoeStationSignal.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTrainSegment.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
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

void AHoeStationSignal::SetStation(AHoeStationHub* InStation)
{
	Station = InStation;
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

	// Поезд подаёт домашняя станция, остальные находят его на карте.
	if (!TrainSegment.IsValid())
	{
		TActorIterator<AHoeTrainSegment> It(GetWorld());
		TrainSegment = It ? *It : nullptr;
	}
	if (AHoeTrainSegment* Train = TrainSegment.Get())
	{
		// В сети несколько станций: колокол отправляет только поезд у своего перрона, а не тормозит его за километры.
		if (AHoeRailNetwork::Find(GetWorld()) && Train->GetDockedHub() != Station.Get())
		{
			AHoeCharacter::NotifyActorToast(Interactor, 166, 4.0f, FColor::Silver, TEXT("Вечный Состав сейчас не у этого перрона"));
			return;
		}
		Train->RequestDepartOrToggleStop();
	}
}
