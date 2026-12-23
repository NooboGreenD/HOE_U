#include "Interaction/HoeBench.h"
#include "Components/HoeHealthComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"

namespace
{
	constexpr double SeatDropCm = 10.0;
	constexpr double StandAheadCm = 72.0;
}

AHoeBench::AHoeBench()
{
	InteractableTag = TEXT("Bench");
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Sitters.SetNum(Places);
}

void AHoeBench::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeBench, Sitters);
}

AHoeBench* AHoeBench::FindUnder(const AActor* Character)
{
	AHoeBench* Bench = Character ? Cast<AHoeBench>(Character->GetAttachParentActor()) : nullptr;
	return Bench && Bench->Sitters.ContainsByPredicate([Character](const ACharacter* Char) { return Char == Character; }) ? Bench : nullptr;
}

FString AHoeBench::GetPromptText() const
{
	const APlayerController* Player = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (Player && FindUnder(Player->GetPawn())) return TEXT("Встать");
	if (ActorHasTag(TEXT("ET20Bow"))) return TEXT("Перископ — по ходу движения");
	if (ActorHasTag(TEXT("ET20Stern"))) return TEXT("Перископ — вдоль состава");
	return TEXT("Присесть");
}

bool AHoeBench::CanInteract(const APawn* Interactor) const
{
	if (!Super::CanInteract(Interactor) || !Interactor)
	{
		return false;
	}
	if (FindUnder(Interactor) == this)
	{
		return true;
	}
	// Со своего этажа, а не сквозь палубу.
	const double Up = Interactor->GetActorLocation().Z - GetActorLocation().Z;
	if (ActorHasTag(TEXT("SingleChair")))
	{
		return !Interactor->GetAttachParentActor() && Up > 20.0 && Up < 170.0 && !Sitters[Places / 2];
	}
	return !Interactor->GetAttachParentActor() && Up > 20.0 && Up < 170.0 && Sitters.ContainsByPredicate([](const ACharacter* Char) { return Char == nullptr; });
}

void AHoeBench::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	ACharacter* Char = HasAuthority() ? Cast<ACharacter>(Interactor) : nullptr;
	if (!Char || !CanInteract(Char))
	{
		return;
	}
	if (FindUnder(Char) == this)
	{
		Release(Sitters.IndexOfByPredicate([Char](const ACharacter* Other) { return Other == Char; }));
		return;
	}
	const FVector Local = GetActorTransform().InverseTransformPosition(Char->GetActorLocation());
	if (ActorHasTag(TEXT("SingleChair")))
	{
		SeatAt(*Char, Places / 2);
		return;
	}
	int32 Best = INDEX_NONE;
	for (int32 i = 0; i < Places; ++i)
	{
		if (!Sitters[i] && (Best == INDEX_NONE || FMath::Abs(Local.Y - PlaceAt(i).Y) < FMath::Abs(Local.Y - PlaceAt(Best).Y)))
		{
			Best = i;
		}
	}
	if (Best != INDEX_NONE)
	{
		SeatAt(*Char, Best);
	}
}

bool AHoeBench::SeatAt(ACharacter& Char, int32 Index)
{
	if (!Sitters.IsValidIndex(Index) || Sitters[Index])
	{
		return false;
	}
	Sitters[Index] = &Char;
	Seat(&Char, Index);
	ForceNetUpdate();
	return true;
}

void AHoeBench::Release(int32 Index)
{
	ACharacter* Char = Sitters[Index];
	Sitters[Index] = nullptr;
	if (IsValid(Char))
	{
		Unseat(Char, Index);
	}
	ForceNetUpdate();
}

void AHoeBench::OnRep_Sitters(const TArray<ACharacter*>& Old)
{
	for (int32 i = 0; i < Sitters.Num(); ++i)
	{
		ACharacter* Was = Old.IsValidIndex(i) ? Old[i] : nullptr;
		if (Was == Sitters[i])
		{
			continue;
		}
		if (IsValid(Was))
		{
			Unseat(Was, i);
		}
		if (Sitters[i])
		{
			Seat(Sitters[i], i);
		}
	}
}

