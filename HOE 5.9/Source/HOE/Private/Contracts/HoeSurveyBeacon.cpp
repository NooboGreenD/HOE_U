#include "Contracts/HoeSurveyBeacon.h"
#include "Character/HoeCharacter.h"
#include "Story/HoeStoryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeSurvey, Log, All);

AHoeSurveyBeacon::AHoeSurveyBeacon()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("SurveyBeacon");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> TorusFallbackMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	BaseMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BaseMesh"));
	BaseMesh->SetupAttachment(RootComponent);
	BaseMesh->SetMobility(EComponentMobility::Movable);
	BaseMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 20.0f));
	BaseMesh->SetRelativeScale3D(FVector(0.85f, 0.85f, 0.40f));
	BaseMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BaseMesh->SetCollisionObjectType(ECC_WorldDynamic);
	BaseMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	BaseMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	if (CubeMesh.Succeeded())
	{
		BaseMesh->SetStaticMesh(CubeMesh.Object);
	}

	SpireMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SpireMesh"));
	SpireMesh->SetupAttachment(RootComponent);
	SpireMesh->SetMobility(EComponentMobility::Movable);
	SpireMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 125.0f));
	SpireMesh->SetRelativeScale3D(FVector(0.28f, 0.28f, 1.85f));
	SpireMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	SpireMesh->SetCollisionObjectType(ECC_WorldDynamic);
	SpireMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	SpireMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	if (CylinderMesh.Succeeded())
	{
		SpireMesh->SetStaticMesh(CylinderMesh.Object);
	}

	TuningRingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TuningRingMesh"));
	TuningRingMesh->SetupAttachment(RootComponent);
	TuningRingMesh->SetMobility(EComponentMobility::Movable);
	TuningRingMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 215.0f));
	TuningRingMesh->SetRelativeScale3D(FVector(0.52f, 0.52f, 0.52f));
	TuningRingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (TorusFallbackMesh.Succeeded())
	{
		TuningRingMesh->SetStaticMesh(TorusFallbackMesh.Object);
	}
}

void AHoeSurveyBeacon::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeSurveyBeacon, LandmarkTag);
	DOREPLIFETIME(AHoeSurveyBeacon, LandmarkTitle);
	DOREPLIFETIME(AHoeSurveyBeacon, MemoryNote);
	DOREPLIFETIME(AHoeSurveyBeacon, bUniversalFieldBeacon);
}

void AHoeSurveyBeacon::ConfigureLandmark(FName InLandmarkTag, const FString& InTitle, const FString& InMemoryNote, bool bInUniversalFieldBeacon)
{
	LandmarkTag = InLandmarkTag;
	LandmarkTitle = InTitle;
	MemoryNote = InMemoryNote;
	bUniversalFieldBeacon = bInUniversalFieldBeacon;
}

void AHoeSurveyBeacon::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	const double Now = World ? World->GetTimeSeconds() : 0.0;

	UHoeSocialEconomyComponent* Econ = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	const FString PlayerKey = (Econ && !Econ->GetCallsign().IsEmpty())
		? Econ->GetCallsign()
		: FString::Printf(TEXT("Pawn_%u"), Interactor->GetUniqueID());

	if (const double* PrevTime = LastSurveyTimeByPlayer.Find(PlayerKey))
	{
		const double Cooldown = 8.0;
		if (Now - *PrevTime < Cooldown)
		{
			AHoeCharacter::NotifyActorToast(
				Interactor,
				176,
				2.8f,
				FColor::Silver,
				FString::Printf(TEXT("[Чутьё · %s] Камертон вехи ещё звенит (повтор через %.0f с или найди следующую веху)"),
					*LandmarkTitle, FMath::Max(1.0, Cooldown - (Now - *PrevTime))));
			return;
		}
	}
	LastSurveyTimeByPlayer.Add(PlayerKey, Now);

	UE_LOG(LogHoeSurvey, Log, TEXT("[HOE] Промер межевой вехи %s (%s): «%s»"),
		*LandmarkTitle, *LandmarkTag.ToString(), *MemoryNote);

	if (UHoeMetricsLogger* Metrics = Interactor->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogBeaconSurveyed(LandmarkTag);
	}
	if (const AHoeCharacter* Surveyor = Cast<AHoeCharacter>(Interactor); Surveyor && Surveyor->Story)
	{
		Surveyor->Story->NoteSurvey(GetActorLocation());
	}

	bool bContractAdvanced = false;
	if (Econ)
	{
		bContractAdvanced = Econ->NotifyLandmarkSurveyed(LandmarkTag, bUniversalFieldBeacon, LandmarkTitle);
	}

	if (!bContractAdvanced)
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			176,
			4.5f,
			FColor::Cyan,
			FString::Printf(TEXT("[Чутьё металла · %s]: «%s»"), *LandmarkTitle, *MemoryNote));
	}
}
