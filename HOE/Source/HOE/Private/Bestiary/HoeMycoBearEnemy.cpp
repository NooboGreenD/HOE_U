#include "Bestiary/HoeMycoBearEnemy.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Interaction/HoeBreakableBarricade.h"
#include "Interaction/HoeFireCell.h"
#include "Interaction/HoeSteamBarrel.h"
#include "Interaction/HoeSteamVent.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeMycoBearEnemy::AHoeMycoBearEnemy()
{
	Tags.Add(TEXT("MycoBear"));

	if (BodyMesh)
	{
		BodyMesh->SetRelativeScale3D(FVector(1.38f, 1.32f, 2.05f));
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	SporeCapMainMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SporeCapMainMesh"));
	SporeCapMainMesh->SetupAttachment(GetCapsuleComponent());
	SporeCapMainMesh->SetMobility(EComponentMobility::Movable);
	SporeCapMainMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SporeCapMainMesh->SetRelativeLocation(FVector(-12.0f, 0.0f, 96.0f));
	SporeCapMainMesh->SetRelativeScale3D(FVector(1.05f, 1.05f, 0.45f));

	SporeCapSideMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SporeCapSideMesh"));
	SporeCapSideMesh->SetupAttachment(GetCapsuleComponent());
	SporeCapSideMesh->SetMobility(EComponentMobility::Movable);
	SporeCapSideMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SporeCapSideMesh->SetRelativeLocation(FVector(18.0f, 34.0f, 68.0f));
	SporeCapSideMesh->SetRelativeRotation(FRotator(0.0f, 0.0f, 24.0f));
	SporeCapSideMesh->SetRelativeScale3D(FVector(0.68f, 0.68f, 0.34f));

	if (SphereMesh.Succeeded())
	{
		SporeCapMainMesh->SetStaticMesh(SphereMesh.Object);
		SporeCapSideMesh->SetStaticMesh(SphereMesh.Object);
	}
}

void AHoeMycoBearEnemy::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeMycoBearEnemy, bEnraged);
}

void AHoeMycoBearEnemy::BeginPlay()
{
	Super::BeginPlay();
	if (bHasSilhouette)
	{
		SporeCapMainMesh->SetRelativeLocation(FVector(-12.0f, 0.0f, 62.0f));
		SporeCapSideMesh->SetRelativeLocation(FVector(22.0f, 30.0f, 50.0f));
	}

	if (HasAuthority() && Health)
	{
		Health->SetCustomMaxHealth(160.0f);
	}

	FHoePaletteHelper::ApplySwatch(BodyMesh, EHoePaletteSwatch::TarredTimber);
	RefreshSymbioteVisuals();
}

void AHoeMycoBearEnemy::OnRep_Enraged()
{
	RefreshSymbioteVisuals();
}

void AHoeMycoBearEnemy::RefreshSymbioteVisuals()
{
	const EHoePaletteSwatch CapSwatch = bEnraged
		? EHoePaletteSwatch::CorruptedViolet
		: EHoePaletteSwatch::AshwoodLarchFoliage;
	FHoePaletteHelper::ApplySwatch(SporeCapMainMesh, CapSwatch);
	FHoePaletteHelper::ApplySwatch(SporeCapSideMesh, CapSwatch);
}

void AHoeMycoBearEnemy::SetAttacksPaused(float Seconds)
{
	Super::SetAttacksPaused(Seconds);

	// Пар сбивает споровую ярость симбионта (docs/12 §5: слепота / пар / огонь).
	if (HasAuthority() && bEnraged && Seconds >= 2.0f)
	{
		bEnraged = false;
		RefreshSymbioteVisuals();
		if (APawn* NearPlayer = FindNearestPlayerPawn())
		{
			AHoeCharacter::NotifyActorToast(
				NearPlayer,
				198,
				3.8f,
				FColor::Cyan,
				TEXT("[Медведь-грибник] Горячий пар ожёг гриб-симбионт — споровая ярость погашена!"));
		}
	}
}

void AHoeMycoBearEnemy::AttackCycle()
{
	// Спокоен до ранения; в Тревоге/Яви рычит и бьёт, только если подойти вплотную (< 180 см).
	if (!bEnraged)
	{
		bool bHighResonance = false;
		if (const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
				UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
		{
			bHighResonance = (Director->GetStateAt(GetActorLocation()) != EHoeResonanceState::Calm);
		}

		const APawn* Player = FindNearestPlayerPawn();
		if (!bHighResonance || !Player || FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) > 180.0f)
		{
			return;
		}
	}
	Super::AttackCycle();
}

