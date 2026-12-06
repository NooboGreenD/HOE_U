#include "PvP/HoeSupplyCaravan.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AHoeSupplyCaravan::AHoeSupplyCaravan()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	SetReplicatingMovement(true);
	bAlwaysRelevant = true;
	InteractableTag = TEXT("SupplyCaravan");

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	WagonHullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WagonHullMesh"));
	WagonHullMesh->SetupAttachment(RootComponent);
	WagonHullMesh->SetMobility(EComponentMobility::Movable);
	WagonHullMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	WagonHullMesh->SetCollisionObjectType(ECC_WorldDynamic);
	WagonHullMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	WagonHullMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	WagonHullMesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	WagonHullMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 75.0f));
	WagonHullMesh->SetRelativeScale3D(FVector(2.8f, 1.45f, 1.15f));
	if (CubeMesh.Succeeded())
	{
		WagonHullMesh->SetStaticMesh(CubeMesh.Object);
	}

	SteamBoilerMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SteamBoilerMesh"));
	SteamBoilerMesh->SetupAttachment(RootComponent);
	SteamBoilerMesh->SetMobility(EComponentMobility::Movable);
	SteamBoilerMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SteamBoilerMesh->SetRelativeLocation(FVector(95.0f, 0.0f, 145.0f));
	SteamBoilerMesh->SetRelativeScale3D(FVector(0.85f, 0.85f, 0.95f));
	if (CylinderMesh.Succeeded())
	{
		SteamBoilerMesh->SetStaticMesh(CylinderMesh.Object);
	}

	SynodSealMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SynodSealMesh"));
	SynodSealMesh->SetupAttachment(RootComponent);
	SynodSealMesh->SetMobility(EComponentMobility::Movable);
	SynodSealMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SynodSealMesh->SetRelativeLocation(FVector(-120.0f, 0.0f, 105.0f));
	SynodSealMesh->SetRelativeScale3D(FVector(0.22f, 0.75f, 0.55f));
	if (CubeMesh.Succeeded())
	{
		SynodSealMesh->SetStaticMesh(CubeMesh.Object);
	}

	ConvoyLantern = CreateDefaultSubobject<UPointLightComponent>(TEXT("ConvoyLantern"));
	ConvoyLantern->SetupAttachment(RootComponent);
	ConvoyLantern->SetRelativeLocation(FVector(155.0f, 0.0f, 165.0f));
	ConvoyLantern->SetIntensity(3600.0f);
	ConvoyLantern->SetAttenuationRadius(700.0f);
	ConvoyLantern->SetLightColor(FLinearColor(1.0f, 0.68f, 0.22f));
	ConvoyLantern->SetCastShadows(false);
}

void AHoeSupplyCaravan::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeSupplyCaravan, bSabotaged);
	DOREPLIFETIME(AHoeSupplyCaravan, bDelivered);
}

void AHoeSupplyCaravan::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(WagonHullMesh, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(SteamBoilerMesh, EHoePaletteSwatch::RailSteel);
	FHoePaletteHelper::ApplySwatch(SynodSealMesh, bSabotaged ? EHoePaletteSwatch::ColdVeinPulse : EHoePaletteSwatch::WornBrass);
}

void AHoeSupplyCaravan::BeginPlay()
{
	Super::BeginPlay();

	StartPos = GetActorLocation();
	ForwardDir = GetActorForwardVector().GetSafeNormal2D();
	if (ForwardDir.IsNearlyZero())
	{
		ForwardDir = FVector::ForwardVector;
	}

	if (HasAuthority())
	{
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(
				CaravanMoveTimerHandle,
				this,
				&AHoeSupplyCaravan::AdvanceCaravanStep,
				0.25f,
				true);
		}
	}
}

