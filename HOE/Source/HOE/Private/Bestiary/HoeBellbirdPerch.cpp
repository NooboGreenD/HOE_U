#include "Bestiary/HoeBellbirdPerch.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeBestiary, Log, All);

AHoeBellbirdPerch::AHoeBellbirdPerch()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("BellbirdPerch");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));

	PostMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PostMesh"));
	PostMesh->SetupAttachment(RootComponent);
	PostMesh->SetMobility(EComponentMobility::Movable);
	PostMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 95.0f));
	PostMesh->SetRelativeScale3D(FVector(0.16f, 0.16f, 1.90f));
	PostMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PostMesh->SetCollisionObjectType(ECC_WorldDynamic);
	PostMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	PostMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);

	PerchBarMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PerchBarMesh"));
	PerchBarMesh->SetupAttachment(RootComponent);
	PerchBarMesh->SetMobility(EComponentMobility::Movable);
	PerchBarMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 185.0f));
	PerchBarMesh->SetRelativeScale3D(FVector(0.10f, 1.15f, 0.08f));
	PerchBarMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	UStaticMesh* BirdShape = ConeMesh.Succeeded() ? ConeMesh.Object : nullptr;
	auto CreateBird = [this, BirdShape](const TCHAR* Name, const FVector& RelLoc, float Yaw) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetRelativeLocation(RelLoc);
		Comp->SetRelativeRotation(FRotator(18.0f, Yaw, 0.0f));
		Comp->SetRelativeScale3D(FVector(0.22f, 0.16f, 0.34f));
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (BirdShape)
		{
			Comp->SetStaticMesh(BirdShape);
		}
		return Comp;
	};

	if (CubeMesh.Succeeded())
	{
		PostMesh->SetStaticMesh(CubeMesh.Object);
		PerchBarMesh->SetStaticMesh(CubeMesh.Object);
	}

	BirdMeshA = CreateBird(TEXT("BirdMeshA"), FVector(0.0f, -38.0f, 204.0f), -20.0f);
	BirdMeshB = CreateBird(TEXT("BirdMeshB"), FVector(0.0f,   2.0f, 206.0f),  15.0f);
	BirdMeshC = CreateBird(TEXT("BirdMeshC"), FVector(0.0f,  40.0f, 204.0f),  35.0f);
}

void AHoeBellbirdPerch::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeBellbirdPerch, bFlockSinging);
}

void AHoeBellbirdPerch::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority())
	{
		SyncWithWeather();
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(WeatherPollTimerHandle, this, &AHoeBellbirdPerch::SyncWithWeather, 1.0f, true);
		}
	}

	RefreshBirdVisuals();
}

void AHoeBellbirdPerch::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(WeatherPollTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeBellbirdPerch::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(PostMesh, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(PerchBarMesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(BirdMeshA, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(BirdMeshB, EHoePaletteSwatch::AshwoodLarchFoliage);
	FHoePaletteHelper::ApplySwatch(BirdMeshC, EHoePaletteSwatch::WornBrass);
}

void AHoeBellbirdPerch::Hush(float Seconds)
{
	HushedUntil = GetWorld()->GetTimeSeconds() + Seconds;
	SyncWithWeather();
}

void AHoeBellbirdPerch::SyncWithWeather()
{
	if (!HasAuthority())
	{
		return;
	}

	bool bShouldSing = true;
	if (const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(
			UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
	{
		bShouldSing = (Director->GetStateAt(GetActorLocation()) == EHoeResonanceState::Calm);
	}
	bShouldSing = bShouldSing && GetWorld()->GetTimeSeconds() >= HushedUntil;

	if (bShouldSing != bFlockSinging)
	{
		bFlockSinging = bShouldSing;
		RefreshBirdVisuals();
		UE_LOG(LogHoeBestiary, Log, TEXT("[BESTIARY] Звонари %s"),
			bFlockSinging ? TEXT("вернулись на жердь и поют код станции (Покой)") : TEXT("разом смолкли и скрылись в кронах (примета Тревоги!)"));
	}
}

void AHoeBellbirdPerch::OnRep_FlockSinging()
{
	RefreshBirdVisuals();
}

void AHoeBellbirdPerch::RefreshBirdVisuals()
{
	if (BirdMeshA) BirdMeshA->SetVisibility(bFlockSinging);
	if (BirdMeshB) BirdMeshB->SetVisibility(bFlockSinging);
	if (BirdMeshC) BirdMeshC->SetVisibility(bFlockSinging);
}

void AHoeBellbirdPerch::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	if (!bFlockSinging)
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			194,
			4.2f,
			FColor::Orange,
			TEXT("[Звонари · Класс I] Жердь пуста и нема: птицы смолкли — в бору стоит Тревога или Явь!"));
		return;
	}

	const double NowSec = FPlatformTime::Seconds();
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
		GetWorld(),
		EHoeSoundCue::BellbirdChime,
		GetActorLocation() + FVector(0.0f, 0.0f, 200.0f),
		0.95f);

	if (NowSec >= NextFeatherHarvestRealSec)
	{
		NextFeatherHarvestRealSec = NowSec + 20.0;
		if (UHoeInventoryComponent* Inv = Interactor->FindComponentByClass<UHoeInventoryComponent>())
		{
			Inv->AddItem(FHoeCraftLibrary::BrassId(), 1);
		}
		AHoeCharacter::NotifyActorToast(
			Interactor,
			194,
			4.5f,
			FColor::Yellow,
			TEXT("[Звонари · Покой] Птицы высвистывают чистый код «Бор-Пассажа» — подобрано перо-камертон (+1 латунь)"));
	}
	else
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			194,
			3.8f,
			FColor::Silver,
			FString::Printf(TEXT("[Звонари · Покой] Пересвист ровный — Тревоги нет (новое перо-камертон через %.0f с)"),
				FMath::Max(1.0, NextFeatherHarvestRealSec - NowSec)));
	}
}
