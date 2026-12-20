#include "Train/HoeCompartmentRack.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

// ============================================================================
// AHoeCompartmentRack
// ============================================================================

AHoeCompartmentRack::AHoeCompartmentRack()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	InteractableTag = TEXT("Личное купе VWS [E — отдых/сейф · H — вклад/стиль]");

	InteractSphere = CreateDefaultSubobject<USphereComponent>(TEXT("InteractSphere"));
	InteractSphere->InitSphereRadius(240.0f);
	InteractSphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	InteractSphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	InteractSphere->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	InteractSphere->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	RootComponent = InteractSphere;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	BerthFrameMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BerthFrameMesh"));
	BerthFrameMesh->SetupAttachment(RootComponent);
	BerthFrameMesh->SetMobility(EComponentMobility::Movable);
	BerthFrameMesh->SetRelativeLocation(FVector(-35.0f, 0.0f, -32.0f));
	BerthFrameMesh->SetRelativeScale3D(FVector(1.75f, 0.82f, 0.42f));
	BerthFrameMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		BerthFrameMesh->SetStaticMesh(CubeMesh.Object);
	}

	SafeChestMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SafeChestMesh"));
	SafeChestMesh->SetupAttachment(RootComponent);
	SafeChestMesh->SetMobility(EComponentMobility::Movable);
	SafeChestMesh->SetRelativeLocation(FVector(88.0f, -8.0f, -26.0f));
	SafeChestMesh->SetRelativeScale3D(FVector(0.68f, 0.56f, 0.52f));
	SafeChestMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		SafeChestMesh->SetStaticMesh(CubeMesh.Object);
	}

	TrophyShelfMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TrophyShelfMesh"));
	TrophyShelfMesh->SetupAttachment(RootComponent);
	TrophyShelfMesh->SetMobility(EComponentMobility::Movable);
	TrophyShelfMesh->SetRelativeLocation(FVector(10.0f, 24.0f, 44.0f));
	TrophyShelfMesh->SetRelativeScale3D(FVector(1.85f, 0.28f, 0.10f));
	TrophyShelfMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		TrophyShelfMesh->SetStaticMesh(CubeMesh.Object);
	}

	auto CreateTrophyRelic = [this](const TCHAR* Name, UStaticMesh* MeshAsset, const FVector& RelLoc, const FVector& RelScale) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetRelativeLocation(RelLoc);
		Comp->SetRelativeScale3D(RelScale);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetVisibility(false);
		if (MeshAsset)
		{
			Comp->SetStaticMesh(MeshAsset);
		}
		return Comp;
	};

	TrophyRelic0Mesh = CreateTrophyRelic(TEXT("TrophyRelic0Mesh"), ConeMesh.Succeeded() ? ConeMesh.Object : nullptr, FVector(-55.0f, 24.0f, 64.0f), FVector(0.20f, 0.20f, 0.34f));
	TrophyRelic1Mesh = CreateTrophyRelic(TEXT("TrophyRelic1Mesh"), CylinderMesh.Succeeded() ? CylinderMesh.Object : nullptr, FVector(-12.0f, 24.0f, 64.0f), FVector(0.22f, 0.22f, 0.34f));
	TrophyRelic2Mesh = CreateTrophyRelic(TEXT("TrophyRelic2Mesh"), SphereMesh.Succeeded() ? SphereMesh.Object : nullptr, FVector(32.0f, 24.0f, 66.0f), FVector(0.28f, 0.28f, 0.28f));
	TrophyRelic3Mesh = CreateTrophyRelic(TEXT("TrophyRelic3Mesh"), ConeMesh.Succeeded() ? ConeMesh.Object : nullptr, FVector(76.0f, 24.0f, 66.0f), FVector(0.26f, 0.26f, 0.42f));

	BerthWarmLamp = CreateDefaultSubobject<UPointLightComponent>(TEXT("BerthWarmLamp"));
	BerthWarmLamp->SetupAttachment(RootComponent);
	BerthWarmLamp->SetMobility(EComponentMobility::Movable);
	BerthWarmLamp->SetRelativeLocation(FVector(10.0f, -15.0f, 92.0f));
	BerthWarmLamp->SetLightColor(FLinearColor(1.0f, 0.66f, 0.24f));
	BerthWarmLamp->SetIntensity(2800.0f);
	BerthWarmLamp->SetAttenuationRadius(420.0f);
	BerthWarmLamp->SetCastShadows(false);
}

