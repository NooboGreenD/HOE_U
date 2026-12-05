#include "Character/HoeCharacter.h"

#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeStaminaComponent.h"
#include "Enemy/HoeCrowdManager.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Enemy/HoePressurerEnemy.h"
#include "Enemy/HoeShieldbearerEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeCliffArena.h"
#include "Interaction/HoeFireGrid.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "Interaction/HoeSteamBarrel.h"
#include "Interaction/HoeSteamVent.h"
#include "Settings/HoeCombatSettings.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "InputAction.h"
#include "InputModifiers.h"
#include "InputMappingContext.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeCharacter, Log, All);

AHoeCharacter::AHoeCharacter()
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

	// Камера: 2.2 м плечо, смещение 0.4 м вправо (docs/04 §1).
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 220.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 40.0f, 30.0f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 12.0f;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->SetFieldOfView(70.0f);

	// Грейбокс-тело (фидбек плейтеста: «персонажа самого не видно»): капсула + нос-указатель.
	// Клетка 100 см: корпус 70x50x120 см на уровне -80..+40, нос спереди на высоте груди.
	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(GetCapsuleComponent());
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -20.0f));
	BodyMesh->SetRelativeScale3D(FVector(0.7f, 0.5f, 1.2f));

	NoseMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("NoseMesh"));
	NoseMesh->SetupAttachment(BodyMesh);
	NoseMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	NoseMesh->SetRelativeLocation(FVector(45.0f, 0.0f, 25.0f));
	NoseMesh->SetRelativeScale3D(FVector(0.18f, 0.18f, 0.18f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
		NoseMesh->SetStaticMesh(CubeMesh.Object);
	}

	Stamina = CreateDefaultSubobject<UHoeStaminaComponent>(TEXT("Stamina"));
	Combat = CreateDefaultSubobject<UHoeCombatComponent>(TEXT("Combat"));
	Health = CreateDefaultSubobject<UHoeHealthComponent>(TEXT("Health"));
	Metrics = CreateDefaultSubobject<UHoeMetricsLogger>(TEXT("Metrics"));
}

