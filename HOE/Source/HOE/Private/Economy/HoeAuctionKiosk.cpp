#include "Economy/HoeAuctionKiosk.h"
#include "Character/HoeCharacter.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeAuctionKiosk::AHoeAuctionKiosk()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("AuctionKiosk");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	CounterMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CounterMesh"));
	CounterMesh->SetupAttachment(RootComponent);
	CounterMesh->SetMobility(EComponentMobility::Movable);
	CounterMesh->SetRelativeScale3D(FVector(0.75f, 1.30f, 0.95f));
	CounterMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	CounterMesh->SetCollisionObjectType(ECC_WorldDynamic);
	CounterMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	CounterMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	BoardMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoardMesh"));
	BoardMesh->SetupAttachment(RootComponent);
	BoardMesh->SetMobility(EComponentMobility::Movable);
	BoardMesh->SetRelativeLocation(FVector(-25.0f, 0.0f, 105.0f));
	BoardMesh->SetRelativeScale3D(FVector(0.14f, 1.50f, 1.10f));
	BoardMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		CounterMesh->SetStaticMesh(CubeMesh.Object);
		BoardMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeAuctionKiosk::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	AHoeRegionEconomyManager* Manager = AHoeRegionEconomyManager::GetOrSpawn(GetWorld());
	UHoeSocialEconomyComponent* Econ = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (!Manager || !Econ)
	{
		return;
	}

	FString Feedback;
	const bool bSuccess = (Econ->GetOpMode() == EHoeEconomyOpMode::Contribute)
		? Manager->TryListPlayerItem(Interactor, Feedback)
		: Manager->TryBuyOrReclaimLot(Interactor, Feedback);

	const FColor MsgColor = bSuccess ? FColor::Green : FColor::Orange;
	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Interactor))
	{
		HoeChar->ClientNotifyEconomyMessage(Feedback, MsgColor);
	}
	else if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(170, 4.5f, MsgColor, Feedback);
	}
}
