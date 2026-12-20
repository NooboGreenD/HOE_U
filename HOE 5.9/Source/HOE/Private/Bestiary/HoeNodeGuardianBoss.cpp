#include "Bestiary/HoeNodeGuardianBoss.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeGuardianBoss, Log, All);

// ============================================================================
// AHoeGuardianConduitPylon
// ============================================================================

AHoeGuardianConduitPylon::AHoeGuardianConduitPylon()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	InteractableTag = TEXT("Контур Хранителя [E — разомкнуть]");

	InteractSphere = CreateDefaultSubobject<USphereComponent>(TEXT("InteractSphere"));
	InteractSphere->InitSphereRadius(240.0f);
	InteractSphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	InteractSphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	InteractSphere->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	InteractSphere->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	RootComponent = InteractSphere;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));

	BasePedestalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BasePedestalMesh"));
	BasePedestalMesh->SetupAttachment(RootComponent);
	BasePedestalMesh->SetMobility(EComponentMobility::Movable);
	BasePedestalMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 45.0f));
	BasePedestalMesh->SetRelativeScale3D(FVector(0.95f, 0.95f, 0.90f));
	BasePedestalMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	BasePedestalMesh->SetCollisionResponseToAllChannels(ECR_Block);
	BasePedestalMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	if (CubeMesh.Succeeded())
	{
		BasePedestalMesh->SetStaticMesh(CubeMesh.Object);
	}

	BrassCoilMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassCoilMesh"));
	BrassCoilMesh->SetupAttachment(RootComponent);
	BrassCoilMesh->SetMobility(EComponentMobility::Movable);
	BrassCoilMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 130.0f));
	BrassCoilMesh->SetRelativeScale3D(FVector(0.56f, 0.56f, 0.85f));
	BrassCoilMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CylinderMesh.Succeeded())
	{
		BrassCoilMesh->SetStaticMesh(CylinderMesh.Object);
	}

	VeinCrystalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("VeinCrystalMesh"));
	VeinCrystalMesh->SetupAttachment(RootComponent);
	VeinCrystalMesh->SetMobility(EComponentMobility::Movable);
	VeinCrystalMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 215.0f));
	VeinCrystalMesh->SetRelativeScale3D(FVector(0.48f, 0.48f, 1.05f));
	VeinCrystalMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (ConeMesh.Succeeded())
	{
		VeinCrystalMesh->SetStaticMesh(ConeMesh.Object);
	}

	ConduitLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ConduitLight"));
	ConduitLight->SetupAttachment(VeinCrystalMesh);
	ConduitLight->SetMobility(EComponentMobility::Movable);
	ConduitLight->SetIntensity(3200.0f);
	ConduitLight->SetAttenuationRadius(560.0f);
	ConduitLight->SetLightColor(FLinearColor(0.14f, 0.94f, 0.98f));
	ConduitLight->SetCastShadows(false);
}

void AHoeGuardianConduitPylon::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeGuardianConduitPylon, bSevered);
}

void AHoeGuardianConduitPylon::InitOwnerBoss(AHoeNodeGuardianBoss* InBoss, int32 InPylonIndex)
{
	OwnerBoss = InBoss;
	PylonIndex = InPylonIndex;
}

void AHoeGuardianConduitPylon::BeginPlay()
{
	Super::BeginPlay();
	ApplyGreyboxPalette();
	RefreshPylonVisuals();
}

void AHoeGuardianConduitPylon::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(BasePedestalMesh, EHoePaletteSwatch::ShrineBlackMetal);
	FHoePaletteHelper::ApplySwatch(BrassCoilMesh, EHoePaletteSwatch::WornBrass);
	RefreshPylonVisuals();
}

void AHoeGuardianConduitPylon::OnRep_Severed()
{
	bActive = !bSevered;
	RefreshPylonVisuals();
}

void AHoeGuardianConduitPylon::RefreshPylonVisuals()
{
	if (VeinCrystalMesh)
	{
		FHoePaletteHelper::ApplySwatch(
			VeinCrystalMesh,
			bSevered ? EHoePaletteSwatch::BrassPatina : EHoePaletteSwatch::ColdVeinPulse);
		VeinCrystalMesh->SetRelativeScale3D(bSevered ? FVector(0.32f, 0.32f, 0.55f) : FVector(0.48f, 0.48f, 1.05f));
	}
	if (ConduitLight)
	{
		ConduitLight->SetVisibility(!bSevered);
	}
}

