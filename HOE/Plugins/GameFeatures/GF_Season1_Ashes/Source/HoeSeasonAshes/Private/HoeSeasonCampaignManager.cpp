#include "HoeSeasonCampaignManager.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Zone/HoeShardSubsystem.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Visual/HoePaletteHelper.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeCampaign, Log, All);

// ============================================================================
// UHoeSeasonCampaignCatalogAsset
// ============================================================================

void UHoeSeasonCampaignCatalogAsset::PopulateCanonicalSeasonS1Ashes()
{
	SeasonId = TEXT("S1_Ashes");
	SeasonTitle = FText::FromString(TEXT("Сезон 1 — «Пепел»"));
	Chapters.Reset();

	{
		FHoeCampaignChapterDef C;
		C.Stage = EHoeCampaignStage::Reconnaissance;
		C.RequiredPoints = 0;
		C.BeatCode = TEXT("B1.0-B1.1");
		C.Title = FText::FromString(TEXT("Разведка: «Молчание звонарей»"));
		C.ChroniclerSummary = TEXT("Птицы вдоль ветки Бор—Пристань смолкли за сутки до прилива; Агра сверяет швы первых подрядчиков.");
		Chapters.Add(C);
	}
	{
		FHoeCampaignChapterDef C;
		C.Stage = EHoeCampaignStage::Mobilization;
		C.RequiredPoints = AHoeSeasonCampaignManager::Stage2Threshold;
		C.BeatCode = TEXT("B1.2");
		C.Title = FText::FromString(TEXT("Мобилизация: «Лицензионная трещина»"));
		C.ChroniclerSummary = TEXT("Партия казённых лицензий отпечатана дважды; артели спешно клепают костыли и стяжки для просевшего пути.");
		Chapters.Add(C);
	}
	{
		FHoeCampaignChapterDef C;
		C.Stage = EHoeCampaignStage::DecisiveAction;
		C.RequiredPoints = AHoeSeasonCampaignManager::Stage3Threshold;
		C.BeatCode = TEXT("B1.2-B1.3");
		C.Title = FText::FromString(TEXT("Решающие действия: «Удержание линии»"));
		C.ChroniclerSummary = TEXT("Жила под насыпью гудит в такт Мельнице; караваны и цеха держат перегон до пробуждения Осколка.");
		Chapters.Add(C);
	}
	{
		FHoeCampaignChapterDef C;
		C.Stage = EHoeCampaignStage::FirstBreathFinale;
		C.RequiredPoints = AHoeSeasonCampaignManager::FinaleThreshold;
		C.BeatCode = TEXT("B1.3");
		C.Title = FText::FromString(TEXT("Исход: «Первый Вдох Осколка»"));
		C.ChroniclerSummary = TEXT("Осколок впервые за сорок лет выдохнул публично: тракт просел шрамом базальта, но ветка Бор—Пристань устояла.");
		Chapters.Add(C);
	}

	MarkPackageDirty();
}

// ============================================================================
// AHoeWorldSeasonScar
// ============================================================================

