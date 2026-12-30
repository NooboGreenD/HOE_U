#include "Character/HoeCharacter.h"
#include "World/HoeQuarryHoist.h"
#include "Character/HoeBodyComponent.h"
#include "HoeHUD.h"
#include "Level/HoeLevelBootstrapSubsystem.h"

#include "Audio/HoeAudioTactileSubsystem.h"
#include "Bestiary/HoeBellbirdPerch.h"
#include "Bestiary/HoeBrassStagEnemy.h"
#include "Bestiary/HoeBurrowerEnemy.h"
#include "Bestiary/HoeEchoPilgrim.h"
#include "Bestiary/HoeMycoBearEnemy.h"
#include "Bestiary/HoeNodeGuardianBoss.h"
#include "Campaign/HoeCampaignChronicleBoard.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeHookComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "UI/HoeItemText.h"
#include "Enemy/HoeCrowdManager.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Enemy/HoePressurerEnemy.h"
#include "Enemy/HoeShieldbearerEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeCliffArena.h"
#include "Interaction/HoeFireGrid.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "Interaction/HoeSteamBarrel.h"
#include "Interaction/HoeSteamVent.h"
#include "Interaction/HoeSynodShrine.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "PvP/HoeSeamRiftZone.h"
#include "PvP/HoeSupplyCaravan.h"
#include "Settings/HoeCombatSettings.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "World/HoeBiomeManager.h"
#include "RuntimeGen/GenSources/PCGGenSourceComponent.h"
#include "Weather/HoeWeatherDirector.h"
#include "Components/HoeFactionComponent.h"
#include "Economy/HoeAuctionKiosk.h"
#include "Economy/HoeGuildChest.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Economy/HoeTelegraphPost.h"
#include "Interaction/HoeContractBoard.h"
#include "Train/HoeDriverSeat.h"
#include "HOERailVehiclePrototype.h"
#include "HOERailTurnoutVisual.h"
#include "HOERailTurntablePrototype.h"
#include "Interaction/HoeBench.h"
#include "World/HoeVessel.h"
#include "Train/HoeTrainMap.h"
#include "Train/HoeTicketOffice.h"
#include "Interaction/HoeCraftingBench.h"
#include "Contracts/HoeSurveyBeacon.h"
#include "Weather/HoeManifestationSite.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeCompartmentRack.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Transport/HoeRentYard.h"
#include "World/HoeAirMast.h"
#include "Zone/HoeBotSwarm.h"
#include "Zone/HoeShardSubsystem.h"
#include "Zone/HoeStressTest.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Visual/HoePaletteHelper.h"

#include "Story/HoeStoryComponent.h"
#include "Story/HoeStoryPerson.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/LocalPlayer.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"
#include "InputAction.h"
#include "InputModifiers.h"
#include "InputMappingContext.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeCharacter, Log, All);

AHoeCharacter::AHoeCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UHoeMovement>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = false;

	// Капсула стандартная (реализм масштаба: человек 1.75 м — docs/03 §3).
	GetCapsuleComponent()->InitCapsuleSize(35.0f, 90.0f);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = true;
	bUseControllerRotationRoll = false;

	if (UCharacterMovementComponent* Movement = GetCharacterMovement())
	{
		Movement->bOrientRotationToMovement = false; // yaw = камера (3PP овер-плечо)
		Movement->MaxWalkSpeed = WalkSpeed;
		Movement->BrakingDecelerationWalking = 1200.0f;
		Movement->JumpZVelocity = 420.0f;
		Movement->AirControl = 0.15f;
	}

	// Камера из-за правого плеча: 2.2 м назад, 0.55 м вправо и выше центра капсулы.
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 220.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 55.0f, 70.0f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 12.0f;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(70.0f);

	// Тело манекена стоит лицом на +Y и ногами в нуле.
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.0f, 0.0f, -91.0f), FRotator(0.0f, -90.0f, 0.0f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body = CreateDefaultSubobject<UHoeBodyComponent>(TEXT("Body"));

	Stamina = CreateDefaultSubobject<UHoeStaminaComponent>(TEXT("Stamina"));
	Combat = CreateDefaultSubobject<UHoeCombatComponent>(TEXT("Combat"));
	ResonanceTools = CreateDefaultSubobject<UHoeResonanceToolComponent>(TEXT("ResonanceTools"));
	Hook = CreateDefaultSubobject<UHoeHookComponent>(TEXT("Hook"));
	Health = CreateDefaultSubobject<UHoeHealthComponent>(TEXT("Health"));
	Metrics = CreateDefaultSubobject<UHoeMetricsLogger>(TEXT("Metrics"));
	Factions = CreateDefaultSubobject<UHoeFactionComponent>(TEXT("Factions"));
	Inventory = CreateDefaultSubobject<UHoeInventoryComponent>(TEXT("Inventory"));
	Taint = CreateDefaultSubobject<UHoeTaintComponent>(TEXT("Taint"));
	Economy = CreateDefaultSubobject<UHoeSocialEconomyComponent>(TEXT("Economy"));
	Mastery = CreateDefaultSubobject<UHoeMasteryComponent>(TEXT("Mastery"));
	PvpTerritory = CreateDefaultSubobject<UHoePvpTerritoryComponent>(TEXT("PvpTerritory"));
	VwsCompartment = CreateDefaultSubobject<UHoeVwsCompartmentComponent>(TEXT("VwsCompartment"));
	Story = CreateDefaultSubobject<UHoeStoryComponent>(TEXT("Story"));
}

void AHoeCharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);

	// PCG сажает лес только вокруг локальных игроков. Без этого на сервере нет стволов вокруг подключённых (docs/41 §5.3).
	const APlayerController* Player = Cast<APlayerController>(NewController);
	if (Player && !Player->IsLocalController() && !FindComponentByClass<UPCGGenSourceComponent>())
	{
		NewObject<UPCGGenSourceComponent>(this, TEXT("NatureSource"))->RegisterComponent();
	}
}

void AHoeCharacter::BeginPlay()
{
	Super::BeginPlay();

	CachedSpawnLocation = GetActorLocation();
	Health->OnDied.AddDynamic(this, &AHoeCharacter::HandleDied);
	Health->OnHealthChanged.AddDynamic(this, &AHoeCharacter::HandleHealthChanged);

	// Спринт 30: в топологии шарда профиль грузит UHoeShardSubsystem после логина (слот Player_<id> или handoff-токен).
	bool bLoaded = false;
	if (HasAuthority() && UHoeCombatSettings::Get().bEnableAutoPersistence && !UHoeShardSubsystem::IsTopologyActive(this))
	{
		if (UWorld* World = GetWorld())
		{
			if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				bLoaded = Persist->LoadCharacterSnapshot(this);
				if (bLoaded)
				{
					NotifyActorToast(
						this,
						191,
						4.8f,
						FColor::Cyan,
						FString::Printf(
							TEXT("[PERSISTENCE] Профиль %s загружен: колёсы %d · импл. %d/8 · Тлен %d · контр. %d ([;] сохр. · ['] сброс)"),
							Economy ? *Economy->GetSlotSlug() : TEXT("Resonator"),
							Economy ? Economy->GetWheels() : 0,
							Inventory ? Inventory->GetEquippedImplantCount() : 0,
							Taint ? Taint->GetTaint() : 0,
							Economy ? Economy->GetCompletedContractsTotal() : 0));
				}
			}
		}
	}

	// Новичка одевает история (docs/45), загруженному профилю экипировку уже вернули.
	// В топологии шарда профиль придёт позже, там новичок пока получает набор сразу.
	if (HasAuthority() && Inventory)
	{
		if (Story->IsRunning())
		{
			Story->Resume();
		}
		else if (!bLoaded && UHoeCombatSettings::Get().bStoryForNewcomers && !UHoeShardSubsystem::IsTopologyActive(this))
		{
			Story->StartNew();
		}
		else
		{
			Inventory->GiveStarterKit();
		}
	}
	RefreshBodyVisuals();

	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Резонатор готов: стамина %.0f/%.0f, HP %.0f/%.0f"), Stamina->GetCurrent(), Stamina->GetMax(), Health->GetCurrent(), Health->GetMax());
}

void AHoeCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(TactileSpringTimerHandle);
		// Спринт 30: пешка, ушедшая в соседний процесс шарда, не перезаписывает профиль (снапшот уже передан токеном).
		if (HasAuthority() && UHoeCombatSettings::Get().bEnableAutoPersistence && !UHoeShardSubsystem::ShouldSuppressEndPlaySave(this))
		{
			if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
			{
				Persist->SaveCharacterSnapshot(this, TEXT("CharacterEndPlay"));
			}
		}
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeCharacter::RefreshBodyVisuals()
{
	if (!GetWorld() || GetWorld()->GetNetMode() == NM_DedicatedServer || HasAnyFlags(RF_ClassDefaultObject))
	{
		return;
	}

	if (Body)
	{
		Body->Build();
		Body->Refresh();
	}
}

void AHoeCharacter::MulticastStaffWave_Implementation(float Reach)
{
#if ENABLE_DRAW_DEBUG
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	// Черновик эффекта: три дуги веера. Настоящая волна появится вместе с эффектами.
	const FVector Origin = GetActorLocation() - FVector(0.0f, 0.0f, 30.0f);
	const float Yaw = static_cast<float>(GetActorRotation().Yaw);
	for (int32 Ring = 1; Ring <= 3; ++Ring)
	{
		const float Radius = Reach * Ring / 3.0f;
		for (int32 Step = -5; Step < 5; ++Step)
		{
			DrawDebugLine(GetWorld(), Origin + FRotator(0.0f, Yaw + Step * 10.0f, 0.0f).Vector() * Radius,
				Origin + FRotator(0.0f, Yaw + (Step + 1) * 10.0f, 0.0f).Vector() * Radius, FColor(60, 235, 220), false, 0.12f + 0.1f * Ring, 0, 5.0f);
		}
	}
#endif
}

void AHoeCharacter::BaseChange()
{
	Super::BaseChange();

	AActor* BaseActor = APawn::GetMovementBaseActor(this);
	if (AHoeTrainCar* TrainCar = Cast<AHoeTrainCar>(BaseActor))
	{
		// На 24-ядерном CPU без явной зависимости тиков TrainSegment и CMC тикают вразнобой -> рывки против хода.
		if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
		{
			MoveComp->AddTickPrerequisiteActor(TrainCar);
			if (AHoeTrainSegment* Segment = TrainCar->GetTrainSegment())
			{
				MoveComp->AddTickPrerequisiteActor(Segment);
			}
			if (CameraBoom)
			{
				CameraBoom->AddTickPrerequisiteComponent(MoveComp);
			}
		}
		if (CameraBoom)
		{
			// World-space CameraLag на подвижном составе даёт асимметрию по/против хода (+54..-54 см).
			CameraBoom->bEnableCameraLag = false;
		}
		if (!bOnTrainDeck)
		{
			bOnTrainDeck = true;
			if (HasAuthority() && Metrics)
			{
				Metrics->LogTrainBoarded();
			}
		}
	}
	else if (AHoeVessel* Vessel = Cast<AHoeVessel>(BaseActor))
	{
		// Судно само переносит пассажиров в своём тике: шаг и камера считаются после него.
		bOnTrainDeck = false;
		GetCharacterMovement()->AddTickPrerequisiteActor(Vessel);
		if (CameraBoom)
		{
			CameraBoom->AddTickPrerequisiteActor(Vessel);
			CameraBoom->AddTickPrerequisiteComponent(GetCharacterMovement());
			CameraBoom->bEnableCameraLag = false;
		}
	}
	else if (BaseActor != nullptr)
	{
		bOnTrainDeck = false;
		// Вернулись на твёрдую землю / перрон (в прыжке внутри вагона BaseActor == nullptr — флаг не мигает).
		if (CameraBoom)
		{
			CameraBoom->bEnableCameraLag = true;
		}
	}
}

void AHoeCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!EnhancedInput)
	{
		UE_LOG(LogHoeCharacter, Error, TEXT("[HOE] Требуется EnhancedInputComponent (см. DefaultInput.ini)"));
		return;
	}

	EnsureProtoInputAssets();
	SetupProtoBindings(EnhancedInput);

	if (const APlayerController* PC = Cast<APlayerController>(Controller))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			// Миграция в ассеты: ImportedIMC (BP-наследник) имеет приоритет над программным IMC.
			const UInputMappingContext* ContextToUse = ImportedIMC ? ImportedIMC.Get() : ProtoIMC.Get();
			Subsystem->AddMappingContext(ContextToUse, 0);
		}
	}
}