bool AHoeGuardianConduitPylon::CanInteract(const APawn* Interactor) const
{
	return !bSevered && Super::CanInteract(Interactor);
}

void AHoeGuardianConduitPylon::Interact(APawn* Interactor)
{
	if (!HasAuthority() || bSevered || !Interactor)
	{
		return;
	}

	if (UHoeStaminaComponent* Stam = Interactor->FindComponentByClass<UHoeStaminaComponent>())
	{
		Stam->TrySpend(12.0f);
	}
	if (UHoeMasteryComponent* Mastery = Interactor->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::RailEngineer, 12);
	}

	SeverConduit(Interactor, TEXT("ручным сбросом клапана [E]"));
}

void AHoeGuardianConduitPylon::SeverConduit(APawn* InstigatorPawn, const TCHAR* MethodLabel)
{
	if (!HasAuthority() || bSevered)
	{
		return;
	}

	bSevered = true;
	bActive = false;
	RefreshPylonVisuals();

	if (UWorld* World = GetWorld())
	{
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::SteamBurst,
			GetActorLocation() + FVector(0.0f, 0.0f, 140.0f),
			1.15f,
			EHoeTactileImpulse::ParrySpark,
			550.0f);
	}

	if (AHoeNodeGuardianBoss* Boss = OwnerBoss.Get())
	{
		Boss->NotifyConduitStateChanged();
		const int32 LeftCount = Boss->GetActiveConduitCount();
		if (InstigatorPawn)
		{
			AHoeCharacter::NotifyActorToast(
				InstigatorPawn,
				244,
				4.5f,
				LeftCount == 0 ? FColor::Green : FColor::Cyan,
				LeftCount == 0
					? FString::Printf(TEXT("[ВСЕ КОНТУРЫ СОРВАНЫ (%s)!] Ядро Узла-Хранителя ОБНАЖЕНО (урон ×1.65)!"), MethodLabel ? MethodLabel : TEXT("пробой"))
					: FString::Printf(TEXT("[Пилон #%d разомкнут (%s)] Осталось активных контуров: %d"), PylonIndex + 1, MethodLabel ? MethodLabel : TEXT("пробой"), LeftCount));
		}
	}
}

void AHoeGuardianConduitPylon::ReenergizeConduit()
{
	if (!HasAuthority())
	{
		return;
	}
	bSevered = false;
	bActive = true;
	RefreshPylonVisuals();
}

// ============================================================================
// AHoeNodeGuardianBoss
// ============================================================================

AHoeNodeGuardianBoss::AHoeNodeGuardianBoss()
{
	bAlwaysRelevant = true;
	Tags.Add(TEXT("Guardian"));

	if (UCapsuleComponent* Cap = GetCapsuleComponent())
	{
		Cap->SetCapsuleSize(78.0f, 155.0f);
	}
	if (BodyMesh)
	{
		BodyMesh->SetRelativeScale3D(FVector(1.35f, 1.35f, 2.55f));
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	BrassContainmentRingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassContainmentRingMesh"));
	BrassContainmentRingMesh->SetupAttachment(GetCapsuleComponent());
	BrassContainmentRingMesh->SetMobility(EComponentMobility::Movable);
	BrassContainmentRingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BrassContainmentRingMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 25.0f));
	BrassContainmentRingMesh->SetRelativeScale3D(FVector(1.85f, 1.85f, 0.24f));
	if (CylinderMesh.Succeeded())
	{
		BrassContainmentRingMesh->SetStaticMesh(CylinderMesh.Object);
	}

	ShoulderCrownMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShoulderCrownMesh"));
	ShoulderCrownMesh->SetupAttachment(GetCapsuleComponent());
	ShoulderCrownMesh->SetMobility(EComponentMobility::Movable);
	ShoulderCrownMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ShoulderCrownMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 92.0f));
	ShoulderCrownMesh->SetRelativeScale3D(FVector(1.65f, 2.05f, 0.36f));
	if (CubeMesh.Succeeded())
	{
		ShoulderCrownMesh->SetStaticMesh(CubeMesh.Object);
	}

	ShardHeartCoreMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShardHeartCoreMesh"));
	ShardHeartCoreMesh->SetupAttachment(GetCapsuleComponent());
	ShardHeartCoreMesh->SetMobility(EComponentMobility::Movable);
	ShardHeartCoreMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ShardHeartCoreMesh->SetRelativeLocation(FVector(42.0f, 0.0f, 52.0f));
	ShardHeartCoreMesh->SetRelativeScale3D(FVector(0.72f, 0.72f, 0.72f));
	if (SphereMesh.Succeeded())
	{
		ShardHeartCoreMesh->SetStaticMesh(SphereMesh.Object);
	}

	CorePulseLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("CorePulseLight"));
	CorePulseLight->SetupAttachment(ShardHeartCoreMesh);
	CorePulseLight->SetMobility(EComponentMobility::Movable);
	CorePulseLight->SetIntensity(6500.0f);
	CorePulseLight->SetAttenuationRadius(920.0f);
	CorePulseLight->SetLightColor(FLinearColor(0.14f, 0.92f, 0.98f));
	CorePulseLight->SetCastShadows(false);
}