AHoeWorldSeasonScar::AHoeWorldSeasonScar()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));

	SunkenRoadSlabMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SunkenRoadSlabMesh"));
	SunkenRoadSlabMesh->SetupAttachment(RootComponent);
	SunkenRoadSlabMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 8.0f));
	SunkenRoadSlabMesh->SetRelativeRotation(FRotator(-4.0f, 12.0f, 3.0f));
	SunkenRoadSlabMesh->SetRelativeScale3D(FVector(5.60f, 3.40f, 0.18f));
	SunkenRoadSlabMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	SunkenRoadSlabMesh->SetCollisionResponseToAllChannels(ECR_Block);
	SunkenRoadSlabMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	if (CubeMesh.Succeeded())
	{
		SunkenRoadSlabMesh->SetStaticMesh(CubeMesh.Object);
	}

	BasaltRibLeftMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BasaltRibLeftMesh"));
	BasaltRibLeftMesh->SetupAttachment(RootComponent);
	BasaltRibLeftMesh->SetRelativeLocation(FVector(-135.0f, -110.0f, 95.0f));
	BasaltRibLeftMesh->SetRelativeRotation(FRotator(18.0f, 25.0f, -14.0f));
	BasaltRibLeftMesh->SetRelativeScale3D(FVector(0.55f, 0.45f, 2.20f));
	BasaltRibLeftMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		BasaltRibLeftMesh->SetStaticMesh(CubeMesh.Object);
	}

	BasaltRibRightMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BasaltRibRightMesh"));
	BasaltRibRightMesh->SetupAttachment(RootComponent);
	BasaltRibRightMesh->SetRelativeLocation(FVector(145.0f, 115.0f, 105.0f));
	BasaltRibRightMesh->SetRelativeRotation(FRotator(-16.0f, -32.0f, 15.0f));
	BasaltRibRightMesh->SetRelativeScale3D(FVector(0.52f, 0.48f, 2.40f));
	BasaltRibRightMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		BasaltRibRightMesh->SetStaticMesh(CubeMesh.Object);
	}

	BrassSealCollarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassSealCollarMesh"));
	BrassSealCollarMesh->SetupAttachment(RootComponent);
	BrassSealCollarMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 32.0f));
	BrassSealCollarMesh->SetRelativeScale3D(FVector(1.85f, 1.85f, 0.32f));
	BrassSealCollarMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CylinderMesh.Succeeded())
	{
		BrassSealCollarMesh->SetStaticMesh(CylinderMesh.Object);
	}

	ShardSpireCoreMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShardSpireCoreMesh"));
	ShardSpireCoreMesh->SetupAttachment(RootComponent);
	ShardSpireCoreMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 195.0f));
	ShardSpireCoreMesh->SetRelativeScale3D(FVector(1.15f, 1.15f, 3.40f));
	ShardSpireCoreMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	ShardSpireCoreMesh->SetCollisionResponseToAllChannels(ECR_Block);
	ShardSpireCoreMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	if (ConeMesh.Succeeded())
	{
		ShardSpireCoreMesh->SetStaticMesh(ConeMesh.Object);
	}

	ShardBreathLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("ShardBreathLight"));
	ShardBreathLight->SetupAttachment(RootComponent);
	ShardBreathLight->SetRelativeLocation(FVector(0.0f, 0.0f, 260.0f));
	ShardBreathLight->SetLightColor(FLinearColor(0.14f, 0.94f, 1.0f));
	ShardBreathLight->SetIntensity(16000.0f);
	ShardBreathLight->SetAttenuationRadius(1100.0f);
	ShardBreathLight->SetCastShadows(false);
}

void AHoeWorldSeasonScar::BeginPlay()
{
	Super::BeginPlay();

	UWorld* ScarWorld = GetWorld();
	if (ScarWorld && ScarWorld->GetNetMode() != NM_DedicatedServer && !HasAnyFlags(RF_ClassDefaultObject))
	{
		FHoePaletteHelper::ApplySwatch(SunkenRoadSlabMesh, EHoePaletteSwatch::ShrineBlackMetal);
		FHoePaletteHelper::ApplySwatch(BasaltRibLeftMesh, EHoePaletteSwatch::VeinFlesh);
		FHoePaletteHelper::ApplySwatch(BasaltRibRightMesh, EHoePaletteSwatch::VeinFlesh);
		FHoePaletteHelper::ApplySwatch(BrassSealCollarMesh, EHoePaletteSwatch::WornBrass);
		FHoePaletteHelper::ApplySwatch(ShardSpireCoreMesh, EHoePaletteSwatch::ColdVeinPulse);
	}

	// На сервере по краям просевшего шрама вскрываются 2 богатые живые жилы для артелей.
	if (HasAuthority() && ScarWorld)
	{
		FActorSpawnParameters VeinParams;
		VeinParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		VeinParams.ObjectFlags |= RF_Transient;

		const FVector BaseLoc = GetActorLocation();
		SpawnedVeins.Add(ScarWorld->SpawnActor<AHoeResourceNodeVein>(BaseLoc + FVector(220.0f, -150.0f, 32.0f), FRotator::ZeroRotator, VeinParams));
		SpawnedVeins.Add(ScarWorld->SpawnActor<AHoeResourceNodeVein>(BaseLoc + FVector(-220.0f, 150.0f, 32.0f), FRotator::ZeroRotator, VeinParams));
	}
}