void AHoeBench::Seat(ACharacter* Char, int32 Index)
{
	// Как у AHoeDriverSeat: движение выключено на обеих сторонах, сидящего везёт то, к чему прикреплена скамья.
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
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
		Char->SetActorRelativeLocation(PlaceAt(Index) + FVector(0.0, 0.0, Half - SeatDropCm));
		Char->SetActorRelativeRotation(FRotator::ZeroRotator);
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("Bench"));
	}
	if (ActorHasTag(TEXT("ET20Bow")) || ActorHasTag(TEXT("ET20Stern")))
	{
		if (APlayerController* PC=Cast<APlayerController>(Char->GetController()); PC && PC->IsLocalController())
		{
			if (!FindComponentByClass<UCameraComponent>())
			{
				const bool bFront=ActorHasTag(TEXT("ET20Bow"));
				UCameraComponent* Lens=NewObject<UCameraComponent>(this,NAME_None,RF_Transient);
				Lens->SetupAttachment(RootComponent);
				Lens->SetRelativeLocationAndRotation(FVector(83,bFront ? -230 : 235,626),FRotator(-9,bFront ? 0 : 177,0));
				Lens->SetFieldOfView(68.f);
				Lens->RegisterComponent();
			}
			PC->SetViewTarget(this);
		}
	}
}

void AHoeBench::Unseat(ACharacter* Char, int32 Index)
{
	if (APlayerController* PC=Cast<APlayerController>(Char->GetController()); PC && PC->GetViewTarget()==this)
		PC->SetViewTarget(Char);
	if (HasAuthority())
	{
		// Погибшего или перенесённого игрока к скамье не возвращаем.
		const bool bHere = Char->GetAttachParentActor() == this;
		const UHoeHealthComponent* Health = Char->FindComponentByClass<UHoeHealthComponent>();
		if (bHere)
		{
			Char->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		}
		if (bHere && (!Health || Health->IsAlive()))
		{
			const double Half = Char->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			FVector Exit = PlaceAt(Index) + FVector(StandAheadCm, 0.0, Half + 3.0);
			if (ActorHasTag(TEXT("RoomSeat")))
			{
				// Face the table while seated, then stand in the aisle. Never step into the tabletop.
				const double Sign = ActorHasTag(TEXT("TableSeat")) ? -1.0 : 1.0;
				const FCollisionShape Capsule = FCollisionShape::MakeCapsule(Char->GetCapsuleComponent()->GetScaledCapsuleRadius(), Half);
				FCollisionQueryParams Query(SCENE_QUERY_STAT(HoeSeatExit), false, Char);
				Query.AddIgnoredActor(this);
				Exit = PlaceAt(Index) + FVector(0, 0, Half + 3.0);
				for (const FVector& Offset : {FVector(90 * Sign,0,0), FVector(87 * Sign,72,0),
					FVector(87 * Sign,-72,0), FVector(0,94,0), FVector(0,-94,0)})
				{
					const FVector Goal = GetActorTransform().TransformPosition(Exit + Offset);
					if (!GetWorld()->OverlapBlockingTestByChannel(Goal, FQuat::Identity, ECC_Pawn, Capsule, Query)
						&& !GetWorld()->LineTraceTestByChannel(Char->GetActorLocation(), Goal, ECC_Pawn, Query)
						&& GetWorld()->LineTraceTestByChannel(Goal, Goal - FVector(0,0,Half+35), ECC_Pawn, Query))
					{
						Exit += Offset;
						break;
					}
				}
			}
			Char->SetActorLocationAndRotation(GetActorTransform().TransformPosition(Exit),
				FRotator(0.0, GetActorRotation().Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		}
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(Char, TEXT("Bench"));
	}
	Char->GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Char->bUseControllerRotationYaw = GetDefault<ACharacter>(Char->GetClass())->bUseControllerRotationYaw;
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
		Move->NetworkSmoothingMode = GetDefault<UCharacterMovementComponent>(Move->GetClass())->NetworkSmoothingMode;
		Move->PendingLaunchVelocity = FVector::ZeroVector;
		Move->SetComponentTickEnabled(true);
		Move->SetMovementMode(MOVE_Walking);
	}
}

void AHoeBench::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!HasAuthority())
	{
		return;
	}
	for (int32 i = 0; i < Sitters.Num(); ++i)
	{
		ACharacter* Char = Sitters[i];
		if (!Char)
		{
			continue;
		}
		const UHoeHealthComponent* Health = IsValid(Char) ? Char->FindComponentByClass<UHoeHealthComponent>() : nullptr;
		if (!IsValid(Char) || (Health && !Health->IsAlive()) || Char->GetAttachParentActor() != this)
		{
			Release(i);
		}
	}
}

void AHoeBench::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (HasAuthority() && EndPlayReason == EEndPlayReason::Destroyed)
	{
		for (int32 i = 0; i < Sitters.Num(); ++i)
		{
			if (IsValid(Sitters[i]))
			{
				Release(i);
			}
		}
	}
	Super::EndPlay(EndPlayReason);
}
