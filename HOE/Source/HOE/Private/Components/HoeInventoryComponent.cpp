#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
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
}

void UHoeInventoryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeInventoryComponent, Items);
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

	const AActor* OwnerActor = GetOwner();
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();

	if (Def->bImplant)
	{
		if (CountOf(Def->Id) > 0)
		{
			OutFailureReason = FString::Printf(TEXT("«%s» уже вживлён в тело резонатора"), *Def->DisplayName);
			return false;
		}

		const int32 MaxInSlot = FHoeCraftLibrary::GetSlotMaxCount(Def->ImplantSlot);
		const int32 UsedInSlot = GetImplantCountInSlot(Def->ImplantSlot);
		if (MaxInSlot > 0 && UsedInSlot >= MaxInSlot)
		{
			OutFailureReason = FString::Printf(TEXT("Слот тела [%s] занят (%d/%d) — выбери другой раздел имплантов"),
				FHoeCraftLibrary::GetSlotName(Def->ImplantSlot), UsedInSlot, MaxInSlot);
			return false;
		}

		const int32 CurWeight = GetTotalVeinWeight();
		const UHoeMasteryComponent* Mastery = OwnerActor ? OwnerActor->FindComponentByClass<UHoeMasteryComponent>() : nullptr;
		const int32 EffectiveMaxWeight = (Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::CarverPact))
			? (S.MaxVeinWeight + 8)
			: S.MaxVeinWeight;
		if (CurWeight + Def->VeinWeight > EffectiveMaxWeight)
		{
			OutFailureReason = FString::Printf(TEXT("Превышен вес жилы (%d + %d > %d): запрет Синода (техника «Клеймо Резчика» даёт до %d)!"),
				CurWeight, Def->VeinWeight, EffectiveMaxWeight, S.MaxVeinWeight + 8);
			return false;
		}

		if (Def->TaintGain > 0 && S.bEnforceSliceTaintCap && OwnerActor)
		{
			if (const UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>())
			{
				if (Taint->GetTaint() >= Taint->GetMaxTaint())
				{
					OutFailureReason = FString::Printf(
						TEXT("Предел Тлена %d/%d: жила отторгает шов — очисти Тлен у Агры в Вагоне 3!"),
						Taint->GetTaint(), Taint->GetMaxTaint());
					return false;
				}
			}
		}
	}

	if (!Def->RequiredFactionId.IsNone() && Def->MinFactionStep > 0 && OwnerActor)
	{
		if (const UHoeFactionComponent* Factions = OwnerActor->FindComponentByClass<UHoeFactionComponent>())
		{
			const int32 CurStep = Factions->GetStepIndex(Def->RequiredFactionId);
			if (CurStep < Def->MinFactionStep)
			{
				OutFailureReason = FString::Printf(TEXT("Нужна лицензия «%s» ступень ≥%d (сейчас %d) — сдай контракт в кассу!"),
					*UHoeFactionComponent::GetFactionDisplayName(Def->RequiredFactionId).ToString(),
					Def->MinFactionStep, CurStep);
				return false;
			}
		}
	}

	const int32 HaveBrass = CountOf(FHoeCraftLibrary::BrassId());
	const int32 HaveVein = CountOf(FHoeCraftLibrary::VeinId());
	if (HaveBrass < Def->BrassCost || HaveVein < Def->VeinCost)
	{
		OutFailureReason = FString::Printf(TEXT("Не хватает: латунь %d/%d, жила %d/%d (нужно для «%s»)"),
			HaveBrass, Def->BrassCost, HaveVein, Def->VeinCost, *Def->DisplayName);
		return false;
	}

	for (const TPair<FName, int32>& Cost : Def->RawCost)
	{
		if (CountOf(Cost.Key) < Cost.Value)
		{
			const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Cost.Key);
			OutFailureReason = FString::Printf(TEXT("Не хватает: %s %d/%d"), Raw ? Raw->Name : *Cost.Key.ToString(), CountOf(Cost.Key), Cost.Value);
			return false;
		}
	}

	OutFailureReason.Reset();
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

	UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>();
	if (Def->TaintGain > 0)
	{
		const bool bSurgicalSeam = Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::SurgicalSeam);
		const int32 ActualTaintGain = FMath::Max(0, Def->TaintGain - (bSurgicalSeam ? 1 : 0));
		if (ActualTaintGain > 0)
		{
			if (UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>())
			{
				Taint->AddTaint(ActualTaintGain);
			}
		}
	}
	if (Mastery)
	{
		Mastery->GrantProfessionXp(Def->bImplant ? EHoeProfessionId::TinkerSurgeon : EHoeProfessionId::Blacksmith, Def->bImplant ? 15 : 10);
	}

	const int32 EquippedImplants = GetEquippedImplantCount();
	const int32 TotalWeight = GetTotalVeinWeight();

	if (UHoeMetricsLogger* Metrics = OwnerActor->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogItemCrafted(Def->Id, Def->DisplayName, Def->bImplant, EquippedImplants, TotalWeight);
	}

	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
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