void AHoeWorldSeasonScar::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Деактивация сезона (Destroy) убирает и вскрытые шрамом жилы; при выгрузке мира они уходят сами.
	if (EndPlayReason == EEndPlayReason::Destroyed && HasAuthority())
	{
		for (const TWeakObjectPtr<AActor>& Vein : SpawnedVeins)
		{
			if (AActor* VeinActor = Vein.Get())
			{
				VeinActor->Destroy();
			}
		}
	}
	SpawnedVeins.Reset();
	Super::EndPlay(EndPlayReason);
}

// ============================================================================
// AHoeSeasonCampaignManager
// ============================================================================

AHoeSeasonCampaignManager::AHoeSeasonCampaignManager()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeSeasonCampaignManager::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeSeasonCampaignManager, CurrentStage);
	DOREPLIFETIME(AHoeSeasonCampaignManager, TotalPoints);
	DOREPLIFETIME(AHoeSeasonCampaignManager, CraftRolePoints);
	DOREPLIFETIME(AHoeSeasonCampaignManager, ReconRolePoints);
	DOREPLIFETIME(AHoeSeasonCampaignManager, CombatRolePoints);
	DOREPLIFETIME(AHoeSeasonCampaignManager, bWorldScarSpawned);
	DOREPLIFETIME(AHoeSeasonCampaignManager, ScarWorldLocation);
}

AHoeSeasonCampaignManager* AHoeSeasonCampaignManager::GetOrSpawn(UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	if (AHoeSeasonCampaignManager* Existing = Cast<AHoeSeasonCampaignManager>(
			UGameplayStatics::GetActorOfClass(World, AHoeSeasonCampaignManager::StaticClass())))
	{
		return Existing;
	}
	if (World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	return World->SpawnActor<AHoeSeasonCampaignManager>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
}

const AHoeSeasonCampaignManager* AHoeSeasonCampaignManager::Find(const UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<AHoeSeasonCampaignManager> It(const_cast<UWorld*>(World)); It; ++It)
	{
		if (const AHoeSeasonCampaignManager* Found = *It)
		{
			return Found;
		}
	}
	return nullptr;
}

void AHoeSeasonCampaignManager::TeardownWorld(UWorld* World)
{
	if (!World || World->GetNetMode() == NM_Client)
	{
		return;
	}
	TArray<AActor*> ToDestroy;
	for (TActorIterator<AHoeWorldSeasonScar> It(World); It; ++It)
	{
		ToDestroy.Add(*It);
	}
	for (TActorIterator<AHoeSeasonCampaignManager> It(World); It; ++It)
	{
		ToDestroy.Add(*It);
	}
	for (AActor* Actor : ToDestroy)
	{
		if (IsValid(Actor))
		{
			Actor->Destroy();
		}
	}
	UE_LOG(LogHoeCampaign, Log, TEXT("[S1 ASHES] Сезон снят с мира: убрано акторов %d"), ToDestroy.Num());
}

void AHoeSeasonCampaignManager::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority() && bWorldScarSpawned)
	{
		EnsureWorldScarActorSpawned(ScarWorldLocation);
	}
}

const TCHAR* AHoeSeasonCampaignManager::GetStageShortTitle(EHoeCampaignStage Stage)
{
	switch (Stage)
	{
		case EHoeCampaignStage::Reconnaissance:    return TEXT("1/4 Разведка «Молчание звонарей» (B1.0–B1.1)");
		case EHoeCampaignStage::Mobilization:      return TEXT("2/4 Мобилизация «Лицензионная трещина» (B1.2)");
		case EHoeCampaignStage::DecisiveAction:    return TEXT("3/4 Решающие действия «Линия Бор—Пристань»");
		case EHoeCampaignStage::FirstBreathFinale:
		default:                                   return TEXT("4/4 ФИНАЛ «Первый Вдох Осколка» (B1.3 · Шрам открыт!)");
	}
}

