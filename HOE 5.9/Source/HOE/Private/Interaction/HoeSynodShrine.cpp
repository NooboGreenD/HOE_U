#include "Interaction/HoeSynodShrine.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

AHoeSynodShrine::AHoeSynodShrine()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	InteractableTag = TEXT("SynodShrine");

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	PedestalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PedestalMesh"));
	PedestalMesh->SetupAttachment(RootComponent);
	PedestalMesh->SetMobility(EComponentMobility::Movable);
	PedestalMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PedestalMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 22.0f));
	PedestalMesh->SetRelativeScale3D(FVector(1.8f, 1.8f, 0.44f));
	if (CylinderMesh.Succeeded())
	{
		PedestalMesh->SetStaticMesh(CylinderMesh.Object);
	}

	BlackPillarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BlackPillarMesh"));
	BlackPillarMesh->SetupAttachment(RootComponent);
	BlackPillarMesh->SetMobility(EComponentMobility::Movable);
	BlackPillarMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BlackPillarMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 135.0f));
	BlackPillarMesh->SetRelativeScale3D(FVector(0.46f, 0.46f, 2.2f));
	if (CubeMesh.Succeeded())
	{
		BlackPillarMesh->SetStaticMesh(CubeMesh.Object);
	}

	BrassHaloMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassHaloMesh"));
	BrassHaloMesh->SetupAttachment(RootComponent);
	BrassHaloMesh->SetMobility(EComponentMobility::Movable);
	BrassHaloMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BrassHaloMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 225.0f));
	BrassHaloMesh->SetRelativeScale3D(FVector(1.05f, 1.05f, 0.12f));
	if (CylinderMesh.Succeeded())
	{
		BrassHaloMesh->SetStaticMesh(CylinderMesh.Object);
	}

	ShrineLampLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ShrineLampLight"));
	ShrineLampLight->SetupAttachment(RootComponent);
	ShrineLampLight->SetRelativeLocation(FVector(0.0f, 0.0f, 255.0f));
	ShrineLampLight->SetIntensity(4200.0f);
	ShrineLampLight->SetAttenuationRadius(750.0f);
	ShrineLampLight->SetLightColor(FLinearColor(1.0f, 0.72f, 0.24f));
	ShrineLampLight->SetCastShadows(false);
}

void AHoeSynodShrine::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(PedestalMesh, EHoePaletteSwatch::Fieldstone);
	FHoePaletteHelper::ApplySwatch(BlackPillarMesh, EHoePaletteSwatch::ShrineBlackMetal);
	FHoePaletteHelper::ApplySwatch(BrassHaloMesh, EHoePaletteSwatch::WornBrass);
}

void AHoeSynodShrine::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	UHoeTaintComponent* Taint = Interactor->FindComponentByClass<UHoeTaintComponent>();
	UHoeSocialEconomyComponent* Econ = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* Inv = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>();
	UHoePvpTerritoryComponent* Pvp = Interactor->FindComponentByClass<UHoePvpTerritoryComponent>();
	UHoeHealthComponent* Health = Interactor->FindComponentByClass<UHoeHealthComponent>();

	const int32 CurTaint = Taint ? Taint->GetTaint() : 0;
	const bool bHasEcho = Taint && Taint->IsEchoPathActive();
	const int32 CurBounty = Pvp ? Pvp->GetBloodBountyWheels() : 0;
	const bool bHasTremor = Pvp && Pvp->HasDefeatTremor();

	if (CurTaint <= 0 && !bHasEcho && CurBounty <= 0 && !bHasTremor)
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			225,
			3.2f,
			FColor::Silver,
			TEXT("[Молельня Латунного Синода] Вы чисты перед Печатью (Тлен 0, кровяных нет)"));
		return;
	}

	// Подать Синоду: 20 колёс (+ кровяной тариф, если есть) и 1 латунь; если монет мало — списываем в счёт епитимьи сколько есть.
	const int32 RequiredTithe = 20 + CurBounty;
	int32 PaidWheels = 0;
	if (Econ && Econ->GetWheels() > 0)
	{
		PaidWheels = FMath::Min(Econ->GetWheels(), RequiredTithe);
		Econ->TrySpendWheels(PaidWheels, TEXT("SynodAtonementTithe"));
	}
	if (Inv && Inv->HasAtLeast(FHoeCraftLibrary::BrassId(), 1))
	{
		Inv->TryConsume(FHoeCraftLibrary::BrassId(), 1);
	}

	if (Taint)
	{
		Taint->CleanseEchoPath();
		Taint->ReduceTaint(35);
	}
	if (Pvp)
	{
		Pvp->ClearBloodBountyAndTremor();
	}
	if (Health)
	{
		Health->ResetHealth();
	}
	if (Factions)
	{
		Factions->AddRep(UHoeFactionComponent::SynodFactionId, 4);
	}
	if (UHoeMasteryComponent* Mastery = Interactor->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::Apothecary, 20);
	}

	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Interactor))
	{
		if (UWorld* World = GetWorld())
		{
			if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persist->SaveCharacterSnapshot(HoeChar, TEXT("SynodShrineAtonement"));
			}
		}
	}

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		GetWorld(),
		EHoeSoundCue::StationBell,
		GetActorLocation() + FVector(0.0f, 0.0f, 180.0f),
		1.0f,
		EHoeTactileImpulse::ParrySpark,
		420.0f);

	AHoeCharacter::NotifyActorToast(
		Interactor,
		225,
		5.0f,
		FColor::Yellow,
		FString::Printf(
			TEXT("[Обряд Синода совершён!] Тлен -35 (сейчас %d/%d), Путь Эхо и кровяные сняты · подать -%d колёс · Синод +4"),
			Taint ? Taint->GetTaint() : 0,
			Taint ? Taint->GetMaxTaint() : 100,
			PaidWheels));
}
