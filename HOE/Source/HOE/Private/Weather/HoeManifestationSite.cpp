#include "Weather/HoeManifestationSite.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Bestiary/HoeBrassStagEnemy.h"
#include "Bestiary/HoeEchoPilgrim.h"
#include "Campaign/HoeSeasonCampaignManager.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Enemy/HoePressurerEnemy.h"
#include "Enemy/HoeShieldbearerEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeFireGrid.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Interaction/HoeSteamVent.h"
#include "Settings/HoeCombatSettings.h"
#include "Visual/HoePaletteHelper.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeManifestation, Log, All);

AHoeManifestationSite::AHoeManifestationSite()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("ManifestationSite");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	PedestalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PedestalMesh"));
	PedestalMesh->SetupAttachment(RootComponent);
	PedestalMesh->SetMobility(EComponentMobility::Movable);
	PedestalMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 25.0f));
	PedestalMesh->SetRelativeScale3D(FVector(1.50f, 1.50f, 0.50f));
	PedestalMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PedestalMesh->SetCollisionObjectType(ECC_WorldDynamic);
	PedestalMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	PedestalMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	if (CubeMesh.Succeeded())
	{
		PedestalMesh->SetStaticMesh(CubeMesh.Object);
	}

	CoreMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoreMesh"));
	CoreMesh->SetupAttachment(RootComponent);
	CoreMesh->SetMobility(EComponentMobility::Movable);
	CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 130.0f));
	CoreMesh->SetRelativeScale3D(FVector(0.75f, 0.75f, 1.80f));
	CoreMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	CoreMesh->SetCollisionObjectType(ECC_WorldDynamic);
	CoreMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	CoreMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	if (CylinderMesh.Succeeded())
	{
		CoreMesh->SetStaticMesh(CylinderMesh.Object);
	}

	CrownMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CrownMesh"));
	CrownMesh->SetupAttachment(RootComponent);
	CrownMesh->SetMobility(EComponentMobility::Movable);
	CrownMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 245.0f));
	CrownMesh->SetRelativeScale3D(FVector(0.90f, 0.90f, 0.90f));
	CrownMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (SphereMesh.Succeeded())
	{
		CrownMesh->SetStaticMesh(SphereMesh.Object);
	}

	SiteAccentLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("SiteAccentLight"));
	SiteAccentLight->SetupAttachment(RootComponent);
	SiteAccentLight->SetMobility(EComponentMobility::Movable);
	SiteAccentLight->SetRelativeLocation(FVector(0.0f, 0.0f, 210.0f));
	SiteAccentLight->SetLightColor(FLinearColor(0.12f, 0.92f, 0.95f));
	SiteAccentLight->SetIntensity(14000.0f);
	SiteAccentLight->SetAttenuationRadius(1350.0f);
	SiteAccentLight->SetCastShadows(false);
}

void AHoeManifestationSite::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeManifestationSite, ManifestationType);
	DOREPLIFETIME(AHoeManifestationSite, bResolved);
}

void AHoeManifestationSite::InitManifestation(EHoeManifestationType InType)
{
	ManifestationType = InType;
	UpdateVisualLayout();
}

const TCHAR* AHoeManifestationSite::GetTypeName(EHoeManifestationType Type)
{
	switch (Type)
	{
		case EHoeManifestationType::FogChime:    return TEXT("Звон тумана");
		case EHoeManifestationType::ColonyStack: return TEXT("Стог");
		case EHoeManifestationType::CrownDrop:   return TEXT("Капля Венца");
		case EHoeManifestationType::VeinRift:    return TEXT("Излом жил");
		case EHoeManifestationType::ShardBreath: return TEXT("Первый Вдох Осколка");
		case EHoeManifestationType::MirrorTide:  return TEXT("Зеркальный прилив Капища");
		default:                                 return TEXT("нет");
	}
}

