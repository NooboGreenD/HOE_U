#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Story/HoeStoryComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeTaintComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeVwsCompartmentComponent.h"

#include "Engine/World.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeInventory, Log, All);

UHoeInventoryComponent::UHoeInventoryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
	EnsureWornSized();
}

void UHoeInventoryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeInventoryComponent, Items);
	DOREPLIFETIME(UHoeInventoryComponent, Worn);
	DOREPLIFETIME(UHoeInventoryComponent, UsedGear);
	DOREPLIFETIME(UHoeInventoryComponent, Implants);
	DOREPLIFETIME(UHoeInventoryComponent, bSpareInHands);
	DOREPLIFETIME(UHoeInventoryComponent, FoodRegenPct);
	DOREPLIFETIME(UHoeInventoryComponent, FoodUntil);
	DOREPLIFETIME(UHoeInventoryComponent, SelectedRecipeId);
}

void UHoeInventoryComponent::BeginPlay()
{
	Super::BeginPlay();
	Broadcast();
}

void UHoeInventoryComponent::SetSelectedRecipeId(FName NewRecipeId)
{
	if (FHoeCraftLibrary::Find(NewRecipeId) == nullptr)
	{
		return;
	}

	SelectedRecipeId = NewRecipeId;
	Broadcast();
}

void UHoeInventoryComponent::AddItem(FName Id, int32 Amount)
{
	if (Amount <= 0)
	{
		return;
	}

	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	for (FHoeItemStack& Stack : Items)
	{
		if (Stack.Id == Id)
		{
			Stack.Count += Amount;
			Broadcast();
			return;
		}
	}

	FHoeItemStack Stack;
	Stack.Id = Id;
	Stack.Count = Amount;
	Items.Add(Stack);
	Broadcast();
}

bool UHoeInventoryComponent::TryQuarryTransaction(bool bSort)
{
    if (!GetOwner() || !GetOwner()->HasAuthority()) return false;
    const FName Lean(TEXT("ZasevyeLeanOre"));
    const FName Output = bSort ? FName(TEXT("AditOre")) : Lean;
    const int32 Amount = bSort ? 2 : 4;
    if (CountOf(Output) > MAX_int32 - Amount) return false;
    if (bSort)
    {
        const int32 Index = Items.IndexOfByPredicate([Lean](const FHoeItemStack& S)
            { return S.Id == Lean && S.Count >= 4; });
        if (Index == INDEX_NONE) return false;
        Items[Index].Count -= 4;
        if (!Items[Index].Count) Items.RemoveAt(Index);
    }
    // AddItem broadcasts once, after both stacks have their final values.
    AddItem(Output, Amount);
    return true;
}

bool UHoeInventoryComponent::TryConsume(FName Id, int32 Amount)
{
	if (Amount <= 0)
	{
		return true;
	}

	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || !HasAtLeast(Id, Amount))
	{
		return false;
	}

	for (int32 i = 0; i < Items.Num(); ++i)
	{
		if (Items[i].Id == Id)
		{
			Items[i].Count -= Amount;
			if (Items[i].Count <= 0)
			{
				Items.RemoveAt(i);
			}
			break;
		}
	}

	Broadcast();
	return true;
}

bool UHoeInventoryComponent::CanCraftRecipe(FName RecipeId, FString& OutFailureReason) const
{
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(RecipeId);
	if (!Def)
	{
		OutFailureReason = FString::Printf(TEXT("Чертёж «%s» не найден в каталоге"), *RecipeId.ToString());
		return false;
	}

	if (Def->Fit > 0)
	{
		OutFailureReason = TEXT("Притёртый имплант не делают на верстаке: его доводят в лазарете");
		return false;
	}
	if (!HasCraftRights(*Def, OutFailureReason))
	{
		return false;
	}

	const int32 HaveBrass = CountOf(FHoeCraftLibrary::BrassId());
	const int32 HaveVein = CountOf(FHoeCraftLibrary::VeinId());
	if (HaveBrass < Def->BrassCost || HaveVein < Def->VeinCost)
	{
		OutFailureReason = HaveBrass < Def->BrassCost ? FString::Printf(TEXT("Не хватает: латунный лом %d/%d"), HaveBrass, Def->BrassCost)
			: FString::Printf(TEXT("Не хватает: живая жила %d/%d"), HaveVein, Def->VeinCost);
		return false;
	}

	for (const TPair<FName, int32>& Cost : Def->RawCost)
	{
		if (CountOf(Cost.Key) < Cost.Value)
		{
			OutFailureReason = FString::Printf(TEXT("Не хватает: %s %d/%d"), *FHoeCraftLibrary::GetItemName(Cost.Key).ToLower(), CountOf(Cost.Key), Cost.Value);
			return false;
		}
	}

	OutFailureReason.Reset();
	return true;
}

