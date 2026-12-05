#include "Character/HoeCharacter.h"

#include "Components/HoeCombatComponent.h"
#include "Components/HoeStaminaComponent.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputAction.h"
#include "InputModifiers.h"
#include "InputMappingContext.h"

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

	Stamina = CreateDefaultSubobject<UHoeStaminaComponent>(TEXT("Stamina"));
	Combat = CreateDefaultSubobject<UHoeCombatComponent>(TEXT("Combat"));
}

void AHoeCharacter::BeginPlay()
{
	Super::BeginPlay();
	UE_LOG(LogHoeCharacter, Log, TEXT("[HOE] Резонатор готов: стамина %.0f/%.0f"), Stamina->GetCurrent(), Stamina->GetMax());
}

void AHoeCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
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
			Subsystem->AddMappingContext(ProtoIMC, 0);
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

	// Спринт Shift, прыжок Space.
	ProtoIMC->MapKey(IA_Sprint, EKeys::LeftShift);
	ProtoIMC->MapKey(IA_Jump, EKeys::SpaceBar);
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
