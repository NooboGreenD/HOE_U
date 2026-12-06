#include "Bestiary/HoeEchoPilgrim.h"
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
#include "Visual/HoePaletteHelper.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

// ============================================================================
// AHoeEchoMercyInteractable
// ============================================================================

AHoeEchoMercyInteractable::AHoeEchoMercyInteractable()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("EchoMercyRite");
	bReplicates = true;
	bAlwaysRelevant = true;

	SealMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SealMesh"));
	SealMesh->SetMobility(EComponentMobility::Movable);
	SealMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SealMesh->SetRelativeScale3D(FVector(0.55f, 0.55f, 0.14f));
	RootComponent = SealMesh;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylinderMesh.Succeeded())
	{
		SealMesh->SetStaticMesh(CylinderMesh.Object);
	}
}

void AHoeEchoMercyInteractable::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(SealMesh, EHoePaletteSwatch::ColdVeinPulse);
}

void AHoeEchoMercyInteractable::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	if (AHoeEchoPilgrim* Pilgrim = OwnerPilgrim.Get())
	{
		Pilgrim->PerformMercyRite(Interactor);
	}
}

// ============================================================================
// AHoeEchoPilgrim
// ============================================================================

AHoeEchoPilgrim::AHoeEchoPilgrim()
{
	Tags.Add(TEXT("EchoPilgrim"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	CollarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CollarMesh"));
	CollarMesh->SetupAttachment(GetCapsuleComponent());
	CollarMesh->SetMobility(EComponentMobility::Movable);
	CollarMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CollarMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 52.0f));
	CollarMesh->SetRelativeScale3D(FVector(0.62f, 0.62f, 0.12f));

	LanternMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("LanternMesh"));
	LanternMesh->SetupAttachment(GetCapsuleComponent());
	LanternMesh->SetMobility(EComponentMobility::Movable);
	LanternMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	LanternMesh->SetRelativeLocation(FVector(46.0f, 32.0f, 18.0f));
	LanternMesh->SetRelativeScale3D(FVector(0.24f, 0.24f, 0.34f));

	if (CubeMesh.Succeeded())
	{
		CollarMesh->SetStaticMesh(CubeMesh.Object);
	}
	if (SphereMesh.Succeeded())
	{
		LanternMesh->SetStaticMesh(SphereMesh.Object);
	}

	// Обетный фонарь без теней (в бюджете docs/13 §6.4: <= 140 кд, затухание 420 см).
	LanternLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("LanternLight"));
	LanternLight->SetupAttachment(LanternMesh);
	LanternLight->SetMobility(EComponentMobility::Movable);
	LanternLight->SetIntensity(140.0f);
	LanternLight->SetAttenuationRadius(420.0f);
	LanternLight->SetLightColor(FLinearColor(1.0f, 0.58f, 0.18f));
	LanternLight->SetCastShadows(false);
}

void AHoeEchoPilgrim::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeEchoPilgrim, bKnockedDown);
}

void AHoeEchoPilgrim::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority() && Health)
	{
		Health->SetCustomMaxHealth(90.0f);
	}

	FHoePaletteHelper::ApplySwatch(BodyMesh, EHoePaletteSwatch::WaxedCanvas);
	FHoePaletteHelper::ApplySwatch(CollarMesh, EHoePaletteSwatch::ColdVeinPulse);
	FHoePaletteHelper::ApplySwatch(LanternMesh, EHoePaletteSwatch::WarmLanternGlow);
	RefreshPilgrimPosture();
}

void AHoeEchoPilgrim::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(KnockdownTimerHandle);
	}
	CleanupMercyInteractable();
	Super::EndPlay(EndPlayReason);
}

void AHoeEchoPilgrim::OnRep_KnockedDown()
{
	RefreshPilgrimPosture();
}

void AHoeEchoPilgrim::RefreshPilgrimPosture()
{
	if (!BodyMesh)
	{
		return;
	}

	if (bKnockedDown)
	{
		// Преклонение колен: силуэт оседает и наклоняется вперёд, фонарь теплеет.
		BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -34.0f));
		BodyMesh->SetRelativeRotation(FRotator(24.0f, 0.0f, 0.0f));
		BodyMesh->SetRelativeScale3D(FVector(0.85f, 0.85f, 1.15f));
		FHoePaletteHelper::ApplySwatch(CollarMesh, EHoePaletteSwatch::WarmLanternGlow);
	}
	else
	{
		BodyMesh->SetRelativeLocation(FVector::ZeroVector);
		BodyMesh->SetRelativeRotation(FRotator::ZeroRotator);
		BodyMesh->SetRelativeScale3D(FVector(0.85f, 0.85f, 1.75f));
		FHoePaletteHelper::ApplySwatch(CollarMesh, EHoePaletteSwatch::ColdVeinPulse);
	}
}

void AHoeEchoPilgrim::AttackCycle()
{
	if (bKnockedDown)
	{
		return;
	}
	Super::AttackCycle();
}