void AHoeCharacter::EnsureProtoInputAssets()
{
	if (ProtoIMC)
	{
		return;
	}

	auto MakeAxis1D = [this](const TCHAR* Name) {
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = EInputActionValueType::Axis1D;
		return Action;
	};

	IA_MoveForward = MakeAxis1D(TEXT("IA_MoveForward"));
	IA_MoveRight = MakeAxis1D(TEXT("IA_MoveRight"));
	IA_LookYaw = MakeAxis1D(TEXT("IA_LookYaw"));
	IA_LookPitch = MakeAxis1D(TEXT("IA_LookPitch"));
	IA_AttackLight = MakeAxis1D(TEXT("IA_AttackLight"));
	IA_AttackHeavy = MakeAxis1D(TEXT("IA_AttackHeavy"));
	IA_Block = MakeAxis1D(TEXT("IA_Block"));
	IA_Parry = MakeAxis1D(TEXT("IA_Parry"));
	IA_Dodge = MakeAxis1D(TEXT("IA_Dodge"));
	IA_Sprint = MakeAxis1D(TEXT("IA_Sprint"));
	IA_Jump = MakeAxis1D(TEXT("IA_Jump"));
	IA_DebugSpawnDummy = MakeAxis1D(TEXT("IA_DebugSpawnDummy"));
	IA_DebugSpawnWalker = MakeAxis1D(TEXT("IA_DebugSpawnWalker"));
	IA_DebugSpawnPressurer = MakeAxis1D(TEXT("IA_DebugSpawnPressurer"));
	IA_DebugSpawnShieldbearer = MakeAxis1D(TEXT("IA_DebugSpawnShieldbearer"));
	IA_DebugSpawnCrowd = MakeAxis1D(TEXT("IA_DebugSpawnCrowd"));
	IA_Interact = MakeAxis1D(TEXT("IA_Interact"));
	IA_Shove = MakeAxis1D(TEXT("IA_Shove"));
	IA_DebugCycleState = MakeAxis1D(TEXT("IA_DebugCycleState"));
	IA_DebugGrantResources = MakeAxis1D(TEXT("IA_DebugGrantResources"));
	IA_DebugAddTaint = MakeAxis1D(TEXT("IA_DebugAddTaint"));
	IA_DebugSpawnNodeBrass = MakeAxis1D(TEXT("IA_DebugSpawnNodeBrass"));
	IA_DebugSpawnNodeVein = MakeAxis1D(TEXT("IA_DebugSpawnNodeVein"));
	IA_DebugSpawnBotSwarm = MakeAxis1D(TEXT("IA_DebugSpawnBotSwarm"));
	IA_DebugSpawnZones = MakeAxis1D(TEXT("IA_DebugSpawnZones"));
	IA_DebugSpawnStress = MakeAxis1D(TEXT("IA_DebugSpawnStress"));
	IA_DebugSpawnContractBoard = MakeAxis1D(TEXT("IA_DebugSpawnContractBoard"));
	IA_DebugSpawnStation = MakeAxis1D(TEXT("IA_DebugSpawnStation"));
	IA_CycleCraftCategory = MakeAxis1D(TEXT("IA_CycleCraftCategory"));
	IA_CycleCraftRecipe = MakeAxis1D(TEXT("IA_CycleCraftRecipe"));
	IA_DebugSpawnBench = MakeAxis1D(TEXT("IA_DebugSpawnBench"));
	IA_DebugSpawnEconomyHub = MakeAxis1D(TEXT("IA_DebugSpawnEconomyHub"));
	IA_ToggleEconomyMode = MakeAxis1D(TEXT("IA_ToggleEconomyMode"));
	IA_CycleEconomySlot = MakeAxis1D(TEXT("IA_CycleEconomySlot"));
	IA_TriggerManifestation = MakeAxis1D(TEXT("IA_TriggerManifestation"));
	IA_DebugSpawnSurveyBeacon = MakeAxis1D(TEXT("IA_DebugSpawnSurveyBeacon"));
	IA_DeploySliceShowcase = MakeAxis1D(TEXT("IA_DeploySliceShowcase"));
	IA_ExportG2Report = MakeAxis1D(TEXT("IA_ExportG2Report"));
	IA_FileBugMarker = MakeAxis1D(TEXT("IA_FileBugMarker"));
	IA_SavePersistenceSnapshot = MakeAxis1D(TEXT("IA_SavePersistenceSnapshot"));
	IA_WipePersistenceProfile = MakeAxis1D(TEXT("IA_WipePersistenceProfile"));
	IA_CycleBestiarySpecies = MakeAxis1D(TEXT("IA_CycleBestiarySpecies"));
	IA_SpawnBestiarySpecies = MakeAxis1D(TEXT("IA_SpawnBestiarySpecies"));
	IA_DebugSpawnBarricade = MakeAxis1D(TEXT("IA_DebugSpawnBarricade"));
	IA_CycleWeapon = MakeAxis1D(TEXT("IA_CycleWeapon"));
	IA_CycleResonanceTool = MakeAxis1D(TEXT("IA_CycleResonanceTool"));
	IA_UseResonanceTool = MakeAxis1D(TEXT("IA_UseResonanceTool"));
	IA_CycleMasteryCursor = MakeAxis1D(TEXT("IA_CycleMasteryCursor"));
	IA_ActivateMasterySlot = MakeAxis1D(TEXT("IA_ActivateMasterySlot"));
	IA_TogglePvpFlag = MakeAxis1D(TEXT("IA_TogglePvpFlag"));
	IA_ToggleEchoPath = MakeAxis1D(TEXT("IA_ToggleEchoPath"));
	IA_BuyExpeditionInsurance = MakeAxis1D(TEXT("IA_BuyExpeditionInsurance"));
	IA_DebugSpawnSynodShrine = MakeAxis1D(TEXT("IA_DebugSpawnSynodShrine"));
	IA_DebugSpawnSeamRift = MakeAxis1D(TEXT("IA_DebugSpawnSeamRift"));
	IA_DebugSpawnSupplyCaravan = MakeAxis1D(TEXT("IA_DebugSpawnSupplyCaravan"));
	IA_CycleWorldBiome = MakeAxis1D(TEXT("IA_CycleWorldBiome"));
	IA_DebugSpawnGuardianBoss = MakeAxis1D(TEXT("IA_DebugSpawnGuardianBoss"));
	IA_SpawnOrUseVwsPavilion = MakeAxis1D(TEXT("IA_SpawnOrUseVwsPavilion"));
	IA_SeasonCampaignSupply = MakeAxis1D(TEXT("IA_SeasonCampaignSupply"));
	IA_DebugSpawnCliff = MakeAxis1D(TEXT("IA_DebugSpawnCliff"));
	IA_DebugSpawnFire = MakeAxis1D(TEXT("IA_DebugSpawnFire"));
	IA_DebugSpawnBarrel = MakeAxis1D(TEXT("IA_DebugSpawnBarrel"));
	IA_DebugSpawnVent = MakeAxis1D(TEXT("IA_DebugSpawnVent"));

	ProtoIMC = NewObject<UInputMappingContext>(this, TEXT("IMC_Proto"));

	// Движение: WASD.
	ProtoIMC->MapKey(IA_MoveForward, EKeys::W);
	{
		FEnhancedActionKeyMapping& M = ProtoIMC->MapKey(IA_MoveForward, EKeys::S);
		M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	}
	ProtoIMC->MapKey(IA_MoveRight, EKeys::D);
	{
		FEnhancedActionKeyMapping& M = ProtoIMC->MapKey(IA_MoveRight, EKeys::A);
		M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	}

	// Взгляд: мышь (pitch инвертирован: мышь вверх = взгляд вверх).
	ProtoIMC->MapKey(IA_LookYaw, EKeys::MouseX);
	{
		FEnhancedActionKeyMapping& M = ProtoIMC->MapKey(IA_LookPitch, EKeys::MouseY);
		M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	}

	// Бой (docs/10 §1): ЛКМ лёгкий, ПКМ тяжёлый, F блок (удержание), Q парирование, Ctrl рывок.
	ProtoIMC->MapKey(IA_AttackLight, EKeys::LeftMouseButton);
	ProtoIMC->MapKey(IA_AttackHeavy, EKeys::RightMouseButton);
	ProtoIMC->MapKey(IA_Block, EKeys::F);
	ProtoIMC->MapKey(IA_Parry, EKeys::Q);
	ProtoIMC->MapKey(IA_Dodge, EKeys::LeftControl);

	// Спринт Shift, прыжок Space, дебаг-спавн F1/F2 (спринт 1).
	ProtoIMC->MapKey(IA_Sprint, EKeys::LeftShift);
	ProtoIMC->MapKey(IA_Jump, EKeys::SpaceBar);
	// NB: цифры, а не F1-F9 — F-клавиши перехватываются редактором (F1 справка, F8 консоль).
	ProtoIMC->MapKey(IA_DebugSpawnDummy, EKeys::One);
	ProtoIMC->MapKey(IA_DebugSpawnWalker, EKeys::Two);
	ProtoIMC->MapKey(IA_DebugSpawnPressurer, EKeys::Three);
	ProtoIMC->MapKey(IA_DebugSpawnShieldbearer, EKeys::Four);
	ProtoIMC->MapKey(IA_DebugSpawnCrowd, EKeys::Five);
	ProtoIMC->MapKey(IA_DebugSpawnCliff, EKeys::Six);
	ProtoIMC->MapKey(IA_DebugSpawnFire, EKeys::Seven);
	ProtoIMC->MapKey(IA_DebugSpawnBarrel, EKeys::Eight);
	ProtoIMC->MapKey(IA_DebugSpawnVent, EKeys::Nine);

	// Интерактивное кольцо (docs/04 §1), толчок (docs/10 §5) и цикл погоды (спринт 6).
	ProtoIMC->MapKey(IA_Interact, EKeys::E);
	ProtoIMC->MapKey(IA_Shove, EKeys::G);
	ProtoIMC->MapKey(IA_DebugCycleState, EKeys::Zero);
	ProtoIMC->MapKey(IA_DebugGrantResources, EKeys::C);
	ProtoIMC->MapKey(IA_DebugAddTaint, EKeys::X);
	ProtoIMC->MapKey(IA_DebugSpawnNodeBrass, EKeys::N);
	ProtoIMC->MapKey(IA_DebugSpawnNodeVein, EKeys::F4);   // M занята картой материка
	ProtoIMC->MapKey(IA_DebugSpawnBotSwarm, EKeys::B);
	ProtoIMC->MapKey(IA_DebugSpawnZones, EKeys::V);
	ProtoIMC->MapKey(IA_DebugSpawnStress, EKeys::T);
	ProtoIMC->MapKey(IA_DebugSpawnContractBoard, EKeys::Y);
	ProtoIMC->MapKey(IA_DebugSpawnStation, EKeys::U);
	ProtoIMC->MapKey(IA_CycleCraftCategory, EKeys::Z);
	ProtoIMC->MapKey(IA_CycleCraftRecipe, EKeys::R);
	ProtoIMC->MapKey(IA_DebugSpawnBench, EKeys::K);
	ProtoIMC->MapKey(IA_DebugSpawnEconomyHub, EKeys::J);
	ProtoIMC->MapKey(IA_ToggleEconomyMode, EKeys::H);
	ProtoIMC->MapKey(IA_CycleEconomySlot, EKeys::P);
	ProtoIMC->MapKey(IA_TriggerManifestation, EKeys::O);
	ProtoIMC->MapKey(IA_DebugSpawnSurveyBeacon, EKeys::L);
	ProtoIMC->MapKey(IA_DeploySliceShowcase, EKeys::Comma);
	ProtoIMC->MapKey(IA_ExportG2Report, EKeys::Period);
	ProtoIMC->MapKey(IA_FileBugMarker, EKeys::Slash);
	ProtoIMC->MapKey(IA_SavePersistenceSnapshot, EKeys::Semicolon);
	ProtoIMC->MapKey(IA_WipePersistenceProfile, EKeys::Apostrophe);
	ProtoIMC->MapKey(IA_CycleBestiarySpecies, EKeys::RightBracket);
	ProtoIMC->MapKey(IA_SpawnBestiarySpecies, EKeys::LeftBracket);
	ProtoIMC->MapKey(IA_DebugSpawnBarricade, EKeys::Backslash);
	ProtoIMC->MapKey(IA_CycleWeapon, EKeys::Tab);
	ProtoIMC->MapKey(IA_CycleResonanceTool, EKeys::Equals);
	ProtoIMC->MapKey(IA_UseResonanceTool, EKeys::MiddleMouseButton);
	ProtoIMC->MapKey(IA_UseResonanceTool, EKeys::Hyphen);
	ProtoIMC->MapKey(IA_CycleMasteryCursor, EKeys::Right);
	ProtoIMC->MapKey(IA_ActivateMasterySlot, EKeys::Up);
	ProtoIMC->MapKey(IA_TogglePvpFlag, EKeys::Left);
	ProtoIMC->MapKey(IA_ToggleEchoPath, EKeys::Down);
	ProtoIMC->MapKey(IA_BuyExpeditionInsurance, EKeys::PageDown);
	ProtoIMC->MapKey(IA_DebugSpawnSynodShrine, EKeys::Home);
	ProtoIMC->MapKey(IA_DebugSpawnSeamRift, EKeys::End);
	ProtoIMC->MapKey(IA_DebugSpawnSupplyCaravan, EKeys::PageUp);
	ProtoIMC->MapKey(IA_CycleWorldBiome, EKeys::Insert);
	ProtoIMC->MapKey(IA_DebugSpawnGuardianBoss, EKeys::Delete);
	ProtoIMC->MapKey(IA_SpawnOrUseVwsPavilion, EKeys::BackSpace);
	ProtoIMC->MapKey(IA_SeasonCampaignSupply, EKeys::Enter);
}