const TCHAR* AHoeManifestationSite::GetTypeLoreHint(EHoeManifestationType Type)
{
	switch (Type)
	{
		case EHoeManifestationType::FogChime:
			return TEXT("бор оглох от звона — разряди обелиск [E] до схода пелены");
		case EHoeManifestationType::ColonyStack:
			return TEXT("колониальный рой у гнезда — подави ядро Стога [E / удар]");
		case EHoeManifestationType::CrownDrop:
			return TEXT("упал раскалённый осколок Венца в огне — расколи ядро руды [E / удар]");
		case EHoeManifestationType::VeinRift:
			return TEXT("прорыв Шва и паровой гейзер — наложи пломбу на Излом [E]");
		case EHoeManifestationType::ShardBreath:
			return TEXT("купол малой гравитации Ковчега — сними гармонику Осколка [E]");
		case EHoeManifestationType::MirrorTide:
			return TEXT("вышел паломник-Эхо у алтаря — сверши обряд пощады [E] без крови");
		default:
			return TEXT("");
	}
}

void AHoeManifestationSite::BeginPlay()
{
	Super::BeginPlay();

	UpdateVisualLayout();
	AHoeWeatherDirector::RefreshCharacterGravity(GetWorld());

	// Для «Первого Вдоха Осколка» обновляем вход/выход игроков из купола гравитации каждые 0.35 с на сервере и клиентах.
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().SetTimer(
			GravityRefreshTimerHandle,
			FTimerDelegate::CreateWeakLambda(this, [this]()
			{
				if (ManifestationType == EHoeManifestationType::ShardBreath && !bResolved)
				{
					AHoeWeatherDirector::RefreshCharacterGravity(GetWorld());
				}
			}),
			0.35f,
			true);
	}

	if (!HasAuthority())
	{
		return;
	}

	SpawnManifestationEntourage();
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		GetWorld(),
		EHoeSoundCue::FogChimeManifest,
		GetActorLocation(),
		1.05f,
		EHoeTactileImpulse::ResonanceTremor,
		1600.0f);

	const float Lifetime = FMath::Max(20.0f, UHoeCombatSettings::Get().ManifestationDurationSeconds);
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().SetTimer(
			ExpireTimerHandle,
			this,
			&AHoeManifestationSite::ExpireUnresolved,
			Lifetime,
			false);
	}
}

void AHoeManifestationSite::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ExpireTimerHandle);
		World->GetTimerManager().ClearTimer(GravityRefreshTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
	AHoeWeatherDirector::RefreshCharacterGravity(GetWorld());
}

void AHoeManifestationSite::OnRep_Manifestation()
{
	UpdateVisualLayout();
	AHoeWeatherDirector::RefreshCharacterGravity(GetWorld());
}

