#include "Train/HoeTavernCounter.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeStaminaComponent.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeTavern, Log, All);

AHoeTavernCounter::AHoeTavernCounter()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("TavernCounter");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	CounterMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CounterMesh"));
	CounterMesh->SetupAttachment(RootComponent);
	CounterMesh->SetMobility(EComponentMobility::Movable);
	CounterMesh->SetRelativeScale3D(FVector(1.60f, 0.70f, 0.95f));
	CounterMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	CounterMesh->SetCollisionObjectType(ECC_WorldDynamic);
	CounterMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	CounterMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		CounterMesh->SetStaticMesh(CubeMesh.Object);
	}

	// Каноничные слухи Пепельного бора (docs/11 §4.5/§6: ремесленный тон -> генерация контрактов в кассу).
	{
		FHoeRumorEntry R;
		R.SourceName = TEXT("смолокур с вырубки");
		R.BaseHops = 2;
		R.RumorText = TEXT("У старой смолокурни котёл лопнул — латунную клёпку берут втридорога, платят срезкой");
		R.GeneratedContract.Id = TEXT("SmolaShare");
		R.GeneratedContract.Title = FText::FromString(TEXT("Смоляной пай"));
		R.GeneratedContract.Briefing = TEXT("Слух из таверны: доставить три куска лома для лопнувшего котла смолокурни");
		R.GeneratedContract.Type = EHoeContractType::Collect;
		R.GeneratedContract.FactionId = UHoeFactionComponent::TinkersFactionId;
		R.GeneratedContract.RepGain = 5;
		R.GeneratedContract.RewardWheels = 40;
		R.GeneratedContract.RequireBrass = 3;
		R.GeneratedContract.RewardVein = 2;
		Rumors.Add(R);
	}
	{
		FHoeRumorEntry R;
		R.SourceName = TEXT("переписчик Отца Меди");
		R.BaseHops = 1;
		R.RumorText = TEXT("У капища-озера сняли свежую жилу без пломбы Синода — сдай образчик в опись");
		R.GeneratedContract.Id = TEXT("UnlistedCut");
		R.GeneratedContract.Title = FText::FromString(TEXT("Неучтённый срез"));
		R.GeneratedContract.Briefing = TEXT("Слух из таверны: сдать неучтённый живой срез в карантинную опись Синода");
		R.GeneratedContract.Type = EHoeContractType::Collect;
		R.GeneratedContract.FactionId = UHoeFactionComponent::SynodFactionId;
		R.GeneratedContract.RepGain = 5;
		R.GeneratedContract.RewardWheels = 40;
		R.GeneratedContract.RequireVein = 1;
		R.GeneratedContract.RewardBrass = 3;
		Rumors.Add(R);
	}
	{
		FHoeRumorEntry R;
		R.SourceName = TEXT("обходчик третьей версты");
		R.BaseHops = 3;
		R.RumorText = TEXT("У редкого леса Осколков шпалы повело — дорожной артели нужен крепёж до гудка");
		R.GeneratedContract.Id = TEXT("RumorRailSpikes");
		R.GeneratedContract.Title = FText::FromString(TEXT("Костыли для настила"));
		R.GeneratedContract.Briefing = TEXT("Слух из таверны: три латунных заготовки под срочный ремонт стрелки");
		R.GeneratedContract.Type = EHoeContractType::Collect;
		R.GeneratedContract.FactionId = UHoeFactionComponent::EternalTrainFactionId;
		R.GeneratedContract.RepGain = 5;
		R.GeneratedContract.RewardWheels = 45;
		R.GeneratedContract.RequireBrass = 3;
		R.GeneratedContract.RewardBrass = 1;
		R.GeneratedContract.RewardVein = 1;
		Rumors.Add(R);
	}
	{
		FHoeRumorEntry R;
		R.SourceName = TEXT("Пепел Ефим, кочегар");
		R.BaseHops = 2;
		R.RumorText = TEXT("Агра шепталась: сорок часов жиле, дальше гниль — неси чистый припой и срезку");
		R.GeneratedContract.Id = TEXT("AgraSolder");
		R.GeneratedContract.Title = FText::FromString(TEXT("Припой для Агры"));
		R.GeneratedContract.Briefing = TEXT("Слух из таверны: принести латунь и жилу хирургу третьего вагона");
		R.GeneratedContract.Type = EHoeContractType::Collect;
		R.GeneratedContract.FactionId = UHoeFactionComponent::TinkersFactionId;
		R.GeneratedContract.RepGain = 6;
		R.GeneratedContract.RewardWheels = 50;
		R.GeneratedContract.RequireBrass = 2;
		R.GeneratedContract.RequireVein = 1;
		R.GeneratedContract.RewardVein = 2;
		Rumors.Add(R);
	}
}

void AHoeTavernCounter::SetLinkedBoard(AHoeContractBoard* InBoard)
{
	LinkedBoard = InBoard;
}

void AHoeTavernCounter::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority() || Rumors.Num() == 0)
	{
		return;
	}

	// Горячий сбитень у вагонной печи (docs/04 §11: привал в вагоне-таверне).
	if (UHoeStaminaComponent* Stamina = Interactor->FindComponentByClass<UHoeStaminaComponent>())
	{
		Stamina->RestoreFull();
	}

	const FHoeRumorEntry& Rumor = Rumors[NextRumorIndex % Rumors.Num()];
	const int32 ExtraHops = TotalTellCount / Rumors.Num();
	const int32 Hops = Rumor.BaseHops + ExtraHops;
	++NextRumorIndex;
	++TotalTellCount;

	bool bAddedNewContract = false;
	if (AHoeContractBoard* Board = LinkedBoard.Get())
	{
		bAddedNewContract = Board->AddContractIfNew(Rumor.GeneratedContract);
	}
	else
	{
		bAddedNewContract = FHoeContractLibrary::RegisterRumorContract(Rumor.GeneratedContract);
	}

	const FString Suffix = bAddedNewContract
		? FString::Printf(TEXT(" -> В кассе Вагона 1 открыт контракт «%s»! (стамина 100%%)"), *Rumor.GeneratedContract.Title.ToString())
		: TEXT(" (уже в описи кассы; стамина 100%)");

	const FString Line = FString::Printf(TEXT("Таверна [слух, хопов %d, %s]: «%s»%s"),
		Hops, *Rumor.SourceName, *Rumor.RumorText, *Suffix);

	UE_LOG(LogHoeTavern, Log, TEXT("[HOE] %s"), *Line);
	AHoeCharacter::NotifyActorToast(Interactor, 162, 5.0f, bAddedNewContract ? FColor::Yellow : FColor::Silver, Line);
}