FString AHoeSeasonCampaignManager::BuildChroniclerDispatch() const
{
	switch (CurrentStage)
	{
		case EHoeCampaignStage::Reconnaissance:
			return FString::Printf(
				TEXT("Летописец: «Звонари вдоль насыпи притихли. Несите лом и промеры вех (%d/%d до B1.2)»"),
				TotalPoints, Stage2Threshold);
		case EHoeCampaignStage::Mobilization:
			return FString::Printf(
				TEXT("Летописец: «Двойные лицензии Синода вскрыты. Артели клепают костыли линии (%d/%d до штурма)»"),
				TotalPoints, Stage3Threshold);
		case EHoeCampaignStage::DecisiveAction:
			return FString::Printf(
				TEXT("Летописец: «Жила гудит под шпалами! Держите перегон до Первого Вдоха (%d/%d)»"),
				TotalPoints, FinaleThreshold);
		case EHoeCampaignStage::FirstBreathFinale:
		default:
			return FString::Printf(
				TEXT("Летописец: «Осколок выдохнул! Дорога просела Шрамом, но линия Бор—Пристань процветает (вклад %d)»"),
				TotalPoints);
	}
}

FString AHoeSeasonCampaignManager::BuildHudSnippet() const
{
	return FString::Printf(
		TEXT("Сезон S1 «Пепел» [Enter]: %s · %d/%d (рем.%d / разв.%d / бой %d)"),
		GetStageShortTitle(CurrentStage),
		TotalPoints,
		FinaleThreshold,
		CraftRolePoints,
		ReconRolePoints,
		CombatRolePoints);
}

void AHoeSeasonCampaignManager::AddRoleContribution(
	APawn* ContributorPawn,
	EHoeCampaignRoleTrack Track,
	int32 Points,
	const TCHAR* SourceLabel,
	bool bSilentMinor)
{
	if (!HasAuthority() || Points <= 0)
	{
		return;
	}

	switch (Track)
	{
		case EHoeCampaignRoleTrack::CraftAndLine:    CraftRolePoints += Points; break;
		case EHoeCampaignRoleTrack::ReconAndCaravan: ReconRolePoints += Points; break;
		case EHoeCampaignRoleTrack::CombatAndSeam:   CombatRolePoints += Points; break;
	}
	TotalPoints = CraftRolePoints + ReconRolePoints + CombatRolePoints;

	UE_LOG(LogHoeCampaign, Log, TEXT("[S1 ASHES] +%d очков (%s) -> всего %d/%d"),
		Points, SourceLabel ? SourceLabel : TEXT("Action"), TotalPoints, FinaleThreshold);

	if (!bSilentMinor && ContributorPawn)
	{
		AHoeCharacter::NotifyActorToast(
			ContributorPawn,
			256,
			4.2f,
			FColor::Cyan,
			FString::Printf(TEXT("[КАМПАНИЯ S1 «ПЕПЕЛ» +%d] %s -> %d/%d (%s)"),
				Points,
				SourceLabel ? SourceLabel : TEXT("Вклад"),
				TotalPoints,
				FinaleThreshold,
				GetStageShortTitle(CurrentStage)));
	}

	RecomputeStageAndCheckFinale(ContributorPawn, true);

	if (UWorld* MgrWorld = GetWorld())
	{
		if (UHoePersistenceSubsystem* Persist = MgrWorld->GetSubsystem<UHoePersistenceSubsystem>())
		{
			Persist->SaveAllActiveSnapshots(TEXT("SeasonCampaignContribution"));
		}
	}
}