float UHoeInventoryComponent::GetTotalDamageBonusPct() const
{
	float ImplantTotal = 0.0f;
	float BestGearDamage = 0.0f;

	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Count <= 0)
		{
			continue;
		}

		if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
		{
			if (Def->bImplant)
			{
				ImplantTotal += Def->DamageBonusPct;
			}
			else if (Def->DamageBonusPct > BestGearDamage)
			{
				BestGearDamage = Def->DamageBonusPct;
			}
		}
	}
	return ImplantTotal + BestGearDamage;
}

float UHoeInventoryComponent::GetTotalRegenBonusPct() const
{
	float ImplantTotal = 0.0f;
	float BestGearRegen = 0.0f;

	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Count <= 0)
		{
			continue;
		}

		if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
		{
			if (Def->bImplant)
			{
				ImplantTotal += Def->RegenBonusPct;
			}
			else if (Def->RegenBonusPct > BestGearRegen)
			{
				BestGearRegen = Def->RegenBonusPct;
			}
		}
	}
	return ImplantTotal + BestGearRegen;
}

int32 UHoeInventoryComponent::GetEquippedImplantCount() const
{
	int32 Count = 0;
	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Count > 0)
		{
			if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
			{
				if (Def->bImplant)
				{
					++Count;
				}
			}
		}
	}
	return Count;
}

int32 UHoeInventoryComponent::GetImplantCountInSlot(EHoeImplantSlot Slot) const
{
	if (Slot == EHoeImplantSlot::None)
	{
		return 0;
	}

	int32 Count = 0;
	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Count > 0)
		{
			if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
			{
				if (Def->bImplant && Def->ImplantSlot == Slot)
				{
					++Count;
				}
			}
		}
	}
	return Count;
}

int32 UHoeInventoryComponent::GetTotalVeinWeight() const
{
	int32 Total = 0;
	for (const FHoeItemStack& Stack : Items)
	{
		if (Stack.Count > 0)
		{
			if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
			{
				if (Def->bImplant)
				{
					Total += Def->VeinWeight;
				}
			}
		}
	}
	return Total;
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

void UHoeInventoryComponent::RestoreSnapshot(const TArray<FHoeItemStack>& InItems, FName InSelectedRecipeId)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	Items.Reset();
	for (const FHoeItemStack& Stack : InItems)
	{
		if (!Stack.Id.IsNone() && Stack.Count > 0)
		{
			Items.Add(Stack);
		}
	}

	if (FHoeCraftLibrary::Find(InSelectedRecipeId) != nullptr)
	{
		SelectedRecipeId = InSelectedRecipeId;
	}
	else
	{
		SelectedRecipeId = TEXT("BrassRivets");
	}
	Broadcast();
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
