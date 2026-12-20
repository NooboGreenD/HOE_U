#include "Train/HoeInfirmaryTable.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeInfirmary, Log, All);

AHoeInfirmaryTable::AHoeInfirmaryTable()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("InfirmaryTable");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	TableMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("TableMesh"));
	TableMesh->SetupAttachment(RootComponent);
	TableMesh->SetMobility(EComponentMobility::Movable);
	TableMesh->SetRelativeScale3D(FVector(1.40f, 0.80f, 0.85f));
	TableMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	TableMesh->SetCollisionObjectType(ECC_WorldDynamic);
	TableMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	TableMesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		TableMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeInfirmaryTable::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);

	if (!Interactor || !Interactor->HasAuthority())
	{
		return;
	}

	UHoeHealthComponent* Health = Interactor->FindComponentByClass<UHoeHealthComponent>();
	UHoeTaintComponent* Taint = Interactor->FindComponentByClass<UHoeTaintComponent>();
	UHoeInventoryComponent* Inventory = Interactor->FindComponentByClass<UHoeInventoryComponent>();
	if (!Health || !Taint || !Inventory)
	{
		return;
	}

	UHoePvpTerritoryComponent* Pvp = Interactor->FindComponentByClass<UHoePvpTerritoryComponent>();
	const bool bNeedsHeal = Health->GetCurrent() < Health->GetMax();
	const int32 OldTaint = Taint->GetTaint();
	const bool bNeedsCleanse = OldTaint > 0 || (Pvp && Pvp->HasDefeatTremor());

	if (!bNeedsHeal && !bNeedsCleanse)
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			163,
			4.0f,
			FColor::Silver,
			TEXT("Лазарет (Агра): «Швы целы, жила тихая — зря стол не занимай» (HP 100/100, Тлен 0)"));
		return;
	}

	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const int32 BrassCost = FMath::Max(1, S.InfirmaryBrassCost);
	if (!Inventory->TryConsume(TEXT("BrassScrap"), BrassCost))
	{
		AHoeCharacter::NotifyActorToast(
			Interactor,
			163,
			4.0f,
			FColor::Red,
			FString::Printf(TEXT("Лазарет: нужна %d латунь за скобы и обряд очистки (C — debug-ресурсы)"), BrassCost));
		return;
	}

	Health->ResetHealth();
	Taint->ReduceTaint(FMath::Max(1, S.InfirmaryTaintCleanse));
	if (Pvp && Pvp->GetBloodBountyWheels() == 0)
	{
		Pvp->ClearBloodBountyAndTremor();
	}
	if (UHoeMasteryComponent* Mastery = Interactor->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::Apothecary, 12);
	}
	if (UHoeFactionComponent* Factions = Interactor->FindComponentByClass<UHoeFactionComponent>())
	{
		Factions->AddRep(UHoeFactionComponent::TinkersFactionId, 1);
	}

	const FString Msg = FString::Printf(
		TEXT("Лазарет (Агра и Отец Медь): швы запаяны, HP %.0f/%.0f, Тлен %d -> %d (-%d латунь, Жестянщики +1)"),
		Health->GetCurrent(), Health->GetMax(), OldTaint, Taint->GetTaint(), BrassCost);
	UE_LOG(LogHoeInfirmary, Log, TEXT("[HOE] %s"), *Msg);
	AHoeCharacter::NotifyActorToast(Interactor, 163, 4.5f, FColor::Green, Msg);
}