void AHoeNodeGuardianBoss::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeNodeGuardianBoss, ActiveConduitCount);
	DOREPLIFETIME(AHoeNodeGuardianBoss, bOverloadPhase);
}

void AHoeNodeGuardianBoss::BeginPlay()
{
	Super::BeginPlay();
	if (bHasSilhouette)
	{
		ShoulderCrownMesh->SetHiddenInGame(true);
	}

	if (HasAuthority() && Health)
	{
		Health->SetCustomMaxHealth(420.0f);
	}

	FHoePaletteHelper::ApplySwatch(BodyMesh, EHoePaletteSwatch::ShrineBlackMetal);
	FHoePaletteHelper::ApplySwatch(ShoulderCrownMesh, EHoePaletteSwatch::WornBrass);
	RefreshGuardianVisuals();

	if (HasAuthority())
	{
		SpawnConduitPylonsServer();
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(
				DischargePulseTimerHandle,
				this,
				&AHoeNodeGuardianBoss::PulseResonanceDischargeServer,
				9.0f,
				true);

			for (TActorIterator<AHoeCharacter> It(World); It; ++It)
			{
				if (FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) <= FMath::Square(4500.0))
				{
					AHoeCharacter::NotifyActorToast(
						*It,
						245,
						6.0f,
						FColor::Orange,
						TEXT("[КЛАСС IV: УЗЕЛ-ХРАНИТЕЛЬ ПРОБУЖДЁН!] Разомкни 3 пилона вокруг ([E] / крюк «Тяга» / удары), чтобы вскрыть Ядро Осколка!"));
				}
			}
		}
	}
}

void AHoeNodeGuardianBoss::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(DischargePulseTimerHandle);
	}
	CleanupConduitPylons();
	Super::EndPlay(EndPlayReason);
}

void AHoeNodeGuardianBoss::OnRep_BossPhaseVisuals()
{
	RefreshGuardianVisuals();
}

void AHoeNodeGuardianBoss::RefreshGuardianVisuals()
{
	const bool bShielded = ActiveConduitCount > 0;
	FHoePaletteHelper::ApplySwatch(
		BrassContainmentRingMesh,
		bShielded ? EHoePaletteSwatch::ColdVeinPulse : EHoePaletteSwatch::WornBrass);

	if (bOverloadPhase)
	{
		FHoePaletteHelper::ApplySwatch(ShardHeartCoreMesh, EHoePaletteSwatch::CorruptedViolet);
		if (CorePulseLight)
		{
			CorePulseLight->SetLightColor(FLinearColor(0.68f, 0.18f, 1.0f));
			CorePulseLight->SetIntensity(bShielded ? 9000.0f : 5200.0f);
		}
	}
	else
	{
		FHoePaletteHelper::ApplySwatch(
			ShardHeartCoreMesh,
			bShielded ? EHoePaletteSwatch::ColdVeinPulse : EHoePaletteSwatch::WarmLanternGlow);
		if (CorePulseLight)
		{
			CorePulseLight->SetLightColor(bShielded ? FLinearColor(0.14f, 0.92f, 0.98f) : FLinearColor(1.0f, 0.56f, 0.16f));
			CorePulseLight->SetIntensity(bShielded ? 7500.0f : 4400.0f);
		}
	}
}