void AHoeCharacter::BeginPlay()
{
	Super::BeginPlay();

	CachedSpawnLocation = GetActorLocation();
	Health->OnDied.AddDynamic(this, &AHoeCharacter::HandleDied);

	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Резонатор готов: стамина %.0f/%.0f, HP %.0f/%.0f"), Stamina->GetCurrent(), Stamina->GetMax(), Health->GetCurrent(), Health->GetMax());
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

	// Интерактивное кольцо (docs/04 §1) и толчок (docs/10 §5).
	ProtoIMC->MapKey(IA_Interact, EKeys::E);
	ProtoIMC->MapKey(IA_Shove, EKeys::G);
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
	Input->BindAction(IA_DebugSpawnCliff, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnCliff);
	Input->BindAction(IA_DebugSpawnFire, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnFire);
	Input->BindAction(IA_DebugSpawnBarrel, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnBarrel);
	Input->BindAction(IA_DebugSpawnVent, ETriggerEvent::Started, this, &AHoeCharacter::OnDebugSpawnVent);

	Input->BindAction(IA_Jump, ETriggerEvent::Started, this, &ACharacter::Jump);
	Input->BindAction(IA_Jump, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
}

void AHoeCharacter::OnMoveForward(const FInputActionValue& Value)
{
	AddMovementInput(GetActorForwardVector(), Value.Get<float>());
}

void AHoeCharacter::OnMoveRight(const FInputActionValue& Value)
{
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
	Combat->TryLightAttack();
}

void AHoeCharacter::OnAttackHeavy(const FInputActionValue& Value)
{
	Combat->TryHeavyAttack();
}

void AHoeCharacter::OnBlockStart(const FInputActionValue& Value)
{
	Combat->PressBlock();
}

void AHoeCharacter::OnBlockStop(const FInputActionValue& Value)
{
	Combat->ReleaseBlock();
}

void AHoeCharacter::OnParry(const FInputActionValue& Value)
{
	Combat->TryParry();
}

void AHoeCharacter::OnDodge(const FInputActionValue& Value)
{
	Combat->TryDodge(GetLastMovementInputVector());
}

void AHoeCharacter::OnDebugSpawnDummy(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 200.0f;
	const FRotator Rotation = (-GetActorForwardVector()).Rotation(); // лицом к игроку
	AHoeDummyEnemy* Enemy = World->SpawnActor<AHoeDummyEnemy>(Location, Rotation, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн Dummy: %s"), *GetNameSafe(Enemy));
}

void AHoeCharacter::OnDebugSpawnWalker(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 200.0f;
	const FRotator Rotation = (-GetActorForwardVector()).Rotation();
	AHoeWalkerEnemy* Enemy = World->SpawnActor<AHoeWalkerEnemy>(Location, Rotation, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн Walker: %s"), *GetNameSafe(Enemy));
}

void AHoeCharacter::OnDebugSpawnPressurer(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 200.0f;
	AHoePressurerEnemy* Enemy = World->SpawnActor<AHoePressurerEnemy>(Location, (-GetActorForwardVector()).Rotation(), Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн Pressurer: %s"), *GetNameSafe(Enemy));
}

void AHoeCharacter::OnDebugSpawnShieldbearer(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 200.0f;
	AHoeShieldbearerEnemy* Enemy = World->SpawnActor<AHoeShieldbearerEnemy>(Location, (-GetActorForwardVector()).Rotation(), Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн Shieldbearer: %s"), *GetNameSafe(Enemy));
}

void AHoeCharacter::OnDebugSpawnCrowd(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 300.0f;
	AHoeCrowdManager* Crowd = World->SpawnActor<AHoeCrowdManager>(Location, FRotator::ZeroRotator, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн Crowd x%d: %s"), UHoeCombatSettings::Get().CrowdSize, *GetNameSafe(Crowd));
}

void AHoeCharacter::OnInteract(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Контекстное кольцо: ближайший интерактив в 3 м (диегетика без этикеток — docs/03 §9).
	const UHoeInteractableRegistry* Registry = World->GetSubsystem<UHoeInteractableRegistry>();
	AHoeInteractable* Target = Registry ? Registry->FindNearest(GetActorLocation(), 300.0f) : nullptr;
	if (Target && Target->CanInteract(this))
	{
		Target->Interact(this);
	}
	else
	{
		UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Интеракт: рядом нет интерактивов"));
	}
}

void AHoeCharacter::OnShove(const FInputActionValue& Value)
{
	Combat->TryShove(GetActorForwardVector());
}

void AHoeCharacter::OnDebugSpawnCliff(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	// Арена обрыва: платформа начинается в 50 см перед игроком.
	const FVector Location = GetActorLocation() + GetActorForwardVector() * 450.0f;
	World->SpawnActor<AHoeCliffArena>(Location, FRotator::ZeroRotator, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн арены обрыва — поставь Dummy (клавиша 1) на платформу и толкай (G)"));
}

void AHoeCharacter::OnDebugSpawnFire(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 300.0f;
	World->SpawnActor<AHoeFireGrid>(Location, FRotator::ZeroRotator, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн огня — отойди, распространение идёт само"));
}

void AHoeCharacter::OnDebugSpawnBarrel(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 250.0f;
	World->SpawnActor<AHoeSteamBarrel>(Location, FRotator::ZeroRotator, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн паровой бочки — ударь ЛКМ или E"));
}

void AHoeCharacter::OnDebugSpawnVent(const FInputActionValue& Value)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	const FVector Location = GetActorLocation() + GetActorForwardVector() * 250.0f;
	World->SpawnActor<AHoeSteamVent>(Location, FRotator::ZeroRotator, Params);
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Спавн пар-шлюза — открой (E), замани врага в пар"));
}

void AHoeCharacter::HandleDied()
{
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Резонатор погиб — респавн через 3 с"));
	Metrics->LogDeath(Stamina->GetCurrent());
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(105, 3.0f, FColor::Red, TEXT("Погиб — респавн через 3 с"));
	}

	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		DisableInput(PC);
	}
	GetWorldTimerManager().SetTimer(RespawnTimerHandle, this, &AHoeCharacter::Respawn, 3.0f, false);
}

void AHoeCharacter::Respawn()
{
	Health->ResetHealth();
	Combat->ReleaseBlock();
	SetActorLocation(CachedSpawnLocation);

	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		EnableInput(PC);
	}
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Респавн: HP %.0f/%.0f"), Health->GetCurrent(), Health->GetMax());
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(105, 2.0f, FColor::Green, TEXT("Респавн"));
	}
}

void AHoeCharacter::OnSprintStart(const FInputActionValue& Value)
{
	bSprinting = true;
	GetCharacterMovement()->MaxWalkSpeed = SprintSpeed;
}

void AHoeCharacter::OnSprintStop(const FInputActionValue& Value)
{
	bSprinting = false;
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
}