bool AHoeSeasonCampaignManager::SubmitDirectSupply(APawn* ContributorPawn, FString& OutDispatchMessage, FColor& OutColor)
{
	if (!HasAuthority() || !ContributorPawn)
	{
		return false;
	}

	UHoeInventoryComponent* InvComp = ContributorPawn->FindComponentByClass<UHoeInventoryComponent>();
	UHoeSocialEconomyComponent* EconComp = ContributorPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeFactionComponent* FacComp = ContributorPawn->FindComponentByClass<UHoeFactionComponent>();
	UHoeMasteryComponent* MasteryComp = ContributorPawn->FindComponentByClass<UHoeMasteryComponent>();
	UHoeMetricsLogger* MetricsComp = ContributorPawn->FindComponentByClass<UHoeMetricsLogger>();

	bool bContributed = false;
	EHoeCampaignRoleTrack SupplyTrack = EHoeCampaignRoleTrack::CraftAndLine;
	int32 SupplyPoints = 0;
	FString SupplyKindNote;

	if (InvComp && InvComp->TryConsume(FHoeCraftLibrary::VeinId(), 1))
	{
		bContributed = true;
		SupplyTrack = EHoeCampaignRoleTrack::ReconAndCaravan;
		SupplyPoints = 90;
		ReconRolePoints += SupplyPoints;
		SupplyKindNote = TEXT("сдана 1 живая жила (+90 вклада S1, премия +30 колёс)");
		if (EconComp)
		{
			EconComp->AddWheels(30, TEXT("SeasonS1VeinSupply"));
		}
		if (MetricsComp)
		{
			MetricsComp->LogEconomyEvent(TEXT("SeasonS1VeinSupply"), 30);
		}
	}
	else if (InvComp && InvComp->TryConsume(FHoeCraftLibrary::BrassId(), 2))
	{
		bContributed = true;
		SupplyTrack = EHoeCampaignRoleTrack::CraftAndLine;
		SupplyPoints = 80;
		CraftRolePoints += SupplyPoints;
		SupplyKindNote = TEXT("сданы 2 слитка латуни (+80 вклада S1, премия +22 колеса)");
		if (EconComp)
		{
			EconComp->AddWheels(22, TEXT("SeasonS1BrassSupply"));
		}
		if (MetricsComp)
		{
			MetricsComp->LogEconomyEvent(TEXT("SeasonS1BrassSupply"), 22);
		}
	}
	else if (EconComp && EconComp->TrySpendWheels(18, TEXT("SeasonS1BondContribution")))
	{
		bContributed = true;
		SupplyTrack = EHoeCampaignRoleTrack::CombatAndSeam;
		SupplyPoints = 80;
		CombatRolePoints += SupplyPoints;
		SupplyKindNote = TEXT("оплачен дорожный пай 18 колёс (+80 вклада S1)");
		if (MetricsComp)
		{
			MetricsComp->LogEconomyEvent(TEXT("SeasonS1BondContribution"), -18);
		}
	}

	TotalPoints = CraftRolePoints + ReconRolePoints + CombatRolePoints;

	if (bContributed)
	{
		// Прямая поставка идёт мимо UHoeSeasonSubsystem::AddContribution, поэтому вклад зоны докладываем в метасервер здесь.
		UHoeShardSubsystem::ReportCampaignContribution(GetWorld(), SupplyTrack, SupplyPoints);
		if (FacComp)
		{
			FacComp->AddRep(UHoeFactionComponent::EternalTrainFactionId, 3);
		}
		if (MasteryComp)
		{
			MasteryComp->GrantProfessionXp(EHoeProfessionId::GuildSteward, 16);
		}
		RecomputeStageAndCheckFinale(ContributorPawn, true);

		if (UWorld* MgrWorld = GetWorld())
		{
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
				MgrWorld,
				EHoeSoundCue::StationBell,
				ContributorPawn->GetActorLocation(),
				0.85f);
			if (UHoePersistenceSubsystem* Persist = MgrWorld->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persist->SaveAllActiveSnapshots(TEXT("SeasonS1DirectSupply"));
			}
		}

		OutColor = (CurrentStage == EHoeCampaignStage::FirstBreathFinale) ? FColor::Yellow : FColor::Green;
		OutDispatchMessage = FString::Printf(TEXT("[S1 «ПЕПЕЛ»] %s | %s"), *SupplyKindNote, *BuildChroniclerDispatch());
		return true;
	}

	OutColor = FColor::Cyan;
	OutDispatchMessage = FString::Printf(
		TEXT("[СВОДКА S1 «ПЕПЕЛ»] %s (для вклада нужно 1 жила, 2 латуни или 18 колёс)"),
		*BuildChroniclerDispatch());
	return false;
}