void AHoeCompartmentRack::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeCompartmentRack, DisplayedStyle);
	DOREPLIFETIME(AHoeCompartmentRack, DisplayedTrophyMask);
}

void AHoeCompartmentRack::BeginPlay()
{
	Super::BeginPlay();
	FHoeArtKit::SwapMesh(BerthFrameMesh, TEXT("SM_Kit_Berth"), FTransform(FVector(-35.0f, 0.0f, -48.0f)));
	RefreshCompartmentVisuals();
}

void AHoeCompartmentRack::ApplyGreyboxPalette()
{
	RefreshCompartmentVisuals();
}

void AHoeCompartmentRack::OnRep_VisualState()
{
	RefreshCompartmentVisuals();
}

void AHoeCompartmentRack::RefreshCompartmentVisuals()
{
	UWorld* RackWorld = GetWorld();
	if (!RackWorld || RackWorld->GetNetMode() == NM_DedicatedServer || HasAnyFlags(RF_ClassDefaultObject))
	{
		return;
	}

	EHoePaletteSwatch BerthSwatch = EHoePaletteSwatch::TarredTimber;
	EHoePaletteSwatch ChestSwatch = EHoePaletteSwatch::WornBrass;
	FLinearColor LampCol(1.0f, 0.66f, 0.24f);

	switch (DisplayedStyle)
	{
		case EHoeCompartmentStyle::SynodBrass:
			BerthSwatch = EHoePaletteSwatch::WornBrass;
			ChestSwatch = EHoePaletteSwatch::KilnBrick;
			LampCol = FLinearColor(1.0f, 0.78f, 0.34f);
			break;
		case EHoeCompartmentStyle::BaronyStone:
			BerthSwatch = EHoePaletteSwatch::Fieldstone;
			ChestSwatch = EHoePaletteSwatch::RailSteel;
			LampCol = FLinearColor(0.96f, 0.62f, 0.26f);
			break;
		case EHoeCompartmentStyle::CarverVeinSilk:
			BerthSwatch = EHoePaletteSwatch::CorruptedViolet;
			ChestSwatch = EHoePaletteSwatch::ShrineBlackMetal;
			LampCol = FLinearColor(0.32f, 0.90f, 0.96f);
			break;
		case EHoeCompartmentStyle::AshwoodTimber:
		default:
			break;
	}

	FHoePaletteHelper::ApplySwatch(BerthFrameMesh, BerthSwatch);
	FHoePaletteHelper::ApplySwatch(SafeChestMesh, ChestSwatch);
	FHoePaletteHelper::ApplySwatch(TrophyShelfMesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(TrophyRelic0Mesh, EHoePaletteSwatch::WarmLanternGlow);
	FHoePaletteHelper::ApplySwatch(TrophyRelic1Mesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(TrophyRelic2Mesh, EHoePaletteSwatch::ColdVeinPulse);
	FHoePaletteHelper::ApplySwatch(TrophyRelic3Mesh, EHoePaletteSwatch::CorruptedViolet);

	if (TrophyRelic0Mesh) { TrophyRelic0Mesh->SetVisibility((DisplayedTrophyMask & (1 << 0)) != 0); }
	if (TrophyRelic1Mesh) { TrophyRelic1Mesh->SetVisibility((DisplayedTrophyMask & (1 << 1)) != 0); }
	if (TrophyRelic2Mesh) { TrophyRelic2Mesh->SetVisibility((DisplayedTrophyMask & (1 << 2)) != 0); }
	if (TrophyRelic3Mesh) { TrophyRelic3Mesh->SetVisibility((DisplayedTrophyMask & (1 << 3)) != 0); }

	if (BerthWarmLamp)
	{
		BerthWarmLamp->SetLightColor(LampCol);
	}
}

void AHoeCompartmentRack::Interact(APawn* Interactor)
{
	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	UHoeVwsCompartmentComponent* VwsComp = Interactor->FindComponentByClass<UHoeVwsCompartmentComponent>();
	if (!VwsComp)
	{
		return;
	}

	FString Feedback;
	FColor ToastCol = FColor::Green;
	if (VwsComp->TryInteractCompartment(Feedback, ToastCol))
	{
		DisplayedStyle = VwsComp->GetCompartmentStyle();
		DisplayedTrophyMask = VwsComp->GetTrophyMask();
		RefreshCompartmentVisuals();
		AHoeCharacter::NotifyActorToast(Interactor, 253, 5.8f, ToastCol, Feedback);
	}
}

// ============================================================================
// AHoeGuildPlatformAnvil
// ============================================================================

AHoeGuildPlatformAnvil::AHoeGuildPlatformAnvil()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	InteractableTag = TEXT("Цеховая платформа VWS [E — паёк/учредить · H — апгрейд]");

	InteractSphere = CreateDefaultSubobject<USphereComponent>(TEXT("InteractSphere"));
	InteractSphere->InitSphereRadius(240.0f);
	InteractSphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	InteractSphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	InteractSphere->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	InteractSphere->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	RootComponent = InteractSphere;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	AnvilBaseMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AnvilBaseMesh"));
	AnvilBaseMesh->SetupAttachment(RootComponent);
	AnvilBaseMesh->SetMobility(EComponentMobility::Movable);
	AnvilBaseMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -26.0f));
	AnvilBaseMesh->SetRelativeScale3D(FVector(0.86f, 0.62f, 0.56f));
	AnvilBaseMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		AnvilBaseMesh->SetStaticMesh(CubeMesh.Object);
	}

	BrassPressMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassPressMesh"));
	BrassPressMesh->SetupAttachment(RootComponent);
	BrassPressMesh->SetMobility(EComponentMobility::Movable);
	BrassPressMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 18.0f));
	BrassPressMesh->SetRelativeScale3D(FVector(0.46f, 0.46f, 0.40f));
	BrassPressMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CylinderMesh.Succeeded())
	{
		BrassPressMesh->SetStaticMesh(CylinderMesh.Object);
	}

	GuildBannerPoleMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GuildBannerPoleMesh"));
	GuildBannerPoleMesh->SetupAttachment(RootComponent);
	GuildBannerPoleMesh->SetMobility(EComponentMobility::Movable);
	GuildBannerPoleMesh->SetRelativeLocation(FVector(-48.0f, 18.0f, 52.0f));
	GuildBannerPoleMesh->SetRelativeScale3D(FVector(0.08f, 0.08f, 1.95f));
	GuildBannerPoleMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CylinderMesh.Succeeded())
	{
		GuildBannerPoleMesh->SetStaticMesh(CylinderMesh.Object);
	}

	GuildBannerClothMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GuildBannerClothMesh"));
	GuildBannerClothMesh->SetupAttachment(RootComponent);
	GuildBannerClothMesh->SetMobility(EComponentMobility::Movable);
	GuildBannerClothMesh->SetRelativeLocation(FVector(-18.0f, 18.0f, 92.0f));
	GuildBannerClothMesh->SetRelativeScale3D(FVector(0.55f, 0.05f, 0.72f));
	GuildBannerClothMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		GuildBannerClothMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeGuildPlatformAnvil::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeGuildPlatformAnvil, DisplayedPlatformTier);
}

