#include "Interaction/HoeBreakableBarricade.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Interaction/HoeFireCell.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Interaction/HoeSteamBarrel.h"
#include "Interaction/HoeSteamVent.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/BoxComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AHoeBreakableBarricade::AHoeBreakableBarricade()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	BarrierBox = CreateDefaultSubobject<UBoxComponent>(TEXT("BarrierBox"));
	BarrierBox->SetupAttachment(RootComponent);
	BarrierBox->SetMobility(EComponentMobility::Movable);
	BarrierBox->SetRelativeLocation(FVector(0.0f, 0.0f, 92.0f));
	BarrierBox->SetBoxExtent(FVector(22.0f, 125.0f, 92.0f));
	BarrierBox->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	BarrierBox->SetCollisionObjectType(ECC_WorldDynamic);
	BarrierBox->SetCollisionResponseToAllChannels(ECR_Block);
	BarrierBox->SetGenerateOverlapEvents(true);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* BoxAsset = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;

	auto MakePart = [this, BoxAsset](const TCHAR* Name, const FVector& RelLoc, const FRotator& RelRot, const FVector& Scale) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetRelativeLocation(RelLoc);
		Comp->SetRelativeRotation(RelRot);
		Comp->SetRelativeScale3D(Scale);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (BoxAsset)
		{
			Comp->SetStaticMesh(BoxAsset);
		}
		return Comp;
	};

	// Каменные устои проёма (остаются стоять после пролома досок).
	PostLeftMesh  = MakePart(TEXT("PostLeftMesh"),  FVector(0.0f, -118.0f, 88.0f), FRotator::ZeroRotator, FVector(0.28f, 0.28f, 1.76f));
	PostRightMesh = MakePart(TEXT("PostRightMesh"), FVector(0.0f,  118.0f, 88.0f), FRotator::ZeroRotator, FVector(0.28f, 0.28f, 1.76f));

	// 4 предфрактурированные смолёные доски и 2 косые латунные стяжки.
	PlankMesh0     = MakePart(TEXT("PlankMesh0"),     FVector(0.0f, 0.0f,  34.0f), FRotator(0.0f, 0.0f,  1.5f), FVector(0.12f, 2.28f, 0.24f));
	PlankMesh1     = MakePart(TEXT("PlankMesh1"),     FVector(2.0f, 0.0f,  72.0f), FRotator(0.0f, 0.0f, -2.0f), FVector(0.12f, 2.28f, 0.24f));
	PlankMesh2     = MakePart(TEXT("PlankMesh2"),     FVector(0.0f, 0.0f, 112.0f), FRotator(0.0f, 0.0f,  1.0f), FVector(0.12f, 2.28f, 0.24f));
	PlankMesh3     = MakePart(TEXT("PlankMesh3"),     FVector(2.0f, 0.0f, 150.0f), FRotator(0.0f, 0.0f, -1.2f), FVector(0.12f, 2.28f, 0.24f));
	StrapLeftMesh  = MakePart(TEXT("StrapLeftMesh"),  FVector(8.0f, -48.0f, 92.0f), FRotator(0.0f, 0.0f,  34.0f), FVector(0.08f, 1.45f, 0.12f));
	StrapRightMesh = MakePart(TEXT("StrapRightMesh"), FVector(8.0f,  48.0f, 92.0f), FRotator(0.0f, 0.0f, -34.0f), FVector(0.08f, 1.45f, 0.12f));

	// Диегетический маркер запечатанного тайника за щелями досок (пульс Жилы в латунной оправе).
	CacheSealMesh  = MakePart(TEXT("CacheSealMesh"),  FVector(-42.0f, 0.0f, 32.0f), FRotator(0.0f, 25.0f, 0.0f), FVector(0.36f, 0.36f, 0.42f));
}

void AHoeBreakableBarricade::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeBreakableBarricade, bCracked);
	DOREPLIFETIME(AHoeBreakableBarricade, bShattered);
	DOREPLIFETIME(AHoeBreakableBarricade, bContainsHiddenCache);
}

void AHoeBreakableBarricade::SetContainsHiddenCache(bool bInHasCache)
{
	bContainsHiddenCache = bInHasCache;
	if (CacheSealMesh)
	{
		CacheSealMesh->SetVisibility(bContainsHiddenCache && !bShattered);
	}
}

