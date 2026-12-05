#include "Economy/HoeGuildChest.h"
#include "Character/HoeCharacter.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeGuildChest::AHoeGuildChest()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("GuildChest");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	ChestBaseMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ChestBaseMesh"));
	ChestBaseMesh->SetupAttachment(RootComponent);
	ChestBaseMesh->SetMobility(EComponentMobility::Movable);
	ChestBaseMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -15.0f));
	ChestBaseMesh->SetRelativeScale3D(FVector(0.90f, 1.45f, 0.65f));
	ChestBaseMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	ChestBaseMesh->SetCollisionObjectType(ECC_WorldDynamic);
	ChestBaseMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	ChestBaseMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	ChestLidMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ChestLidMesh"));
	ChestLidMesh->SetupAttachment(RootComponent);
	ChestLidMesh->SetMobility(EComponentMobility::Movable);
	ChestLidMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 26.0f));
	ChestLidMesh->SetRelativeScale3D(FVector(0.96f, 1.52f, 0.18f));
	ChestLidMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		ChestBaseMesh->SetStaticMesh(CubeMesh.Object);
		ChestLidMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeGuildChest::Interact(APawn* Interactor)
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
		? Manager->TryGuildDeposit(Interactor, Feedback)
		: Manager->TryGuildWithdraw(Interactor, Feedback);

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