void AHoeMycoBearEnemy::ExecuteStrike()
{
	if (!Health || !Health->IsAlive() || IsAttacksPaused())
	{
		return;
	}

	// Лапа медведя крушит любую смолёную баррикаду на пути к игроку (docs/04 §3).
	if (UWorld* World = GetWorld())
	{
		TArray<FHitResult> BarricadeHits;
		FCollisionQueryParams BParams(TEXT("HoeBearBarricadeSmash"), false, this);
		const FVector SwipeCenter = GetActorLocation() + GetActorForwardVector() * 125.0f;
		if (World->SweepMultiByChannel(BarricadeHits, SwipeCenter, SwipeCenter, FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeSphere(135.0f), BParams))
		{
			for (const FHitResult& BHit : BarricadeHits)
			{
				if (AHoeBreakableBarricade* Barricade = Cast<AHoeBreakableBarricade>(BHit.GetActor()))
				{
					Barricade->OnShovedOrRammed(this);
				}
			}
		}
	}

	APawn* Player = FindNearestPlayerPawn();
	if (!Player || FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) > 260.0f)
	{
		return;
	}

	UHoeCombatComponent* PlayerCombat = Player->FindComponentByClass<UHoeCombatComponent>();
	UHoeHealthComponent* PlayerHealth = Player->FindComponentByClass<UHoeHealthComponent>();
	if (!PlayerCombat)
	{
		return;
	}

	const float HpBefore = PlayerHealth ? PlayerHealth->GetCurrent() : 0.0f;
	const float ClawDamage = bEnraged ? 34.0f : 26.0f;
	const FVector DirToEnemy = (GetActorLocation() - Player->GetActorLocation()).GetSafeNormal2D();
	PlayerCombat->NotifyIncomingHit(DirToEnemy, ClawDamage);

	// Если удар медведя в ярости прошёл сквозь защиту (снял HP), облако спор заражает +2 Тлена.
	if (bEnraged && PlayerHealth && PlayerHealth->GetCurrent() < HpBefore - 0.5f)
	{
		if (UHoeTaintComponent* Taint = Player->FindComponentByClass<UHoeTaintComponent>())
		{
			Taint->AddTaint(2);
			AHoeCharacter::NotifyActorToast(
				Player,
				198,
				3.8f,
				FColor::Magenta,
				TEXT("[Медведь-грибник] Удар в споровой ярости! Облако спор симбионта: Тлен +2 (сбивай паром/огнём или парируй [Q])"));
		}
	}
}

float AHoeMycoBearEnemy::ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser)
{
	// Огонь и пар ожигают гриб-симбионт сильнее стали и сбивают споровую ярость.
	if (DamageCauser && (DamageCauser->IsA<AHoeFireCell>() || DamageCauser->IsA<AHoeSteamBarrel>() || DamageCauser->IsA<AHoeSteamVent>()))
	{
		if (bEnraged)
		{
			bEnraged = false;
			RefreshSymbioteVisuals();
			if (APawn* NearPlayer = FindNearestPlayerPawn())
			{
				AHoeCharacter::NotifyActorToast(
					NearPlayer,
					198,
					3.8f,
					FColor::Orange,
					TEXT("[Медведь-грибник] Жар/пар выжег споры симбионта (урон x1.75, ярость снята)!"));
			}
		}
		SetAttacksPaused(2.8f);
		return RawDamage * 1.75f;
	}

	if (!bEnraged)
	{
		bEnraged = true;
		RefreshSymbioteVisuals();
		APawn* AttackerPawn = nullptr;
		if (InstigatedBy)
		{
			AttackerPawn = InstigatedBy->GetPawn();
		}
		if (!AttackerPawn)
		{
			AttackerPawn = FindNearestPlayerPawn();
		}
		AHoeCharacter::NotifyActorToast(
			AttackerPawn,
			198,
			4.2f,
			FColor::Purple,
			TEXT("[Медведь-грибник · Класс III] Ранение разбудило гриб-симбионт — споровая ярость! Пар и огонь гасят споры."));
	}

	return RawDamage;
}

void AHoeMycoBearEnemy::GrantBestiaryDrops(APawn* KillerPawn)
{
	if (!KillerPawn)
	{
		return;
	}
	if (UHoeInventoryComponent* Inv = KillerPawn->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->AddItem(FHoeCraftLibrary::VeinId(), 2);
		Inv->AddItem(FHoeCraftLibrary::BrassId(), 1);
		AHoeCharacter::NotifyActorToast(
			KillerPawn,
			196,
			4.2f,
			FColor::Cyan,
			TEXT("[Трофей бора] Медведь-грибник: собраны шляпки симбионта (+2 жилы «живой», +1 латунь)"));
	}
}