void AHoeNodeGuardianBoss::SpawnConduitPylonsServer()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority())
	{
		return;
	}

	CleanupConduitPylons();
	const FVector Center = GetActorLocation();
	constexpr float RingRadiusCm = 560.0f;

	for (int32 i = 0; i < 3; ++i)
	{
		const float AngleRad = FMath::DegreesToRadians(static_cast<float>(i) * 120.0f + 30.0f);
		FVector SpawnPos = Center + FVector(FMath::Cos(AngleRad) * RingRadiusCm, FMath::Sin(AngleRad) * RingRadiusCm, 0.0f);

		FHitResult GroundHit;
		FCollisionQueryParams TraceParams(SCENE_QUERY_STAT(GuardianPylonGround), false, this);
		if (World->LineTraceSingleByChannel(
				GroundHit,
				SpawnPos + FVector(0.0f, 0.0f, 500.0f),
				SpawnPos - FVector(0.0f, 0.0f, 900.0f),
				ECC_WorldStatic,
				TraceParams))
		{
			SpawnPos = GroundHit.ImpactPoint;
		}
		else
		{
			SpawnPos.Z = Center.Z - 150.0f;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		if (AHoeGuardianConduitPylon* Pylon = World->SpawnActor<AHoeGuardianConduitPylon>(SpawnPos, FRotator::ZeroRotator, Params))
		{
			Pylon->InitOwnerBoss(this, i);
			SpawnedPylons.Add(Pylon);
		}
	}

	RecountConduitsServer();
}

void AHoeNodeGuardianBoss::CleanupConduitPylons()
{
	for (TObjectPtr<AHoeGuardianConduitPylon>& Pylon : SpawnedPylons)
	{
		if (Pylon && !Pylon->IsActorBeingDestroyed())
		{
			Pylon->Destroy();
		}
	}
	SpawnedPylons.Empty();
}

void AHoeNodeGuardianBoss::NotifyConduitStateChanged()
{
	if (!HasAuthority())
	{
		return;
	}
	RecountConduitsServer();
}

void AHoeNodeGuardianBoss::RecountConduitsServer()
{
	int32 Count = 0;
	for (const TObjectPtr<AHoeGuardianConduitPylon>& Pylon : SpawnedPylons)
	{
		if (Pylon && !Pylon->IsSevered())
		{
			++Count;
		}
	}

	const int32 PrevCount = ActiveConduitCount;
	ActiveConduitCount = Count;
	RefreshGuardianVisuals();

	if (PrevCount > 0 && ActiveConduitCount == 0)
	{
		// Короткое оглушение Хранителя при полном обрушении контура!
		SetAttacksPaused(3.0f);
		if (UWorld* World = GetWorld())
		{
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
				World,
				EHoeSoundCue::GuardBreak,
				GetActorLocation() + FVector(0.0f, 0.0f, 80.0f),
				1.30f,
				EHoeTactileImpulse::GuardBreak,
				950.0f);
		}
	}
}

void AHoeNodeGuardianBoss::SetAttacksPaused(float Seconds)
{
	Super::SetAttacksPaused(Seconds);

	// Системный контрплей docs/12 §5: пар или мороз «Стынь» сбивает накопление резонансного выброса!
	if (HasAuthority() && bChargingDischarge)
	{
		bChargingDischarge = false;
		if (UWorld* World = GetWorld())
		{
			for (TActorIterator<AHoeCharacter> It(World); It; ++It)
			{
				if (FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) <= FMath::Square(1600.0))
				{
					AHoeCharacter::NotifyActorToast(
						*It,
						246,
						3.5f,
						FColor::Cyan,
						TEXT("[Перегрев Хранителя погашен средой!] Резонансный выброс сорван паром/«Стынью»!"));
				}
			}
		}
	}
}

void AHoeNodeGuardianBoss::OnShovedByPlayer(APawn* ShoverPawn)
{
	Super::OnShovedByPlayer(ShoverPawn);
	if (HasAuthority() && ActiveConduitCount == 0)
	{
		SetAttacksPaused(1.25f);
	}
}