bool UHoeInventoryComponent::HasCraftRights(const FHoeItemDef& Def, FString& OutFailureReason) const
{
	const AActor* OwnerActor = GetOwner();
	OutFailureReason.Reset();
	if (Def.bUnique && OwnsUnique(Def.Id))
	{
		OutFailureReason = TEXT("Уникальная вещь бывает одна, и она у вас уже есть");
		return false;
	}

	const EHoeProfessionId Profession = Def.bImplant ? EHoeProfessionId::TinkerSurgeon : EHoeProfessionId::Blacksmith;
	const UHoeMasteryComponent* Mastery = OwnerActor ? OwnerActor->FindComponentByClass<UHoeMasteryComponent>() : nullptr;
	if (Mastery && Mastery->GetProfessionTier(Profession) < Def.MinCraftTier)
	{
		OutFailureReason = FString::Printf(TEXT("Нужна ступень «%s» %d, у вас %d"),
			UHoeMasteryComponent::GetProfessionDisplayName(Profession), Def.MinCraftTier, Mastery->GetProfessionTier(Profession));
		return false;
	}

	if (!Def.RequiredFactionId.IsNone() && Def.MinFactionStep > 0 && OwnerActor)
	{
		if (const UHoeFactionComponent* Factions = OwnerActor->FindComponentByClass<UHoeFactionComponent>())
		{
			const int32 CurStep = Factions->GetStepIndex(Def.RequiredFactionId);
			if (CurStep < Def.MinFactionStep)
			{
				OutFailureReason = FString::Printf(TEXT("Чертёж даёт фракция «%s» со ступени %d, у вас %d. Репутацию поднимают контракты"),
					*UHoeFactionComponent::GetFactionDisplayName(Def.RequiredFactionId).ToString(),
					Def.MinFactionStep, CurStep);
				return false;
			}
		}
	}

	return true;
}

bool UHoeInventoryComponent::TryCraft(FName RecipeId, FString* OutFailureReason)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return false;
	}

	FString Failure;
	if (!CanCraftRecipe(RecipeId, Failure))
	{
		if (OutFailureReason)
		{
			*OutFailureReason = Failure;
		}
		UE_LOG(LogHoeInventory, Log, TEXT("[HOE] Крафт отклонён (%s): %s"), *RecipeId.ToString(), *Failure);
		return false;
	}

	const FHoeItemDef* Def = FHoeCraftLibrary::Find(RecipeId);
	if (!Def)
	{
		return false;
	}

	TryConsume(FHoeCraftLibrary::BrassId(), Def->BrassCost);
	TryConsume(FHoeCraftLibrary::VeinId(), Def->VeinCost);
	for (const TPair<FName, int32>& Cost : Def->RawCost)
	{
		TryConsume(Cost.Key, Cost.Value);
	}
	AddItem(Def->Id, 1);

	// Тлен импланта приходит при вживлении, а не на верстаке.
	if (Def->TaintGain > 0 && !Def->bImplant)
	{
		if (UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>())
		{
			Taint->AddTaint(Def->TaintGain);
		}
	}
	if (UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
	{
		// Простая работа мастера уже не учит: расти можно только на вещах своего уровня.
		static constexpr int32 XpByGrade[FHoeCraftLibrary::GradeCount] = { 10, 12, 15, 20, 30 };
		const EHoeProfessionId Profession = Def->bImplant ? EHoeProfessionId::TinkerSurgeon : EHoeProfessionId::Blacksmith;
		const bool bTeaches = Mastery->GetProfessionTier(Profession) < FHoeCraftLibrary::GetGradeTeachCap(Def->Grade);
		const bool bFullWork = Def->IsGear() || Def->bImplant;
		Mastery->GrantProfessionXp(Profession, !bTeaches ? 1 : bFullWork ? XpByGrade[static_cast<int32>(Def->Grade)] : 5);
	}

	const int32 EquippedImplants = GetEquippedImplantCount();
	const int32 TotalWeight = GetTotalVeinWeight();
	if (UHoeMetricsLogger* Metrics = OwnerActor->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogItemCrafted(Def->Id, Def->DisplayName, false, EquippedImplants, TotalWeight);
	}

	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		if (OwnerChar->Story)
		{
			OwnerChar->Story->NoteCrafted(Def->Id);
		}
		OwnerChar->RefreshBodyVisuals();
		if (UHoeVwsCompartmentComponent* VwsComp = OwnerChar->FindComponentByClass<UHoeVwsCompartmentComponent>())
		{
			VwsComp->SyncEarnedTrophiesFromCharacter();
		}
		if (UWorld* CraftWorld = GetWorld())
		{
			UHoeSeasonSubsystem::AddContribution(CraftWorld, OwnerChar, EHoeCampaignRoleTrack::CraftAndLine, 15, TEXT("Ремесленная сборка"), true);
			if (UHoeCombatSettings::Get().bEnableAutoPersistence)
			{
				if (UHoePersistenceSubsystem* Persist = CraftWorld->GetSubsystem<UHoePersistenceSubsystem>())
				{
					Persist->SaveCharacterSnapshot(OwnerChar, TEXT("Craft"));
				}
			}
		}
	}

	UE_LOG(LogHoeInventory, Log, TEXT("[HOE] Скрафчено: %s (Тлен +%d, имплантов %d/8, вес жилы %d/%d)"),
		*Def->DisplayName, Def->TaintGain, EquippedImplants, TotalWeight, UHoeCombatSettings::Get().MaxVeinWeight);
	return true;
}

int32 UHoeInventoryComponent::CountOf(FName Id) const
{
	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Id == Id)
		{
			return Stack.Count;
		}
	}
	return 0;
}

bool UHoeInventoryComponent::HasAtLeast(FName Id, int32 Amount) const
{
	return CountOf(Id) >= Amount;
}

int32 UHoeInventoryComponent::GetDistinctItemCount() const
{
	const FName Brass = FHoeCraftLibrary::BrassId();
	const FName Vein = FHoeCraftLibrary::VeinId();

	int32 CraftedKinds = 0;
	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Count > 0 && Stack.Id != Brass && Stack.Id != Vein && !FHoeRawMaterials::Find(Stack.Id))
		{
			++CraftedKinds;
		}
	}
	return CraftedKinds;
}

void UHoeInventoryComponent::OnRep_Items()
{
	Broadcast();
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		OwnerChar->RefreshBodyVisuals();
	}
}

void UHoeInventoryComponent::OnRep_SelectedRecipe()
{
	Broadcast();
}

void UHoeInventoryComponent::Broadcast()
{
	OnInventoryChanged.Broadcast();
}
