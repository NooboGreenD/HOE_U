#include "Interaction/HoeCraftingBench.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Craft/HoeCraftLibrary.h"

#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeBench, Log, All);

AHoeCraftingBench::AHoeCraftingBench()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("CraftBench");

	// Сеть: верстак спавнит сервер.
	bReplicates = true;

	// Root обязателен для реплицируемого актора (IsNetRelevantFor).
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetRelativeScale3D(FVector(0.8f, 1.0f, 1.2f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeCraftingBench::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	if (UHoeInventoryComponent* Inventory = Interactor->FindComponentByClass<UHoeInventoryComponent>())
	{
		if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(RecipeId))
		{
			Inventory->TryCraft(RecipeId);
		}
		else
		{
			UE_LOG(LogHoeBench, Warning, TEXT("[HOE] Верстак: рецепт %s не найден"), *RecipeId.ToString());
		}
	}
}