float AHoeNodeGuardianBoss::ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser)
{
	if (!HasAuthority() || RawDamage <= 0.0f)
	{
		return RawDamage;
	}

	APawn* AttackerPawn = nullptr;
	if (InstigatedBy)
	{
		AttackerPawn = InstigatedBy->GetPawn();
	}
	else
	{
		AttackerPawn = Cast<APawn>(DamageCauser);
	}

	if (ActiveConduitCount > 0)
	{
		if (UWorld* World = GetWorld())
		{
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
				World,
				EHoeSoundCue::BrassAntlerRing,
				GetActorLocation() + FVector(0.0f, 0.0f, 70.0f),
				0.95f);
		}
		if (AttackerPawn)
		{
			AHoeCharacter::NotifyActorToast(
				AttackerPawn,
				247,
				2.8f,
				FColor::Silver,
				FString::Printf(TEXT("[Контур памяти поглотил 85%% удара!] Отключи пилоны вокруг Хранителя (%d/3 активны)"), ActiveConduitCount));
		}
		return FMath::Max(1.0f, RawDamage * 0.15f);
	}

	const float ExposedDamage = RawDamage * 1.65f;

	// Фаза III: при падении ниже 35% HP Хранитель один раз реактивирует аварийный пилон и переходит в Перегрузку Шва!
	if (!bOverloadTriggeredServer && Health && (Health->GetCurrent() - ExposedDamage) <= Health->GetMax() * 0.35f)
	{
		bOverloadTriggeredServer = true;
		bOverloadPhase = true;
		if (SpawnedPylons.Num() > 0 && SpawnedPylons[0])
		{
			SpawnedPylons[0]->ReenergizeConduit();
		}
		RecountConduitsServer();

		if (UWorld* World = GetWorld())
		{
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
				World,
				EHoeSoundCue::FogChimeManifest,
				GetActorLocation() + FVector(0.0f, 0.0f, 95.0f),
				1.25f,
				EHoeTactileImpulse::ResonanceTremor,
				1200.0f);

			for (TActorIterator<AHoeCharacter> It(World); It; ++It)
			{
				if (FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) <= FMath::Square(2600.0))
				{
					AHoeCharacter::NotifyActorToast(
						*It,
						245,
						5.0f,
						FColor::Magenta,
						TEXT("[ФАЗА III — ПЕРЕГРУЗКА ОСКОЛКА!] Хранитель перезапустил аварийный пилон #1 — сорви его для добивания!"));
				}
			}
		}
	}

	return ExposedDamage;
}

void AHoeNodeGuardianBoss::AttackCycle()
{
	if (!HasAuthority() || IsAttacksPaused() || (Health && !Health->IsAlive()))
	{
		return;
	}
	Super::AttackCycle();
}

void AHoeNodeGuardianBoss::ExecuteStrike()
{
	if (!HasAuthority() || IsAttacksPaused() || (Health && !Health->IsAlive()))
	{
		return;
	}

	APawn* TargetPawn = FindNearestPlayerPawn();
	if (!TargetPawn)
	{
		return;
	}

	const double DistSq = FVector::DistSquared(TargetPawn->GetActorLocation(), GetActorLocation());
	if (DistSq > FMath::Square(340.0))
	{
		return;
	}

	const float StrikeDmg = bOverloadPhase ? 38.0f : 30.0f;
	FDamageEvent DmgEvent;
	TargetPawn->TakeDamage(StrikeDmg, DmgEvent, GetController(), this);

	if (UWorld* World = GetWorld())
	{
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			World,
			EHoeSoundCue::HeavyImpact,
			TargetPawn->GetActorLocation(),
			1.20f,
			EHoeTactileImpulse::HeavyStrike,
			420.0f);
	}
}

