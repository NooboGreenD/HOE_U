#include "Bestiary/HoeBurrowerEnemy.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Interaction/HoeResourceNode.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AHoeBurrowerEnemy::AHoeBurrowerEnemy()
{
	Tags.Add(TEXT("Burrower"));

	if (BodyMesh)
	{
		BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -24.0f));
		BodyMesh->SetRelativeScale3D(FVector(1.25f, 1.05f, 0.92f));
	}

	ClawsMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ClawsMesh"));
	ClawsMesh->SetupAttachment(GetCapsuleComponent());
	ClawsMesh->SetMobility(EComponentMobility::Movable);
	ClawsMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ClawsMesh->SetRelativeLocation(FVector(58.0f, 0.0f, -42.0f));
	ClawsMesh->SetRelativeScale3D(FVector(0.45f, 0.92f, 0.28f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		ClawsMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeBurrowerEnemy::BeginPlay()
{
	Super::BeginPlay();
	if (bHasSilhouette)
	{
		ClawsMesh->SetHiddenInGame(true);
	}

	if (HasAuthority())
	{
		if (Health)
		{
			Health->SetCustomMaxHealth(95.0f);
		}
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(
				BurrowDigTimerHandle,
				this,
				&AHoeBurrowerEnemy::ExcavateOreBurrowTick,
				14.0f,
				true,
				6.0f);
		}
	}

	FHoePaletteHelper::ApplySwatch(BodyMesh, EHoePaletteSwatch::Fieldstone);
	FHoePaletteHelper::ApplySwatch(ClawsMesh, EHoePaletteSwatch::RailSteel);
}

void AHoeBurrowerEnemy::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(BurrowDigTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeBurrowerEnemy::ExcavateOreBurrowTick()
{
	UWorld* World = GetWorld();
	if (!World || !HasAuthority() || !Health || !Health->IsAlive() || ExcavatedBurrowsCount >= 2)
	{
		return;
	}

	const float SideSign = (ExcavatedBurrowsCount % 2 == 0) ? 1.0f : -1.0f;
	FVector DigPos = GetActorLocation() + GetActorRightVector() * (145.0f * SideSign) + GetActorForwardVector() * 85.0f;

	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeBurrowGround"), false, this);
	if (World->LineTraceSingleByChannel(
			GroundHit,
			DigPos + FVector(0.0f, 0.0f, 200.0f),
			DigPos - FVector(0.0f, 0.0f, 600.0f),
			ECC_WorldStatic,
			QueryParams))
	{
		DigPos.Z = GroundHit.ImpactPoint.Z + 30.0f;
	}
	else
	{
		DigPos.Z = GetActorLocation().Z - 52.0f;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	if (World->SpawnActor<AHoeResourceNode>(DigPos, GetActorRotation(), Params))
	{
		++ExcavatedBurrowsCount;
		if (APawn* NearPlayer = FindNearestPlayerPawn())
		{
			if (FVector::DistSquared(NearPlayer->GetActorLocation(), GetActorLocation()) <= FMath::Square(1800.0f))
			{
				AHoeCharacter::NotifyActorToast(
					NearPlayer,
					197,
					4.2f,
					FColor::Yellow,
					TEXT("[Экология бора] Борсуч-копатель вскрыл выход мёртвой руды — можно собрать ноду [E / удар] без боя!"));
			}
		}
	}
}

void AHoeBurrowerEnemy::AttackCycle()
{
	// Борсуч защищает только свою тропу вблизи (< 190 см), если его не ранили.
	if (!bProvoked)
	{
		const APawn* Player = FindNearestPlayerPawn();
		if (!Player || FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) > 190.0f)
		{
			return;
		}
	}
	Super::AttackCycle();
}

float AHoeBurrowerEnemy::ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser)
{
	bProvoked = true;
	return RawDamage;
}

void AHoeBurrowerEnemy::OnShovedByPlayer(APawn* ShoverPawn)
{
	bProvoked = true;
	SetAttacksPaused(1.2f);
}

void AHoeBurrowerEnemy::GrantBestiaryDrops(APawn* KillerPawn)
{
	if (!KillerPawn)
	{
		return;
	}
	if (UHoeInventoryComponent* Inv = KillerPawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->AddItem(FHoeCraftLibrary::BrassId(), 1);
		AHoeCharacter::NotifyActorToast(
			KillerPawn,
			196,
			3.5f,
			FColor::Yellow,
			TEXT("[Трофей бора] Борсуч-копатель: добыта рудная крошка на когтях (+1 латунь)"));
	}
}