void AHoeSupplyCaravan::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(CaravanMoveTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeSupplyCaravan::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	if (bSabotaged)
	{
		AHoeCharacter::NotifyActorToast(Interactor, 226, 3.2f, FColor::Red, TEXT("[Караван разграблен] Пломба Синода сорвана, котёл стравил пар"));
		return;
	}
	if (bDelivered)
	{
		AHoeCharacter::NotifyActorToast(Interactor, 226, 3.2f, FColor::Green, TEXT("[Караван прибыл] Груз жилы сдан интенданту линии"));
		return;
	}

	if (AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Interactor))
	{
		EscortRoster.AddUnique(HoeChar);
		UHoeAudioTactileSubsystem::NotifyActorFeedback(HoeChar, EHoeSoundCue::TrainDepart, EHoeTactileImpulse::None, 0.5f);
		AHoeCharacter::NotifyActorToast(
			HoeChar,
			226,
			4.5f,
			FColor::Cyan,
			FString::Printf(
				TEXT("[Конвой Державы Колёс] Вы в охранении каравана (пройдено %.0f/%.0f м) — держитесь рядом! (Саботаж: флаг [←] + ПКМ)"),
				TravelProgressCm / 100.0f,
				TotalRouteCm / 100.0f));
	}
}

void AHoeSupplyCaravan::OnWeaponHit(APawn* AttackerPawn, bool bHeavyOrRifle)
{
	if (!HasAuthority() || bSabotaged || bDelivered || !AttackerPawn)
	{
		return;
	}

	AHoeCharacter* Raider = Cast<AHoeCharacter>(AttackerPawn);
	UHoePvpTerritoryComponent* Pvp = Raider ? Raider->FindComponentByClass<UHoePvpTerritoryComponent>() : nullptr;
	if (!Raider || !Pvp || (!Pvp->IsPvpFlagged() && !Pvp->IsInSeamFullLoot()))
	{
		AHoeCharacter::NotifyActorToast(
			AttackerPawn,
			226,
			3.2f,
			FColor::Silver,
			TEXT("[Караван Державы] Для налёта на казённый груз поднимите Пограничный флаг [←] и ударьте тяжело [ПКМ / Колун / Штуцер]"));
		return;
	}

	if (!bHeavyOrRifle)
	{
		AHoeCharacter::NotifyActorToast(
			AttackerPawn,
			226,
			2.8f,
			FColor::Orange,
			TEXT("[Латунная пломба держит!] Нужен тяжёлый удар [ПКМ], Двуручный колун или выстрел Пар-винтовки!"));
		return;
	}

	bSabotaged = true;
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(CaravanMoveTimerHandle);
	}
	ApplyGreyboxPalette();
	SetLifeSpan(45.0f);

	if (UHoeInventoryComponent* Inv = Raider->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->AddItem(FHoeCraftLibrary::VeinId(), 3);
	}
	if (UHoeSocialEconomyComponent* Econ = Raider->FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		Econ->AddWheels(40, TEXT("CaravanSabotageLoot"));
	}
	if (UHoeFactionComponent* Fac = Raider->FindComponentByClass<UHoeFactionComponent>())
	{
		Fac->AddRep(UHoeFactionComponent::CarversFactionId, 5);
		Fac->AddRep(UHoeFactionComponent::FreeBaroniesFactionId, 3);
		Fac->AddRep(UHoeFactionComponent::WheelEmpireFactionId, -10);
		Fac->AddRep(UHoeFactionComponent::SynodFactionId, -8);
	}
	if (UHoeMasteryComponent* Mastery = Raider->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::VeinCarver, 20);
	}
	Pvp->AddBloodBounty(35, TEXT("Разграбление казённого каравана"));

	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		GetWorld(),
		EHoeSoundCue::SteamBurst,
		GetActorLocation() + FVector(0.0f, 0.0f, 110.0f),
		1.2f,
		EHoeTactileImpulse::GuardBreak,
		520.0f);

	AHoeCharacter::NotifyActorToast(
		Raider,
		226,
		5.2f,
		FColor::Orange,
		TEXT("[САБОТАЖ КАРАВАНА!] Пломба Синода сорвана: +3 живой Жилы, +40 колёс, Резчики +5 | Кровяные +35!"));
}

