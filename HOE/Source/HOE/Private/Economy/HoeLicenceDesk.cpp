#include "Economy/HoeLicenceDesk.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "World/HoeVeinCut.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeLicenceDesk::AHoeLicenceDesk()
{
	InteractableTag = TEXT("LicenceDesk");
	bReplicates = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	DeskBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DeskBody"));
	DeskBody->SetupAttachment(RootComponent);
	DeskBody->SetMobility(EComponentMobility::Movable);
	DeskBody->SetRelativeLocation(FVector(0.0f, 0.0f, 45.0f));
	DeskBody->SetRelativeScale3D(FVector(0.8f, 1.9f, 0.9f));
	DeskBody->SetCollisionProfileName(TEXT("BlockAll"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		DeskBody->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeLicenceDesk::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	UHoeSocialEconomyComponent* Economy = Inventory ? Interactor->FindComponentByClass<UHoeSocialEconomyComponent>() : nullptr;
	if (!Economy)
	{
		return;
	}

	const FName Id = bForger ? AHoeVeinCut::ForgedLicenceId() : AHoeVeinCut::LicenceId();
	const int32 Price = bForger ? ForgedPriceWheels : PriceWheels;
	const UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>();
	if (!bForger && Factions && Factions->GetRep(UHoeFactionComponent::SynodFactionId) < MinSynodRep)
	{
		AHoeCharacter::NotifyActorToast(Interactor, 229, 4.5f, FColor::Orange, TEXT("Синод вам не доверяет и лицензию не продаст. Поможет забота об огнях-молельнях"));
		return;
	}
	if (Inventory->CountOf(Id) + StampsPerPack > MaxStamps)
	{
		AHoeCharacter::NotifyActorToast(Interactor, 229, 3.5f, FColor::Silver, FString::Printf(TEXT("У вас уже %d отметок, больше %d не дают"), Inventory->CountOf(Id), MaxStamps));
		return;
	}
	if (!Economy->TrySpendWheels(Price, TEXT("VeinLicence")))
	{
		AHoeCharacter::NotifyActorToast(Interactor, 229, 3.5f, FColor::Orange, FString::Printf(TEXT("Лицензия на %d срезов стоит %d колёс"), StampsPerPack, Price));
		return;
	}

	Inventory->AddItem(Id, StampsPerPack);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.5f);
	AHoeCharacter::NotifyActorToast(Interactor, 229, 5.0f, FColor::Yellow, bForger
		? FString::Printf(TEXT("Поддельная лицензия на %d срезов. Каждый четвёртый раз подделку узнают"), StampsPerPack)
		: FString::Printf(TEXT("Лицензия Синода на %d срезов, у вас %d отметок. Режьте, пока жила тёмная"), StampsPerPack, Inventory->CountOf(Id)));
}