void AHoeCharacter::SetupProtoBindings(UEnhancedInputComponent* Input)
{
	Input->BindAction(IA_MoveForward, ETriggerEvent::Triggered, this, &AHoeCharacter::OnMoveForward);
	Input->BindAction(IA_MoveRight, ETriggerEvent::Triggered, this, &AHoeCharacter::OnMoveRight);
	Input->BindAction(IA_LookYaw, ETriggerEvent::Triggered, this, &AHoeCharacter::OnLookYaw);
	Input->BindAction(IA_LookPitch, ETriggerEvent::Triggered, this, &AHoeCharacter::OnLookPitch);

	Input->BindAction(IA_AttackLight, ETriggerEvent::Started, this, &AHoeCharacter::OnAttackLight);
	Input->BindAction(IA_AttackHeavy, ETriggerEvent::Started, this, &AHoeCharacter::OnAttackHeavy);

	Input->BindAction(IA_Block, ETriggerEvent::Started, this, &AHoeCharacter::OnBlockStart);
	Input->BindAction(IA_Block, ETriggerEvent::Completed, this, &AHoeCharacter::OnBlockStop);
	Input->BindAction(IA_Parry, ETriggerEvent::Started, this, &AHoeCharacter::OnParry);
	Input->BindAction(IA_Dodge, ETriggerEvent::Started, this, &AHoeCharacter::OnDodge);

	Input->BindAction(IA_Sprint, ETriggerEvent::Started, this, &AHoeCharacter::OnSprintStart);
	Input->BindAction(IA_Sprint, ETriggerEvent::Completed, this, &AHoeCharacter::OnSprintStop);

	Input->BindAction(IA_DebugSpawnDummy, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnDummy);
	Input->BindAction(IA_DebugSpawnWalker, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnWalker);
	Input->BindAction(IA_DebugSpawnPressurer, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnPressurer);
	Input->BindAction(IA_DebugSpawnShieldbearer, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnShieldbearer);
	Input->BindAction(IA_DebugSpawnCrowd, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnCrowd);
	Input->BindAction(IA_Interact, ETriggerEvent::Started, this, &AHoeCharacter::OnInteract);
	Input->BindAction(IA_Shove, ETriggerEvent::Started, this, &AHoeCharacter::OnShove);
	Input->BindAction(IA_DebugCycleState, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugCycleState);
	Input->BindAction(IA_DebugGrantResources, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugGrantResources);
	Input->BindAction(IA_DebugAddTaint, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugAddTaint);
	Input->BindAction(IA_DebugSpawnNodeBrass, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnNodeBrass);
	Input->BindAction(IA_DebugSpawnNodeVein, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnNodeVein);
	Input->BindAction(IA_DebugSpawnBotSwarm, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnBotSwarm);
	Input->BindAction(IA_DebugSpawnZones, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnZones);
	Input->BindAction(IA_DebugSpawnStress, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnStress);
	Input->BindAction(IA_DebugSpawnContractBoard, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnContractBoard);
	Input->BindAction(IA_DebugSpawnStation, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnStation);
	Input->BindAction(IA_CycleCraftCategory, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleCraftCategory);
	Input->BindAction(IA_CycleCraftRecipe, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleCraftRecipe);
	Input->BindAction(IA_DebugSpawnBench, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnBench);
	Input->BindAction(IA_DebugSpawnEconomyHub, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnEconomyHub);
	Input->BindAction(IA_ToggleEconomyMode, ETriggerEvent::Started, this, &AHoeCharacter::OnToggleEconomyMode);
	Input->BindAction(IA_CycleEconomySlot, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleEconomySlot);
	Input->BindAction(IA_TriggerManifestation, ETriggerEvent::Started, this, &AHoeCharacter::OnTriggerManifestation);
	Input->BindAction(IA_DebugSpawnSurveyBeacon, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnSurveyBeacon);
	Input->BindAction(IA_DeploySliceShowcase, ETriggerEvent::Started, this, &AHoeCharacter::OnDeploySliceShowcase);
	Input->BindAction(IA_ExportG2Report, ETriggerEvent::Started, this, &AHoeCharacter::OnExportG2Report);
	Input->BindAction(IA_FileBugMarker, ETriggerEvent::Started, this, &AHoeCharacter::OnFileBugMarker);
	Input->BindAction(IA_SavePersistenceSnapshot, ETriggerEvent::Started, this, &AHoeCharacter::OnSavePersistenceSnapshot);
	Input->BindAction(IA_WipePersistenceProfile, ETriggerEvent::Started, this, &AHoeCharacter::OnWipePersistenceProfile);
	Input->BindAction(IA_CycleBestiarySpecies, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleBestiarySpecies);
	Input->BindAction(IA_SpawnBestiarySpecies, ETriggerEvent::Started, this, &AHoeCharacter::OnSpawnBestiarySpecies);
	Input->BindAction(IA_DebugSpawnBarricade, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnBarricade);
	Input->BindAction(IA_CycleWeapon, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleWeapon);
	Input->BindAction(IA_CycleResonanceTool, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleResonanceTool);
	Input->BindAction(IA_UseResonanceTool, ETriggerEvent::Started, this, &AHoeCharacter::OnUseResonanceTool);
	Input->BindAction(IA_CycleMasteryCursor, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleMasteryCursor);
	Input->BindAction(IA_ActivateMasterySlot, ETriggerEvent::Started, this, &AHoeCharacter::OnActivateMasterySlot);
	Input->BindAction(IA_TogglePvpFlag, ETriggerEvent::Started, this, &AHoeCharacter::OnTogglePvpFlag);
	Input->BindAction(IA_ToggleEchoPath, ETriggerEvent::Started, this, &AHoeCharacter::OnToggleEchoPath);
	Input->BindAction(IA_BuyExpeditionInsurance, ETriggerEvent::Started, this, &AHoeCharacter::OnBuyExpeditionInsurance);
	Input->BindAction(IA_DebugSpawnSynodShrine, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnSynodShrine);
	Input->BindAction(IA_DebugSpawnSeamRift, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnSeamRift);
	Input->BindAction(IA_DebugSpawnSupplyCaravan, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnSupplyCaravan);
	Input->BindAction(IA_CycleWorldBiome, ETriggerEvent::Started, this, &AHoeCharacter::OnCycleWorldBiome);
	Input->BindAction(IA_DebugSpawnGuardianBoss, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnGuardianBoss);
	Input->BindAction(IA_SpawnOrUseVwsPavilion, ETriggerEvent::Started, this, &AHoeCharacter::OnSpawnOrUseVwsPavilion);
	Input->BindAction(IA_SeasonCampaignSupply, ETriggerEvent::Started, this, &AHoeCharacter::OnSeasonCampaignSupply);
	Input->BindAction(IA_DebugSpawnCliff, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnCliff);
	Input->BindAction(IA_DebugSpawnFire, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnFire);
	Input->BindAction(IA_DebugSpawnBarrel, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnBarrel);
	Input->BindAction(IA_DebugSpawnVent, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnVent);

	Input->BindAction(IA_Jump, ETriggerEvent::Started, this, &ACharacter::Jump);
	Input->BindAction(IA_Jump, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
}

void AHoeCharacter::OnMoveForward(const FInputActionValue& Value)
{
    if(AHOERailWagonPrototype::FindPassengerVehicle(this))return;
    if (AHOERailVehiclePrototype::FindDriverVehicle(this))
    {
        const float Axis=Value.Get<float>();const double Now=GetWorld()->GetTimeSeconds();
        if (FMath::Abs(Axis)>.5f&&Now>=NextNarrowRailNotchLocal)
        {
            NextNarrowRailNotchLocal=Now+.35;NarrowRailNotch(Axis>0.f?1:-1);
        }
        return;
    }
	if (AHoeDriverSeat* Seat = AHoeDriverSeat::FindUnder(this))
	{
		Seat->HandleRegulatorInput(Value.Get<float>());
		return;
	}
	RideInput.X = Value.Get<float>();
	AddMovementInput(GetActorForwardVector(), Value.Get<float>());
}

void AHoeCharacter::Jump()
{
    if(AHOERailWagonPrototype::FindPassengerVehicle(this))return;
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)){NarrowRailAux(1);return;}
	if (AHoeDriverSeat* Seat = AHoeDriverSeat::FindUnder(this))
	{
		Seat->HandleWhistleInput();
		return;
	}
	if (const AHoeVessel* Vessel = AHoeVessel::FindUnder(this); Vessel && Vessel->IsFast())
	{
		return;
	}
	if (Mount && !Mount->IsAnimal())
	{
		return;
	}
	if (Hook->IsActive())
	{
		Hook->RequestRelease();
		return;
	}
	Super::Jump();
}

void AHoeCharacter::ApplyDriverView(const AHoeDriverSeat* Seat)
{
	if (!CameraBoom)
	{
		return;
	}
	CameraBoom->TargetArmLength = Seat ? Seat->GetCameraArm() : GetDefault<AHoeCharacter>()->CameraBoom->TargetArmLength;
	CameraBoom->bDoCollisionTest = Seat == nullptr;
	CameraBoom->bEnableCameraLag = false;
	// Из кабины своё тело не загораживает окно.
	const bool bHideBody = Seat && !Seat->IsOutsideView();
	ForEachComponent<UPrimitiveComponent>(true, [bHideBody](UPrimitiveComponent* Part) { Part->SetOwnerNoSee(bHideBody); });
	// Камера считается после того, как паровоз сдвинулся.
	if (Seat)
	{
		CameraBoom->AddTickPrerequisiteActor(Seat->GetAttachParentActor());
	}
	ApplyCameraAimState();
}

void AHoeCharacter::OnMoveRight(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	RideInput.Y = Value.Get<float>();
	AddMovementInput(GetActorRightVector(), Value.Get<float>());
}

void AHoeCharacter::OnLookYaw(const FInputActionValue& Value)
{
	AddControllerYawInput(Value.Get<float>());
}

void AHoeCharacter::OnLookPitch(const FInputActionValue& Value)
{
	AddControllerPitchInput(Value.Get<float>());
}

void AHoeCharacter::OnAttackLight(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	// В седле не дерутся: руки заняты поводом или рычагами (docs/43).
	if (Mount)
	{
		return;
	}
	Combat->TryLightAttack();
}

void AHoeCharacter::OnAttackHeavy(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	if (Mount)
	{
		return;
	}
	Combat->TryHeavyAttack();
}

void AHoeCharacter::OnBlockStart(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	if (Mount)
	{
		return;
	}
	if (Combat && Combat->GetWeaponClass() == EHoeWeaponClass::SteamRifle)
	{
		bRifleAiming = true;
		ApplyCameraAimState();
		return;
	}
	Combat->PressBlock();
}

void AHoeCharacter::OnBlockStop(const FInputActionValue& Value)
{
	if (bRifleAiming)
	{
		bRifleAiming = false;
		ApplyCameraAimState();
	}
	Combat->ReleaseBlock();
}

void AHoeCharacter::OnCycleWeapon(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	if (Mount)
	{
		return;
	}
	if (bRifleAiming)
	{
		bRifleAiming = false;
		ApplyCameraAimState();
	}
	if (Combat)
	{
		Combat->CycleWeaponClass();
	}
}

void AHoeCharacter::OnCycleResonanceTool(const FInputActionValue& Value)
{
	if (ResonanceTools)
	{
		ResonanceTools->CycleActiveTool();
	}
}

void AHoeCharacter::OnUseResonanceTool(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	if (Mount)
	{
		return;
	}
	if (ResonanceTools)
	{
		ResonanceTools->TryUseActiveTool();
	}
}

void AHoeCharacter::OnCycleMasteryCursor(const FInputActionValue& Value)
{
	if (Mastery)
	{
		Mastery->CycleMasteryCursor();
	}
}

void AHoeCharacter::OnActivateMasterySlot(const FInputActionValue& Value)
{
	if (Mastery)
	{
		Mastery->ActivateOrTrainSelected();
	}
}

void AHoeCharacter::OnTogglePvpFlag(const FInputActionValue& Value)
{
	if (PvpTerritory)
	{
		PvpTerritory->TogglePvpFlag();
	}
}

void AHoeCharacter::OnToggleEchoPath(const FInputActionValue& Value)
{
	if (Taint)
	{
		Taint->RequestToggleEchoPath();
	}
}

void AHoeCharacter::OnBuyExpeditionInsurance(const FInputActionValue& Value)
{
	if (PvpTerritory)
	{
		PvpTerritory->BuyInsuranceOrSelectProtectedNode();
	}
}

void AHoeCharacter::OnDebugSpawnSynodShrine(const FInputActionValue& Value)
{
	SpawnDebugActorOrServer(AHoeSynodShrine::StaticClass(), 320.0f, true);
}

void AHoeCharacter::OnDebugSpawnSeamRift(const FInputActionValue& Value)
{
	SpawnDebugActorOrServer(AHoeSeamRiftZone::StaticClass(), 650.0f, false);
}

void AHoeCharacter::OnDebugSpawnSupplyCaravan(const FInputActionValue& Value)
{
	SpawnDebugActorOrServer(AHoeSupplyCaravan::StaticClass(), 450.0f, false);
}

void AHoeCharacter::OnCycleWorldBiome(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerCycleWorldBiome_Implementation();
	}
	else
	{
		ServerCycleWorldBiome();
	}
}

void AHoeCharacter::ServerCycleWorldBiome_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerCycleWorldBiome")))
	{
		return;
	}

	if (UWorld* World = GetWorld())
	{
		if (AHoeBiomeManager* Mgr = AHoeBiomeManager::GetOrSpawn(World))
		{
			Mgr->CycleToNextBiome(this);
		}
	}
}

void AHoeCharacter::OnDebugSpawnGuardianBoss(const FInputActionValue& Value)
{
	SpawnDebugActorOrServer(AHoeNodeGuardianBoss::StaticClass(), 920.0f, true);
}

void AHoeCharacter::OnParry(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	if (Mount)
	{
		return;
	}
	Combat->TryParry();
}

void AHoeCharacter::OnDodge(const FInputActionValue& Value)
{
	const AHoeVessel* Vessel = AHoeVessel::FindUnder(this);
	if (!Mount && !AHoeDriverSeat::FindUnder(this) && !AHOERailVehiclePrototype::FindDriverVehicle(this) && !AHOERailWagonPrototype::FindPassengerVehicle(this) && !AHoeBench::FindUnder(this) && !(Vessel && Vessel->IsFast()))
	{
		Combat->TryDodge(GetLastMovementInputVector());
	}
}

void AHoeCharacter::OnDebugSpawnDummy(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeDummyEnemy::StaticClass(), 300.0f, true);
}

void AHoeCharacter::OnDebugSpawnWalker(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeWalkerEnemy::StaticClass(), 300.0f, true);
}

void AHoeCharacter::OnDebugSpawnPressurer(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoePressurerEnemy::StaticClass(), 300.0f, true);
}

void AHoeCharacter::OnDebugSpawnShieldbearer(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeShieldbearerEnemy::StaticClass(), 300.0f, true);
}

void AHoeCharacter::OnDebugSpawnCrowd(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeCrowdManager::StaticClass(), 300.0f, false);
}