bool AHoeEchoPilgrim::InterceptLethalBlow(APawn* AttackerPawn)
{
	// Первый летальный удар не убивает Паломника-Эхо, а ставит его на колени (окно пощады 16 с).
	if (bKnockedDown || !HasAuthority() || !Health)
	{
		return false;
	}

	bKnockedDown = true;
	Health->RestoreCurrentHealth(22.0f);
	SetAttacksPaused(16.5f);
	RefreshPilgrimPosture();

	if (UWorld* World = GetWorld())
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;

		MercyInteractable = World->SpawnActor<AHoeEchoMercyInteractable>(
			GetActorLocation() + FVector(0.0f, 0.0f, -68.0f),
			GetActorRotation(),
			Params);
		if (MercyInteractable)
		{
			MercyInteractable->AttachToActor(this, FAttachmentTransformRules::KeepWorldTransform);
			MercyInteractable->SetOwnerPilgrim(this);
		}

		World->GetTimerManager().SetTimer(
			KnockdownTimerHandle,
			this,
			&AHoeEchoPilgrim::ExpireKnockdownWindow,
			16.0f,
			false);
	}

	AHoeCharacter::NotifyActorToast(
		AttackerPawn,
		199,
		6.0f,
		FColor::Cyan,
		TEXT("[Паломник-Эхо на коленях!] [E] вблизи — обряд пощады (Жестянщики +4, Тлен -4, +15 колёс) | Удар — добить (Тлен +2)"));
	return true;
}

void AHoeEchoPilgrim::ExpireKnockdownWindow()
{
	if (!HasAuthority() || !bKnockedDown || !Health || !Health->IsAlive())
	{
		return;
	}

	// Если никто не добил и не провёл обряд за 16 с — резонанс снова поднимает паломника.
	bKnockedDown = false;
	CleanupMercyInteractable();
	Health->RestoreCurrentHealth(40.0f);
	RefreshPilgrimPosture();
}

void AHoeEchoPilgrim::PerformMercyRite(APawn* SaviorPawn)
{
	if (!HasAuthority() || !bKnockedDown || !SaviorPawn)
	{
		return;
	}

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(KnockdownTimerHandle);
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::EchoMercyChime,
			GetActorLocation() + FVector(0.0f, 0.0f, 60.0f),
			1.10f);
	}
	CleanupMercyInteractable();

	if (UHoeFactionComponent* Factions = SaviorPawn->FindComponentByClass<UHoeFactionComponent>())
	{
		Factions->AddRep(UHoeFactionComponent::TinkersFactionId, 4);
	}
	if (UHoeTaintComponent* Taint = SaviorPawn->FindComponentByClass<UHoeTaintComponent>())
	{
		Taint->ReduceTaint(4);
	}
	UHoeMasteryComponent* Mastery = SaviorPawn->FindComponentByClass<UHoeMasteryComponent>();
	const int32 BonusMercyVein = (Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::MercyTracker)) ? 1 : 0;
	if (UHoeInventoryComponent* Inv = SaviorPawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->AddItem(FHoeCraftLibrary::VeinId(), 1 + BonusMercyVein);
	}
	if (Mastery)
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::BeastHunter, 15);
	}
	if (UHoeSocialEconomyComponent* Econ = SaviorPawn->FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		Econ->AddWheels(15, TEXT("Пощада Паломника-Эхо"));
		// Пощада засчитывает упокоение носителя по контракту без накопления Тлена!
		Econ->NotifyEnemyKilled(this);
	}

	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(SaviorPawn))
	{
		if (UWorld* World = GetWorld())
		{
			if (UHoePersistenceSubsystem* Persistence = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persistence->SaveCharacterSnapshot(HoeChar, TEXT("EchoMercyRite"));
			}
		}
	}

	AHoeCharacter::NotifyActorToast(
		SaviorPawn,
		199,
		5.5f,
		FColor::Green,
		TEXT("[Пощада свершена!] Ошейник снят, Паломник-Эхо отпущен с миром: Жестянщики +4, Тлен -4, +15 колёс, +1 жила"));

	SetLifeSpan(0.25f);
	SetActorEnableCollision(false);
}

void AHoeEchoPilgrim::GrantBestiaryDrops(APawn* KillerPawn)
{
	if (!KillerPawn)
	{
		return;
	}
	if (UHoeInventoryComponent* Inv = KillerPawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->AddItem(FHoeCraftLibrary::BrassId(), 1);
	}
	AHoeCharacter::NotifyActorToast(
		KillerPawn,
		199,
		4.5f,
		FColor::Magenta,
		TEXT("[Добивание Паломника-Эхо] Обет разбит сталью: Тлен +2, +1 латунь обетной пряжки"));
}

void AHoeEchoPilgrim::HandleDied()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(KnockdownTimerHandle);
	}
	CleanupMercyInteractable();
	Super::HandleDied();
}

void AHoeEchoPilgrim::CleanupMercyInteractable()
{
	if (MercyInteractable)
	{
		MercyInteractable->Destroy();
		MercyInteractable = nullptr;
	}
}
