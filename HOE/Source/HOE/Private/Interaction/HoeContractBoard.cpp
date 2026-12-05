#include "Interaction/HoeContractBoard.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeContracts, Log, All);

AHoeContractBoard::AHoeContractBoard()
{
	PrimaryActorTick.bCanEverTick = false;

	// Сеть: доска — реплицируемый интерактив прототипа (рут обязателен — IsNetRelevantFor).
	bReplicates = true;

	// Root обязателен для реплицируемого актора (паттерн верстака: у базы члена Root нет).
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
		BodyMesh->SetRelativeScale3D(FVector(0.6f, 1.2f, 0.9f));
	}
	// Коллизия интерактива (паттерн ноды, плейтест PR #29): QueryOnly + WorldDynamic.
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BodyMesh->SetCollisionObjectType(ECC_WorldDynamic);
	BodyMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);

	// Стартовые контракты кассы (2 фракции слайса; 30 контрактов — эпик контента).
	FHoeContractDef Tribute;
	Tribute.Id = TEXT("TinTribute");
	Tribute.Title = FText::FromString(TEXT("Жестяная повинность"));
	Tribute.Type = EHoeContractType::Collect;
	Tribute.FactionId = UHoeFactionComponent::TinkersFactionId;
	Tribute.RepGain = 3;
	Tribute.RequireBrass = 2;
	Tribute.RewardVein = 1;
	Contracts.Add(Tribute);

	FHoeContractDef Ledger;
	Ledger.Id = TEXT("SynodLedger");
	Ledger.Title = FText::FromString(TEXT("Синодская опись"));
	Ledger.Type = EHoeContractType::Collect;
	Ledger.FactionId = UHoeFactionComponent::SynodFactionId;
	Ledger.RepGain = 3;
	Ledger.RequireVein = 2;
	Ledger.RewardBrass = 2;
	Ledger.RewardWheels = 30;
	Contracts.Add(Ledger);
}

bool AHoeContractBoard::AddContractIfNew(const FHoeContractDef& NewContract)
{
	if (!HasAuthority() || NewContract.Id.IsEmpty())
	{
		return false;
	}

	for (const FHoeContractDef& Existing : Contracts)
	{
		if (Existing.Id == NewContract.Id)
		{
			return false;
		}
	}

	Contracts.Add(NewContract);
	UE_LOG(LogHoeContracts, Log, TEXT("[HOE] Касса пополнилась слуховым контрактом %s (всего %d)"), *NewContract.Id, Contracts.Num());
	return true;
}

void AHoeContractBoard::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	// Сеть: логика контрактов — сервер (E-контур персонажа роутит через ServerInteract).
	if (!Interactor || !Interactor->HasAuthority() || Contracts.Num() == 0)
	{
		return;
	}

	UHoeInventoryComponent* Inventory = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>();
	if (!Inventory || !Factions)
	{
		return;
	}

	const UHoeSocialEconomyComponent* Econ = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>();
	const FString PlayerKey = (Econ && !Econ->GetCallsign().IsEmpty())
		? Econ->GetCallsign()
		: FString::Printf(TEXT("Pawn_%u"), Interactor->GetUniqueID());
	FHoeContractState& State = States.FindOrAdd(PlayerKey);

	// 1) Ничего не принято — принять следующий контракт по кругу.
	if (State.ContractIndex == INDEX_NONE)
	{
		// Принимаем следующий контракт после последнего сданного (по кругу).
		const int32 Chosen = (State.LastCompletedIndex + 1) % Contracts.Num();
		State.ContractIndex = Chosen;
		const FHoeContractDef& Contract = Contracts[Chosen];
		UE_LOG(LogHoeContracts, Log, TEXT("[HOE] Принят контракт %s (%s, фракция %s)"),
			*Contract.Id, *PlayerKey, *UHoeFactionComponent::GetFactionDisplayName(Contract.FactionId).ToString());
		AHoeCharacter::NotifyActorToast(
			Interactor,
			159,
			4.0f,
			FColor::Yellow,
			FString::Printf(TEXT("Принято: %s — сдать: латунь %d / жила %d (E на кассе)"),
				*Contract.Title.ToString(), Contract.RequireBrass, Contract.RequireVein));
		return;
	}

	// 2) Контракт принят — попытка сдать (Collect).
	const FHoeContractDef& Contract = Contracts[FMath::Clamp(State.ContractIndex, 0, Contracts.Num() - 1)];
	const bool bHasBrass = Contract.RequireBrass == 0 || Inventory->HasAtLeast(TEXT("BrassScrap"), Contract.RequireBrass);
	const bool bHasVein = Contract.RequireVein == 0 || Inventory->HasAtLeast(TEXT("VeinLiving"), Contract.RequireVein);

	if (!bHasBrass || !bHasVein)
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			160,
			4.0f,
			FColor::Red,
			FString::Printf(TEXT("Не хватает: латунь %d/%d, жила %d/%d"),
				FMath::Min(Inventory->CountOf(TEXT("BrassScrap")), Contract.RequireBrass), Contract.RequireBrass,
				FMath::Min(Inventory->CountOf(TEXT("VeinLiving")), Contract.RequireVein), Contract.RequireVein));
		return;
	}

	// Сдача: списание, награда, колёсы и репутация (сервер-авторитет).
	if (Contract.RequireBrass > 0) Inventory->TryConsume(TEXT("BrassScrap"), Contract.RequireBrass);
	if (Contract.RequireVein > 0) Inventory->TryConsume(TEXT("VeinLiving"), Contract.RequireVein);
	if (Contract.RewardBrass > 0) Inventory->AddItem(TEXT("BrassScrap"), Contract.RewardBrass);
	if (Contract.RewardVein > 0) Inventory->AddItem(TEXT("VeinLiving"), Contract.RewardVein);
	if (Contract.RewardWheels > 0)
	{
		if (UHoeSocialEconomyComponent* MutableEcon = Interactor->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			MutableEcon->AddWheels(Contract.RewardWheels, TEXT("Сдача контракта кассы"));
		}
	}
	Factions->AddRep(Contract.FactionId, Contract.RepGain);
	State.LastCompletedIndex = State.ContractIndex;
	State.ContractIndex = INDEX_NONE;

	UE_LOG(LogHoeContracts, Log, TEXT("[HOE] Сдан контракт %s (%s): репутация +%d, колёс +%d"),
		*Contract.Id, *PlayerKey, Contract.RepGain, Contract.RewardWheels);
	AHoeCharacter::NotifyActorToast(
		Interactor,
		159,
		4.0f,
		FColor::Green,
		FString::Printf(TEXT("Сдано: %s — награда: латунь %d / жила %d / колёс +%d, репутация %s +%d"),
			*Contract.Title.ToString(), Contract.RewardBrass, Contract.RewardVein, Contract.RewardWheels,
			*UHoeFactionComponent::GetFactionDisplayName(Contract.FactionId).ToString(), Contract.RepGain));
}