void AHoeGuildPlatformAnvil::BeginPlay()
{
	Super::BeginPlay();
	RefreshAnvilVisuals();
}

void AHoeGuildPlatformAnvil::ApplyGreyboxPalette()
{
	RefreshAnvilVisuals();
}

void AHoeGuildPlatformAnvil::OnRep_PlatformTier()
{
	RefreshAnvilVisuals();
}

void AHoeGuildPlatformAnvil::RefreshAnvilVisuals()
{
	UWorld* AnvilWorld = GetWorld();
	if (!AnvilWorld || AnvilWorld->GetNetMode() == NM_DedicatedServer || HasAnyFlags(RF_ClassDefaultObject))
	{
		return;
	}

	FHoePaletteHelper::ApplySwatch(AnvilBaseMesh, EHoePaletteSwatch::RailSteel);
	FHoePaletteHelper::ApplySwatch(BrassPressMesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(GuildBannerPoleMesh, EHoePaletteSwatch::WornBrass);

	const EHoePaletteSwatch BannerSwatch =
		(DisplayedPlatformTier >= 3) ? EHoePaletteSwatch::ColdVeinPulse :
		(DisplayedPlatformTier == 2) ? EHoePaletteSwatch::WornBrass :
		                               EHoePaletteSwatch::KilnBrick;
	FHoePaletteHelper::ApplySwatch(GuildBannerClothMesh, BannerSwatch);
}

void AHoeGuildPlatformAnvil::Interact(APawn* Interactor)
{
	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	UWorld* AnvilWorld = GetWorld();
	AHoeRegionEconomyManager* RegionMgr = AHoeRegionEconomyManager::GetOrSpawn(AnvilWorld);
	UHoeSocialEconomyComponent* EconComp = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* InvComp = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeMasteryComponent* MasteryComp = Interactor->FindComponentByClass<UHoeMasteryComponent>();
	if (!RegionMgr || !EconComp)
	{
		return;
	}

	// Если игрок ещё не в цехе — сразу учреждаем/принимаем на борту Вечного Состава.
	if (EconComp->GetGuildId() <= 0)
	{
		FString JoinMsg;
		const bool bJoined = RegionMgr->TryJoinOrFoundGuild(Interactor, JoinMsg);
		AHoeCharacter::NotifyActorToast(Interactor, 254, 5.5f, bJoined ? FColor::Green : FColor::Orange, JoinMsg);
		return;
	}

	const FHoeGuildRecord* GuildRec = RegionMgr->FindGuildById(EconComp->GetGuildId());
	const int32 CurTier = GuildRec ? FMath::Clamp(GuildRec->PlatformTier, 1, 3) : 1;
	DisplayedPlatformTier = CurTier;

	if (EconComp->GetOpMode() == EHoeEconomyOpMode::Contribute)
	{
		FString UpgMsg;
		const bool bOk = RegionMgr->TryUpgradeGuildPlatform(Interactor, UpgMsg);
		const FHoeGuildRecord* UpdatedGuild = RegionMgr->FindGuildById(EconComp->GetGuildId());
		DisplayedPlatformTier = UpdatedGuild ? FMath::Clamp(UpdatedGuild->PlatformTier, 1, 3) : CurTier;
		RefreshAnvilVisuals();

		if (bOk)
		{
			UHoeSeasonSubsystem::AddContribution(
				AnvilWorld,
				Interactor,
				EHoeCampaignRoleTrack::CraftAndLine,
				60,
				TEXT("Модернизация цеховой платформы VWS"),
				false);
			if (MasteryComp)
			{
				MasteryComp->GrantProfessionXp(EHoeProfessionId::Blacksmith, 18);
			}
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
				AnvilWorld,
				EHoeSoundCue::ParryClang,
				GetActorLocation(),
				0.9f);
		}
		AHoeCharacter::NotifyActorToast(Interactor, 254, 5.5f, bOk ? FColor::Yellow : FColor::Orange, UpgMsg);
	}
	else
	{
		const double NowSec = AnvilWorld ? AnvilWorld->GetTimeSeconds() : 0.0;
		const double* LastPtr = LastRationClaimServerTime.Find(Interactor);
		if (LastPtr && (NowSec - *LastPtr) < 45.0)
		{
			const int32 WaitSec = FMath::CeilToInt(45.0 - (NowSec - *LastPtr));
			AHoeCharacter::NotifyActorToast(
				Interactor,
				254,
				4.5f,
				FColor::Silver,
				FString::Printf(TEXT("[ЦЕХОВАЯ ПЛАТФОРМА Тир %d/3] Следующий прокат через %d с ([H] — режим модернизации цеха)"),
					DisplayedPlatformTier, WaitSec));
			return;
		}

		LastRationClaimServerTime.Add(Interactor, NowSec);
		if (InvComp)
		{
			InvComp->AddItem(FHoeCraftLibrary::BrassId(), DisplayedPlatformTier);
		}
		AHoeCharacter::NotifyActorToast(
			Interactor,
			254,
			5.2f,
			FColor::Green,
			FString::Printf(TEXT("[ЦЕХОВАЯ ПЛАТФОРМА «%s» · Тир %d/3] Выдан цеховой прокат +%d латуни ([H] + [E] — апгрейд и вклад в S1)"),
				*EconComp->GetGuildName(), DisplayedPlatformTier, DisplayedPlatformTier));

		if (UHoePersistenceSubsystem* Persist = AnvilWorld->GetSubsystem<UHoePersistenceSubsystem>())
		{
			if (const AHoeCharacter* CharOwner = Cast<AHoeCharacter>(Interactor))
			{
				Persist->SaveCharacterSnapshot(CharOwner, TEXT("GuildPlatformRation"));
			}
		}
	}
}

