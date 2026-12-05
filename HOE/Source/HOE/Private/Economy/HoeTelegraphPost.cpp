#include "Economy/HoeTelegraphPost.h"
#include "Character/HoeCharacter.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeTelegraphPost::AHoeTelegraphPost()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("TelegraphPost");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	DeskMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DeskMesh"));
	DeskMesh->SetupAttachment(RootComponent);
	DeskMesh->SetMobility(EComponentMobility::Movable);
	DeskMesh->SetRelativeScale3D(FVector(0.65f, 0.90f, 0.95f));
	DeskMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	DeskMesh->SetCollisionObjectType(ECC_WorldDynamic);
	DeskMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	DeskMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	PoleMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PoleMesh"));
	PoleMesh->SetupAttachment(RootComponent);
	PoleMesh->SetMobility(EComponentMobility::Movable);
	PoleMesh->SetRelativeLocation(FVector(-25.0f, 0.0f, 115.0f));
	PoleMesh->SetRelativeScale3D(FVector(0.16f, 0.16f, 2.60f));
	PoleMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	CrossbarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CrossbarMesh"));
	CrossbarMesh->SetupAttachment(RootComponent);
	CrossbarMesh->SetMobility(EComponentMobility::Movable);
	CrossbarMesh->SetRelativeLocation(FVector(-25.0f, 0.0f, 225.0f));
	CrossbarMesh->SetRelativeScale3D(FVector(0.12f, 1.35f, 0.12f));
	CrossbarMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		DeskMesh->SetStaticMesh(CubeMesh.Object);
		PoleMesh->SetStaticMesh(CubeMesh.Object);
		CrossbarMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeTelegraphPost::Interact(APawn* Interactor)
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
		? Manager->TrySendRailParcel(Interactor, Feedback)
		: Manager->TryClaimPlayerMail(Interactor, Feedback);

	const FColor MsgColor = bSuccess ? FColor::Cyan : FColor::Orange;
	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Interactor))
	{
		HoeChar->ClientNotifyEconomyMessage(Feedback, MsgColor);
	}
	else if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(170, 4.5f, MsgColor, Feedback);
	}
}
