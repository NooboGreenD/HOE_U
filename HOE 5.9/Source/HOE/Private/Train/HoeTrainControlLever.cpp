#include "Train/HoeTrainControlLever.h"
#include "Character/HoeCharacter.h"
#include "Train/HoeTrainSegment.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeWorldClock.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeBarometer, Log, All);

AHoeTrainControlLever::AHoeTrainControlLever()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("TrainControlLever");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));

	PedestalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PedestalMesh"));
	PedestalMesh->SetupAttachment(RootComponent);
	PedestalMesh->SetMobility(EComponentMobility::Movable);
	PedestalMesh->SetRelativeScale3D(FVector(0.55f, 0.70f, 0.95f));
	PedestalMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PedestalMesh->SetCollisionObjectType(ECC_WorldDynamic);
	PedestalMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	PedestalMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	ColumnMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ColumnMesh"));
	ColumnMesh->SetupAttachment(RootComponent);
	ColumnMesh->SetMobility(EComponentMobility::Movable);
	ColumnMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 70.0f));
	ColumnMesh->SetRelativeScale3D(FVector(0.18f, 0.18f, 0.65f));
	ColumnMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	if (CubeMesh.Succeeded())
	{
		PedestalMesh->SetStaticMesh(CubeMesh.Object);
		ColumnMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeTrainControlLever::SetTrainSegment(AHoeTrainSegment* InTrain)
{
	TrainSegment = InTrain;
}

void AHoeTrainControlLever::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	// 1) Барометр Резонанса Дара Межевого (docs/04 §8: планирование вылазки).
	FString Forecast = TEXT("Барометр Резонанса: поле тихое (директор погоды не найден)");
	if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
			UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass())))
	{
		const EHoeResonanceState State = Weather->GetState();
		const EHoeManifestationType Manif = Weather->GetActiveManifestation();
		const TCHAR* Note = TEXT("поле ровно, выход чист");
		if (State == EHoeResonanceState::Alarm)
		{
			Note = TEXT("жилы гудят (добыча жилы ×1.5) — жди гончих у вырубки");
		}
		else if (State == EHoeResonanceState::Manifest)
		{
			Note = TEXT("шлюзы рвёт, добыча ×3, гравитация Наследия!");
		}
		const FString ManifPart = (Manif != EHoeManifestationType::None)
			? FString::Printf(TEXT(" · Явление: %s"), AHoeManifestationSite::GetTypeName(Manif))
			: TEXT("");
		Forecast = FString::Printf(TEXT("Барометр Резонанса (Дар Межевой): [%s%s] — %s"),
			AHoeWeatherDirector::GetStateName(State), *ManifPart, Note);
		if (const AHoeWorldClock* Clock = AHoeWorldClock::Find(GetWorld()))
		{
			Forecast += TEXT(". Прогноз: ") + Clock->FormatForecast();
		}
	}

	UE_LOG(LogHoeBarometer, Log, TEXT("[HOE] %s"), *Forecast);
	AHoeCharacter::NotifyActorToast(Interactor, 164, 4.5f, FColor::Orange, Forecast);

	// 2) Переключение хода состава (отправление с игроком на борту / стоп-кран / возврат к станции).
	if (AHoeTrainSegment* Train = TrainSegment.Get())
	{
		Train->RequestDepartOrToggleStop();
	}
}
