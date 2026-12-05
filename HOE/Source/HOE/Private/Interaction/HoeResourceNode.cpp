#include "Interaction/HoeResourceNode.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Craft/HoeCraftLibrary.h"

#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeNode, Log, All);

AHoeResourceNode::AHoeResourceNode()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("ResourceNode");

	// Сеть: нода спавнится сервером.
	bReplicates = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetRelativeScale3D(FVector(0.6f, 0.6f, 0.6f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeResourceNode::OnWeaponHit(APawn* InstigatorPawn)
{
	if (!HasAuthority() || Charges <= 0)
	{
		return;
	}

	--Charges;

	if (InstigatorPawn)
	{
		if (UHoeInventoryComponent* Inventory = InstigatorPawn->FindComponentByClass<UHoeInventoryComponent>())
		{
			Inventory->AddItem(ResourceId, 1);
			UE_LOG(LogHoeNode, Log, TEXT("[HOE] Нода %s: добыто +1 (осталось зарядов %d)"), *ResourceId.ToString(), Charges);
		}
	}

	if (Charges <= 0)
	{
		bActive = false;
		SetLifeSpan(0.2f);
		UE_LOG(LogHoeNode, Log, TEXT("[HOE] Нода %s истощена"), *ResourceId.ToString());
	}
}

void AHoeResourceNode::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	OnWeaponHit(Interactor);
}