void AHoeCharacter::OnInteract(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
    if(auto* Wagon=AHOERailWagonPrototype::FindPassengerVehicle(this)){NarrowRailPassenger(Wagon,3);return;}
    if (auto* Vehicle=AHOERailVehiclePrototype::FindDriverVehicle(this))
    {
        NarrowRailInteract(Vehicle);return;
    }
    if (!Mount && Health && Health->IsAlive() && Hook && !Hook->IsActive())
        if(auto* Vehicle=AHOERailVehiclePrototype::FindBoardingVehicle(this)){NarrowRailInteract(Vehicle);return;}
    if(!Mount&&Health&&Health->IsAlive()&&Hook&&!Hook->IsActive())
    {
        AHOERailVehiclePrototype* Lead=nullptr;AHOERailWagonPrototype* Wagon=nullptr;bool bDetach=false;
        if(AHOERailVehiclePrototype::FindCouplingTarget(this,Lead,Wagon,bDetach)){NarrowRailCouple(Lead,Wagon,bDetach);return;}
        uint8 PassengerAction=0;if(AHOERailWagonPrototype::FindAccessTarget(this,Wagon,PassengerAction)){NarrowRailPassenger(Wagon,PassengerAction);return;}
        if(auto* Lever=AHOERailTurnoutVisual::FindNearbyLever(this)){NarrowRailSwitch(Lever);return;}
        if(auto* Table=AHOERailTurntablePrototype::FindNearbyConsole(this))
        {
            if(auto* PC=Cast<APlayerController>(Controller))
                if(auto* Hud=PC->GetHUD<AHoeHUD>()){Hud->OpenRailConsole(Table);return;}
        }
    }


	// Контекстное кольцо: ближайший интерактив в 3 м (диегетика без этикеток — docs/03 §9).
	const UHoeInteractableRegistry* Registry = World->GetSubsystem<UHoeInteractableRegistry>();
	AHoeInteractable* Target = Mount ? static_cast<AHoeInteractable*>(Mount) : AHoeBench::FindUnder(this);
	if (!Target)
	{
		Target = Story->FindAwaited(300.0);
	}
	if (!Target && Registry)
	{
		Target = Registry->FindNearest(GetActorLocation(), 300.0f);
	}
	if (Target && Target->CanInteract(this))
	{
		// Стойка с выбором открывает страницу книги, действие выполнит её кнопка (docs/40).
		const APlayerController* PC = Cast<APlayerController>(Controller);
		AHoeHUD* Hud = PC ? PC->GetHUD<AHoeHUD>() : nullptr;
		if (AHoeQuarryControl* Lever = Cast<AHoeQuarryControl>(Target))
        {
            const uint8 Mode = PC && PC->IsInputKeyDown(EKeys::LeftAlt) ? 1 :
                PC && PC->IsInputKeyDown(EKeys::LeftShift) ? 2 : 0;
            ServerQuarry(Lever, Lever->Revision(), ++QuarrySerial, Mode);
            return;
        }
        if (Hud && Hud->OpenStand(*Target))
		{
			return;
		}

		// Сеть: действие интерактива выполняет сервер (взрывы/пар/урон живут там).
		if (HasAuthority())
		{
			Target->Interact(this);
		}
		else
		{
			ServerInteract(Target);
		}
	}
	else
	{
		UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Интеракт: рядом нет интерактивов"));
	}
}

void AHoeCharacter::NarrowRailInteract(AHOERailVehiclePrototype* Target)
{
    if(HasAuthority()){ServerNarrowRailInteract(Target);return;}
    if(!IsLocallyControlled())return;
    TWeakObjectPtr<AHOERailVehiclePrototype> Weak(Target);
    // Dispatch on the normal pawn world tick (also works from editor test scripting, whose
    // FEditorScriptExecutionGuard forces actor RPCs to execute locally).
    GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Weak]()
    { if(IsLocallyControlled())ServerNarrowRailInteract(Weak.Get()); }));
}
void AHoeCharacter::NarrowRailNotch(int32 Delta)
{
    if(HasAuthority()){ServerNarrowRailNotch(Delta);return;}
    if(IsLocallyControlled())GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Delta]()
    { if(IsLocallyControlled())ServerNarrowRailNotch(Delta); }));
}
void AHoeCharacter::NarrowRailAux(uint8 Action)
{
    if(HasAuthority()){ServerNarrowRailAux(Action);return;}
    if(IsLocallyControlled())GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Action]()
    { if(IsLocallyControlled())ServerNarrowRailAux(Action); }));
}
void AHoeCharacter::NarrowRailPassenger(AHOERailWagonPrototype* Wagon,uint8 Action)
{
    if(HasAuthority()){ServerNarrowRailPassenger(Wagon,Action);return;}
    if(!IsLocallyControlled())return;TWeakObjectPtr<AHOERailWagonPrototype> Weak(Wagon);
    GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Weak,Action]()
    {if(IsLocallyControlled())ServerNarrowRailPassenger(Weak.Get(),Action);}));
}
void AHoeCharacter::ServerNarrowRailPassenger_Implementation(AHOERailWagonPrototype* Wagon,uint8 Action)
{
    if(!HasAuthority()||!Health||!Health->IsAlive()||Mount||!Hook||Hook->IsActive()||!IsValid(Wagon)||
       !UHoeAntiCheatSubsystem::AdmitRpc(this,EHoeAcRpcChannel::Interact,TEXT("ServerNarrowRailPassenger")))return;
    if(Wagon->RequestAccessAction(this,Action))
    {
        if(Action>=1&&Action<=3)UHoeAntiCheatSubsystem::NotifyLegalTeleport(this,TEXT("RailPassenger"));
        NotifyActorToast(this,172,2.f,FColor::Green,TEXT("\u0413\u043e\u0442\u043e\u0432\u043e"));
    }
    else NotifyActorToast(this,172,2.f,FColor::Yellow,TEXT("\u041e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u0435\u0441\u044c \u0438\u043b\u0438 \u043e\u0441\u0432\u043e\u0431\u043e\u0434\u0438\u0442\u0435 \u043f\u0440\u043e\u0445\u043e\u0434"));
}
void AHoeCharacter::NarrowRailCouple(AHOERailVehiclePrototype* Lead,AHOERailWagonPrototype* Wagon,bool bDetach)
{
    if(HasAuthority()){ServerNarrowRailCouple(Lead,Wagon,bDetach);return;}
    if(!IsLocallyControlled())return;
    TWeakObjectPtr<AHOERailVehiclePrototype> WeakLead(Lead);TWeakObjectPtr<AHOERailWagonPrototype> WeakWagon(Wagon);
    GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,WeakLead,WeakWagon,bDetach]()
    {if(IsLocallyControlled())ServerNarrowRailCouple(WeakLead.Get(),WeakWagon.Get(),bDetach);}));
}
void AHoeCharacter::ServerNarrowRailCouple_Implementation(AHOERailVehiclePrototype* Lead,AHOERailWagonPrototype* Wagon,bool bDetach)
{
    if(!HasAuthority()||!Health||!Health->IsAlive()||Mount||!Hook||Hook->IsActive()||!IsValid(Lead)||!IsValid(Wagon)||
        !UHoeAntiCheatSubsystem::AdmitRpc(this,EHoeAcRpcChannel::Interact,TEXT("ServerNarrowRailCouple")))return;
    const bool bOk=bDetach?Lead->RequestPlayerUncouple(this,Wagon):Lead->RequestPlayerCouple(this,Wagon);
    NotifyActorToast(this,171,3.f,bOk?FColor::Green:FColor::Yellow,
        bOk?(Lead->bStandardGaugeVehicle?(bDetach?TEXT("\u0412\u0430\u0433\u043e\u043d \u043e\u0442\u0446\u0435\u043f\u043b\u0451\u043d"):TEXT("\u0412\u0430\u0433\u043e\u043d \u043f\u0440\u0438\u0446\u0435\u043f\u043b\u0451\u043d")):
        (bDetach?TEXT("\u0412\u0430\u0433\u043e\u043d\u0435\u0442\u043a\u0430 \u043e\u0442\u0446\u0435\u043f\u043b\u0435\u043d\u0430"):TEXT("\u0412\u0430\u0433\u043e\u043d\u0435\u0442\u043a\u0430 \u043f\u0440\u0438\u0446\u0435\u043f\u043b\u0435\u043d\u0430"))):
        TEXT("\u0421\u0446\u0435\u043f\u043a\u0430 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u0430"));
}
void AHoeCharacter::NarrowRailSwitch(AHOERailTurnoutVisual* Lever)
{
    if(HasAuthority()){ServerNarrowRailSwitch(Lever);return;}
    if(!IsLocallyControlled())return;
    TWeakObjectPtr<AHOERailTurnoutVisual> Weak(Lever);
    GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Weak]()
    {if(IsLocallyControlled())ServerNarrowRailSwitch(Weak.Get());}));
}
void AHoeCharacter::NarrowRailTable(AHOERailTurntablePrototype* Table,int32 Index)
{
    if(HasAuthority()){ServerNarrowRailTable(Table,Index);return;}
    if(!IsLocallyControlled())return;
    TWeakObjectPtr<AHOERailTurntablePrototype> Weak(Table);
    GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this,Weak,Index]()
    {if(IsLocallyControlled())ServerNarrowRailTable(Weak.Get(),Index);}));
}
void AHoeCharacter::ServerNarrowRailSwitch_Implementation(AHOERailTurnoutVisual* Lever)
{
    if(!HasAuthority()||!Health||!Health->IsAlive()||Mount||!Hook||Hook->IsActive()||!IsValid(Lever)||
       !UHoeAntiCheatSubsystem::AdmitRpc(this,EHoeAcRpcChannel::Interact,TEXT("ServerNarrowRailSwitch")))return;
    const bool bOk=Lever->RequestPlayerSwitch(this);
    NotifyActorToast(this,172,3.f,bOk?FColor::Green:FColor::Yellow,bOk?
        TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u043f\u0435\u0440\u0435\u0432\u043e\u0434\u0438\u0442\u0441\u044f"):
        TEXT("\u0421\u0442\u0440\u0435\u043b\u043a\u0430 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u0430"));
}
void AHoeCharacter::ServerNarrowRailTable_Implementation(AHOERailTurntablePrototype* Table,int32 Index)
{
    if(!HasAuthority()||!Health||!Health->IsAlive()||Mount||!Hook||Hook->IsActive()||!IsValid(Table)||
       !UHoeAntiCheatSubsystem::AdmitRpc(this,EHoeAcRpcChannel::Interact,TEXT("ServerNarrowRailTable")))return;
    const bool bOk=Table->RequestPlayerIndex(this,Index);
    NotifyActorToast(this,173,3.f,bOk?FColor::Green:FColor::Yellow,bOk?
        TEXT("\u041a\u0440\u0443\u0433 \u043f\u043e\u0432\u043e\u0440\u0430\u0447\u0438\u0432\u0430\u0435\u0442\u0441\u044f"):
        TEXT("\u041f\u043e\u0432\u043e\u0440\u043e\u0442 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d"));
}
FString AHoeCharacter::NarrowRailKeyLabel(int32 Action)const
{
    const UInputAction* A=nullptr;
    switch(Action)
    {
        case 0:case 1:A=IA_MoveForward;break;
        case 2:A=IA_DebugSpawnBotSwarm;break;
        case 3:A=IA_Interact;break;
        case 4:A=IA_Jump;break;
        case 5:A=IA_DebugSpawnZones;break;
        case 6:A=IA_DebugSpawnSurveyBeacon;break;
        default:break;
    }
    const UInputMappingContext* Ctx=ImportedIMC?ImportedIMC.Get():ProtoIMC.Get();
    if(A&&Ctx)
        for(const auto& Mapping:Ctx->GetMappings())
        {
            if(Mapping.Action!=A)continue;
            bool bNegate=false;
            for(const auto& M:Mapping.Modifiers)if(M&&M->IsA<UInputModifierNegate>())bNegate=true;
            if((Action==0&&bNegate)||(Action==1&&!bNegate))continue;
            return Mapping.Key.GetDisplayName(false).ToString();
        }
    return TEXT("?");
}
void AHoeCharacter::ServerNarrowRailInteract_Implementation(AHOERailVehiclePrototype* Target)
{
    UE_LOG(LogHoeCharacter,Log,TEXT("HOE narrow server E authority=%d target=%s character=%s alive=%d attached=%s"),HasAuthority(),*GetNameSafe(Target),*GetName(),Health&&Health->IsAlive(),*GetNameSafe(GetAttachParentActor()));
    if(!HasAuthority()||!IsValid(Target)||!Health||!Health->IsAlive()||Mount||!Hook||Hook->IsActive()||
        !UHoeAntiCheatSubsystem::AdmitRpc(this,EHoeAcRpcChannel::Interact,TEXT("ServerNarrowRailInteract")))return;
    if(Target!=AHOERailVehiclePrototype::FindDriverVehicle(this)&&!Target->CanBoardDriver(this))
    {
        UE_LOG(LogHoeCharacter,Warning,TEXT("HOE narrow E rejected: board range/pose"));return;
    }
    if(Target==AHOERailVehiclePrototype::FindDriverVehicle(this))
    {
        if(Target->RequestDriverExit(this))
        {
            UHoeAntiCheatSubsystem::NotifyLegalTeleport(this,TEXT("NarrowRailExit"));
            NotifyActorToast(this,170,3.f,FColor::Green,TEXT("\u0412\u044b \u0432\u044b\u0448\u043b\u0438 \u0438\u0437 \u043f\u0430\u0440\u043e\u0432\u043e\u0437\u0430"));
        }
        else NotifyActorToast(this,170,3.f,FColor::Yellow,TEXT("\u041e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u0435 \u043f\u0430\u0440\u043e\u0432\u043e\u0437 \u0438 \u043e\u0441\u0432\u043e\u0431\u043e\u0434\u0438\u0442\u0435 \u0432\u044b\u0445\u043e\u0434"));
    }
    else if(Target->RequestDriverBoard(this))
    {
        bRifleAiming=false;Combat->ReleaseBlock();bSprinting=false;
        UHoeAntiCheatSubsystem::NotifyLegalTeleport(this,TEXT("NarrowRailBoard"));
        NotifyActorToast(this,170,5.f,FColor::Yellow,TEXT("W/S: \u0441\u0442\u0443\u043f\u0435\u043d\u0438 | B: \u0442\u043e\u0440\u043c\u043e\u0437 | V: \u043e\u0431\u0437\u043e\u0440 | E: \u0432\u044b\u0445\u043e\u0434 | Space: \u0441\u0432\u0438\u0441\u0442\u043e\u043a | L: \u0444\u043e\u043d\u0430\u0440\u044c"));
    }
}
void AHoeCharacter::ServerNarrowRailNotch_Implementation(int32 Delta)
{
    if(HasAuthority()&&Health&&Health->IsAlive())
        if(auto* Rail=AHOERailVehiclePrototype::FindDriverVehicle(this))Rail->RequestDriverNotch(this,Delta);
}
void AHoeCharacter::ServerNarrowRailAux_Implementation(uint8 Action)
{
    if(!HasAuthority()||!Health||!Health->IsAlive())return;
    if(auto* Rail=AHOERailVehiclePrototype::FindDriverVehicle(this))
    {
        switch(Action)
        {
        case 0:Rail->RequestDriverBrake(this);break;
        case 1:Rail->RequestDriverWhistle(this);break;
        case 2:Rail->RequestDriverLantern(this);break;
        default:break;
        }
    }
}

void AHoeCharacter::ServerQuarry_Implementation(AHoeInteractable* Target, uint32 Revision, uint32 Serial, uint8 Mode)
{
    if (Serial <= LastQuarrySerial || Mode > 2) return;
    LastQuarrySerial = Serial;
    if (AHoeQuarryControl* Lever = Cast<AHoeQuarryControl>(Target))
    {
        if (UHoeAntiCheatSubsystem::AdmitInteract(this, Lever))
            Lever->Request(this, Revision, Mode);
    }
}

