#include "Bestiary/HoeBrassStagEnemy.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeBrassStagEnemy::AHoeBrassStagEnemy()
{
	Tags.Add(TEXT("BrassStag"));

	if (BodyMesh)
	{
		BodyMesh->SetRelativeScale3D(FVector(1.15f, 0.78f, 1.55f));
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	AntlerLeftMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AntlerLeftMesh"));
	AntlerLeftMesh->SetupAttachment(GetCapsuleComponent());
	AntlerLeftMesh->SetMobility(EComponentMobility::Movable);
	AntlerLeftMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AntlerLeftMesh->SetRelativeLocation(FVector(36.0f, -34.0f, 92.0f));
	AntlerLeftMesh->SetRelativeRotation(FRotator(18.0f, -22.0f, -28.0f));
	AntlerLeftMesh->SetRelativeScale3D(FVector(0.16f, 0.65f, 0.95f));

	AntlerRightMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("AntlerRightMesh"));
	AntlerRightMesh->SetupAttachment(GetCapsuleComponent());
	AntlerRightMesh->SetMobility(EComponentMobility::Movable);
	AntlerRightMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	AntlerRightMesh->SetRelativeLocation(FVector(36.0f, 34.0f, 92.0f));
	AntlerRightMesh->SetRelativeRotation(FRotator(18.0f, 22.0f, 28.0f));
	AntlerRightMesh->SetRelativeScale3D(FVector(0.16f, 0.65f, 0.95f));

	if (CubeMesh.Succeeded())
	{
		AntlerLeftMesh->SetStaticMesh(CubeMesh.Object);
		AntlerRightMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeBrassStagEnemy::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeBrassStagEnemy, bAntlerMemoryCharged);
}

void AHoeBrassStagEnemy::BeginPlay()
{
	Super::BeginPlay();
	FHoeArtKit::SwapMesh(AntlerLeftMesh, TEXT("SM_Kit_Antler"), FTransform(FRotator::ZeroRotator, FVector(84.0f, -6.0f, 72.0f), FVector(1.0f, -1.0f, 1.0f)));
	FHoeArtKit::SwapMesh(AntlerRightMesh, TEXT("SM_Kit_Antler"), FTransform(FVector(84.0f, 6.0f, 72.0f)));

	if (HasAuthority() && Health)
	{
		Health->SetCustomMaxHealth(115.0f);
	}

	FHoePaletteHelper::ApplySwatch(BodyMesh, EHoePaletteSwatch::WaxedCanvas);
	RefreshAntlerVisuals();
}

void AHoeBrassStagEnemy::OnRep_AntlerMemory()
{
	RefreshAntlerVisuals();
}

void AHoeBrassStagEnemy::RefreshAntlerVisuals()
{
	const EHoePaletteSwatch AntlerSwatch = bAntlerMemoryCharged
		? EHoePaletteSwatch::ColdVeinPulse
		: EHoePaletteSwatch::WornBrass;
	FHoePaletteHelper::ApplySwatch(AntlerLeftMesh, AntlerSwatch);
	FHoePaletteHelper::ApplySwatch(AntlerRightMesh, AntlerSwatch);
}

bool AHoeBrassStagEnemy::IsInRutOrProvoked() const
{
	if (bProvoked)
	{
		return true;
	}
	if (const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
			UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
	{
		return Director->GetStateAt(GetActorLocation()) != EHoeResonanceState::Calm;
	}
	return false;
}

void AHoeBrassStagEnemy::AttackCycle()
{
	// В Покое олень-латунник мирно пасётся, пока его не спровоцируют ударом (docs/12 §1.2, §4.1).
	if (!IsInRutOrProvoked())
	{
		return;
	}
	Super::AttackCycle();
}

float AHoeBrassStagEnemy::ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser)
{
	bProvoked = true;

	APawn* AttackerPawn = nullptr;
	if (InstigatedBy)
	{
		AttackerPawn = InstigatedBy->GetPawn();
	}
	else
	{
		AttackerPawn = Cast<APawn>(DamageCauser);
	}
	if (!AttackerPawn)
	{
		return RawDamage;
	}

	const FVector ToAttacker = (AttackerPawn->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	const float FrontalDot = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), ToAttacker);

	// Лобовой сектор (рога впереди): рога запоминают первый удар и отражают повторный лобовой!
	if (FrontalDot > 0.25f)
	{
		if (bAntlerMemoryCharged)
		{
			bAntlerMemoryCharged = false;
			RefreshAntlerVisuals();
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
				GetWorld(),
				EHoeSoundCue::BrassAntlerRing,
				GetActorLocation() + FVector(0.0f, 0.0f, 90.0f),
				1.15f,
				EHoeTactileImpulse::GuardBreak,
				450.0f);

			if (UHoeCombatComponent* PlayerCombat = AttackerPawn->FindComponentByClass<UHoeCombatComponent>())
			{
				PlayerCombat->NotifyIncomingHit(-ToAttacker, 12.0f);
			}
			else
			{
				AttackerPawn->TakeDamage(12.0f, FDamageEvent(), nullptr, this);
			}

			AHoeCharacter::NotifyActorToast(
				AttackerPawn,
				195,
				4.2f,
				FColor::Cyan,
				TEXT("[Олень-латунник] Рога вернули «память удара» (отдача 12 ед.)! Уходи во фланг [Ctrl] или сбивай толчком [G]!"));
			return RawDamage * 0.25f;
		}

		bAntlerMemoryCharged = true;
		RefreshAntlerVisuals();
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			GetWorld(),
			EHoeSoundCue::BrassAntlerRing,
			GetActorLocation() + FVector(0.0f, 0.0f, 90.0f),
			0.75f);
		AHoeCharacter::NotifyActorToast(
			AttackerPawn,
			195,
			3.8f,
			FColor::Yellow,
			TEXT("[Олень-латунник] Латунные рога запомнили лобовой удар — зайди сбоку [Ctrl] или толкни [G]!"));
		return RawDamage;
	}

	// Удар во фланг или в спину сбрасывает заряд памяти рогов и наносит полный урон.
	if (bAntlerMemoryCharged)
	{
		bAntlerMemoryCharged = false;
		RefreshAntlerVisuals();
		AHoeCharacter::NotifyActorToast(
			AttackerPawn,
			195,
			3.0f,
			FColor::Green,
			TEXT("[Олень-латунник] Обход во фланг обошёл память рогов!"));
	}
	return RawDamage * 1.15f;
}

void AHoeBrassStagEnemy::OnShovedByPlayer(APawn* ShoverPawn)
{
	bProvoked = true;
	SetAttacksPaused(1.4f);
	if (bAntlerMemoryCharged)
	{
		bAntlerMemoryCharged = false;
		RefreshAntlerVisuals();
		AHoeCharacter::NotifyActorToast(
			ShoverPawn,
			195,
			3.5f,
			FColor::Green,
			TEXT("[Олень-латунник] Толчок [G] сбил резонансную память с латунных рогов!"));
	}
}

void AHoeBrassStagEnemy::GrantBestiaryDrops(APawn* KillerPawn)
{
	if (!KillerPawn)
	{
		return;
	}
	if (UHoeInventoryComponent* Inv = KillerPawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->AddItem(FHoeCraftLibrary::BrassId(), 2);
		AHoeCharacter::NotifyActorToast(
			KillerPawn,
			196,
			3.8f,
			FColor::Yellow,
			TEXT("[Трофей бора] Олень-латунник: срезаны рога с памятью металла (+2 латуни)"));
	}
}
