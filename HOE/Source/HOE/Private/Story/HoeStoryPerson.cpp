#include "Story/HoeStoryPerson.h"

#include "Bestiary/HoeBellbirdPerch.h"
#include "Character/HoeCharacter.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Contracts/HoeSurveyBeacon.h"
#include "Enemy/HoeEnemySpawnPoint.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeSteamVent.h"
#include "Story/HoeStoryComponent.h"
#include "Train/HoeStationHub.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"

AHoeStoryPerson::AHoeStoryPerson()
{
	InteractableTag = TEXT("StoryPerson");
	bReplicates = true;
	bAlwaysRelevant = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(28.0f, HalfHeightCm);
	Capsule->SetMobility(EComponentMobility::Movable);
	Capsule->SetCollisionObjectType(ECC_WorldDynamic);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Capsule->SetCanEverAffectNavigation(false);
	Capsule->CanCharacterStepUpOn = ECB_No;
	RootComponent = Capsule;

	BodyMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	BodyMesh->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -HalfHeightCm), FRotator(0.0, -90.0, 0.0));
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
}

void AHoeStoryPerson::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeStoryPerson, Who);
}

void AHoeStoryPerson::BeginPlay()
{
	Super::BeginPlay();
	Dress();
}

void AHoeStoryPerson::SetWho(FName InWho)
{
	Who = InWho;
	Dress();
}

void AHoeStoryPerson::OnRep_Who()
{
	Dress();
}

FString AHoeStoryPerson::GetTitle() const
{
	return Who == HoeStory::Agra ? TEXT("Жестянщица Агра") : Who == HoeStory::Dar ? TEXT("Кассир Дар Межевой") : Who == HoeStory::Efim ? TEXT("Кочегар Пепел Ефим") : TEXT("Пассажир");
}

