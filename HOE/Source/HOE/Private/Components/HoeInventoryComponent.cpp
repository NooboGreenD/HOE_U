#include "Components/HoeInventoryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"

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
}

void UHoeInventoryComponent::BeginPlay()
{
	Super::BeginPlay();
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

bool UHoeInventoryComponent::TryCraft(FName RecipeId)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return false;
	}

	const FHoeItemDef* Def = FHoeCraftLibrary::Find(RecipeId);
	if (!Def)
	{
		UE_LOG(LogHoeInventory, Warning, TEXT("[HOE] Рецепт не найден: %s"), *RecipeId.ToString());
		return false;
	}

	if (!HasAtLeast(FHoeCraftLibrary::BrassId(), Def->BrassCost) || !HasAtLeast(FHoeCraftLibrary::VeinId(), Def->VeinCost))
	{
		UE_LOG(LogHoeInventory, Log, TEXT("[HOE] Не хватает ресурсов: %s (латунь %d, жила %d)"), *Def->DisplayName, Def->BrassCost, Def->VeinCost);
		return false;
	}

	TryConsume(FHoeCraftLibrary::BrassId(), Def->BrassCost);
	TryConsume(FHoeCraftLibrary::VeinId(), Def->VeinCost);
	AddItem(Def->Id, 1);

	if (Def->TaintGain > 0)
	{
		if (UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>())
		{
			Taint->AddTaint(Def->TaintGain);
		}
	}

	UE_LOG(LogHoeInventory, Log, TEXT("[HOE] Скрафчено: %s (Тлен +%d)"), *Def->DisplayName, Def->TaintGain);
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
	float Total = 0.0f;
	for (const FHoeItemStack& Stack : Items)
	{
		if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
		{
			if (Def->bImplant)
			{
				Total += Def->DamageBonusPct;
			}
		}
	}
	return Total;
}

float UHoeInventoryComponent::GetTotalRegenBonusPct() const
{
	float Total = 0.0f;
	for (const FHoeItemStack& Stack : Items)
	{
		if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id))
		{
			if (Def->bImplant)
			{
				Total += Def->RegenBonusPct;
			}
		}
	}
	return Total;
}

void UHoeInventoryComponent::OnRep_Items()
{
	Broadcast();
}

void UHoeInventoryComponent::Broadcast()
{
	OnInventoryChanged.Broadcast();
}