void AHoeCharacter::ServerInteract_Implementation(AHoeInteractable* Target)
{
	// Спринт 29 / F4.4: частота интеракта и дистанция до цели (клиентский поиск — 300 см).
	if (!UHoeAntiCheatSubsystem::AdmitInteract(this, Target))
	{
		return;
	}
	// Валидация на сервере: цель существует и активна.
	if (Target && !Target->IsA<AHoeQuarryControl>() && Target->CanInteract(this))
    {
        Target->Interact(this);
	}
}

void AHoeCharacter::ServerUseStand_Implementation(AHoeInteractable* Target, EHoeEconomyOpMode Mode, FName Id, int32 Number)
{
	if (!UHoeAntiCheatSubsystem::AdmitInteract(this, Target) || !Target || !Target->CanInteract(this))
	{
		return;
	}

	if (Target->IsA<AHoeQuarryControl>()) return;
    if (AHoeTrainMap* WallMap = Cast<AHoeTrainMap>(Target))
	{
		WallMap->ChooseStation(this, Id.IsNone() ? FString() : Id.ToString());
		return;
	}
	// Reading the timetable is a validated, read-only action. It never chooses a story-train route.
	if (Target->IsA<AHoeTicketOffice>()) return;

	if (AHoeRentYard* Yard = Cast<AHoeRentYard>(Target))
	{
		Yard->Serve(*this, Id);
		return;
	}

	if (AHoeFlyerDesk* FlyerDesk = Cast<AHoeFlyerDesk>(Target))
	{
		FlyerDesk->Serve(*this, Id);
		return;
	}

	if (AHoeStoryPerson* Person = Cast<AHoeStoryPerson>(Target))
	{
		Person->Serve(*this, Id);
		return;
	}

	if (Mode == EHoeEconomyOpMode::Acquire)
	{
		const AHoeRegionEconomyManager* Manager = AHoeRegionEconomyManager::Find(GetWorld());
		if (Target->IsA<AHoeCraftingBench>())
		{
			Inventory->SetSelectedRecipeId(Id);
		}
		else if (Target->IsA<AHoeContractBoard>())
		{
			Economy->SelectContract(Id);
		}
		else if (Target->IsA<AHoeAuctionKiosk>())
		{
			// Лоты сдвигаются после каждой покупки, поэтому клиент присылает номер лота, а не место в списке.
			const int32 Index = Manager ? Manager->GetAuctionLots().IndexOfByPredicate([Number](const FHoeAuctionLot& Lot) { return Lot.LotId == Number; }) : INDEX_NONE;
			if (Index == INDEX_NONE)
			{
				ClientNotifyEconomyMessage(TEXT("Этот лот уже продан"), FColor::Orange);
				return;
			}
			Economy->SetSelectedIndex(Index);
		}
		else if (Target->IsA<AHoeGuildChest>() && Economy->GetGuildId() > 0)
		{
			const FHoeGuildRecord* Guild = Manager ? Manager->FindGuildById(Economy->GetGuildId()) : nullptr;
			const int32 Index = Guild ? Guild->Storage.IndexOfByPredicate([Id](const FHoeItemStack& Stack) { return Stack.Id == Id; }) : INDEX_NONE;
			if (Index == INDEX_NONE)
			{
				ClientNotifyEconomyMessage(TEXT("Этой вещи на складе уже нет"), FColor::Orange);
				return;
			}
			Economy->SetSelectedIndex(Index);
		}
	}

	// Режим [H] игрока остаётся прежним: окно задаёт свой только на это действие.
	const bool bSwitchMode = Economy->GetOpMode() != Mode;
	if (bSwitchMode)
	{
		Economy->ToggleOpMode();
	}
	Economy->SetContributeItem(Mode == EHoeEconomyOpMode::Contribute ? Id : NAME_None);
	Target->Interact(this);
	Economy->SetContributeItem(NAME_None);
	if (bSwitchMode)
	{
		Economy->ToggleOpMode();
	}
}

void AHoeCharacter::RequestSeasonSupply()
{
	ServerSeasonCampaignSupply();
}

void AHoeCharacter::SpawnDebugActor(TSubclassOf<AActor> ActorClass, float ForwardOffsetCm, bool bFacePlayer)
{
	UWorld* World = GetWorld();
	if (!World || !ActorClass)
	{
		return;
	}

	const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
	const FVector Location = GetActorLocation() + Forward * ForwardOffsetCm;
	const FRotator Rotation = bFacePlayer ? (-Forward).Rotation() : FRotator::ZeroRotator;

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	AActor* Spawned = World->SpawnActor<AActor>(ActorClass, Location, Rotation, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Сервер-спавн %s: %s"), *ActorClass->GetName(), *GetNameSafe(Spawned));
}

void AHoeCharacter::SpawnDebugActorOrServer(TSubclassOf<AActor> ActorClass, float ForwardOffsetCm, bool bFacePlayer)
{
	if (HasAuthority())
	{
		SpawnDebugActor(ActorClass, ForwardOffsetCm, bFacePlayer);
	}
	else
	{
		ServerDebugSpawn(ActorClass, ForwardOffsetCm, bFacePlayer);
	}
}

void AHoeCharacter::ServerDebugSpawn_Implementation(TSubclassOf<AActor> ActorClass, float ForwardOffsetCm, bool bFacePlayer)
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDebugSpawn")))
	{
		return;
	}

	SpawnDebugActor(ActorClass, ForwardOffsetCm, bFacePlayer);
}

void AHoeCharacter::OnShove(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	if (Mount)
	{
		return;
	}
	Combat->TryShove(GetActorForwardVector());
}

void AHoeCharacter::OnDebugCycleState(const FInputActionValue& Value)
{
	// Сеть: переключение состояния погоды — сервер (эффекты живут там).
	if (HasAuthority())
	{
		ServerCycleWeatherState_Implementation();
	}
	else
	{
		ServerCycleWeatherState();
	}
}

void AHoeCharacter::ServerCycleWeatherState_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerCycleWeatherState")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()));
	if (!Director)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		Director = World->SpawnActor<AHoeWeatherDirector>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}
	if (Director)
	{
		Director->AdvanceState();
	}
}

void AHoeCharacter::OnDebugSpawnBotSwarm(const FInputActionValue& Value)
{
    if(AHOERailWagonPrototype::FindPassengerVehicle(this))return;
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)){NarrowRailAux(0);return;}
	// Сеть: спавн роя ботов — сервер (нагрузочный тест зон, docs/05 §3).
	SpawnDebugActorOrServer(AHoeBotSwarm::StaticClass(), 1400.0f, false);
}

void AHoeCharacter::OnDebugSpawnNodeBrass(const FInputActionValue& Value)
{
	// Сеть: ноды спавнит сервер (добыча — серверный инвентарь).
	SpawnDebugActorOrServer(AHoeResourceNode::StaticClass(), 250.0f, false);
}

void AHoeCharacter::OnDebugSpawnNodeVein(const FInputActionValue& Value)
{
	SpawnDebugActorOrServer(AHoeResourceNodeVein::StaticClass(), 250.0f, false);
}

void AHoeCharacter::OnDebugGrantResources(const FInputActionValue& Value)
{
	// Сеть: ресурсы выдаёт сервер (инвентарь реплицируется).
	if (HasAuthority())
	{
		ServerDebugGrantResources_Implementation();
	}
	else
	{
		ServerDebugGrantResources();
	}
}

void AHoeCharacter::ServerDebugGrantResources_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDebugGrantResources")))
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	Inventory->AddItem(FHoeCraftLibrary::BrassId(), S.CraftDebugBrassAmount);
	Inventory->AddItem(FHoeCraftLibrary::VeinId(), S.CraftDebugVeinAmount);
	if (Economy)
	{
		Economy->AddWheels(S.DebugWheelsAmount, TEXT("Debug C"));
	}
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Debug: ресурсы +%d латунь, +%d жила, +%d колёс"),
		S.CraftDebugBrassAmount, S.CraftDebugVeinAmount, S.DebugWheelsAmount);
}

void AHoeCharacter::OnDebugAddTaint(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerDebugAddTaint_Implementation();
	}
	else
	{
		ServerDebugAddTaint();
	}
}

void AHoeCharacter::ServerDebugAddTaint_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDebugAddTaint")))
	{
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	Taint->AddTaint(S.DebugTaintStep);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Debug: Тлен +%d"), S.DebugTaintStep);
}

void AHoeCharacter::OnDebugSpawnStress(const FInputActionValue& Value)
{
	// Сеть: стресс-конфигурация ставится сервером (спринт 9, QUICKSTART_IRIS).
	SpawnDebugActorOrServer(AHoeStressTest::StaticClass(), 1400.0f, false);
}

void AHoeCharacter::OnDebugSpawnContractBoard(const FInputActionValue& Value)
{
	// Спринт 10: касса контрактов (E — принять/сдать, QUICKSTART_SLICE).
	SpawnDebugActorOrServer(AHoeContractBoard::StaticClass(), 300.0f, false);
}

void AHoeCharacter::OnDebugSpawnStation(const FInputActionValue& Value)
{
	// Спринт 11: станция «Бор-Пассаж» + 3-вагонный Вечный Состав (QUICKSTART_TRAIN).
	if (HasAuthority())
	{
		ServerDebugSpawnStation_Implementation();
	}
	else
	{
		ServerDebugSpawnStation();
	}
}

void AHoeCharacter::ServerDebugSpawnStation_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDebugSpawnStation")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	if (UGameplayStatics::GetActorOfClass(World, AHoeStationHub::StaticClass()) != nullptr)
	{
		NotifyActorToast(this, 161, 3.0f, FColor::Silver, TEXT("Станция «Бор-Пассаж» уже развёрнута в мире"));
		return;
	}

	const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
	const FVector Right = GetActorRightVector().GetSafeNormal2D();
	FVector SpawnPos = GetActorLocation() + Forward * 500.0f - Right * 700.0f;

	// Снап перрона ровно на уровень земли (капсула персонажа на +90 см над полом).
	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeStationGround"), false, this);
	if (World->LineTraceSingleByChannel(
			GroundHit,
			SpawnPos + FVector(0.0f, 0.0f, 300.0f),
			SpawnPos - FVector(0.0f, 0.0f, 1200.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		SpawnPos.Z = GroundHit.ImpactPoint.Z;
	}
	else
	{
		SpawnPos.Z = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	// Поворот -90° от взгляда игрока: перрон и все 3 вагона панорамно перед лицом, петля рельс уходит вперёд.
	const FRotator SpawnRot(0.0f, Forward.Rotation().Yaw - 90.0f, 0.0f);

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	World->SpawnActor<AHoeStationHub>(SpawnPos, SpawnRot, Params);
}

void AHoeCharacter::OnCycleCraftCategory(const FInputActionValue& Value)
{
	CurrentCraftCategoryIndex = (CurrentCraftCategoryIndex + 1) % FHoeCraftLibrary::CategoryCount;
	CurrentCraftRecipeIndex = 0;
	ApplySelectedCraftRecipe();
}

void AHoeCharacter::OnCycleCraftRecipe(const FInputActionValue& Value)
{
	const EHoeCraftCategory Cat = static_cast<EHoeCraftCategory>(CurrentCraftCategoryIndex);
	TArray<const FHoeItemDef*> RecipesInCat;
	FHoeCraftLibrary::GetRecipesByCategory(Cat, RecipesInCat);
	if (RecipesInCat.Num() <= 0)
	{
		return;
	}

	CurrentCraftRecipeIndex = (CurrentCraftRecipeIndex + 1) % RecipesInCat.Num();
	ApplySelectedCraftRecipe();
}

void AHoeCharacter::ApplySelectedCraftRecipe()
{
	const EHoeCraftCategory Cat = static_cast<EHoeCraftCategory>(CurrentCraftCategoryIndex);
	TArray<const FHoeItemDef*> RecipesInCat;
	FHoeCraftLibrary::GetRecipesByCategory(Cat, RecipesInCat);
	if (RecipesInCat.Num() <= 0)
	{
		return;
	}

	CurrentCraftRecipeIndex = FMath::Clamp(CurrentCraftRecipeIndex, 0, RecipesInCat.Num() - 1);
	const FHoeItemDef* Chosen = RecipesInCat[CurrentCraftRecipeIndex];
	if (!Chosen || !Inventory)
	{
		return;
	}

	Inventory->SetSelectedRecipeId(Chosen->Id);
	if (!HasAuthority())
	{
		ServerSelectCraftRecipe(Chosen->Id);
	}

	if (GEngine)
	{
		const FString SlotInfo = Chosen->bImplant
			? FString::Printf(TEXT(" [Слот: %s %d/%d, вес +%d]"),
				FHoeCraftLibrary::GetSlotName(Chosen->ImplantSlot),
				Inventory->GetImplantCountInSlot(Chosen->ImplantSlot),
				FHoeCraftLibrary::GetSlotMaxCount(Chosen->ImplantSlot),
				Chosen->VeinWeight)
			: TEXT("");

		FString BonusInfo;
		if (!FMath::IsNearlyZero(Chosen->DamageBonusPct) || !FMath::IsNearlyZero(Chosen->RegenBonusPct))
		{
			BonusInfo = FString::Printf(TEXT(" | урон %+.0f%%, реген %+.0f%%"), Chosen->DamageBonusPct, Chosen->RegenBonusPct);
		}

		const FString Card = FString::Printf(
			TEXT("[Раздел %d/%d: %s | %d/%d] %s%s: %s%s | %s"),
			CurrentCraftCategoryIndex + 1,
			FHoeCraftLibrary::CategoryCount,
			FHoeCraftLibrary::GetCategoryName(Cat),
			CurrentCraftRecipeIndex + 1,
			RecipesInCat.Num(),
			*FHoeCraftLibrary::GetFullName(*Chosen),
			*SlotInfo,
			*HoeItemText::FormatCost(*Chosen),
			*BonusInfo,
			*Chosen->MasterNote);

		PushLocalHudToast(166, 6.0f, Chosen->bImplant ? FColor::Cyan : FColor::Yellow, Card);
	}
}

void AHoeCharacter::ServerSelectCraftRecipe_Implementation(FName NewRecipeId)
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerSelectCraftRecipe")))
	{
		return;
	}

	if (Inventory)
	{
		Inventory->SetSelectedRecipeId(NewRecipeId);
	}
}

void AHoeCharacter::OnDebugSpawnBench(const FInputActionValue& Value)
{
	// Спринт 12: быстрый полевой верстак (E — крафт выбранного Z/R чертежа).
	SpawnDebugActorOrServer(AHoeCraftingBench::StaticClass(), 240.0f, false);
}

void AHoeCharacter::ClientNotifyCraftMessage_Implementation(const FString& Message, FColor Color)
{
	PushLocalHudToast(155, 3.5f, Color, Message);
}

void AHoeCharacter::GuildCreate(const FString& GuildTitle)
{
	if (IsLocallyControlled())
	{
		ServerGuildCreate(GuildTitle);
	}
}

void AHoeCharacter::ServerGuildCreate_Implementation(const FString& GuildTitle)
{
	FString Reply = TEXT("Реестр цехов недоступен");
	AHoeRegionEconomyManager* Registry = AHoeRegionEconomyManager::GetOrSpawn(GetWorld());
	const bool bCreated = Registry && Registry->TryFoundGuild(this, GuildTitle, Reply);
	ClientNotifyEconomyMessage(Reply, bCreated ? FColor::Green : FColor::Orange);
}

void AHoeCharacter::ClientNotifyEconomyMessage_Implementation(const FString& Message, FColor Color)
{
	PushLocalHudToast(170, 5.0f, Color, Message);
}

void AHoeCharacter::ClientPushHudToast_Implementation(int32 Key, float DurationSeconds, FColor Color, const FString& Message)
{
	PushLocalHudToast(Key, DurationSeconds, Color, Message);
}

void AHoeCharacter::NotifyActorToast(AActor* TargetActor, int32 Key, float DurationSeconds, FColor Color, const FString& Message)
{
	AHoeCharacter* HoeChar = Cast<AHoeCharacter>(TargetActor);
	if (!HoeChar || Message.IsEmpty())
	{
		return;
	}

	if (HoeChar->IsLocallyControlled())
	{
		HoeChar->PushLocalHudToast(Key, DurationSeconds, Color, Message);
	}
	else if (HoeChar->HasAuthority())
	{
		HoeChar->ClientPushHudToast(Key, DurationSeconds, Color, Message);
	}
}

void AHoeCharacter::PushLocalHudToast(int32 Key, float DurationSeconds, FColor Color, const FString& Message)
{
	if (!IsLocallyControlled() || Message.IsEmpty())
	{
		return;
	}

	const double ExpireAt = FPlatformTime::Seconds() + FMath::Max(0.5f, DurationSeconds);
	const FLinearColor LinearCol(Color);

	for (FHoeHudToast& Existing : LocalHudToasts)
	{
		if (Existing.Key == Key)
		{
			Existing.Text = Message;
			Existing.Color = LinearCol;
			Existing.ExpireRealTime = ExpireAt;
			return;
		}
	}

	FHoeHudToast NewToast;
	NewToast.Key = Key;
	NewToast.Text = Message;
	NewToast.Color = LinearCol;
	NewToast.ExpireRealTime = ExpireAt;
	LocalHudToasts.Insert(NewToast, 0);

	if (LocalHudToasts.Num() > 6)
	{
		LocalHudToasts.SetNum(6);
	}
}

void AHoeCharacter::PushLocalPlayerToast(const UWorld* World, int32 Key, float DurationSeconds, FColor Color, const FString& Message)
{
	const APlayerController* PC = World && GEngine ? GEngine->GetFirstLocalPlayerController(World) : nullptr;
	if (AHoeCharacter* LocalCharacter = PC ? Cast<AHoeCharacter>(PC->GetPawn()) : nullptr)
	{
		LocalCharacter->PushLocalHudToast(Key, DurationSeconds, Color, Message);
	}
}

void AHoeCharacter::GatherActiveHudToasts(TArray<FHoeHudToast>& OutToasts)
{
	const double Now = FPlatformTime::Seconds();
	for (int32 i = LocalHudToasts.Num() - 1; i >= 0; --i)
	{
		if (Now >= LocalHudToasts[i].ExpireRealTime)
		{
			LocalHudToasts.RemoveAt(i);
		}
	}
	OutToasts = LocalHudToasts;
}

void AHoeCharacter::OnDebugSpawnEconomyHub(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerDebugSpawnEconomyHub_Implementation();
	}
	else
	{
		ServerDebugSpawnEconomyHub();
	}
}

