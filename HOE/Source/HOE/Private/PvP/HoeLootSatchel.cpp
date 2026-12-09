#include "PvP/HoeLootSatchel.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeLootSatchel::AHoeLootSatchel()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	InteractableTag = TEXT("LootSatchel");

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	SatchelBagMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SatchelBagMesh"));
	SatchelBagMesh->SetupAttachment(RootComponent);
	SatchelBagMesh->SetMobility(EComponentMobility::Movable);
	SatchelBagMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SatchelBagMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 24.0f));
	SatchelBagMesh->SetRelativeScale3D(FVector(0.62f, 0.48f, 0.44f));
	if (SphereMesh.Succeeded())
	{
		SatchelBagMesh->SetStaticMesh(SphereMesh.Object);
	}

	BrassClaspMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassClaspMesh"));
	BrassClaspMesh->SetupAttachment(RootComponent);
	BrassClaspMesh->SetMobility(EComponentMobility::Movable);
	BrassClaspMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BrassClaspMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 48.0f));
	BrassClaspMesh->SetRelativeScale3D(FVector(0.24f, 0.16f, 0.14f));
	if (CubeMesh.Succeeded())
	{
		BrassClaspMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeLootSatchel::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeLootSatchel, OwnerCallsign);
	DOREPLIFETIME(AHoeLootSatchel, DroppedStacks);
	DOREPLIFETIME(AHoeLootSatchel, DroppedGear);
	DOREPLIFETIME(AHoeLootSatchel, DroppedWheels);
	DOREPLIFETIME(AHoeLootSatchel, bSeamFullLoot);
}

void AHoeLootSatchel::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(SatchelBagMesh, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(BrassClaspMesh, bSeamFullLoot ? EHoePaletteSwatch::ColdVeinPulse : EHoePaletteSwatch::WornBrass);
}

void AHoeLootSatchel::InitializeDroppedLoot(
	const FString& InOwnerCallsign,
	const TArray<FHoeItemStack>& InStacks,
	int32 InDroppedWheels,
	bool bInSeamFullLoot,
	const TArray<FHoeGear>& InGear)
{
	DroppedGear = InGear;
	OwnerCallsign = InOwnerCallsign;
	DroppedStacks = InStacks;
	DroppedWheels = FMath::Max(0, InDroppedWheels);
	bSeamFullLoot = bInSeamFullLoot;
	ApplyGreyboxPalette();
	SetLifeSpan(300.0f);
}

void AHoeLootSatchel::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || !bActive || !Interactor)
	{
		return;
	}

	UHoeInventoryComponent* Inv = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeSocialEconomyComponent* Econ = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (!Inv)
	{
		return;
	}

	int32 TotalItems = 0;
	for (const FHoeItemStack& Stack : DroppedStacks)
	{
		if (!Stack.Id.IsNone() && Stack.Count > 0)
		{
			Inv->AddItem(Stack.Id, Stack.Count);
			TotalItems += Stack.Count;
		}
	}

	for (const FHoeGear& Gear : DroppedGear)
	{
		Inv->AddGear(Gear);
		++TotalItems;
	}

	if (DroppedWheels > 0 && Econ)
	{
		Econ->AddWheels(DroppedWheels, TEXT("LootSatchelClaim"));
	}

	bActive = false;
	UHoeAudioTactileSubsystem::NotifyActorFeedback(Interactor, EHoeSoundCue::ParryClang, EHoeTactileImpulse::None, 0.55f);
	AHoeCharacter::NotifyActorToast(
		Interactor,
		222,
		4.5f,
		FColor::Yellow,
		FString::Printf(
			TEXT("[Походный тюк «%s» подобран!] Предметов: +%d · Колёс: +%d%s"),
			OwnerCallsign.IsEmpty() ? TEXT("Резонатор") : *OwnerCallsign,
			TotalItems,
			DroppedWheels,
			bSeamFullLoot ? TEXT(" (трофей Шва)") : TEXT("")));

	Destroy();
}
