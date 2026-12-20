#include "Zone/HoeZoneBot.h"
#include "Zone/HoeZoneSubsystem.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeZoneBot::AHoeZoneBot()
{
	PrimaryActorTick.bCanEverTick = true;

	// Сеть: движение считает сервер, клиентам реплицируется (нагрузка на канал — часть теста).
	bReplicates = true;
	SetReplicateMovement(true);

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetRelativeScale3D(FVector(0.4f, 0.4f, 0.8f));
	RootComponent = BodyMesh;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeZoneBot::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
}

void AHoeZoneBot::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority())
	{
		RegisterSelf();
	}
}

void AHoeZoneBot::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (HasAuthority())
	{
		UnregisterSelf();
	}

	Super::EndPlay(EndPlayReason);
}

void AHoeZoneBot::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Сервер-only: движение к игроку с боковым рысканьем (дёшево — 100 штук).
	if (!HasAuthority())
	{
		return;
	}

	const APawn* Target = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
	if (!Target)
	{
		return;
	}

	UWorld* World = GetWorld();
	const FVector ToTarget = Target->GetActorLocation() - GetActorLocation();
	if (FVector::DistSquared(ToTarget, FVector::ZeroVector) < FMath::Square(150.0f))
	{
		return; // дошёл — стоит (не толкается).
	}

	FVector Dir = FVector(ToTarget.X, ToTarget.Y, 0.0f).GetSafeNormal();
	const float Sway = FMath::Sin(World->GetTimeSeconds() * 2.0f + GetActorLocation().X * 0.01f) * 0.35f;
	const FVector Lateral = FVector::CrossProduct(Dir, FVector::UpVector) * Sway;

	const float Speed = UHoeCombatSettings::Get().BotSpeedCm;
	SetActorLocation(GetActorLocation() + (Dir + Lateral).GetSafeNormal() * Speed * DeltaSeconds);
}

void AHoeZoneBot::RegisterSelf()
{
	if (UHoeZoneSubsystem* Zones = GetWorld()->GetSubsystem<UHoeZoneSubsystem>())
	{
		Zones->RegisterBot(this);
	}
}

void AHoeZoneBot::UnregisterSelf()
{
	if (UHoeZoneSubsystem* Zones = GetWorld()->GetSubsystem<UHoeZoneSubsystem>())
	{
		Zones->UnregisterBot(this);
	}
}