void AHoeCharacter::ServerDebugSpawnEconomyHub_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDebugSpawnEconomyHub")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	AHoeRegionEconomyManager::GetOrSpawn(World);

	const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
	const FVector Right = GetActorRightVector().GetSafeNormal2D();
	const FRotator FacePlayer = (-Forward).Rotation();

	auto SpawnKioskAt = [this, World, FacePlayer](TSubclassOf<AActor> KioskClass, const FVector& DesiredXY, float HeightOffsetCm)
	{
		FVector Pos = DesiredXY;
		FHitResult GroundHit;
		FCollisionQueryParams QueryParams(TEXT("HoeEconGround"), false, this);
		if (World->LineTraceSingleByChannel(
				GroundHit,
				Pos + FVector(0.0f, 0.0f, 300.0f),
				Pos - FVector(0.0f, 0.0f, 1200.0f),
				ECC_WorldStatic,
				QueryParams))
		{
			Pos.Z = GroundHit.ImpactPoint.Z + HeightOffsetCm;
		}
		else
		{
			Pos.Z = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + HeightOffsetCm;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		World->SpawnActor<AActor>(KioskClass, Pos, FacePlayer, Params);
	};

	const FVector BaseCenter = GetActorLocation() + Forward * 280.0f;
	// Шаг 3.4 м между стойками (> радиуса E 3.0 м — нет случайного перехвата соседнего киоска).
	SpawnKioskAt(AHoeGuildChest::StaticClass(), BaseCenter - Right * 340.0f, 45.0f);
	SpawnKioskAt(AHoeAuctionKiosk::StaticClass(), BaseCenter, 48.0f);
	SpawnKioskAt(AHoeTelegraphPost::StaticClass(), BaseCenter + Right * 340.0f, 48.0f);

	ClientNotifyEconomyMessage(
		TEXT("Рядом поставлены сундук цеха, аукцион и почта-телеграф"),
		FColor::Cyan);
}

void AHoeCharacter::OnToggleEconomyMode(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerToggleEconomyMode_Implementation();
	}
	else
	{
		ServerToggleEconomyMode();
	}
}

void AHoeCharacter::ServerToggleEconomyMode_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerToggleEconomyMode")))
	{
		return;
	}

	if (!Economy)
	{
		return;
	}

	Economy->ToggleOpMode();
	const EHoeEconomyOpMode Mode = Economy->GetOpMode();

	if (Mode == EHoeEconomyOpMode::Contribute)
	{
		FName ItemId = NAME_None;
		int32 Count = 0;
		FString ItemName;
		int32 EstPrice = 0;
		if (Economy->PickContributableItem(Inventory, ItemId, Count, ItemName, EstPrice))
		{
			ClientNotifyEconomyMessage(
				FString::Printf(TEXT("Режим [H]: %s — к передаче выбран «%s» ×%d (оценка ~%d колёс)"),
					UHoeSocialEconomyComponent::GetOpModeLabel(Mode), *ItemName, Count, EstPrice),
				FColor::Yellow);
		}
		else
		{
			ClientNotifyEconomyMessage(
				FString::Printf(TEXT("Режим [H]: %s — в сумке пока нет свободных предметов/сырья (нажми C или скрафть предмет)"),
					UHoeSocialEconomyComponent::GetOpModeLabel(Mode)),
				FColor::Yellow);
		}
	}
	else
	{
		ClientNotifyEconomyMessage(
			FString::Printf(TEXT("Режим [H]: %s — E у стоек: купить лот / забрать со склада цеха / получить почту"),
				UHoeSocialEconomyComponent::GetOpModeLabel(Mode)),
			FColor::Cyan);
	}
}

void AHoeCharacter::OnCycleEconomySlot(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerCycleEconomySlot_Implementation();
	}
	else
	{
		ServerCycleEconomySlot();
	}
}

void AHoeCharacter::ServerCycleEconomySlot_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerCycleEconomySlot")))
	{
		return;
	}

	if (!Economy)
	{
		return;
	}

	AHoeRegionEconomyManager* Manager = AHoeRegionEconomyManager::GetOrSpawn(GetWorld());
	Economy->SetSelectedIndex(Economy->GetSelectedIndex() + 1);

	if (Manager)
	{
		ClientNotifyEconomyMessage(Manager->BuildShowcaseSummaryFor(Economy), FColor::Yellow);
	}
}

void AHoeCharacter::OnTriggerManifestation(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerTriggerManifestation_Implementation();
	}
	else
	{
		ServerTriggerManifestation();
	}
}

void AHoeCharacter::ServerTriggerManifestation_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerTriggerManifestation")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
		UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()));
	if (!Director)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		Director = World->SpawnActor<AHoeWeatherDirector>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}

	if (Director)
	{
		Director->SpawnNextManifestation(this, true);
	}
}

void AHoeCharacter::OnDebugSpawnSurveyBeacon(const FInputActionValue& Value)
{
    if(AHOERailWagonPrototype::FindPassengerVehicle(this))return;
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)){NarrowRailAux(2);return;}
	if (HasAuthority())
	{
		ServerDebugSpawnSurveyBeacon_Implementation();
	}
	else
	{
		ServerDebugSpawnSurveyBeacon();
	}
}

void AHoeCharacter::ServerDebugSpawnSurveyBeacon_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDebugSpawnSurveyBeacon")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
	FVector SpawnLoc = GetActorLocation() + Forward * 270.0f;
	const FRotator FacePlayer = (-Forward).Rotation();

	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeBeaconGround"), false, this);
	if (World->LineTraceSingleByChannel(
			GroundHit,
			SpawnLoc + FVector(0.0f, 0.0f, 300.0f),
			SpawnLoc - FVector(0.0f, 0.0f, 1200.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		SpawnLoc.Z = GroundHit.ImpactPoint.Z;
	}
	else
	{
		SpawnLoc.Z = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	if (AHoeSurveyBeacon* Beacon = World->SpawnActor<AHoeSurveyBeacon>(SpawnLoc, FacePlayer, Params))
	{
		Beacon->ConfigureLandmark(
			TEXT("ShardWoods"),
			TEXT("Полевая веха памяти металла"),
			TEXT("Латунный сердечник хранит тёплый след прошедшего отряда и низкий звон Шва"),
			true);

		NotifyActorToast(
			this,
			176,
			3.5f,
			FColor::Cyan,
			TEXT("Установлена полевая межевая веха [E — промер Чутьём для Explore-контрактов]"));
	}
}

void AHoeCharacter::OnDeploySliceShowcase(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerDeploySliceShowcase_Implementation();
	}
	else
	{
		ServerDeploySliceShowcase();
	}
}

void AHoeCharacter::ServerDeploySliceShowcase_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerDeploySliceShowcase")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Спринт 25: на постоянной карте «Бор-Пассаж» полигон уже расставлен — не дублируем актёров.
	if (UHoeLevelBootstrapSubsystem::IsAuthoredMap(World) && UGameplayStatics::GetActorOfClass(World, AHoeCraftingBench::StaticClass()))
	{
		NotifyActorToast(this, 180, 4.0f, FColor::Silver, TEXT("[БОР-ПАССАЖ] Полигон уже стоит на карте — повторный спавн пропущен"));
		return;
	}

	// 1) Региональный менеджер экономики, контроллер 9 биомов и режиссёр погоды.
	AHoeRegionEconomyManager::GetOrSpawn(World);
	AHoeBiomeManager::GetOrSpawn(World);
	if (!UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()))
	{
		FActorSpawnParameters DirParams;
		DirParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		DirParams.ObjectFlags |= RF_Transient;
		World->SpawnActor<AHoeWeatherDirector>(FVector::ZeroVector, FRotator::ZeroRotator, DirParams);
	}

	// 2) Станция «Бор-Пассаж» + 3-вагонный «Вечный Состав» + Аукцион/Цех/Почта + 3 вехи подзон кольца.
	if (!UGameplayStatics::GetActorOfClass(World, AHoeStationHub::StaticClass()))
	{
		ServerDebugSpawnStation_Implementation();
	}

	// 3) Пристанционная ремесленная площадка (слева) и боевой дозор с интерактивами (справа).
	const FVector Forward = GetActorForwardVector().GetSafeNormal2D();
	const FVector Right = GetActorRightVector().GetSafeNormal2D();
	const FRotator FacePlayer = (-Forward).Rotation();

	auto SpawnGroundedAt = [this, World](TSubclassOf<AActor> ClassToSpawn, const FVector& DesiredXY, const FRotator& Rot, float HeightOffsetCm)
	{
		FVector Pos = DesiredXY;
		FHitResult GroundHit;
		FCollisionQueryParams QueryParams(TEXT("HoeShowcaseGround"), false, this);
		if (World->LineTraceSingleByChannel(
				GroundHit,
				Pos + FVector(0.0f, 0.0f, 350.0f),
				Pos - FVector(0.0f, 0.0f, 1200.0f),
				ECC_WorldStatic,
				QueryParams))
		{
			Pos.Z = GroundHit.ImpactPoint.Z + HeightOffsetCm;
		}
		else
		{
			Pos.Z = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + HeightOffsetCm;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		World->SpawnActor<AActor>(ClassToSpawn, Pos, Rot, Params);
	};

	const FVector Origin = GetActorLocation();
	// Ремесленный угол слева от игрока (вне колеи и перрона).
	SpawnGroundedAt(AHoeCraftingBench::StaticClass(), Origin - Right * 380.0f + Forward * 120.0f, FacePlayer, 0.0f);
	SpawnGroundedAt(AHoeResourceNode::StaticClass(), Origin - Right * 560.0f + Forward * 40.0f, FacePlayer, 30.0f);
	SpawnGroundedAt(AHoeResourceNode::StaticClass(), Origin - Right * 560.0f + Forward * 210.0f, FacePlayer, 30.0f);
	SpawnGroundedAt(AHoeResourceNodeVein::StaticClass(), Origin - Right * 720.0f + Forward * 40.0f, FacePlayer, 30.0f);
	SpawnGroundedAt(AHoeResourceNodeVein::StaticClass(), Origin - Right * 720.0f + Forward * 210.0f, FacePlayer, 30.0f);

	// Боевая поляна с паровой бочкой и вентилем справа от игрока.
	SpawnGroundedAt(AHoeSteamBarrel::StaticClass(), Origin + Right * 560.0f + Forward * 180.0f, FacePlayer, 45.0f);
	SpawnGroundedAt(AHoeSteamVent::StaticClass(), Origin + Right * 740.0f + Forward * 80.0f, FacePlayer, 0.0f);
	SpawnGroundedAt(AHoeWalkerEnemy::StaticClass(), Origin + Right * 660.0f + Forward * 340.0f, FacePlayer, 92.0f);
	SpawnGroundedAt(AHoeShieldbearerEnemy::StaticClass(), Origin + Right * 840.0f + Forward * 280.0f, FacePlayer, 92.0f);

	// Фаза F3 (спринты 20–24): молельня Синода, Стенд Летописца S1 «Пепел», паровой караван и дальний Разлом «Шва».
	UHoeSeasonSubsystem::EnsureSeasonDirectors(World);
	SpawnGroundedAt(AHoeSynodShrine::StaticClass(), Origin - Right * 380.0f - Forward * 220.0f, FacePlayer, 0.0f);
	SpawnGroundedAt(AHoeCampaignChronicleBoard::StaticClass(), Origin - Right * 220.0f + Forward * 220.0f, FacePlayer, 65.0f);
	SpawnGroundedAt(AHoeSupplyCaravan::StaticClass(), Origin + Right * 1080.0f - Forward * 280.0f, Forward.Rotation(), 0.0f);
	SpawnGroundedAt(AHoeSeamRiftZone::StaticClass(), Origin + Forward * 2800.0f + Right * 900.0f, FRotator::ZeroRotator, 0.0f);

	NotifyActorToast(
		this,
		180,
		6.0f,
		FColor::Green,
		TEXT("[ПОЛИГОН F3 РАЗВЁРНУТ] Станция + Состав (4 вагона с купе VWS) + Летописец S1 | Слева: Верстак + Молельня | Справа: Караван | Вдали: «Шов»!"));
}