void AHoeBreakableBarricade::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority())
	{
		OnTakeAnyDamage.AddDynamic(this, &AHoeBreakableBarricade::HandleAnyDamage);
	}

	FHoePaletteHelper::ApplySwatch(PostLeftMesh, EHoePaletteSwatch::Fieldstone);
	FHoePaletteHelper::ApplySwatch(PostRightMesh, EHoePaletteSwatch::Fieldstone);
	FHoePaletteHelper::ApplySwatch(PlankMesh0, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(PlankMesh1, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(PlankMesh2, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(PlankMesh3, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(StrapLeftMesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(StrapRightMesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(CacheSealMesh, EHoePaletteSwatch::ColdVeinPulse);

	ApplyVisualState();
}

void AHoeBreakableBarricade::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(ScatterTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeBreakableBarricade::HandleAnyDamage(
	AActor* DamagedActor,
	float Damage,
	const UDamageType* DamageType,
	AController* InstigatedBy,
	AActor* DamageCauser)
{
	if (!HasAuthority() || bShattered || Damage <= 0.0f)
	{
		return;
	}

	APawn* AttackerPawn = nullptr;
	if (InstigatedBy)
	{
		AttackerPawn = InstigatedBy->GetPawn();
	}
	if (!AttackerPawn)
	{
		AttackerPawn = Cast<APawn>(DamageCauser);
	}

	const bool bExplosiveOrHeavy = (Damage >= 34.0f)
		|| (DamageCauser && (DamageCauser->IsA<AHoeSteamBarrel>()
			|| DamageCauser->IsA<AHoeSteamVent>()
			|| DamageCauser->IsA<AHoeFireCell>()));

	if (bExplosiveOrHeavy)
	{
		ShatterBarricade(AttackerPawn);
		return;
	}

	Integrity -= Damage;
	if (Integrity <= 0.0f)
	{
		ShatterBarricade(AttackerPawn);
		return;
	}

	if (!bCracked)
	{
		bCracked = true;
		ApplyVisualState();
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			GetWorld(),
			EHoeSoundCue::TimberCreak,
			GetActorLocation() + FVector(0.0f, 0.0f, 90.0f),
			0.9f,
			EHoeTactileImpulse::HeavyStrike,
			350.0f);

		if (AttackerPawn)
		{
			AHoeCharacter::NotifyActorToast(
				AttackerPawn,
				191,
				3.8f,
				FColor::Yellow,
				TEXT("[Баррикада бора] Стяжки треснули! Проломи тяжёлым ударом [ПКМ], толчком [G] или паром"));
		}
	}
}

void AHoeBreakableBarricade::OnShovedOrRammed(AActor* BreakerActor)
{
	if (!HasAuthority() || bShattered)
	{
		return;
	}

	ShatterBarricade(Cast<APawn>(BreakerActor));
}

void AHoeBreakableBarricade::ShatterBarricade(APawn* BreacherPawn)
{
	if (bShattered)
	{
		return;
	}

	bShattered = true;
	Integrity = 0.0f;
	ApplyVisualState();

	UWorld* World = GetWorld();
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		World,
		EHoeSoundCue::TimberShatter,
		GetActorLocation() + FVector(0.0f, 0.0f, 90.0f),
		1.15f,
		EHoeTactileImpulse::ResonanceTremor,
		750.0f);

	if (BreacherPawn && BreacherPawn->IsA<AHoeCharacter>())
	{
		if (UHoeInventoryComponent* Inv = BreacherPawn->FindComponentByClass<UHoeInventoryComponent>())
		{
			Inv->AddItem(FHoeCraftLibrary::BrassId(), 1);
		}
		AHoeCharacter::NotifyActorToast(
			BreacherPawn,
			191,
			4.2f,
			FColor::Green,
			bContainsHiddenCache
				? TEXT("[Пролом!] Переборка разнесена в щепки: +1 латунь со стяжек, вскрыт тайник живой Жилы!")
				: TEXT("[Пролом!] Переборка разнесена в щепки: проход открыт (+1 латунь со стяжек)"));
	}

	if (bContainsHiddenCache && World)
	{
		FVector CacheLoc = GetActorLocation() - GetActorForwardVector() * 75.0f;
		FHitResult GroundHit;
		FCollisionQueryParams QueryParams(TEXT("HoeBarricadeCacheGround"), false, this);
		if (World->LineTraceSingleByChannel(
				GroundHit,
				CacheLoc + FVector(0.0f, 0.0f, 200.0f),
				CacheLoc - FVector(0.0f, 0.0f, 500.0f),
				ECC_WorldStatic,
				QueryParams))
		{
			CacheLoc.Z = GroundHit.ImpactPoint.Z + 25.0f;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		World->SpawnActor<AHoeResourceNodeVein>(CacheLoc, GetActorRotation(), Params);
	}
}

void AHoeBreakableBarricade::OnRep_BarricadeState()
{
	ApplyVisualState();
}

void AHoeBreakableBarricade::ApplyVisualState()
{
	if (CacheSealMesh)
	{
		CacheSealMesh->SetVisibility(bContainsHiddenCache && !bShattered);
	}

	if (bShattered)
	{
		if (BarrierBox)
		{
			BarrierBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		if (!bScatterPlayedLocally)
		{
			StartLocalScatterAnim();
		}
		return;
	}

	if (bCracked)
	{
		if (PlankMesh1) PlankMesh1->SetRelativeRotation(FRotator(6.0f, 4.0f, -9.5f));
		if (PlankMesh2) PlankMesh2->SetRelativeRotation(FRotator(-5.0f, -3.0f, 8.0f));
		if (StrapLeftMesh) StrapLeftMesh->SetRelativeRotation(FRotator(8.0f, 0.0f, 44.0f));
	}
}

void AHoeBreakableBarricade::StartLocalScatterAnim()
{
	bScatterPlayedLocally = true;
	ScatterElapsedSec = 0.0f;

	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		// На dedicated-сервере сразу укладываем обломки без визуального таймера.
		if (PlankMesh0) PlankMesh0->SetVisibility(false);
		if (PlankMesh1) PlankMesh1->SetVisibility(false);
		if (PlankMesh2) PlankMesh2->SetVisibility(false);
		if (PlankMesh3) PlankMesh3->SetVisibility(false);
		if (StrapLeftMesh) StrapLeftMesh->SetVisibility(false);
		if (StrapRightMesh) StrapRightMesh->SetVisibility(false);
		return;
	}

	World->GetTimerManager().SetTimer(
		ScatterTimerHandle,
		this,
		&AHoeBreakableBarricade::TickLocalScatterAnim,
		0.016f,
		true);
}

void AHoeBreakableBarricade::TickLocalScatterAnim()
{
	ScatterElapsedSec += 0.016f;
	const float Alpha = FMath::Clamp(ScatterElapsedSec / 0.38f, 0.0f, 1.0f);
	const float Ease = 1.0f - FMath::Square(1.0f - Alpha);

	UStaticMeshComponent* Pieces[6] = {
		PlankMesh0, PlankMesh1, PlankMesh2, PlankMesh3, StrapLeftMesh, StrapRightMesh
	};
	const FVector TargetLocs[6] = {
		FVector( 68.0f, -52.0f, 8.0f),
		FVector(-76.0f,  44.0f, 8.0f),
		FVector( 94.0f,  36.0f, 8.0f),
		FVector(-88.0f, -48.0f, 8.0f),
		FVector( 54.0f, -78.0f, 6.0f),
		FVector(-62.0f,  74.0f, 6.0f)
	};
	const FRotator TargetRots[6] = {
		FRotator(84.0f, -32.0f,  14.0f),
		FRotator(-82.0f, 48.0f, -22.0f),
		FRotator(86.0f,  26.0f,  35.0f),
		FRotator(-85.0f,-41.0f, -18.0f),
		FRotator(88.0f, -65.0f,  12.0f),
		FRotator(-88.0f, 58.0f, -15.0f)
	};
	const float StartZ[6] = { 34.0f, 72.0f, 112.0f, 150.0f, 92.0f, 92.0f };

	for (int32 i = 0; i < 6; ++i)
	{
		if (!Pieces[i])
		{
			continue;
		}
		const float ArcZ = FMath::Sin(Alpha * PI) * 28.0f;
		FVector CurLoc = FMath::Lerp(FVector(0.0f, 0.0f, StartZ[i]), TargetLocs[i], Ease);
		CurLoc.Z += ArcZ;
		Pieces[i]->SetRelativeLocation(CurLoc);
		Pieces[i]->SetRelativeRotation(FMath::Lerp(FRotator::ZeroRotator, TargetRots[i], Ease));
		Pieces[i]->SetRelativeScale3D(Pieces[i]->GetRelativeScale3D().GetClampedToMaxSize(1.65f));
	}

	if (Alpha >= 1.0f)
	{
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().ClearTimer(ScatterTimerHandle);
		}
	}
}