void AHoeNodeGuardianBoss::PulseResonanceDischargeServer()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority() || IsAttacksPaused() || (Health && !Health->IsAlive()))
	{
		return;
	}

	// Сначала предупреждающий заряд; через цикл — разряд (сбивается паром или «Стынью»!).
	if (!bChargingDischarge)
	{
		bChargingDischarge = true;
		for (TActorIterator<AHoeCharacter> It(World); It; ++It)
		{
			if (FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) <= FMath::Square(1400.0))
			{
				AHoeCharacter::NotifyActorToast(
					*It,
					246,
					4.0f,
					FColor::Orange,
					TEXT("[Узел-Хранитель копит волну Жилы (9 м)!] Выйди из круга или остуди его «Стынью» / паром!"));
			}
		}
		return;
	}

	bChargingDischarge = false;
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::SteamBurst,
		GetActorLocation() + FVector(0.0f, 0.0f, 60.0f),
		1.35f,
		EHoeTactileImpulse::ResonanceTremor,
		1100.0f);

	for (TActorIterator<AHoeCharacter> It(World); It; ++It)
	{
		AHoeCharacter* Char = *It;
		if (!Char || FVector::DistSquared(Char->GetActorLocation(), GetActorLocation()) > FMath::Square(900.0))
		{
			continue;
		}
		FDamageEvent WaveDmg;
		Char->TakeDamage(24.0f, WaveDmg, GetController(), this);
		if (UHoeTaintComponent* Taint = Char->FindComponentByClass<UHoeTaintComponent>())
		{
			if (!Taint->IsEchoPathActive())
			{
				Taint->AddTaint(2);
			}
		}
	}
}

void AHoeNodeGuardianBoss::GrantBestiaryDrops(APawn* KillerPawn)
{
	if (!HasAuthority() || bRewardsDistributed)
	{
		return;
	}
	bRewardsDistributed = true;

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	int32 RewardedPlayers = 0;
	for (TActorIterator<AHoeCharacter> It(World); It; ++It)
	{
		AHoeCharacter* Participant = *It;
		if (!Participant)
		{
			continue;
		}
		if (Participant != KillerPawn &&
			FVector::DistSquared(Participant->GetActorLocation(), GetActorLocation()) > FMath::Square(3800.0))
		{
			continue;
		}

		++RewardedPlayers;
		if (UHoeInventoryComponent* Inv = Participant->FindComponentByClass<UHoeInventoryComponent>())
		{
			Inv->AddItem(FHoeCraftLibrary::VeinId(), 4);
			Inv->AddItem(FHoeCraftLibrary::BrassId(), 4);
		}
		if (UHoeSocialEconomyComponent* Econ = Participant->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			Econ->AddWheels(90, TEXT("Упокоение Узла-Хранителя [Класс IV]"));
			if (Participant != KillerPawn)
			{
				Econ->NotifyEnemyKilled(this);
			}
		}
		if (UHoeFactionComponent* Fac = Participant->FindComponentByClass<UHoeFactionComponent>())
		{
			Fac->AddRep(UHoeFactionComponent::EternalTrainFactionId, 5);
			Fac->AddRep(UHoeFactionComponent::TinkersFactionId, 5);
			Fac->AddRep(UHoeFactionComponent::SynodFactionId, 4);
		}
		if (UHoeMasteryComponent* Mastery = Participant->FindComponentByClass<UHoeMasteryComponent>())
		{
			Mastery->GrantProfessionXp(EHoeProfessionId::VeinCarver, 35);
			Mastery->GrantProfessionXp(EHoeProfessionId::BeastHunter, 35);
		}
		if (UHoeVwsCompartmentComponent* VwsComp = Participant->FindComponentByClass<UHoeVwsCompartmentComponent>())
		{
			VwsComp->UnlockTrophy(2, TEXT("NodeGuardianClassIV"));
		}
		if (UHoeCombatSettings::Get().bEnableAutoPersistence)
		{
			if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persist->SaveCharacterSnapshot(Participant, TEXT("GuardianBossDefeated"));
			}
		}

		AHoeCharacter::NotifyActorToast(
			Participant,
			245,
			7.0f,
			FColor::Green,
			TEXT("[УЗЕЛ-ХРАНИТЕЛЬ КЛАССА IV ПОВЕРЖЕН!] Кооп-награда: +4 живой жилы, +4 латуни, +90 колёс, Состав/Жестянщики +5, Синод +4!"));
	}

	UHoeSeasonSubsystem::AddContribution(World, KillerPawn, EHoeCampaignRoleTrack::CombatAndSeam, 120, TEXT("Победа над Узлом-Хранителем [Класс IV]"), false);

	UE_LOG(LogHoeGuardianBoss, Log, TEXT("[HOE] Узел-Хранитель Класса IV повержен (кооп-участников награждено: %d)"), RewardedPlayers);
}

void AHoeNodeGuardianBoss::HandleDied()
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(DischargePulseTimerHandle);
	}
	CleanupConduitPylons();
	Super::HandleDied();
}