void AHoeCharacter::OnExportG2Report(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerExportG2Report_Implementation();
	}
	else
	{
		ServerExportG2Report();
	}
}

void AHoeCharacter::ServerExportG2Report_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerExportG2Report")))
	{
		return;
	}

	if (Metrics)
	{
		Metrics->ExportSessionReportJson(TEXT("HotkeyPeriod"), true);
	}
}

void AHoeCharacter::OnFileBugMarker(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerFileBugMarker_Implementation();
	}
	else
	{
		ServerFileBugMarker();
	}
}

void AHoeCharacter::ServerFileBugMarker_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerFileBugMarker")))
	{
		return;
	}

	if (Metrics)
	{
		Metrics->FilePlaytestBugMarker();
	}
}

void AHoeCharacter::OnSavePersistenceSnapshot(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerSavePersistenceSnapshot_Implementation();
	}
	else
	{
		ServerSavePersistenceSnapshot();
	}
}

void AHoeCharacter::ServerSavePersistenceSnapshot_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerSavePersistenceSnapshot")))
	{
		return;
	}

	UWorld* World = GetWorld();
	UHoePersistenceSubsystem* Persist = World ? World->GetSubsystem<UHoePersistenceSubsystem>() : nullptr;
	if (!Persist)
	{
		return;
	}

	const bool bCharOk = Persist->SaveCharacterSnapshot(this, TEXT("HotkeySemicolon"));
	if (const AHoeRegionEconomyManager* RegionMgr = AHoeRegionEconomyManager::Find(World))
	{
		Persist->SaveRegionSnapshot(RegionMgr, TEXT("HotkeySemicolon"));
	}

	NotifyActorToast(
		this,
		191,
		4.8f,
		bCharOk ? FColor::Green : FColor::Orange,
		FString::Printf(
			TEXT("[PERSISTENCE %s] %s: колёсы %d · импл. %d/8 · Тлен %d/%d · контр. %d -> Saved/Persistence/"),
			bCharOk ? TEXT("✅ СОХРАНЕНО") : TEXT("ОШИБКА"),
			Economy ? *Economy->GetSlotSlug() : TEXT("Resonator"),
			Economy ? Economy->GetWheels() : 0,
			Inventory ? Inventory->GetEquippedImplantCount() : 0,
			Taint ? Taint->GetTaint() : 0,
			Taint ? Taint->GetMaxTaint() : 50,
			Economy ? Economy->GetCompletedContractsTotal() : 0));
}

void AHoeCharacter::OnWipePersistenceProfile(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerWipePersistenceProfile_Implementation();
	}
	else
	{
		ServerWipePersistenceProfile();
	}
}

void AHoeCharacter::ServerWipePersistenceProfile_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerWipePersistenceProfile")))
	{
		return;
	}

	const double NowSec = FPlatformTime::Seconds();
	const FString Slug = Economy ? Economy->GetSlotSlug() : TEXT("Resonator_1");

	if (NowSec - LastWipeArmRealTime > 5.0)
	{
		LastWipeArmRealTime = NowSec;
		NotifyActorToast(
			this,
			192,
			5.0f,
			FColor::Orange,
			FString::Printf(
				TEXT("[PERSISTENCE ⚠️] Повторно нажми ['] за 5 с для СБРОСА профиля %s (импланты, инвентарь, Тлен, реп, колёсы)"),
				*Slug));
		return;
	}

	LastWipeArmRealTime = -100.0;
	if (UWorld* World = GetWorld())
	{
		if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
		{
			Persist->WipeCharacterSnapshot(this);
			if (UHoeCombatSettings::Get().bStoryForNewcomers)
			{
				// Как новый персонаж: вещи выдаст Агра.
				const FHoeGearSnapshot Bare;
				Inventory->RestoreSnapshot(TArray<FHoeItemStack>(), TEXT("BrassRivets"), &Bare);
				Story->StartNew();
			}
		}
	}

	NotifyActorToast(
		this,
		192,
		5.0f,
		FColor::Yellow,
		FString::Printf(
			TEXT("[PERSISTENCE ♻️] Профиль %s очищен для нового прогона (колёсы %d · импл. 0/8 · Тлен 0)"),
			*Slug,
			Economy ? Economy->GetWheels() : 0));
}

namespace
{
	const TCHAR* DescribeBestiarySelection(int32 Index)
	{
		switch ((Index % 5 + 5) % 5)
		{
			case 0: return TEXT("1/5 Звонари [Класс I] — поют в Покое ([E] перо), смолкают в Тревоге");
			case 1: return TEXT("2/5 Олень-латунник [Класс II] — рога помнят удар в лоб (фланг [Ctrl] / толчок [G])");
			case 2: return TEXT("3/5 Борсуч-копатель [Класс II] — роет рудные норы раз в 14 с без убийства");
			case 3: return TEXT("4/5 Медведь-грибник [Класс II->III] — споры в ярости (+2 Тлена); пар/огонь гасят");
			default: return TEXT("5/5 Паломник-Эхо [Класс III] — нокдаун -> пощада [E] (Тлен -4) vs добивание (Тлен +2)");
		}
	}
}

void AHoeCharacter::OnCycleBestiarySpecies(const FInputActionValue& Value)
{
	SelectedBestiarySpeciesIndex = (SelectedBestiarySpeciesIndex + 1) % 5;
	PushLocalHudToast(
		193,
		4.5f,
		FColor::Cyan,
		FString::Printf(TEXT("[БЕСТИАРИЙ «]» -> «[» спавн] %s"), DescribeBestiarySelection(SelectedBestiarySpeciesIndex)));
}

void AHoeCharacter::OnSpawnBestiarySpecies(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerSpawnBestiarySpecies_Implementation(SelectedBestiarySpeciesIndex);
	}
	else
	{
		ServerSpawnBestiarySpecies(SelectedBestiarySpeciesIndex);
	}
}

void AHoeCharacter::ServerSpawnBestiarySpecies_Implementation(int32 SpeciesIndex)
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerSpawnBestiarySpecies")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const int32 SafeIndex = (SpeciesIndex % 5 + 5) % 5;
	TSubclassOf<AActor> ClassToSpawn = AHoeBellbirdPerch::StaticClass();
	float VerticalOffset = 0.0f;
	bool bFacePlayer = true;

	switch (SafeIndex)
	{
		case 0:
			ClassToSpawn = AHoeBellbirdPerch::StaticClass();
			VerticalOffset = 0.0f;
			bFacePlayer = false;
			break;
		case 1:
			ClassToSpawn = AHoeBrassStagEnemy::StaticClass();
			VerticalOffset = 94.0f;
			break;
		case 2:
			ClassToSpawn = AHoeBurrowerEnemy::StaticClass();
			VerticalOffset = 90.0f;
			break;
		case 3:
			ClassToSpawn = AHoeMycoBearEnemy::StaticClass();
			VerticalOffset = 96.0f;
			break;
		default:
			ClassToSpawn = AHoeEchoPilgrim::StaticClass();
			VerticalOffset = 92.0f;
			break;
	}

	FVector SpawnLoc = GetActorLocation() + GetActorForwardVector() * 320.0f;
	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeBestiaryFieldSpawn"), false, this);
	if (World->LineTraceSingleByChannel(
			GroundHit,
			SpawnLoc + FVector(0.0f, 0.0f, 400.0f),
			SpawnLoc - FVector(0.0f, 0.0f, 900.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		SpawnLoc.Z = GroundHit.ImpactPoint.Z + VerticalOffset;
	}
	else
	{
		SpawnLoc.Z = GetActorLocation().Z - 88.0f + VerticalOffset;
	}

	FRotator SpawnRot = GetActorRotation();
	if (bFacePlayer)
	{
		SpawnRot.Yaw += 180.0f;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	if (World->SpawnActor<AActor>(ClassToSpawn, SpawnLoc, SpawnRot, Params))
	{
		NotifyActorToast(
			this,
			193,
			4.5f,
			FColor::Green,
			FString::Printf(TEXT("[БЕСТИАРИЙ СПАВН] %s"), DescribeBestiarySelection(SafeIndex)));
	}
}

void AHoeCharacter::OnDebugSpawnBarricade(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerSpawnBarricade_Implementation();
	}
	else
	{
		ServerSpawnBarricade();
	}
}

void AHoeCharacter::ServerSpawnBarricade_Implementation()
{
	// Спринт 29 / F4.4: debug-RPC плейтеста — флаг AntiCheat.DebugRpcs + частота (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitDebugRpc(this, TEXT("ServerSpawnBarricade")))
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FVector SpawnLoc = GetActorLocation() + GetActorForwardVector() * 270.0f;
	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeBarricadeFieldSpawn"), false, this);
	if (World->LineTraceSingleByChannel(
			GroundHit,
			SpawnLoc + FVector(0.0f, 0.0f, 350.0f),
			SpawnLoc - FVector(0.0f, 0.0f, 800.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		SpawnLoc.Z = GroundHit.ImpactPoint.Z;
	}
	else
	{
		SpawnLoc.Z = GetActorLocation().Z - 88.0f;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	if (AHoeBreakableBarricade* Barricade = World->SpawnActor<AHoeBreakableBarricade>(SpawnLoc, GetActorRotation(), Params))
	{
		Barricade->SetContainsHiddenCache(true);
		NotifyActorToast(
			this,
			191,
			4.5f,
			FColor::Yellow,
			TEXT("[БАРРИКАДА «\\»] Смолёная переборка с тайником Жилы — ломай [ПКМ], толчком [G], паром [8] или зверем!"));
	}
}

void AHoeCharacter::ClientPlayTactileAndSound_Implementation(
	EHoeSoundCue Cue,
	EHoeTactileImpulse Impulse,
	FVector WorldLocation,
	bool bSpatial3D,
	float Intensity)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || !IsLocallyControlled())
	{
		return;
	}

	if (Cue != EHoeSoundCue::None)
	{
		if (UHoeAudioTactileSubsystem* AudioSub = World->GetSubsystem<UHoeAudioTactileSubsystem>())
		{
			AudioSub->PlayLocalCue(Cue, WorldLocation, bSpatial3D, Intensity);
		}
	}

	if (Impulse != EHoeTactileImpulse::None)
	{
		ApplyLocalTactileImpulse(Impulse, Intensity);
	}
}

void AHoeCharacter::ApplyLocalTactileImpulse(EHoeTactileImpulse Impulse, float Intensity)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || !IsLocallyControlled())
	{
		return;
	}

	const float Scale = UHoeCombatSettings::Get().TactileCameraScale;
	if (Scale <= 0.01f || Impulse == EHoeTactileImpulse::None)
	{
		return;
	}

	ActiveTactileImpulse = Impulse;
	TactileElapsedSec = 0.0f;
	TactileIntensity = FMath::Clamp(Intensity * Scale, 0.15f, 2.0f);

	switch (Impulse)
	{
		case EHoeTactileImpulse::ParrySpark:      TactileDurationSec = 0.22f; break;
		case EHoeTactileImpulse::HeavyStrike:     TactileDurationSec = 0.24f; break;
		case EHoeTactileImpulse::GuardBreak:      TactileDurationSec = 0.32f; break;
		case EHoeTactileImpulse::ResonanceTremor: TactileDurationSec = 0.52f; break;
		default:                                  TactileDurationSec = 0.20f; break;
	}

	World->GetTimerManager().SetTimer(
		TactileSpringTimerHandle,
		this,
		&AHoeCharacter::TickTactileCameraSpring,
		0.016f,
		true);
}

void AHoeCharacter::GetDesiredCameraBase(FVector& OutOffset, float& OutFov) const
{
    if (const auto* Rail=AHOERailVehiclePrototype::FindDriverVehicle(this))
    {
        OutOffset=Rail->GetDriverCameraOffset();OutFov=78.f;
    }
	else if (const AHoeDriverSeat* Seat = AHoeDriverSeat::FindUnder(this))
	{
		OutOffset = Seat->GetCameraOffset();
		OutFov = 78.0f;
	}
	else if (Mount)
	{
		OutOffset = FVector::ZeroVector;
		OutFov = 75.0f;
	}
	else if (bRifleAiming && Combat && Combat->GetWeaponClass() == EHoeWeaponClass::SteamRifle)
	{
		// Стрелковый зум ×2.2 от третьего лица (овер-плечо FOV 32°, без 1PP — docs/04 §1).
		OutOffset = FVector(45.0f, 52.0f, 36.0f);
		OutFov = 32.0f;
	}
	else
	{
		OutOffset = FVector(0.0f, 55.0f, 70.0f);
		OutFov = 70.0f;
	}
}

