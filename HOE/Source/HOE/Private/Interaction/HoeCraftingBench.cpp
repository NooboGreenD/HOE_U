#include "Interaction/HoeCraftingBench.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/Engine.h"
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
	BodyMesh->SetRelativeScale3D(FVector(0.8f, 1.15f, 1.0f));

	AnvilTopMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AnvilTopMesh"));
	AnvilTopMesh->SetupAttachment(RootComponent);
	AnvilTopMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AnvilTopMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 56.0f));
	AnvilTopMesh->SetRelativeScale3D(FVector(0.92f, 1.28f, 0.12f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
		AnvilTopMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeCraftingBench::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	UHoeInventoryComponent* Inventory = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	if (!Inventory)
	{
		return;
	}

	const FName TargetRecipeId = bUseFixedRecipeOverride ? RecipeId : Inventory->GetSelectedRecipeId();
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(TargetRecipeId);
	if (!Def)
	{
		UE_LOG(LogHoeBench, Warning, TEXT("[HOE] Верстак: рецепт %s не найден"), *TargetRecipeId.ToString());
		return;
	}

	AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Interactor);
	FString FailureReason;

	if (Inventory->TryCraft(TargetRecipeId, &FailureReason))
	{
		const FString SuccessMsg = Def->bImplant
			? FString::Printf(TEXT("Вживлено: %s [%s, вес жилы %d/%d, имплантов %d/8, Тлен +%d]"),
				*Def->DisplayName,
				FHoeCraftLibrary::GetSlotName(Def->ImplantSlot),
				Inventory->GetTotalVeinWeight(),
				UHoeCombatSettings::Get().MaxVeinWeight,
				Inventory->GetEquippedImplantCount(),
				Def->TaintGain)
			: FString::Printf(TEXT("Скрафчено: %s (%s, Тлен +%d)"),
				*Def->DisplayName,
				FHoeCraftLibrary::GetGradeName(Def->Grade),
				Def->TaintGain);

		if (HoeChar)
		{
			HoeChar->ClientNotifyCraftMessage(SuccessMsg, FColor::Green);
		}
		else if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(155, 3.5f, FColor::Green, SuccessMsg);
		}
	}
	else
	{
		if (HoeChar)
		{
			HoeChar->ClientNotifyCraftMessage(FailureReason, FColor::Red);
		}
		else if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(156, 3.5f, FColor::Red, FailureReason);
		}
	}
}
