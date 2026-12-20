#include "Train/HoeTicketOffice.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

AHoeTicketOffice::AHoeTicketOffice()
{
	InteractableTag = TEXT("TicketOffice");
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));

	Booth = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Booth"));
	Booth->SetupAttachment(RootComponent);
	Booth->SetMobility(EComponentMobility::Movable);
	Booth->SetStaticMesh(Cube.Object);
	Booth->SetRelativeLocation(FVector(0.0, 20.0, 110.0));
	Booth->SetRelativeScale3D(FVector(1.5, 0.8, 2.2));
	Booth->SetCollisionProfileName(TEXT("BlockAll"));

	Board = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Board"));
	Board->SetupAttachment(RootComponent);
	Board->SetMobility(EComponentMobility::Movable);
	Board->SetStaticMesh(Cube.Object);
	Board->SetRelativeLocation(FVector(0.0, -24.0, 172.0));
	Board->SetRelativeScale3D(FVector(2.0, 0.12, 1.3));
	Board->SetCollisionProfileName(TEXT("BlockAll"));

	MapSheet = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ContinentMap"));
	MapSheet->SetupAttachment(RootComponent);
	MapSheet->SetMobility(EComponentMobility::Movable);
	MapSheet->SetStaticMesh(Plane.Object);
	MapSheet->SetRelativeLocation(FVector(0.0, -31.0, 172.0));
	MapSheet->SetRelativeRotation(FRotator(90.0, 0.0, 0.0));
	MapSheet->SetRelativeScale3D(FVector(1.8, 1.1, 1.0));
	MapSheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	MapMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Kit/Materials/M_Kit_MapEast.M_Kit_MapEast"), nullptr, LOAD_Quiet);
	if (MapMaterial) MapSheet->SetMaterial(0, MapMaterial);
}

FString AHoeTicketOffice::GetPromptText() const
{
	return FString::Printf(TEXT("Касса станции «%s»: карта и расписание поездов"), *StationTitle);
}

void AHoeTicketOffice::ApplyGreyboxPalette()
{
	Super::ApplyGreyboxPalette();
	if (MapSheet && MapMaterial) MapSheet->SetMaterial(0, MapMaterial);
}
