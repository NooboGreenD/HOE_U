#include "Zone/HoeLoadClientSubsystem.h"

#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeLoadClient, Log, All);

namespace HoeLoadClientDetail
{
	constexpr float MinLegSeconds = 3.0f;
	constexpr float MaxLegSeconds = 7.0f;
	constexpr float MinJumpGapSeconds = 8.0f;
	constexpr float MaxJumpGapSeconds = 20.0f;
	constexpr float JumpHoldSeconds = 0.2f;
}

bool UHoeLoadClientSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	if (!World || World->WorldType != EWorldType::Game)
	{
		return false;
	}
	return FParse::Param(FCommandLine::Get(), TEXT("HoeLoadClient"));
}

TStatId UHoeLoadClientSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UHoeLoadClientSubsystem, STATGROUP_Tickables);
}

void UHoeLoadClientSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	// Только сетевой клиент: на сервере/standalone автопилот не нужен (там свой рой ботов -HoeBots).
	if (InWorld.GetNetMode() != NM_Client)
	{
		bActive = false;
		return;
	}

	float CmdRadius = 0.0f;
	if (FParse::Value(FCommandLine::Get(), TEXT("HoeLoadRadius="), CmdRadius) && CmdRadius > 0.0f)
	{
		RadiusCm = FMath::Clamp(CmdRadius, 300.0f, 50000.0f);
	}
	int32 CmdIdle = -1;
	if (FParse::Value(FCommandLine::Get(), TEXT("HoeLoadIdlePct="), CmdIdle) && CmdIdle >= 0)
	{
		IdlePct = FMath::Clamp(CmdIdle, 0, 90);
	}

	// Разное зерно у каждого процесса: иначе сотни клиентов одной машины ходят строем.
	const uint32 Seed = (static_cast<uint32>(FPlatformProcess::GetCurrentProcessId()) * 2654435761u)
		^ static_cast<uint32>(FPlatformTime::Cycles());
	Rng.Initialize(static_cast<int32>(Seed & 0x7fffffff));

	bActive = true;
	bAnchorSet = false;
	bJumpHeld = false;
	LegEndsAt = 0.0;
	NextJumpAt = InWorld.GetTimeSeconds() + Rng.FRandRange(HoeLoadClientDetail::MinJumpGapSeconds, HoeLoadClientDetail::MaxJumpGapSeconds);
	UE_LOG(LogHoeLoadClient, Display, TEXT("[HOE LOAD] Клиент нагрузки: автопилот включён (радиус %.0f см, простой %d%%)"),
		RadiusCm, IdlePct);
}

void UHoeLoadClientSubsystem::PickNextLeg(const FVector& PawnLocation)
{
	const UWorld* World = GetWorld();
	const double Now = World ? World->GetTimeSeconds() : 0.0;
	LegEndsAt = Now + Rng.FRandRange(HoeLoadClientDetail::MinLegSeconds, HoeLoadClientDetail::MaxLegSeconds);

	const FVector ToAnchor = FVector(Anchor.X - PawnLocation.X, Anchor.Y - PawnLocation.Y, 0.0);
	if (ToAnchor.Size() > RadiusCm)
	{
		// Ушёл слишком далеко — возвращаемся к точке появления с небольшим разбросом.
		bIdleLeg = false;
		const FVector Back = ToAnchor.GetSafeNormal();
		LegDirection = Back.RotateAngleAxis(Rng.FRandRange(-25.0f, 25.0f), FVector::UpVector);
		return;
	}

	bIdleLeg = Rng.RandRange(0, 99) < IdlePct;
	const float Yaw = Rng.FRandRange(0.0f, 360.0f);
	LegDirection = FRotator(0.0f, Yaw, 0.0f).Vector();
}

void UHoeLoadClientSubsystem::Tick(float DeltaTime)
{
	if (!bActive)
	{
		return;
	}
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	APlayerController* PC = World->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn || !Pawn->IsLocallyControlled())
	{
		return;  // ещё не заспавнился / в процессе handoff
	}

	const FVector Location = Pawn->GetActorLocation();
	if (!bAnchorSet)
	{
		Anchor = Location;
		bAnchorSet = true;
		PickNextLeg(Location);
	}

	const double Now = World->GetTimeSeconds();
	if (Now >= LegEndsAt)
	{
		PickNextLeg(Location);
	}

	if (!bIdleLeg)
	{
		PC->SetControlRotation(LegDirection.Rotation());
		Pawn->AddMovementInput(LegDirection, 1.0f);
	}

	if (ACharacter* Character = Cast<ACharacter>(Pawn))
	{
		if (bJumpHeld && Now >= JumpReleaseAt)
		{
			Character->StopJumping();
			bJumpHeld = false;
		}
		else if (!bJumpHeld && Now >= NextJumpAt)
		{
			Character->Jump();
			bJumpHeld = true;
			JumpReleaseAt = Now + HoeLoadClientDetail::JumpHoldSeconds;
			NextJumpAt = Now + Rng.FRandRange(HoeLoadClientDetail::MinJumpGapSeconds, HoeLoadClientDetail::MaxJumpGapSeconds);
		}
	}
}
