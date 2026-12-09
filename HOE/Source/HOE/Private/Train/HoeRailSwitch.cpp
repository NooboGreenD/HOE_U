#include "Train/HoeRailSwitch.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeTrainSegment.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeRailSwitch::AHoeRailSwitch()
{
	InteractableTag = TEXT("RailSwitch");
	bReplicates = true;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	LeverMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LeverMesh"));
	LeverMesh->SetupAttachment(RootComponent);
	LeverMesh->SetRelativeScale3D(FVector(0.5f, 0.5f, 1.08f));
	LeverMesh->SetCollisionObjectType(ECC_WorldDynamic);
	LeverMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		LeverMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeRailSwitch::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	AHoeRailNetwork* Network = AHoeRailNetwork::Find(GetWorld());
	if (!Interactor || !Interactor->HasAuthority() || !Network)
	{
		return;
	}
	Network->CycleSwitch(Section);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.8f);
	const TActorIterator<AHoeTrainSegment> Train(GetWorld());
	const FString Destination = Train ? Train->GetDestination() : FString();
	const FString When = Destination.IsEmpty() ? FString(TEXT("Поезд пойдёт так со следующего отправления"))
		: FString::Printf(TEXT("Поезд ведут по карте к станции «%s», стрелка подействует после неё"), *Destination);
	AHoeCharacter::NotifyActorToast(Interactor, 166, 5.0f, FColor::Cyan,
		FString::Printf(TEXT("Стрелка переведена: %s. %s"), *Network->GetSelectedTitle(Section), *When));
}