void AHoeCharacter::ApplyCameraAimState()
{
	FVector BaseOffset;
	float BaseFov = 70.0f;
	GetDesiredCameraBase(BaseOffset, BaseFov);

	if (CameraBoom)
	{
		CameraBoom->SocketOffset = BaseOffset;
	}
	if (FollowCamera)
	{
		FollowCamera->SetFieldOfView(BaseFov);
	}
	// Скорость верхом каждый кадр ведёт сам транспорт.
	if (UCharacterMovementComponent* Move = Mount ? nullptr : GetCharacterMovement())
	{
		Move->MaxWalkSpeed = (bRifleAiming ? 240.0f : (bSprinting ? SprintSpeed : WalkSpeed)) * (Inventory ? Inventory->GetMoveSpeedMultiplier() : 1.0f);
		// Высота прыжка растёт как квадрат скорости.
		Move->JumpZVelocity = GetDefault<AHoeCharacter>()->GetCharacterMovement()->JumpZVelocity * FMath::Sqrt(1.0f + (Inventory ? Inventory->GetJumpBonusPct() : 0.0f) * 0.01f);
	}
}

void AHoeCharacter::TickTactileCameraSpring()
{
	FVector BaseOffset;
	float BaseFov = 70.0f;
	GetDesiredCameraBase(BaseOffset, BaseFov);

	TactileElapsedSec += 0.016f;
	if (TactileElapsedSec >= TactileDurationSec || !CameraBoom || !FollowCamera)
	{
		if (CameraBoom) CameraBoom->SocketOffset = BaseOffset;
		if (FollowCamera)
		{
			FollowCamera->SetFieldOfView(BaseFov);
			FollowCamera->SetRelativeRotation(FRotator::ZeroRotator);
		}
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().ClearTimer(TactileSpringTimerHandle);
		}
		ActiveTactileImpulse = EHoeTactileImpulse::None;
		return;
	}

	const float Alpha = FMath::Clamp(TactileElapsedSec / FMath::Max(0.05f, TactileDurationSec), 0.0f, 1.0f);
	const float Decay = FMath::Square(1.0f - Alpha);
	const float K = TactileIntensity * Decay;

	FVector OffsetDelta = FVector::ZeroVector;
	float FovDelta = 0.0f;
	FRotator CamRotDelta = FRotator::ZeroRotator;

	switch (ActiveTactileImpulse)
	{
		case EHoeTactileImpulse::ParrySpark:
			// Контур «замах-миг»: упругое поджатие FOV и короткий звонкий крен клинка.
			FovDelta = -2.8f * K;
			OffsetDelta = FVector(6.0f * K, -3.5f * K, 2.5f * K);
			CamRotDelta.Roll = 1.6f * K * FMath::Cos(TactileElapsedSec * 52.0f);
			break;

		case EHoeTactileImpulse::HeavyStrike:
			FovDelta = -1.5f * K;
			OffsetDelta = FVector(12.0f * K, 0.0f, -3.0f * K);
			CamRotDelta.Pitch = -0.85f * K;
			break;

		case EHoeTactileImpulse::GuardBreak:
			FovDelta = 2.6f * K;
			OffsetDelta = FVector(-16.0f * K, 5.0f * K * FMath::Sin(TactileElapsedSec * 38.0f), -6.0f * K);
			CamRotDelta.Roll = -2.2f * K * FMath::Cos(TactileElapsedSec * 34.0f);
			break;

		case EHoeTactileImpulse::ResonanceTremor:
		default:
			OffsetDelta = FVector(
				0.0f,
				4.2f * K * FMath::Sin(TactileElapsedSec * 68.0f),
				4.8f * K * FMath::Cos(TactileElapsedSec * 82.0f));
			CamRotDelta.Roll = 0.9f * K * FMath::Sin(TactileElapsedSec * 46.0f);
			break;
	}

	CameraBoom->SocketOffset = BaseOffset + OffsetDelta;
	FollowCamera->SetFieldOfView(BaseFov + FovDelta);
	FollowCamera->SetRelativeRotation(CamRotDelta);
}

void AHoeCharacter::OnDebugSpawnZones(const FInputActionValue& Value)
{
    if(AHOERailWagonPrototype::FindPassengerVehicle(this))return;
    if(auto* Rail=AHOERailVehiclePrototype::FindDriverVehicle(this)){Rail->ToggleDriverView(this);return;}
	if (AHoeDriverSeat* Seat = AHoeDriverSeat::FindUnder(this))
	{
		Seat->ToggleView();
	}
}

void AHoeCharacter::OnDebugSpawnCliff(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeCliffArena::StaticClass(), 450.0f, false);
}

void AHoeCharacter::OnDebugSpawnFire(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeFireGrid::StaticClass(), 300.0f, false);
}

void AHoeCharacter::OnDebugSpawnBarrel(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeSteamBarrel::StaticClass(), 250.0f, false);
}

void AHoeCharacter::OnDebugSpawnVent(const FInputActionValue& Value)
{
	// Сеть (спринт 4): спавн уходит серверу и реплицируется всем клиентам.
	SpawnDebugActorOrServer(AHoeSteamVent::StaticClass(), 250.0f, false);
}

void AHoeCharacter::HandleHealthChanged(float Current, float Max)
{
	// Сеть: HP реплицируется с сервера; локальный игрок отключает/включает ввод сам.
	if (!IsLocallyControlled())
	{
		return;
	}

	APlayerController* PC = Cast<APlayerController>(Controller);
	if (!PC)
	{
		return;
	}

	if (Current <= 0.0f)
	{
		DisableInput(PC);
	}
	else if (Current >= Max - 1.0f)
	{
		EnableInput(PC);
	}
}

void AHoeCharacter::HandleDied()
{
	// Сеть: смерть и респавн — только на сервере (OnDied стреляет серверно).
	if (!HasAuthority())
	{
		return;
	}

    if(auto* Rail=AHOERailVehiclePrototype::FindDriverVehicle(this))
    {
        Rail->ForceDriverRelease(this);UHoeAntiCheatSubsystem::NotifyLegalTeleport(this,TEXT("NarrowRailDeath"));
    }
    if(auto* Wagon=AHOERailWagonPrototype::FindPassengerVehicle(this)){Wagon->ForcePassengerRelease(this);UHoeAntiCheatSubsystem::NotifyLegalTeleport(this,TEXT("RailPassengerDeath"));}
	if (Mount)
	{
		Mount->Release();
	}
	if (PvpTerritory)
	{
		AHoeCharacter* KillerPlayer = Health ? Cast<AHoeCharacter>(Health->GetLastAttackerPawn()) : nullptr;
		PvpTerritory->HandleOwnerDeathConsequences(GetActorLocation(), KillerPlayer);
	}

	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Резонатор погиб — респавн через 3 с"));
	Metrics->LogDeath(Stamina->GetCurrent());
	NotifyActorToast(this, 105, 3.0f, FColor::Red, TEXT("Погиб — респавн через 3 с"));

	GetWorldTimerManager().SetTimer(RespawnTimerHandle, this, &AHoeCharacter::Respawn, 3.0f, false);
}

void AHoeCharacter::Respawn()
{
	bRifleAiming = false;
	ApplyCameraAimState();
	Health->ResetHealth();
	Combat->ReleaseBlock();
	if (!Story->WakeAtAgra())
	{
		SetActorLocation(CachedSpawnLocation);
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(this, TEXT("Respawn"));
	}

	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		EnableInput(PC);
	}
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Респавн: HP %.0f/%.0f"), Health->GetCurrent(), Health->GetMax());
	NotifyActorToast(this, 105, 2.0f, FColor::Green, TEXT("Респавн"));
}

void AHoeCharacter::OnSprintStart(const FInputActionValue& Value)
{
    if(AHOERailVehiclePrototype::FindDriverVehicle(this)||AHOERailWagonPrototype::FindPassengerVehicle(this))return;
	bSprinting = true;
	ApplyCameraAimState();
	if (!HasAuthority())
	{
		ServerSetSprinting(true);
	}
}

void AHoeCharacter::OnSprintStop(const FInputActionValue& Value)
{
	bSprinting = false;
	ApplyCameraAimState();
	if (!HasAuthority())
	{
		ServerSetSprinting(false);
	}
}

void AHoeCharacter::ServerSetSprinting_Implementation(bool bNewSprinting)
{
	// Спринт 29 / F4.4: сервер знает о спринте — CMC сервера разрешает 600 см/с, а не режет до 420 (без резинки),
	// и порог анти-чита (MaxGroundSpeedCm = 600) совпадает с легальной скоростью.
	bSprinting = bNewSprinting;
	ApplyCameraAimState();
}

void AHoeCharacter::LaunchCharacter(FVector LaunchVelocity, bool bXYOverride, bool bZOverride)
{
	// Любой легальный импульс (рывок, толчок, крюк резонанс-инструмента, отбойник поезда) — окно повышенного порога.
	if (HasAuthority())
	{
		UHoeAntiCheatSubsystem::NotifyLegalLaunch(this, LaunchVelocity, bXYOverride);
	}
	Super::LaunchCharacter(LaunchVelocity, bXYOverride, bZOverride);
}

void AHoeCharacter::OnSpawnOrUseVwsPavilion(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerSpawnOrUseVwsPavilion_Implementation();
	}
	else
	{
		ServerSpawnOrUseVwsPavilion();
	}
}

void AHoeCharacter::ServerSpawnOrUseVwsPavilion_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerSpawnOrUseVwsPavilion")))
	{
		return;
	}

	UWorld* CharWorld = GetWorld();
	if (!CharWorld)
	{
		return;
	}

	// Если рядом (до 6.5 м) уже есть стойка личного купе — сразу используем её (отдых/сейф или вклад/стиль по [H]).
	for (TActorIterator<AHoeCompartmentRack> It(CharWorld); It; ++It)
	{
		AHoeCompartmentRack* ExistingRack = *It;
		if (ExistingRack && FVector::DistSquared(ExistingRack->GetActorLocation(), GetActorLocation()) <= FMath::Square(650.0))
		{
			ExistingRack->Interact(this);
			return;
		}
	}

	FVector SpawnLoc = GetActorLocation() + GetActorForwardVector() * 520.0f;
	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeVwsPavilionSpawn"), false, this);
	if (CharWorld->LineTraceSingleByChannel(
			GroundHit,
			SpawnLoc + FVector(0.0f, 0.0f, 500.0f),
			SpawnLoc - FVector(0.0f, 0.0f, 1000.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		SpawnLoc.Z = GroundHit.ImpactPoint.Z;
	}
	else
	{
		SpawnLoc.Z = GetActorLocation().Z - 88.0f;
	}

	FRotator SpawnRot = GetActorRotation();
	SpawnRot.Yaw += 90.0f;

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SpawnParams.ObjectFlags |= RF_Transient;

	if (CharWorld->SpawnActor<AHoeVwsPavilion>(SpawnLoc, SpawnRot, SpawnParams))
	{
		NotifyActorToast(
			this,
			253,
			5.5f,
			FColor::Cyan,
			TEXT("[VWS ПАВИЛЬОН РАЗВЁРНУТ] Впереди: Личное купе (отдых/сейф/4 трофея) и Цеховая платформа ([E] действие · [H] вклад/апгрейд)!"));
	}
}

void AHoeCharacter::OnSeasonCampaignSupply(const FInputActionValue& Value)
{
	if (HasAuthority())
	{
		ServerSeasonCampaignSupply_Implementation();
	}
	else
	{
		ServerSeasonCampaignSupply();
	}
}

void AHoeCharacter::ServerSeasonCampaignSupply_Implementation()
{
	// Спринт 29 / F4.4: частота UI-RPC на игрока (docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitRpc(this, EHoeAcRpcChannel::Ui, TEXT("ServerSeasonCampaignSupply")))
	{
		return;
	}

	UWorld* CharWorld = GetWorld();
	if (!CharWorld)
	{
		return;
	}

	// Спринт 28 / F4.3: вне контент-волны [Enter] отвечает «межсезонье» и не ставит стенд.
	if (!UHoeSeasonSubsystem::IsSeasonActive())
	{
		NotifyActorToast(this, 255, 5.0f, FColor::Silver, UHoeSeasonSubsystem::GetOffSeasonMessage());
		return;
	}

	bool bHasNearbyBoard = false;
	for (TActorIterator<AHoeCampaignChronicleBoard> It(CharWorld); It; ++It)
	{
		const AHoeCampaignChronicleBoard* Board = *It;
		if (Board && FVector::DistSquared(Board->GetActorLocation(), GetActorLocation()) <= FMath::Square(1400.0))
		{
			bHasNearbyBoard = true;
			break;
		}
	}

	if (!bHasNearbyBoard)
	{
		FVector BoardLoc = GetActorLocation() + GetActorForwardVector() * 280.0f + GetActorRightVector() * 110.0f;
		FHitResult GroundHit;
		FCollisionQueryParams QueryParams(TEXT("HoeChronicleSpawn"), false, this);
		if (CharWorld->LineTraceSingleByChannel(
				GroundHit,
				BoardLoc + FVector(0.0f, 0.0f, 400.0f),
				BoardLoc - FVector(0.0f, 0.0f, 900.0f),
				ECC_WorldStatic,
				QueryParams))
		{
			BoardLoc.Z = GroundHit.ImpactPoint.Z + 65.0f;
		}
		FRotator BoardRot = GetActorRotation();
		BoardRot.Yaw += 180.0f;
		FActorSpawnParameters BoardParams;
		BoardParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		BoardParams.ObjectFlags |= RF_Transient;
		CharWorld->SpawnActor<AHoeCampaignChronicleBoard>(BoardLoc, BoardRot, BoardParams);
	}

	FString DispatchMsg;
	FColor MsgColor = FColor::Cyan;
	UHoeSeasonSubsystem::SubmitDirectSupply(CharWorld, this, DispatchMsg, MsgColor);
	NotifyActorToast(this, 255, 6.2f, MsgColor, DispatchMsg);
}