void AHoeSeasonCampaignManager::RecomputeStageAndCheckFinale(APawn* TriggerPawn, bool bBroadcastStageUp)
{
	EHoeCampaignStage NewStage = EHoeCampaignStage::Reconnaissance;
	if (TotalPoints >= FinaleThreshold)
	{
		NewStage = EHoeCampaignStage::FirstBreathFinale;
	}
	else if (TotalPoints >= Stage3Threshold)
	{
		NewStage = EHoeCampaignStage::DecisiveAction;
	}
	else if (TotalPoints >= Stage2Threshold)
	{
		NewStage = EHoeCampaignStage::Mobilization;
	}

	const bool bStageAdvanced = (static_cast<uint8>(NewStage) > static_cast<uint8>(CurrentStage));
	CurrentStage = NewStage;

	UWorld* MgrWorld = GetWorld();
	if (!MgrWorld)
	{
		return;
	}

	if (CurrentStage == EHoeCampaignStage::FirstBreathFinale && !bWorldScarSpawned)
	{
		FVector PreferredOrigin = FVector(1250.0f, -550.0f, 0.0f);
		if (TriggerPawn)
		{
			PreferredOrigin = TriggerPawn->GetActorLocation() + TriggerPawn->GetActorForwardVector() * 680.0f;
		}
		EnsureWorldScarActorSpawned(PreferredOrigin);

		// Канон docs/11 §3 B1.3: при «Первом Вдохе» Осколка все зоны поднимают Резонанс на +1 ступень!
		if (AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
				UGameplayStatics::GetActorOfClass(MgrWorld, AHoeWeatherDirector::StaticClass())))
		{
			const EHoeResonanceState NextRes =
				(Weather->GetState() == EHoeResonanceState::Calm)
					? EHoeResonanceState::Alarm
					: EHoeResonanceState::Manifest;
			Weather->ForceSetState(NextRes);
		}

		// Награждаем всех активных резонаторов сервера Печатью Сезона S1 (трофей купе #4) и премией Состава.
		// Серверный флаг Season.FinaleRewards (docs/16 §4.4): выключается в ini без сборки, шрам и Резонанс остаются.
		const bool bGrantFinaleRewards = UHoeSeasonSubsystem::IsFeatureEnabled(TEXT("Season.FinaleRewards"));
		for (TActorIterator<AHoeCharacter> It(MgrWorld); It; ++It)
		{
			AHoeCharacter* PlayerChar = *It;
			if (!PlayerChar)
			{
				continue;
			}
			if (!bGrantFinaleRewards)
			{
				AHoeCharacter::NotifyActorToast(
					PlayerChar,
					257,
					8.0f,
					FColor::Yellow,
					TEXT("[ФИНАЛ S1 «ПЕРВЫЙ ВДОХ ОСКОЛКА»!] Мир получил постоянный Шрам Осколка (+2 жилы), Резонанс +1 ступень. Награды финала выдаст Летописец позже."));
				continue;
			}
			if (UHoeVwsCompartmentComponent* Vws = PlayerChar->FindComponentByClass<UHoeVwsCompartmentComponent>())
			{
				Vws->UnlockTrophy(3, TEXT("SeasonS1FirstBreathFinale"));
			}
			if (UHoeSocialEconomyComponent* Econ = PlayerChar->FindComponentByClass<UHoeSocialEconomyComponent>())
			{
				Econ->AddWheels(60, TEXT("SeasonS1FinaleBonus"));
			}
			if (UHoeFactionComponent* Fac = PlayerChar->FindComponentByClass<UHoeFactionComponent>())
			{
				Fac->AddRep(UHoeFactionComponent::EternalTrainFactionId, 5);
				Fac->AddRep(UHoeFactionComponent::TinkersFactionId, 4);
			}

			AHoeCharacter::NotifyActorToast(
				PlayerChar,
				257,
				8.0f,
				FColor::Yellow,
				TEXT("[ФИНАЛ S1 «ПЕРВЫЙ ВДОХ ОСКОЛКА»!] Мир получил постоянный Шрам Осколка (+2 жилы), Резонанс +1 ступень, в купе открыта Печать S1 (+60 колёс)!"));
		}

		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			MgrWorld,
			EHoeSoundCue::TrainDepart,
			ScarWorldLocation,
			1.25f,
			EHoeTactileImpulse::GuardBreak,
			2800.0f);
	}
	else if (bStageAdvanced && bBroadcastStageUp)
	{
		for (TActorIterator<AHoeCharacter> It(MgrWorld); It; ++It)
		{
			AHoeCharacter* PlayerChar = *It;
			if (!PlayerChar)
			{
				continue;
			}
			AHoeCharacter::NotifyActorToast(
				PlayerChar,
				257,
				6.0f,
				FColor::Cyan,
				FString::Printf(TEXT("[НОВАЯ ГЛАВА КАМПАНИИ S1] %s — %s"),
					GetStageShortTitle(CurrentStage),
					*BuildChroniclerDispatch()));
		}
	}
}

