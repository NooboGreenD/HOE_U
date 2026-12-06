#include "Interaction/HoeContractBoard.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeContracts, Log, All);

AHoeContractBoard::AHoeContractBoard()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("ContractBoard");

	// Сеть: доска — реплицируемый интерактив прототипа (рут обязателен — IsNetRelevantFor).
	bReplicates = true;

	// Root обязателен для реплицируемого актора (паттерн верстака: у базы члена Root нет).
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
		BodyMesh->SetRelativeScale3D(FVector(0.6f, 1.2f, 0.9f));
	}
	// Коллизия интерактива (паттерн ноды, плейтест PR #29): QueryOnly + WorldDynamic.
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BodyMesh->SetCollisionObjectType(ECC_WorldDynamic);
	BodyMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
}

int32 AHoeContractBoard::GetContractCount() const
{
	return FHoeContractLibrary::GetAvailableContracts().Num();
}

bool AHoeContractBoard::AddContractIfNew(const FHoeContractDef& NewContract)
{
	if (!HasAuthority() || NewContract.Id.IsEmpty())
	{
		return false;
	}

	if (FHoeContractLibrary::RegisterRumorContract(NewContract))
	{
		UE_LOG(LogHoeContracts, Log, TEXT("[HOE] Общая опись касс пополнилась слуховым контрактом %s (всего %d)"),
			*NewContract.Id, GetContractCount());
		return true;
	}
	return false;
}

void AHoeContractBoard::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	// Сеть: логика контрактов — сервер (E-контур персонажа роутит через ServerInteract).
	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	UHoeInventoryComponent* Inventory = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>();
	UHoeSocialEconomyComponent* Econ = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (!Inventory || !Factions || !Econ)
	{
		return;
	}

	Econ->InteractWithContractBoard(Inventory, Factions);
}