void AHoeSupplyCaravan::AdvanceCaravanStep()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority() || bSabotaged || bDelivered)
	{
		return;
	}

	TravelProgressCm += 32.0f; // ~1.28 м/с неспешного парового хода
	FVector DesiredPos = StartPos + ForwardDir * TravelProgressCm;

	FHitResult GroundHit;
	FCollisionQueryParams Params(TEXT("HoeCaravanGround"), false, this);
	if (World->LineTraceSingleByChannel(
			GroundHit,
			DesiredPos + FVector(0.0f, 0.0f, 320.0f),
			DesiredPos - FVector(0.0f, 0.0f, 900.0f),
			ECC_WorldStatic,
			Params))
	{
		DesiredPos.Z = GroundHit.ImpactPoint.Z;
	}
	SetActorLocation(DesiredPos);

	// На середине пути устраивается налёт дорожного Ходока!
	if (!bAmbushSpawned && TravelProgressCm >= TotalRouteCm * 0.45f)
	{
		bAmbushSpawned = true;
		FActorSpawnParameters AmbushParams;
		AmbushParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		AmbushParams.ObjectFlags |= RF_Transient;
		const FVector RightVec(-ForwardDir.Y, ForwardDir.X, 0.0f);
		World->SpawnActor<AHoeWalkerEnemy>(
			DesiredPos + ForwardDir * 240.0f + RightVec * 220.0f + FVector(0.0f, 0.0f, 92.0f),
			(-ForwardDir).Rotation(),
			AmbushParams);

		for (const TWeakObjectPtr<AHoeCharacter>& EscortPtr : EscortRoster)
		{
			if (AHoeCharacter* Escort = EscortPtr.Get())
			{
				AHoeCharacter::NotifyActorToast(Escort, 226, 3.8f, FColor::Orange, TEXT("[Засада на тракте!] Налётчик вышел к паровому фургону — прикройте конвой!"));
			}
		}
	}

	if (TravelProgressCm >= TotalRouteCm)
	{
		bDelivered = true;
		World->GetTimerManager().ClearTimer(CaravanMoveTimerHandle);
		SetLifeSpan(35.0f);

		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::StationBell,
			DesiredPos + FVector(0.0f, 0.0f, 120.0f),
			1.0f,
			EHoeTactileImpulse::ParrySpark,
			500.0f);

		for (const TWeakObjectPtr<AHoeCharacter>& EscortPtr : EscortRoster)
		{
			AHoeCharacter* Escort = EscortPtr.Get();
			if (!Escort || FVector::DistSquared2D(Escort->GetActorLocation(), DesiredPos) > FMath::Square(3200.0))
			{
				continue;
			}

			const UHoeMasteryComponent* Mastery = Escort->FindComponentByClass<UHoeMasteryComponent>();
			const UHoePvpTerritoryComponent* Pvp = Escort->FindComponentByClass<UHoePvpTerritoryComponent>();
			float RewardMult = 1.0f;
			if (Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::RoadCharter))
			{
				RewardMult += 0.25f;
			}
			if (Pvp && Pvp->IsPvpFlagged())
			{
				RewardMult += 0.20f;
			}
			const int32 FinalWheels = FMath::RoundToInt(35.0f * RewardMult);

			if (UHoeSocialEconomyComponent* Econ = Escort->FindComponentByClass<UHoeSocialEconomyComponent>())
			{
				Econ->AddWheels(FinalWheels, TEXT("CaravanEscortPay"));
			}
			if (UHoeInventoryComponent* Inv = Escort->FindComponentByClass<UHoeInventoryComponent>())
			{
				Inv->AddItem(FHoeCraftLibrary::BrassId(), 2);
			}
			if (UHoeFactionComponent* Fac = Escort->FindComponentByClass<UHoeFactionComponent>())
			{
				Fac->AddRep(UHoeFactionComponent::WheelEmpireFactionId, 4);
				Fac->AddRep(UHoeFactionComponent::EternalTrainFactionId, 3);
			}
			if (UHoeMasteryComponent* MutMastery = Escort->FindComponentByClass<UHoeMasteryComponent>())
			{
				MutMastery->GrantProfessionXp(EHoeProfessionId::CaravanCourier, 30);
			}

			AHoeCharacter::NotifyActorToast(
				Escort,
				226,
				5.2f,
				FColor::Green,
				FString::Printf(TEXT("[Караван доставлен!] Выплата конвою: +%d колёс, +2 латуни, Держава Колёс +4, Состав +3"), FinalWheels));
		}
	}
}