void AHoeSeasonCampaignManager::EnsureWorldScarActorSpawned(const FVector& PreferredOrigin)
{
	UWorld* MgrWorld = GetWorld();
	if (!MgrWorld || MgrWorld->GetNetMode() == NM_Client)
	{
		return;
	}

	if (UGameplayStatics::GetActorOfClass(MgrWorld, AHoeWorldSeasonScar::StaticClass()) != nullptr)
	{
		bWorldScarSpawned = true;
		return;
	}

	FVector SpawnLoc = PreferredOrigin;
	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeSeasonScarGround"), false, this);
	if (MgrWorld->LineTraceSingleByChannel(
			GroundHit,
			SpawnLoc + FVector(0.0f, 0.0f, 600.0f),
			SpawnLoc - FVector(0.0f, 0.0f, 1200.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		SpawnLoc.Z = GroundHit.ImpactPoint.Z;
	}

	FActorSpawnParameters ScarParams;
	ScarParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ScarParams.ObjectFlags |= RF_Transient;

	if (MgrWorld->SpawnActor<AHoeWorldSeasonScar>(SpawnLoc, FRotator::ZeroRotator, ScarParams))
	{
		bWorldScarSpawned = true;
		ScarWorldLocation = SpawnLoc;
		UE_LOG(LogHoeCampaign, Log, TEXT("[S1 ASHES] Физический Шрам Сезона «Первый Вдох» закреплён в мире: (%.0f, %.0f, %.0f)"),
			SpawnLoc.X, SpawnLoc.Y, SpawnLoc.Z);
	}
}

void AHoeSeasonCampaignManager::RestoreCampaignSnapshot(
	int32 InCraftPts,
	int32 InReconPts,
	int32 InCombatPts,
	bool bInScarSpawned,
	const FVector& InScarLoc)
{
	if (!HasAuthority())
	{
		return;
	}

	CraftRolePoints = FMath::Max(0, InCraftPts);
	ReconRolePoints = FMath::Max(0, InReconPts);
	CombatRolePoints = FMath::Max(0, InCombatPts);
	TotalPoints = CraftRolePoints + ReconRolePoints + CombatRolePoints;
	ScarWorldLocation = InScarLoc;

	if (TotalPoints >= FinaleThreshold)
	{
		CurrentStage = EHoeCampaignStage::FirstBreathFinale;
	}
	else if (TotalPoints >= Stage3Threshold)
	{
		CurrentStage = EHoeCampaignStage::DecisiveAction;
	}
	else if (TotalPoints >= Stage2Threshold)
	{
		CurrentStage = EHoeCampaignStage::Mobilization;
	}
	else
	{
		CurrentStage = EHoeCampaignStage::Reconnaissance;
	}

	if (bInScarSpawned || CurrentStage == EHoeCampaignStage::FirstBreathFinale)
	{
		EnsureWorldScarActorSpawned(ScarWorldLocation);
	}
}
