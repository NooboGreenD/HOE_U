#include "Train/HoeDriverSeat.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"
#include "HoeET20.h"

#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeDriver, Log, All);

namespace
{
	constexpr double NotchEverySeconds = 0.35;
	constexpr double WhistleEverySeconds = 2.0;
	/** Верх капсулы сидящего ниже: ноги прячутся под креслом и колонкой тормоза. */
	constexpr double DriverSeatDropCm = 10.0;
	/** Куда машинист встаёт, от кресла: середина пола кабины. */
	const FVector StandAt(-90.0, -110.0, 0.0);
}

AHoeDriverSeat::AHoeDriverSeat()
{
	InteractableTag = TEXT("DriverSeat");
	bReplicates = true;
	bAlwaysRelevant = true;
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AHoeDriverSeat::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeDriverSeat, Driver);
	DOREPLIFETIME(AHoeDriverSeat, TrainSegment);
}

void AHoeDriverSeat::AttachToEngine(AHoeTrainSegment& InTrain, AHoeTrainCar& Engine)
{
	TrainSegment = &InTrain;
	AttachToActor(&Engine, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	SetActorRelativeLocation(HoeET20::Active(&InTrain) ? FVector(214,27,1450) : FVector(-650.0f, 128.0f, AHoeTrainCar::CabFloorCm));
	AddTickPrerequisiteActor(&InTrain);
	AddTickPrerequisiteActor(&Engine);
}

AHoeDriverSeat* AHoeDriverSeat::FindUnder(const AActor* Character)
{
	AHoeDriverSeat* Seat = Character ? Cast<AHoeDriverSeat>(Character->GetAttachParentActor()) : nullptr;
	return Seat && Seat->Driver == Character ? Seat : nullptr;
}

float AHoeDriverSeat::GetCameraArm() const
{
	return bOutsideView ? (HoeET20::Active(TrainSegment) ? 5450.f : 1150.f) : 30.f;
}

FVector AHoeDriverSeat::GetCameraOffset() const
{
	if (!bOutsideView) return FVector(0,16,88);
	return HoeET20::Active(TrainSegment) ? FVector(0,2080,1810) : FVector(0,330,520);
}

bool AHoeDriverSeat::CanInteract(const APawn* Interactor) const
{
	if (!Super::CanInteract(Interactor) || !Interactor || !TrainSegment)
	{
		return false;
	}
	if (Driver)
	{
		return Driver == Interactor;
	}
	// Только изнутри кабины: сквозь борт сесть нельзя.
	const AActor* Engine = GetAttachParentActor();
	const FVector Local = Engine ? Engine->GetActorTransform().InverseTransformPosition(Interactor->GetActorLocation()) : FVector::ZeroVector;
	if (HoeET20::Active(TrainSegment))
	{
		return !Interactor->GetAttachParentActor() && Local.X > -18. && Local.X < 350. && FMath::Abs(Local.Y)<225.
			&& Local.Z > 1450. && Local.Z < 1710.;
	}
	return !Interactor->GetAttachParentActor() && Local.X > -960.0 && Local.X < -450.0 && FMath::Abs(Local.Y) < 190.0
		&& Local.Z > AHoeTrainCar::CabFloorCm && Local.Z < AHoeTrainCar::CabFloorCm + 260.0;
}

void AHoeDriverSeat::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	ACharacter* Char = HasAuthority() ? Cast<ACharacter>(Interactor) : nullptr;
	if (!Char || !CanInteract(Char))
	{
		return;
	}
	if (Driver)
	{
		// Встаёт в своём тике, после паровоза: иначе в долгом кадре кабина успевает уйти из-под ног.
		bLeaving = true;
		return;
	}
	bLeaving = false;
	Driver = Char;
	SetOwner(Char);
	TrainSegment->SetDriven(true);
	Seat(Char);
	UE_LOG(LogHoeDriver, Log, TEXT("[HOE] Машинист сел: %s"), *GetNameSafe(Char));
	AHoeCharacter::NotifyActorToast(Char, 166, 6.0f, FColor::Yellow, TEXT("Вы за регулятором Вечного Состава"));
}

void AHoeDriverSeat::Release()
{
	ACharacter* Old = Driver;
	Driver = nullptr;
	SetOwner(nullptr);
	if (TrainSegment)
	{
		TrainSegment->SetDriven(false);
	}
	if (IsValid(Old))
	{
		Unseat(Old);
	}
	ForceNetUpdate();
	UE_LOG(LogHoeDriver, Log, TEXT("[HOE] Машинист встал: %s"), *GetNameSafe(Old));
}

void AHoeDriverSeat::OnRep_Driver(ACharacter* Old)
{
	if (Old && Old != Driver)
	{
		Unseat(Old);
	}
	if (Driver)
	{
		Seat(Driver);
	}
}

