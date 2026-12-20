#include "Economy/HoeCandleStall.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "World/HoeEmberPillar.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeCandleStall::AHoeCandleStall()
{
	InteractableTag = TEXT("CandleStall");
	bReplicates = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	CounterBody = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CounterBody"));
	CounterBody->SetupAttachment(RootComponent);
	CounterBody->SetMobility(EComponentMobility::Movable);
	CounterBody->SetRelativeLocation(FVector(70.0f, 0.0f, 46.0f));
	CounterBody->SetRelativeScale3D(FVector(0.9f, 3.3f, 0.92f));
	CounterBody->SetCollisionProfileName(TEXT("BlockAll"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		CounterBody->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeCandleStall::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	UHoeInventoryComponent* Inventory = (HasAuthority() && Interactor) ? Interactor->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	UHoeSocialEconomyComponent* Economy = Inventory ? Interactor->FindComponentByClass<UHoeSocialEconomyComponent>() : nullptr;
	if (!Economy)
	{
		return;
	}

	if (Inventory->CountOf(AHoeEmberPillar::CandleId()) >= MaxCandles)
	{
		AHoeCharacter::NotifyActorToast(Interactor, 227, 3.5f, FColor::Silver, FString::Printf(TEXT("Больше %d свечей не унести: они хрупкие"), MaxCandles));
		return;
	}
	if (!Economy->TrySpendWheels(CandlePriceWheels, TEXT("SynodCandle")))
	{
		AHoeCharacter::NotifyActorToast(Interactor, 227, 3.5f, FColor::Orange, FString::Printf(TEXT("Свеча Синода стоит %d колёс"), CandlePriceWheels));
		return;
	}

	Inventory->AddItem(AHoeEmberPillar::CandleId(), 1);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.5f);
	int32 Lit = 0;
	int32 Total = 0;
	AHoeEmberPillar::CountRing(this, Lit, Total);
	AHoeCharacter::NotifyActorToast(Interactor, 227, 4.5f, FColor::Yellow,
		FString::Printf(TEXT("Свеча Синода куплена, у вас %d. Вокруг озера горит %d огней из %d"), Inventory->CountOf(AHoeEmberPillar::CandleId()), Lit, Total));
}