// ============================================================================
// AHoeVwsPavilion
// ============================================================================

AHoeVwsPavilion::AHoeVwsPavilion()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* MeshAsset = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;

	auto MakeBlock = [this, MeshAsset](const TCHAR* Name, const FVector& Loc, const FVector& Scale, bool bWalkable) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetRelativeLocation(Loc);
		Comp->SetRelativeScale3D(Scale);
		if (MeshAsset)
		{
			Comp->SetStaticMesh(MeshAsset);
		}
		if (bWalkable)
		{
			Comp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			Comp->SetCollisionObjectType(ECC_WorldStatic);
			Comp->SetCollisionResponseToAllChannels(ECR_Block);
			Comp->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		}
		else
		{
			Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		return Comp;
	};

	DeckFloorMesh = MakeBlock(TEXT("DeckFloorMesh"), FVector(0.0f, 0.0f, 16.0f), FVector(6.40f, 3.20f, 0.32f), true);
	StepMesh = MakeBlock(TEXT("StepMesh"), FVector(0.0f, -180.0f, 8.0f), FVector(4.20f, 0.45f, 0.16f), true);
	BackWallMesh = MakeBlock(TEXT("BackWallMesh"), FVector(0.0f, 152.0f, 110.0f), FVector(6.40f, 0.16f, 1.56f), true);
	RoofCanopyMesh = MakeBlock(TEXT("RoofCanopyMesh"), FVector(0.0f, 0.0f, 290.0f), FVector(6.40f, 3.20f, 0.14f), false);

	PavilionLantern = CreateDefaultSubobject<UPointLightComponent>(TEXT("PavilionLantern"));
	PavilionLantern->SetupAttachment(RootComponent);
	PavilionLantern->SetRelativeLocation(FVector(0.0f, 0.0f, 248.0f));
	PavilionLantern->SetLightColor(FLinearColor(1.0f, 0.66f, 0.24f));
	PavilionLantern->SetIntensity(4500.0f);
	PavilionLantern->SetAttenuationRadius(700.0f);
	PavilionLantern->SetCastShadows(false);
}

