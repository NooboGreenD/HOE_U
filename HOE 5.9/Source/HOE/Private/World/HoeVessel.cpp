#include "World/HoeVessel.h"
#include "Interaction/HoeBench.h"
#include "Security/HoeAntiCheatSubsystem.h"

#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"

AHoeVessel::AHoeVessel()
{
	// Место считают обе стороны сами; репликация нужна только скамьям, которые к нему прикреплены.
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(false);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

UStaticMeshComponent* AHoeVessel::MakePart(const FName Name, const FVector& At, double Yaw)
{
	UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
	Part->SetupAttachment(RootComponent);
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetRelativeLocationAndRotation(At, FRotator(0.0, Yaw, 0.0));
	Part->SetCollisionProfileName(TEXT("BlockAll"));
	Part->SetCanEverAffectNavigation(false);
	return Part;
}

UStaticMesh* AHoeVessel::LoadKit(const FString& Name)
{
	const FString Path = FString::Printf(TEXT("/Game/HOE/Art/Kit/Meshes/SM_Kit_%s.SM_Kit_%s"), *Name, *Name);
	return LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
}

AHoeVessel* AHoeVessel::FindUnder(const AActor* Character)
{
	if (Character)
	{
		for (TActorIterator<AHoeVessel> It(Character->GetWorld()); It; ++It)
		{
			if (It->IsAboard(Character->GetActorLocation()))
			{
				return *It;
			}
		}
	}
	return nullptr;
}

TArray<ACharacter*> AHoeVessel::GetPlayers() const
{
	TArray<ACharacter*> Players;
	if (const AGameStateBase* GameState = GetWorld()->GetGameState())
	{
		for (const APlayerState* Player : GameState->PlayerArray)
		{
			if (ACharacter* Char = Player ? Cast<ACharacter>(Player->GetPawn()) : nullptr)
			{
				Players.Add(Char);
			}
		}
	}
	return Players;
}

void AHoeVessel::MoveTo(const FTransform& New, bool bCarry, float DeltaSeconds)
{
	const FTransform Old = GetActorTransform();
	const double Step = FVector::Dist(Old.GetLocation(), New.GetLocation());
	if (!New.Equals(Old, 0.001))
	{
		SetActorTransform(New, false, nullptr, ETeleportType::TeleportPhysics);
		if (bCarry)
		{
			Carry(Old, New);
		}
	}
	SpeedCm = bCarry && DeltaSeconds > UE_SMALL_NUMBER ? static_cast<float>(FMath::Min(Step / DeltaSeconds, 20000.0)) : 0.0f;
}

void AHoeVessel::Carry(const FTransform& Old, const FTransform& New)
{
	const double Turn = FMath::FindDeltaAngleDegrees(Old.Rotator().Yaw, New.Rotator().Yaw);
	for (ACharacter* Char : GetPlayers())
	{
		// Сидящего уже сдвинула скамья, стоящего и прыгающего переносит судно: без проверки столкновений, все едут вместе.
		const bool bSeated = Char->GetAttachParentActor() && Char->GetAttachParentActor()->GetAttachParentActor() == this;
		const FVector Local = Old.InverseTransformPosition(Char->GetActorLocation());
		const bool bStands = !Char->GetAttachParentActor() && Holds(Local);
		if (!bSeated && !bStands)
		{
			continue;
		}
		if (bStands)
		{
			Char->SetActorLocationAndRotation(New.TransformPosition(Local), Char->GetActorRotation() + FRotator(0.0, Turn, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
			if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
			{
				Move->Velocity = FRotator(0.0, Turn, 0.0).RotateVector(Move->Velocity);
				Move->SaveBaseLocation();       // иначе движок перенёс бы ещё раз
			}
		}
		if (APlayerController* Player = Cast<APlayerController>(Char->GetController()); Player && Player->IsLocalController())
		{
			Player->SetControlRotation(Player->GetControlRotation() + FRotator(0.0, Turn, 0.0));
		}
	}
}

void AHoeVessel::SpawnBench(const FVector& At, double Yaw)
{
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AHoeBench* Bench = GetWorld()->SpawnActor<AHoeBench>(GetActorLocation(), FRotator::ZeroRotator, Params))
	{
		Bench->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		Bench->SetActorRelativeLocation(At);
		Bench->SetActorRelativeRotation(FRotator(0.0, Yaw, 0.0));
	}
}

void AHoeVessel::Place(ACharacter& Char, const FVector& Feet, const TCHAR* Reason)
{
	if (AHoeBench* Bench = AHoeBench::FindUnder(&Char))
	{
		Bench->Interact(&Char);
	}
	if (UCharacterMovementComponent* Move = Char.GetCharacterMovement())
	{
		Move->StopMovementImmediately();
	}
	Char.SetActorLocation(Feet + FVector(0.0, 0.0, Char.GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 5.0), false, nullptr, ETeleportType::TeleportPhysics);
	UHoeAntiCheatSubsystem::NotifyLegalTeleport(&Char, Reason);
}