void AHoeStoryPerson::Dress()
{
	if (Who.IsNone() || Clothes.Num() > 0 || !GetWorld() || GetWorld()->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!Mesh)
	{
		return;
	}
	BodyMesh->SetSkeletalMesh(Mesh);
	if (UMaterialInterface* Skin = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Character/Materials/M_Hoe_Body.M_Hoe_Body")))
	{
		for (int32 Index = 0; Index < BodyMesh->GetNumMaterials(); ++Index)
		{
			BodyMesh->SetMaterial(Index, Skin);
		}
	}
	if (UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle")))
	{
		BodyMesh->PlayAnimation(Idle, true);
	}

	const TArray<const TCHAR*> Looks = Who == HoeStory::Agra
		? TArray<const TCHAR*>{ TEXT("TinkerGoggles"), TEXT("TinkerApron"), TEXT("TinkerGloves"), TEXT("TinkerGreaves") }
		: Who == HoeStory::Efim ? TArray<const TCHAR*>{ TEXT("TrackCap"), TEXT("TrackBrigandine"), TEXT("TrackGauntlets"), TEXT("TinkerGreaves") }
		: TArray<const TCHAR*>{ TEXT("TrackCap"), TEXT("CarverJacket"), TEXT("TrackBoots") };
	UMaterialInterface* Trim = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Character/Materials/MI_Gear_Grade1.MI_Gear_Grade1"));
	for (const TCHAR* Look : Looks)
	{
		USkeletalMeshComponent* Part = NewObject<USkeletalMeshComponent>(this, NAME_None, RF_Transient);
		Part->SetupAttachment(BodyMesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->bUseAttachParentBound = true;
		Part->RegisterComponent();
		Part->SetSkeletalMesh(LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/HOE/Art/Character/Gear/SK_Gear_%s.SK_Gear_%s"), Look, Look)));
		Part->SetLeaderPoseComponent(BodyMesh, true);
		const int32 Accent = Part->GetMaterialIndex(TEXT("Accent"));
		if (Accent != INDEX_NONE && Trim)
		{
			Part->SetMaterial(Accent, Trim);
		}
		Clothes.Add(Part);
	}
}

void AHoeStoryPerson::FaceTo(const FVector& Where)
{
	// Модель смотрит вдоль своей оси Y, отсюда четверть оборота.
	BodyMesh->SetWorldRotation(FRotator(0.0, (Where - GetActorLocation()).Rotation().Yaw - 90.0, 0.0));
}

void AHoeStoryPerson::PopulateStation(AHoeStationHub& Station)
{
	UWorld* World = Station.GetWorld();
	const FTransform& Base = Station.GetActorTransform();
	const auto OnGround = [World, &Base, &Station](double X, double Y)
	{
		const FVector At = Base.TransformPosition(FVector(X, Y, 0.0));
		FHitResult Hit;
		const FCollisionQueryParams Params(TEXT("HoeStoryGround"), false, &Station);
		// По каналу, а не по типу: невидимые зоны погоды и районов луч не держат.
		return World->LineTraceSingleByChannel(Hit, At + FVector(0.0, 0.0, 1000.0), At - FVector(0.0, 0.0, 1500.0), ECC_WorldStatic, Params)
			? FVector(Hit.ImpactPoint) : At;
	};
	const double Yaw = Station.GetActorRotation().Yaw;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;

	if (AHoeStoryPerson* Person = World->SpawnActor<AHoeStoryPerson>(OnGround(2300.0, -180.0) + FVector(0.0, 0.0, HalfHeightCm), FRotator(0.0, Yaw - 160.0, 0.0), Params))
	{
		Person->SetWho(HoeStory::Efim);
	}
	if (AHoeSteamVent* Valve = World->SpawnActor<AHoeSteamVent>(OnGround(2750.0, -180.0), FRotator(0.0, Yaw, 0.0), Params))
	{
		Valve->SetWarmup(1.8f);
	}
	for (const FVector2D& Place : { FVector2D(4100.0, -500.0), FVector2D(4700.0, -300.0), FVector2D(5200.0, -900.0), FVector2D(3300.0, -2300.0) })
	{
		if (AHoeResourceNode* Heap = World->SpawnActor<AHoeResourceNode>(OnGround(Place.X, Place.Y) + FVector(0.0, 0.0, 30.0), FRotator(0.0, Yaw + Place.X, 0.0), Params))
		{
			Heap->SetRefillSeconds(90.0f);
		}
	}

	// Межевая веха на просеке, где подняли новичка: её промер закрывает шестое задание.
	if (AHoeSurveyBeacon* Beacon = World->SpawnActor<AHoeSurveyBeacon>(OnGround(HoeStory::Clearing.X, HoeStory::Clearing.Y), FRotator(0.0, Yaw, 0.0), Params))
	{
		Beacon->ConfigureLandmark(TEXT("StoryClearing"), TEXT("Межевая веха на просеке"), TEXT("Латунь помнит шаги обходчика и чужой номер, выбитый недавно"));
	}

	// Старое капище за просекой: живая жила из камня и жердь звонарей, которые смолкнут от жадности (задание 7).
	for (const FVector2D& Offset : { FVector2D(0.0, 0.0), FVector2D(260.0, 180.0) })
	{
		const FVector Place = HoeStory::Shrine + FVector(Offset.X, Offset.Y, 0.0);
		if (AHoeResourceNodeVein* Vein = World->SpawnActor<AHoeResourceNodeVein>(OnGround(Place.X, Place.Y) + FVector(0.0, 0.0, 30.0), FRotator(0.0, Yaw + Offset.X, 0.0), Params))
		{
			Vein->SetRefillSeconds(60.0f);
		}
	}
	World->SpawnActor<AHoeBellbirdPerch>(OnGround(HoeStory::Shrine.X + 900.0, HoeStory::Shrine.Y - 600.0), FRotator(0.0, Yaw, 0.0), Params);

	// Открытое место со стороны станции, чтобы ходока было видно издали.
	// Землю под врагом точка ищет сама при каждом появлении: здесь просека может быть ещё не загружена.
	const FVector Den = Base.TransformPosition(HoeStory::Clearing + FVector(920.0, 770.0, 0.0));
	if (AHoeEnemySpawnPoint* Point = World->SpawnActorDeferred<AHoeEnemySpawnPoint>(AHoeEnemySpawnPoint::StaticClass(), FTransform(Den), &Station, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
	{
		Point->SetFlags(RF_Transient);
		Point->RespawnSeconds = 25.0f;
		Point->FinishSpawning(FTransform(Den));
	}
}

void AHoeStoryPerson::Serve(AHoeCharacter& Character, FName Op)
{
	if (HasAuthority() && Character.Story)
	{
		Character.Story->Answer(Who, Op);
	}
}

AHoeSickbed::AHoeSickbed()
{
	InteractableTag = TEXT("Sickbed");
	// Для поиска ближнего предмета стола здесь нет: иначе он заслонял бы операционную.
	bActive = false;
	bAlwaysRelevant = true;
}

bool AHoeSickbed::CanInteract(const APawn* Interactor) const
{
	return Interactor && FindUnder(Interactor) == this;
}

bool AHoeSickbed::Admit(AHoeCharacter& Patient)
{
	if (AHoeBench* Seat = FindUnder(&Patient))
	{
		if (Seat == this)
		{
			return true;
		}
		// С другой скамьи сначала встают.
		Seat->Interact(&Patient);
	}
	// Сначала середина стола.
	for (const int32 Index : { 1, 0, 2 })
	{
		if (HasAuthority() && SeatAt(Patient, Index))
		{
			return true;
		}
	}
	return false;
}

AHoeSickbed* AHoeSickbed::Find(const UWorld* World)
{
	TActorIterator<AHoeSickbed> It(World);
	return It ? *It : nullptr;
}