void AHoeManifestationSite::UpdateVisualLayout()
{
	if (!PedestalMesh || !CoreMesh || !CrownMesh)
	{
		return;
	}

	if (bResolved)
	{
		CoreMesh->SetVisibility(false);
		CrownMesh->SetVisibility(false);
		PedestalMesh->SetRelativeScale3D(FVector(1.20f, 1.20f, 0.22f));
		FHoePaletteHelper::ApplySwatch(PedestalMesh, EHoePaletteSwatch::Fieldstone);
		if (SiteAccentLight)
		{
			SiteAccentLight->SetVisibility(false);
		}
		return;
	}

	CoreMesh->SetVisibility(true);
	CrownMesh->SetVisibility(true);
	if (SiteAccentLight)
	{
		SiteAccentLight->SetVisibility(true);
	}

	switch (ManifestationType)
	{
		case EHoeManifestationType::FogChime:
			// Высокий узкий обелиск-камертон.
			PedestalMesh->SetRelativeScale3D(FVector(1.20f, 1.20f, 0.40f));
			CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 155.0f));
			CoreMesh->SetRelativeRotation(FRotator::ZeroRotator);
			CoreMesh->SetRelativeScale3D(FVector(0.42f, 0.42f, 2.50f));
			CrownMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 295.0f));
			CrownMesh->SetRelativeScale3D(FVector(0.75f, 0.75f, 0.75f));
			break;

		case EHoeManifestationType::ColonyStack:
			// Приземистый колониальный курган «Стога».
			PedestalMesh->SetRelativeScale3D(FVector(2.10f, 2.10f, 0.65f));
			CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 110.0f));
			CoreMesh->SetRelativeRotation(FRotator(8.0f, 0.0f, -6.0f));
			CoreMesh->SetRelativeScale3D(FVector(1.35f, 1.35f, 1.30f));
			CrownMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 195.0f));
			CrownMesh->SetRelativeScale3D(FVector(1.25f, 1.25f, 0.85f));
			break;

		case EHoeManifestationType::CrownDrop:
			// Упавший под углом метеорит «Капли Венца».
			PedestalMesh->SetRelativeScale3D(FVector(1.85f, 1.85f, 0.30f));
			CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 95.0f));
			CoreMesh->SetRelativeRotation(FRotator(28.0f, 15.0f, 18.0f));
			CoreMesh->SetRelativeScale3D(FVector(1.10f, 1.10f, 1.45f));
			CrownMesh->SetRelativeLocation(FVector(25.0f, 10.0f, 165.0f));
			CrownMesh->SetRelativeScale3D(FVector(1.15f, 1.15f, 1.15f));
			break;

		case EHoeManifestationType::VeinRift:
			// Расколотая жильная щель «Излома».
			PedestalMesh->SetRelativeScale3D(FVector(2.20f, 0.95f, 0.45f));
			CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 120.0f));
			CoreMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 14.0f));
			CoreMesh->SetRelativeScale3D(FVector(0.65f, 0.65f, 1.90f));
			CrownMesh->SetRelativeLocation(FVector(-18.0f, 0.0f, 225.0f));
			CrownMesh->SetRelativeScale3D(FVector(0.80f, 0.80f, 0.80f));
			break;

		case EHoeManifestationType::ShardBreath:
			// Парящий в воздухе Осколок Ковчега (купол невесомости).
			PedestalMesh->SetRelativeScale3D(FVector(1.40f, 1.40f, 0.25f));
			CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 195.0f));
			CoreMesh->SetRelativeRotation(FRotator(22.0f, 45.0f, 22.0f));
			CoreMesh->SetRelativeScale3D(FVector(0.85f, 0.85f, 1.20f));
			CrownMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 305.0f));
			CrownMesh->SetRelativeScale3D(FVector(1.05f, 1.05f, 1.05f));
			break;

		case EHoeManifestationType::MirrorTide:
		default:
			// Зеркальный алтарь-монолит у Капища.
			PedestalMesh->SetRelativeScale3D(FVector(1.75f, 1.75f, 0.35f));
			CoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 135.0f));
			CoreMesh->SetRelativeRotation(FRotator::ZeroRotator);
			CoreMesh->SetRelativeScale3D(FVector(0.28f, 1.45f, 2.00f));
			CrownMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 255.0f));
			CrownMesh->SetRelativeScale3D(FVector(0.60f, 0.60f, 0.60f));
			break;
	}

	// Закон контраста (docs/03 §2, §8): пьедестал из антрацитовой Жилы, ядро и венец — по природе Явления.
	if (GetWorld() && GetWorld()->GetNetMode() != NM_DedicatedServer && !HasAnyFlags(RF_ClassDefaultObject))
	{
		FHoePaletteHelper::ApplySwatch(PedestalMesh, EHoePaletteSwatch::VeinFlesh);

		EHoePaletteSwatch CoreSwatch = EHoePaletteSwatch::ShrineBlackMetal;
		EHoePaletteSwatch CrownSwatch = EHoePaletteSwatch::ColdVeinPulse;
		FLinearColor LightColor(0.12f, 0.92f, 0.95f);

		if (ManifestationType == EHoeManifestationType::CrownDrop)
		{
			CoreSwatch = EHoePaletteSwatch::KilnBrick;
			CrownSwatch = EHoePaletteSwatch::WarmLanternGlow;
			LightColor = FLinearColor(1.0f, 0.45f, 0.12f);
		}
		else if (ManifestationType == EHoeManifestationType::VeinRift)
		{
			CoreSwatch = EHoePaletteSwatch::VeinFlesh;
			CrownSwatch = EHoePaletteSwatch::CorruptedViolet;
			LightColor = FLinearColor(0.62f, 0.20f, 1.0f);
		}
		else if (ManifestationType == EHoeManifestationType::ColonyStack)
		{
			CoreSwatch = EHoePaletteSwatch::AshwoodLarchFoliage;
			CrownSwatch = EHoePaletteSwatch::ColdVeinPulse;
			LightColor = FLinearColor(0.25f, 0.85f, 0.68f);
		}

		FHoePaletteHelper::ApplySwatch(CoreMesh, CoreSwatch);
		FHoePaletteHelper::ApplySwatch(CrownMesh, CrownSwatch);
		if (SiteAccentLight)
		{
			SiteAccentLight->SetLightColor(LightColor);
		}
	}
}

