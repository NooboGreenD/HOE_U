#include "Interaction/HoeResourceNode.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Craft/HoeCraftLibrary.h"

#include "Engine/Engine.h"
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
	// NB: коллизия обязательна — свипа оружия бьёт по ECC_WorldDynamic (как у бочки);
	// без неё удары по ноде не ловятся вовсе.
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BodyMesh->SetCollisionObjectType(ECC_WorldDynamic);
	BodyMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	BodyMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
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

			// Фидбек на экран (в PIE виден сразу; в сети — серверное окно).
			if (GEngine)
			{
				GEngine->AddOnScreenDebugMessage(154, 1.5f, FColor::Green,
					FString::Printf(TEXT("Добыто: %s +1 (осталось %d)"), *GetResourceDisplayName(), Charges));
			}
		}
	}

	if (Charges <= 0)
	{
		bActive = false;
		SetLifeSpan(0.2f);
		UE_LOG(LogHoeNode, Log, TEXT("[HOE] Нода %s истощена"), *ResourceId.ToString());
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(154, 1.5f, FColor::Silver, TEXT("Нода истощена"));
		}
	}
}

void AHoeResourceNode::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	OnWeaponHit(Interactor);
}

FString AHoeResourceNode::GetResourceDisplayName() const
{
	return ResourceId == TEXT("VeinLiving") ? TEXT("Жила") : TEXT("Латунь");
}