void AHoeDriverSeat::Seat(ACharacter* Char)
{
	// Движение персонажа выключено на обеих сторонах, его везёт паровоз (как в AHoePulseSled).
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
		Move->AddTickPrerequisiteActor(this);
		Move->StopMovementImmediately();
		Move->DisableMovement();
		Move->SetComponentTickEnabled(false);
		Move->NetworkSmoothingMode = ENetworkSmoothingMode::Disabled;
	}
	Char->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Char->bUseControllerRotationYaw = false;
	if (HasAuthority())
	{
		const double Half = Char->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Char->AttachToActor(this, FAttachmentTransformRules::KeepWorldTransform);
		Char->SetActorRelativeLocation(FVector(0.0, 0.0, Half - DriverSeatDropCm));
		Char->SetActorRelativeRotation(FRotator::ZeroRotator);
	}
	ShownYaw = GetActorRotation().Yaw;
	bOutsideView = false;
	if (APlayerController* Player = Cast<APlayerController>(Char->GetController()); Player && Player->IsLocalController())
	{
		Player->SetControlRotation(FRotator(-4.0, ShownYaw, 0.0));
	}
	if (AHoeCharacter* Hero = Cast<AHoeCharacter>(Char))
	{
		Hero->ApplyDriverView(this);
	}
}

void AHoeDriverSeat::Unseat(ACharacter* Char)
{
	if (HasAuthority())
	{
		Char->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		// Погибшего или перенесённого игрока возвращать в кабину не надо.
		const UHoeHealthComponent* Health = Char->FindComponentByClass<UHoeHealthComponent>();
		if ((!Health || Health->IsAlive()) && FVector::Dist(Char->GetActorLocation(), GetActorLocation()) < 500.0)
		{
			const double Half = Char->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			Char->SetActorLocationAndRotation(GetActorTransform().TransformPosition(StandAt + FVector(0.0, 0.0, Half + 2.0)),
				FRotator(0.0, GetActorRotation().Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		}
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("DriverSeat"));
	}
	Char->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Char->bUseControllerRotationYaw = GetDefault<ACharacter>(Char->GetClass())->bUseControllerRotationYaw;
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
		Move->NetworkSmoothingMode = GetDefault<UCharacterMovementComponent>(Move->GetClass())->NetworkSmoothingMode;
		Move->PendingLaunchVelocity = FVector::ZeroVector;
		Move->SetComponentTickEnabled(true);
		// Сразу на пол: в падении кабина на ходу ушла бы из-под ног.
		Move->SetMovementMode(MOVE_Walking);
	}
	if (AHoeCharacter* Hero = Cast<AHoeCharacter>(Char))
	{
		Hero->ApplyDriverView(nullptr);
	}
}

void AHoeDriverSeat::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (HasAuthority() && Driver)
	{
		const UHoeHealthComponent* Health = IsValid(Driver) ? Driver->FindComponentByClass<UHoeHealthComponent>() : nullptr;
		if (!IsValid(Driver) || (Health && !Health->IsAlive()) || Driver->GetAttachParentActor() != this || bLeaving)
		{
			Release();
			return;
		}
	}
	// Взгляд поворачивает вместе с паровозом.
	const double Yaw = GetActorRotation().Yaw;
	APlayerController* Player = Driver ? Cast<APlayerController>(Driver->GetController()) : nullptr;
	if (Player && Player->IsLocalController())
	{
		Player->SetControlRotation(Player->GetControlRotation() + FRotator(0.0, FMath::FindDeltaAngleDegrees(ShownYaw, Yaw), 0.0));
	}
	ShownYaw = Yaw;
}

void AHoeDriverSeat::HandleRegulatorInput(float Axis)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (FMath::Abs(Axis) > 0.5f && Now >= NextNotchTime)
	{
		NextNotchTime = Now + NotchEverySeconds;
		ServerMoveRegulator(Axis > 0.0f ? 1 : -1);
	}
}

void AHoeDriverSeat::HandleWhistleInput()
{
	ServerWhistle();
}

void AHoeDriverSeat::ToggleView()
{
	bOutsideView = !bOutsideView;
	if (AHoeCharacter* Hero = Cast<AHoeCharacter>(Driver))
	{
		Hero->ApplyDriverView(this);
	}
}

void AHoeDriverSeat::ServerMoveRegulator_Implementation(int32 Notches)
{
	if (Driver && TrainSegment)
	{
		TrainSegment->MoveRegulator(FMath::Clamp(Notches, -1, 1));
	}
}

void AHoeDriverSeat::ServerWhistle_Implementation()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Driver && Now >= NextWhistleTime)
	{
		NextWhistleTime = Now + WhistleEverySeconds;
		if (HoeET20::Active(TrainSegment))
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 1.f);
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::TrainDepart, GetActorLocation(), 1.1f);
	}
}

void AHoeDriverSeat::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (HasAuthority() && IsValid(Driver) && EndPlayReason == EEndPlayReason::Destroyed)
	{
		Release();
	}
	Super::EndPlay(EndPlayReason);
}