void AHoeManifestationSite::SpawnManifestationEntourage()
{
	if (!HasAuthority() || bEntourageSpawned)
	{
		return;
	}
	bEntourageSpawned = true;

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const FVector Origin = GetActorLocation();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	switch (ManifestationType)
	{
		case EHoeManifestationType::FogChime:
			World->SpawnActor<AHoeResourceNode>(Origin + FVector(220.0f, 140.0f, 0.0f), FRotator::ZeroRotator, Params);
			World->SpawnActor<AHoeBrassStagEnemy>(Origin + FVector(-260.0f, 180.0f, 90.0f), FRotator::ZeroRotator, Params);
			break;

		case EHoeManifestationType::ColonyStack:
			World->SpawnActor<AHoeWalkerEnemy>(Origin + FVector(260.0f, -200.0f, 90.0f), FRotator::ZeroRotator, Params);
			World->SpawnActor<AHoePressurerEnemy>(Origin + FVector(-260.0f, 220.0f, 90.0f), FRotator::ZeroRotator, Params);
			World->SpawnActor<AHoeResourceNodeVein>(Origin + FVector(0.0f, 250.0f, 0.0f), FRotator::ZeroRotator, Params);
			break;

		case EHoeManifestationType::CrownDrop:
			World->SpawnActor<AHoeFireGrid>(Origin + FVector(210.0f, 0.0f, 0.0f), FRotator::ZeroRotator, Params);
			World->SpawnActor<AHoeResourceNode>(Origin + FVector(-210.0f, 150.0f, 0.0f), FRotator::ZeroRotator, Params);
			World->SpawnActor<AHoeResourceNode>(Origin + FVector(-210.0f, -150.0f, 0.0f), FRotator::ZeroRotator, Params);
			break;

		case EHoeManifestationType::VeinRift:
			if (AHoeSteamVent* Vent = World->SpawnActor<AHoeSteamVent>(Origin + FVector(190.0f, 0.0f, 0.0f), FRotator::ZeroRotator, Params))
			{
				Vent->Interact(nullptr);
			}
			World->SpawnActor<AHoeShieldbearerEnemy>(Origin + FVector(-250.0f, 0.0f, 90.0f), FRotator::ZeroRotator, Params);
			break;

		case EHoeManifestationType::ShardBreath:
			World->SpawnActor<AHoeResourceNodeVein>(Origin + FVector(220.0f, 0.0f, 0.0f), FRotator::ZeroRotator, Params);
			AHoeWeatherDirector::RefreshCharacterGravity(World);
			break;

		case EHoeManifestationType::MirrorTide:
			if (AHoeEchoPilgrim* EchoPilgrim = World->SpawnActor<AHoeEchoPilgrim>(Origin + FVector(260.0f, 0.0f, 90.0f), FRotator::ZeroRotator, Params))
			{
				// Паломник-Эхо у алтаря Капища: носитель обета с тёплым фонарём (нокаут + пощада [E] или Тлен +2 при добивании).
				EchoPilgrim->SetAttacksPaused(45.0f);
			}
			break;

		default:
			break;
	}
}

void AHoeManifestationSite::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!HasAuthority() || bResolved || !Interactor)
	{
		return;
	}

	ResolveSite(Interactor);
}

void AHoeManifestationSite::OnWeaponHit(APawn* InstigatorPawn)
{
	if (!HasAuthority() || bResolved || !InstigatorPawn)
	{
		return;
	}

	// «Зеркальный прилив Капища» требует обряда пощады [E], а не удара клинком по алтарю.
	if (ManifestationType == EHoeManifestationType::MirrorTide)
	{
		AHoeCharacter::NotifyActorToast(
			InstigatorPawn,
			178,
			3.0f,
			FColor::Orange,
			TEXT("Зеркальный алтарь не берёт сталь — подойди и сверши обряд пощады [E]"));
		return;
	}

	--CoreHitsRemaining;
	if (CoreHitsRemaining > 0)
	{
		AHoeCharacter::NotifyActorToast(
			InstigatorPawn,
			178,
			2.0f,
			FColor::Cyan,
			FString::Printf(TEXT("Ядро «%s» трещит (осталось ударов %d или нажми [E])"),
				GetTypeName(ManifestationType), CoreHitsRemaining));
		return;
	}

	ResolveSite(InstigatorPawn);
}