void AHoeVwsPavilion::BeginPlay()
{
	Super::BeginPlay();

	UWorld* PavWorld = GetWorld();
	if (PavWorld && PavWorld->GetNetMode() != NM_DedicatedServer && !HasAnyFlags(RF_ClassDefaultObject))
	{
		FHoePaletteHelper::ApplySwatch(DeckFloorMesh, EHoePaletteSwatch::RailSteel);
		FHoePaletteHelper::ApplySwatch(StepMesh, EHoePaletteSwatch::WornBrass);
		FHoePaletteHelper::ApplySwatch(BackWallMesh, EHoePaletteSwatch::WaxedCanvas);
		FHoePaletteHelper::ApplySwatch(RoofCanopyMesh, EHoePaletteSwatch::TarredTimber);
	}

	if (HasAuthority() && PavWorld)
	{
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		SpawnParams.ObjectFlags |= RF_Transient;

		if (AHoeCompartmentRack* Rack = PavWorld->SpawnActor<AHoeCompartmentRack>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams))
		{
			Rack->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Rack->SetActorRelativeLocation(FVector(-165.0f, 88.0f, 84.0f));
		}
		if (AHoeGuildPlatformAnvil* Anvil = PavWorld->SpawnActor<AHoeGuildPlatformAnvil>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams))
		{
			Anvil->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Anvil->SetActorRelativeLocation(FVector(175.0f, 88.0f, 84.0f));
		}
	}
}