void AHoeManifestationSite::ResolveSite(APawn* Resolver)
{
	if (!HasAuthority() || bResolved)
	{
		return;
	}

	bResolved = true;
	bActive = false;

	UWorld* World = GetWorld();
	if (World)
	{
		World->GetTimerManager().ClearTimer(ExpireTimerHandle);
	}

	UpdateVisualLayout();

	// Настройка канонической награды за конкретное из 6 «Явлений».
	int32 PrimaryWheels = 35;
	int32 BrassBonus = 0;
	int32 VeinBonus = 0;
	FName RareItemId = NAME_None;
	FName FactionId = UHoeFactionComponent::SynodFactionId;
	int32 RepDelta = 4;
	int32 TaintCleanse = 0;

	switch (ManifestationType)
	{
		case EHoeManifestationType::FogChime:
			PrimaryWheels = 35;
			RareItemId = TEXT("ResonRod");
			FactionId = UHoeFactionComponent::SynodFactionId;
			RepDelta = 4;
			break;

		case EHoeManifestationType::ColonyStack:
			PrimaryWheels = 35;
			VeinBonus = 3;
			FactionId = UHoeFactionComponent::TinkersFactionId;
			RepDelta = 4;
			break;

		case EHoeManifestationType::CrownDrop:
			PrimaryWheels = 45;
			BrassBonus = 5;
			VeinBonus = 2;
			FactionId = UHoeFactionComponent::TinkersFactionId;
			RepDelta = 5;
			break;

		case EHoeManifestationType::VeinRift:
			PrimaryWheels = 40;
			RareItemId = TEXT("CleanVein");
			FactionId = UHoeFactionComponent::SynodFactionId;
			RepDelta = 5;
			TaintCleanse = 5;
			break;

		case EHoeManifestationType::ShardBreath:
			PrimaryWheels = 40;
			BrassBonus = 2;
			RareItemId = TEXT("CouplerCore");
			FactionId = UHoeFactionComponent::EternalTrainFactionId;
			RepDelta = 5;
			break;

		case EHoeManifestationType::MirrorTide:
		default:
			PrimaryWheels = 35;
			FactionId = UHoeFactionComponent::TinkersFactionId;
			RepDelta = 5;
			TaintCleanse = 4;
			break;
	}

	if (Resolver)
	{
		if (UHoeInventoryComponent* Inv = Resolver->FindComponentByClass<UHoeInventoryComponent>())
		{
			if (BrassBonus > 0) Inv->AddItem(FHoeCraftLibrary::BrassId(), BrassBonus);
			if (VeinBonus > 0) Inv->AddItem(FHoeCraftLibrary::VeinId(), VeinBonus);
			if (!RareItemId.IsNone()) Inv->AddItem(RareItemId, 1);
		}
		if (UHoeSocialEconomyComponent* Econ = Resolver->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			Econ->AddWheels(PrimaryWheels, TEXT("Укрощение публичного Явления"));
		}
		if (UHoeFactionComponent* Fac = Resolver->FindComponentByClass<UHoeFactionComponent>())
		{
			Fac->AddRep(FactionId, RepDelta);
		}
		if (UHoeMetricsLogger* Metrics = Resolver->FindComponentByClass<UHoeMetricsLogger>())
		{
			Metrics->LogManifestationResolved(GetTypeName(ManifestationType), true);
		}
		if (TaintCleanse > 0)
		{
			if (UHoeTaintComponent* Taint = Resolver->FindComponentByClass<UHoeTaintComponent>())
			{
				Taint->AddTaint(-TaintCleanse);
			}
		}

		const FHoeItemDef* RareDef = RareItemId.IsNone() ? nullptr : FHoeCraftLibrary::Find(RareItemId);
		const FString RarePart = RareDef ? FString::Printf(TEXT(", трофей: %s"), *RareDef->DisplayName) : TEXT("");
		const FString CleansePart = TaintCleanse > 0 ? FString::Printf(TEXT(", Тлен -%d"), TaintCleanse) : TEXT("");

		AHoeCharacter::NotifyActorToast(
			Resolver,
			178,
			5.0f,
			FColor::Green,
			FString::Printf(TEXT("Явление «%s» укрощено! +%d колёс, лат.+%d/жила+%d, %s +%d%s%s"),
				GetTypeName(ManifestationType),
				PrimaryWheels,
				BrassBonus,
				VeinBonus,
				*UHoeFactionComponent::GetFactionDisplayName(FactionId).ToString(),
				RepDelta,
				*RarePart,
				*CleansePart));
	}

	// Кооперативное участие MMO (docs/04 §8): все прочие резонаторы в радиусе 22 м получают долю за содействие + вклад в кампанию S1.
	if (World)
	{
		if (AHoeSeasonCampaignManager* CampMgr = AHoeSeasonCampaignManager::GetOrSpawn(World))
		{
			CampMgr->AddRoleContribution(Resolver, EHoeCampaignRoleTrack::CombatAndSeam, 45, TEXT("Укрощение публичного Явления"), true);
		}
		constexpr float AssistRadiusSq = 2200.0f * 2200.0f;
		for (int32 i = 0; i < UGameplayStatics::GetNumPlayerControllers(World); ++i)
		{
			APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
			APawn* OtherPawn = PC ? PC->GetPawn() : nullptr;
			if (!OtherPawn || OtherPawn == Resolver)
			{
				continue;
			}
			if (FVector::DistSquared(OtherPawn->GetActorLocation(), GetActorLocation()) > AssistRadiusSq)
			{
				continue;
			}

			if (UHoeSocialEconomyComponent* Econ = OtherPawn->FindComponentByClass<UHoeSocialEconomyComponent>())
			{
				Econ->AddWheels(15, TEXT("Содействие в публичном Явлении"));
			}
			if (UHoeFactionComponent* Fac = OtherPawn->FindComponentByClass<UHoeFactionComponent>())
			{
				Fac->AddRep(FactionId, 2);
			}
			if (UHoeMetricsLogger* OtherMetrics = OtherPawn->FindComponentByClass<UHoeMetricsLogger>())
			{
				OtherMetrics->LogManifestationResolved(GetTypeName(ManifestationType), false);
			}
			AHoeCharacter::NotifyActorToast(
				OtherPawn,
				178,
				4.5f,
				FColor::Cyan,
				FString::Printf(TEXT("Содействие в Явлении «%s»: +15 колёс, %s +2"),
					GetTypeName(ManifestationType),
					*UHoeFactionComponent::GetFactionDisplayName(FactionId).ToString()));
		}

		if (AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
				UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
		{
			Weather->NotifyManifestationEnded(this);
		}
		AHoeWeatherDirector::RefreshCharacterGravity(World);
	}

	UE_LOG(LogHoeManifestation, Log, TEXT("[HOE] Публичное Явление «%s» успешно разрешено"), GetTypeName(ManifestationType));
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(
			151,
			4.0f,
			FColor::Green,
			FString::Printf(TEXT("Мир: Явление «%s» утихло"), GetTypeName(ManifestationType)));
	}

	SetLifeSpan(3.0f);
}

void AHoeManifestationSite::ExpireUnresolved()
{
	if (!HasAuthority() || bResolved)
	{
		return;
	}

	bResolved = true;
	bActive = false;

	if (UWorld* World = GetWorld())
	{
		if (AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
				UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
		{
			Weather->NotifyManifestationEnded(this);
		}
		AHoeWeatherDirector::RefreshCharacterGravity(World);
	}

	UE_LOG(LogHoeManifestation, Log, TEXT("[HOE] Явление «%s» ушло обратно в Шов по таймеру"), GetTypeName(ManifestationType));
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(
			151,
			3.5f,
			FColor::Silver,
			FString::Printf(TEXT("Мир: Явление «%s» рассеялось в бору"), GetTypeName(ManifestationType)));
	}

	Destroy();
}
