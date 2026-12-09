// Экипировка, ношеные вещи и импланты игрока (docs/42). Стопки сумки и крафт: HoeInventoryComponent.cpp.

#include "Components/HoeInventoryComponent.h"

#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Interaction/HoeCraftingBench.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "PvP/HoeLootSatchel.h"
#include "Settings/HoeCombatSettings.h"
#include "Story/HoeStoryComponent.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeVwsCompartmentComponent.h"

#include "Engine/World.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeGear, Log, All);

namespace
{
	constexpr double StandReachCm = 400.0;
	/** До этого веса тело ничего не замечает. */
	constexpr float FreeLoad = 12.0f;
	constexpr float MaxArmourPct = 60.0f;

	double GetServerTime(const UWorld* World)
	{
		const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
		return GameState ? GameState->GetServerWorldTimeSeconds() : 0.0;
	}

	/** Команды проверки: только на сервере или в одиночной игре. */
	AHoeCharacter* GetTester(UWorld* World)
	{
		const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		AHoeCharacter* Character = Controller ? Cast<AHoeCharacter>(Controller->GetPawn()) : nullptr;
		return Character && Character->HasAuthority() ? Character : nullptr;
	}

	FAutoConsoleCommandWithWorldAndArgs CmdGive(TEXT("hoe.Give"), TEXT("Положить вещь в сумку: hoe.Give SynodSword-Rare 1. Без кода: по 40 штук всего сырья."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			AHoeCharacter* Tester = GetTester(World);
			if (!Tester)
			{
				return;
			}
			if (Args.Num() > 0)
			{
				const FName Id(*Args[0]);
				const bool bKnown = FHoeCraftLibrary::Find(Id) || FHoeRawMaterials::Find(Id) || Id == FHoeCraftLibrary::BrassId() || Id == FHoeCraftLibrary::VeinId();
				if (bKnown)
				{
					Tester->Inventory->AddItem(Id, FMath::Clamp(Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1, 1, 999));
				}
				else
				{
					UE_LOG(LogHoeGear, Warning, TEXT("[HOE] hoe.Give: нет вещи %s"), *Args[0]);
				}
				return;
			}
			Tester->Inventory->AddItem(FHoeCraftLibrary::BrassId(), 40);
			Tester->Inventory->AddItem(FHoeCraftLibrary::VeinId(), 40);
			for (const FHoeRawMaterial& Raw : FHoeRawMaterials::GetAll())
			{
				Tester->Inventory->AddItem(Raw.Id, 40);
			}
		}), ECVF_Cheat);

	FAutoConsoleCommandWithWorldAndArgs CmdSmith(TEXT("hoe.Smith"), TEXT("Прибавить ступеней Кузнецу и Жестянщику: hoe.Smith 30"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AHoeCharacter* Tester = GetTester(World); Tester && Args.Num() > 0)
			{
				const int32 Xp = FMath::Clamp(FCString::Atoi(*Args[0]), 0, UHoeMasteryComponent::MaxTier) * UHoeMasteryComponent::XpPerTier;
				Tester->Mastery->GrantProfessionXp(EHoeProfessionId::Blacksmith, Xp);
				Tester->Mastery->GrantProfessionXp(EHoeProfessionId::TinkerSurgeon, Xp);
			}
		}), ECVF_Cheat);

	FAutoConsoleCommandWithWorldAndArgs CmdWheels(TEXT("hoe.Wheels"), TEXT("Прибавить колёс: hoe.Wheels 200"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AHoeCharacter* Tester = GetTester(World); Tester && Args.Num() > 0)
			{
				Tester->Economy->AddWheels(FCString::Atoi(*Args[0]), TEXT("Проверка"));
			}
		}), ECVF_Cheat);

	FAutoConsoleCommandWithWorldAndArgs CmdRep(TEXT("hoe.Rep"), TEXT("Прибавить репутации фракции: hoe.Rep LatunSynod 40"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AHoeCharacter* Tester = GetTester(World); Tester && Args.Num() > 1)
			{
				Tester->Factions->AddRep(FName(*Args[0]), FCString::Atoi(*Args[1]));
			}
		}), ECVF_Cheat);
}

bool FHoeGear::IsBroken() const
{
	const FHoeItemDef* Def = GetDef();
	return Def && Def->Durability > 0 && Wear >= Def->Durability;
}

void UHoeInventoryComponent::EnsureWornSized()
{
	Worn.SetNum(FHoeCraftLibrary::PlaceCount);
}

const FHoeGear& UHoeInventoryComponent::GetGear(EHoeGearPlace Place) const
{
	static const FHoeGear Empty;
	const int32 Index = static_cast<int32>(Place);
	return Worn.IsValidIndex(Index) ? Worn[Index] : Empty;
}

const FHoeItemDef* UHoeInventoryComponent::GetShieldInHands() const
{
	const FHoeGear& Shield = GetGear(EHoeGearPlace::Shield);
	if (Shield.IsEmpty() || Shield.IsBroken())
	{
		return nullptr;
	}
	const FHoeItemDef* Weapon = GetWeaponInHands().GetDef();
	const bool bFreeHand = !Weapon || Weapon->WeaponKind == EHoeWeaponKind::Sword || Weapon->WeaponKind == EHoeWeaponKind::Blade;
	return bFreeHand ? Shield.GetDef() : nullptr;
}

bool UHoeInventoryComponent::HasTrait(EHoeGearTrait Trait) const
{
	const auto Has = [Trait](const FHoeGear& Gear)
	{
		const FHoeItemDef* Def = Gear.GetDef();
		return Def && Def->Trait == Trait && !Gear.IsBroken();
	};
	const FHoeItemDef* Shield = GetShieldInHands();
	return Has(GetWeaponInHands()) || (Shield && Shield->Trait == Trait)
		|| Has(GetGear(EHoeGearPlace::Head)) || Has(GetGear(EHoeGearPlace::Chest)) || Has(GetGear(EHoeGearPlace::Hands)) || Has(GetGear(EHoeGearPlace::Legs));
}

EHoeGearPlace UHoeInventoryComponent::FindPlaceFor(const FHoeItemDef& Def) const
{
	if (Def.WeaponKind == EHoeWeaponKind::Shield)
	{
		return EHoeGearPlace::Shield;
	}
	if (Def.IsWeapon())
	{
		// Сначала пустое место, потом то, что в руках.
		if (GetGear(EHoeGearPlace::Weapon).IsEmpty())
		{
			return EHoeGearPlace::Weapon;
		}
		if (GetGear(EHoeGearPlace::SpareWeapon).IsEmpty() || bSpareInHands)
		{
			return EHoeGearPlace::SpareWeapon;
		}
		return EHoeGearPlace::Weapon;
	}
	return Def.IsArmour() ? Def.ArmourPlace : EHoeGearPlace::Count;
}

float UHoeInventoryComponent::GetArmourPct() const
{
	float Total = 0.0f;
	for (const FHoeGear& Gear : Worn)
	{
		const FHoeItemDef* Def = Gear.GetDef();
		if (Def && Def->IsArmour() && !Gear.IsBroken())
		{
			Total += Def->Armour;
		}
	}
	return FMath::Min(Total, MaxArmourPct);
}

float UHoeInventoryComponent::GetGearLoad() const
{
	float Total = 0.0f;
	for (const FHoeGear& Gear : Worn)
	{
		const FHoeItemDef* Def = Gear.GetDef();
		Total += Def ? Def->Load : 0.0f;
	}
	return Total;
}

float UHoeInventoryComponent::SumImplants(float FHoeItemDef::* Field) const
{
	float Total = 0.0f;
	for (const FName Id : Implants)
	{
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
		Total += Def ? Def->*Field : 0.0f;
	}
	return Total;
}

float UHoeInventoryComponent::GetExtraLoad() const
{
	return HasTrait(EHoeGearTrait::SteamFrame) ? 0.0f : FMath::Max(0.0f, GetGearLoad() - FreeLoad - SumImplants(&FHoeItemDef::CarryBonus));
}

float UHoeInventoryComponent::GetMoveSpeedMultiplier() const
{
	return 1.0f - FMath::Min(0.16f, GetExtraLoad() * 0.006f) + SumImplants(&FHoeItemDef::MoveBonusPct) * 0.01f;
}

float UHoeInventoryComponent::GetJumpBonusPct() const
{
	return SumImplants(&FHoeItemDef::JumpBonusPct);
}

float UHoeInventoryComponent::GetDodgeCostMultiplier() const
{
	return 1.0f + FMath::Min(0.5f, GetExtraLoad() * 0.018f);
}

float UHoeInventoryComponent::GetFoodSecondsLeft() const
{
	return FoodRegenPct > 0.0f ? FMath::Max(0.0f, static_cast<float>(FoodUntil - GetServerTime(GetWorld()))) : 0.0f;
}

float UHoeInventoryComponent::GetFoodRegenPct() const
{
	return GetFoodSecondsLeft() > 0.0f ? FoodRegenPct : 0.0f;
}

float UHoeInventoryComponent::GetTotalDamageBonusPct() const
{
	float Total = SumImplants(&FHoeItemDef::DamageBonusPct);
	const FHoeGear& Weapon = GetWeaponInHands();
	const FHoeItemDef* WeaponDef = Weapon.GetDef();
	if (WeaponDef && !Weapon.IsBroken())
	{
		Total += WeaponDef->DamageBonusPct;
		const UHoeTaintComponent* Taint = WeaponDef->Trait == EHoeGearTrait::TaintEdge ? GetOwner()->FindComponentByClass<UHoeTaintComponent>() : nullptr;
		Total += Taint ? Taint->GetTaint() * 0.25f : 0.0f;
	}
	return Total;
}

float UHoeInventoryComponent::GetTotalRegenBonusPct() const
{
	float Total = GetFoodRegenPct() + SumImplants(&FHoeItemDef::RegenBonusPct);
	for (const FHoeGear& Gear : Worn)
	{
		const FHoeItemDef* Def = Gear.GetDef();
		// Сломанный доспех всё ещё тяжёлый, но уже не греет.
		if (Def && Def->IsArmour() && (Def->RegenBonusPct < 0.0f || !Gear.IsBroken()))
		{
			Total += Def->RegenBonusPct;
		}
	}
	return Total;
}

int32 UHoeInventoryComponent::GetEquippedImplantCount() const
{
	return Implants.FilterByPredicate([](FName Id) { return !Id.IsNone(); }).Num();
}

int32 UHoeInventoryComponent::FindFreeSocket(EHoeImplantSlot Slot) const
{
	for (int32 Socket = 0; Socket < FHoeCraftLibrary::TotalBodySlots; ++Socket)
	{
		if (FHoeCraftLibrary::GetSocketSlot(Socket) == Slot && GetImplant(Socket).IsNone())
		{
			return Socket;
		}
	}
	return INDEX_NONE;
}

bool UHoeInventoryComponent::PutImplant(const FHoeItemDef& Def, int32 Wanted)
{
	const bool bWantedFits = FHoeCraftLibrary::GetSocketSlot(Wanted) == Def.ImplantSlot && GetImplant(Wanted).IsNone();
	const int32 Socket = bWantedFits ? Wanted : FindFreeSocket(Def.ImplantSlot);
	if (Socket == INDEX_NONE)
	{
		return false;
	}
	Implants.SetNum(FHoeCraftLibrary::TotalBodySlots);
	Implants[Socket] = Def.Id;
	return true;
}

int32 UHoeInventoryComponent::GetImplantCountInSlot(EHoeImplantSlot Slot) const
{
	int32 Count = 0;
	for (const FName Id : Implants)
	{
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
		Count += Def && Def->ImplantSlot == Slot ? 1 : 0;
	}
	return Count;
}

int32 UHoeInventoryComponent::GetTotalVeinWeight() const
{
	int32 Total = 0;
	for (const FName Id : Implants)
	{
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
		Total += Def ? Def->VeinWeight : 0;
	}
	return Total;
}

int32 UHoeInventoryComponent::GetMaxVeinWeight() const
{
	const UHoeMasteryComponent* Mastery = GetOwner() ? GetOwner()->FindComponentByClass<UHoeMasteryComponent>() : nullptr;
	return UHoeCombatSettings::Get().MaxVeinWeight + (Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::CarverPact) ? 8 : 0);
}

bool UHoeInventoryComponent::OwnsUnique(FName Id) const
{
	const auto Same = [Id](const FHoeGear& Gear) { return Gear.Id == Id; };
	return CountOf(Id) > 0 || Worn.ContainsByPredicate(Same) || UsedGear.ContainsByPredicate(Same);
}

bool UHoeInventoryComponent::IsStandNear(TSubclassOf<AHoeInteractable> StandClass) const
{
	const UHoeInteractableRegistry* Registry = GetWorld() ? GetWorld()->GetSubsystem<UHoeInteractableRegistry>() : nullptr;
	if (!Registry || !GetOwner())
	{
		return false;
	}
	const FVector Here = GetOwner()->GetActorLocation();
	return Registry->GetAllActive().ContainsByPredicate([Here, StandClass](const AHoeInteractable* Stand)
	{
		return Stand && Stand->IsA(StandClass) && FVector::DistSquared(Stand->GetActorLocation(), Here) < FMath::Square(StandReachCm);
	});
}

bool UHoeInventoryComponent::IsRefValid(const FHoeItemRef& Ref) const
{
	if (Ref.Id.IsNone())
	{
		return false;
	}
	switch (Ref.Store)
	{
		case EHoeItemStore::Bag:  return CountOf(Ref.Id) > 0;
		case EHoeItemStore::Used: return UsedGear.IsValidIndex(Ref.Index) && UsedGear[Ref.Index].Id == Ref.Id;
		case EHoeItemStore::Worn: return Worn.IsValidIndex(Ref.Index) && Worn[Ref.Index].Id == Ref.Id;
		case EHoeItemStore::Body: return Implants.IsValidIndex(Ref.Index) && Implants[Ref.Index] == Ref.Id;
		default:                  return false;
	}
}

int32 UHoeInventoryComponent::GetRefWear(const FHoeItemRef& Ref) const
{
	return Ref.Store == EHoeItemStore::Used ? UsedGear[Ref.Index].Wear : Ref.Store == EHoeItemStore::Worn ? Worn[Ref.Index].Wear : 0;
}

int32 UHoeInventoryComponent::GetRepairBrass(const FHoeGear& Gear)
{
	const FHoeItemDef* Def = Gear.GetDef();
	if (!Def || Def->Durability <= 0 || Gear.Wear <= 0)
	{
		return 0;
	}
	const float Share = FMath::Min(1.0f, static_cast<float>(Gear.Wear) / Def->Durability);
	return FMath::Max(1, FMath::CeilToInt(Share * (2 + 2 * static_cast<int32>(Def->Grade))));
}

bool UHoeInventoryComponent::CanDo(EHoeItemAction Action, const FHoeItemRef& Ref, EHoeGearPlace Place, FString& OutReason) const
{
	OutReason.Reset();
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Ref.Id);
	if (!IsRefValid(Ref))
	{
		OutReason = TEXT("Этой вещи здесь уже нет");
		return false;
	}
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	const UHoeHealthComponent* Health = GetOwner()->FindComponentByClass<UHoeHealthComponent>();
	if (Health && !Health->IsAlive())
	{
		OutReason = TEXT("Сначала встаньте на ноги");
		return false;
	}
	const bool bInBag = Ref.Store == EHoeItemStore::Bag || Ref.Store == EHoeItemStore::Used;
	const UHoeStoryComponent* Story = GetOwner()->FindComponentByClass<UHoeStoryComponent>();
	const bool bForStory = Story && Story->KeepsItem(Ref.Id);

	switch (Action)
	{
		case EHoeItemAction::Equip:
			if (!Def || !Def->IsGear() || Ref.Store == EHoeItemStore::Body || (Place != EHoeGearPlace::Count && !Def->FitsPlace(Place)))
			{
				OutReason = Def && Def->bImplant ? TEXT("Имплант не надевают: его вживляют в лазарете") : TEXT("Сюда это не надеть");
				return false;
			}
			return true;

		case EHoeItemAction::Unequip:
			return Ref.Store == EHoeItemStore::Worn;

		case EHoeItemAction::Use:
			if (!Def || !Def->IsUsable() || Ref.Store != EHoeItemStore::Bag)
			{
				OutReason = TEXT("Это не применяют");
				return false;
			}
			return true;

		case EHoeItemAction::Drop:
		case EHoeItemAction::DropAll:
			if (bInBag && bForStory)
			{
				OutReason = TEXT("Эта вещь нужна для задания");
				return false;
			}
			return bInBag;

		case EHoeItemAction::Repair:
		{
			FHoeGear Gear;
			Gear.Id = Ref.Id;
			Gear.Wear = GetRefWear(Ref);
			if (Gear.Wear <= 0)
			{
				OutReason = TEXT("Вещь целая");
				return false;
			}
			if (!IsStandNear(AHoeCraftingBench::StaticClass()))
			{
				OutReason = TEXT("Чинят у верстака");
				return false;
			}
			if (CountOf(FHoeCraftLibrary::BrassId()) < GetRepairBrass(Gear))
			{
				OutReason = FString::Printf(TEXT("Нужно латуни: %d"), GetRepairBrass(Gear));
				return false;
			}
			return true;
		}

		case EHoeItemAction::Salvage:
			if (!Def || !bInBag || (!Def->IsGear() && !Def->bImplant))
			{
				OutReason = TEXT("Это не разбирают");
				return false;
			}
			if (bForStory)
			{
				OutReason = TEXT("Эта вещь нужна для задания");
				return false;
			}
			if (!IsStandNear(AHoeCraftingBench::StaticClass()))
			{
				OutReason = TEXT("Разбирают у верстака");
				return false;
			}
			return true;

		case EHoeItemAction::Install:
		{
			if (!Def || !Def->bImplant || Ref.Store != EHoeItemStore::Bag)
			{
				OutReason = TEXT("Это не имплант");
				return false;
			}
			if (!IsStandNear(AHoeInfirmaryTable::StaticClass()))
			{
				OutReason = TEXT("Вживляют только в лазарете: в поселении или в третьем вагоне Состава");
				return false;
			}
			if (FindFreeSocket(Def->ImplantSlot) == INDEX_NONE)
			{
				OutReason = FString::Printf(TEXT("Слот занят: %s. Сначала выньте старый имплант"), *FString(FHoeCraftLibrary::GetSlotName(Def->ImplantSlot)).ToLower());
				return false;
			}
			if (GetTotalVeinWeight() + Def->VeinWeight > GetMaxVeinWeight())
			{
				OutReason = FString::Printf(TEXT("Вес жилы %d + %d больше %d: Синод запрещает"), GetTotalVeinWeight(), Def->VeinWeight, GetMaxVeinWeight());
				return false;
			}
			const UHoeTaintComponent* Taint = GetOwner()->FindComponentByClass<UHoeTaintComponent>();
			if (Taint && Def->TaintGain > 0 && S.bEnforceSliceTaintCap && Taint->GetTaint() >= Taint->GetMaxTaint())
			{
				OutReason = TEXT("Тлен на пределе, жила отторгает шов. Сначала лечение");
				return false;
			}
			if (CountOf(FHoeCraftLibrary::BrassId()) < S.InfirmaryBrassCost)
			{
				OutReason = FString::Printf(TEXT("Нужно латуни на скобы: %d"), S.InfirmaryBrassCost);
				return false;
			}
			return true;
		}

		case EHoeItemAction::Extract:
			if (Ref.Store != EHoeItemStore::Body)
			{
				return false;
			}
			if (!IsStandNear(AHoeInfirmaryTable::StaticClass()))
			{
				OutReason = TEXT("Вынимают только в лазарете");
				return false;
			}
			if (CountOf(FHoeCraftLibrary::BrassId()) < S.InfirmaryBrassCost)
			{
				OutReason = FString::Printf(TEXT("Нужно латуни на скобы: %d"), S.InfirmaryBrassCost);
				return false;
			}
			return true;

		case EHoeItemAction::Upgrade:
		{
			const FHoeItemDef* Next = Def ? FHoeCraftLibrary::GetUpgrade(*Def) : nullptr;
			if (!Next)
			{
				OutReason = TEXT("Лучше этот имплант уже не сделать");
				return false;
			}
			if (!IsStandNear(AHoeInfirmaryTable::StaticClass()))
			{
				OutReason = TEXT("Улучшают только в лазарете");
				return false;
			}
			if (!HasCraftRights(*Next, OutReason))
			{
				return false;
			}
			for (const TPair<FName, int32>& Cost : FHoeCraftLibrary::GetUpgradeCost(*Def, *Next))
			{
				if (CountOf(Cost.Key) < Cost.Value)
				{
					OutReason = FString::Printf(TEXT("Не хватает: %s %d/%d"), *FHoeCraftLibrary::GetItemName(Cost.Key).ToLower(), CountOf(Cost.Key), Cost.Value);
					return false;
				}
			}
			return true;
		}
	}
	return false;
}

void UHoeInventoryComponent::RequestAction(EHoeItemAction Action, const FHoeItemRef& Ref, EHoeGearPlace Place)
{
	// На сервере и в одиночной игре RPC исполняется сразу.
	ServerItemAction(Action, Ref, Place);
}

void UHoeInventoryComponent::ServerItemAction_Implementation(EHoeItemAction Action, FHoeItemRef Ref, EHoeGearPlace Place)
{
	FString Reason;
	if (!CanDo(Action, Ref, Place, Reason))
	{
		if (!Reason.IsEmpty())
		{
			AHoeCharacter::NotifyActorToast(GetOwner(), 156, 3.5f, FColor::Orange, Reason);
		}
		return;
	}
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Ref.Id);
	switch (Action)
	{
		case EHoeItemAction::Equip:
			Equip(Ref, Place);
			break;
		case EHoeItemAction::Unequip:
			AddGear(Take(Ref));
			break;
		case EHoeItemAction::Use:
			Use(*Def);
			break;
		case EHoeItemAction::Drop:
			Drop(Ref, 1);
			break;
		case EHoeItemAction::DropAll:
			Drop(Ref, Ref.Store == EHoeItemStore::Bag ? CountOf(Ref.Id) : 1);
			break;
		case EHoeItemAction::Repair:
		{
			FHoeGear& Gear = Ref.Store == EHoeItemStore::Worn ? Worn[Ref.Index] : UsedGear[Ref.Index];
			TryConsume(FHoeCraftLibrary::BrassId(), GetRepairBrass(Gear));
			Gear.Wear = 0;
			if (Ref.Store == EHoeItemStore::Used)
			{
				AddGear(Take(Ref));
			}
			AHoeCharacter::NotifyActorToast(GetOwner(), 155, 3.0f, FColor::Green, FString::Printf(TEXT("Починено: %s"), *Def->DisplayName));
			break;
		}
		case EHoeItemAction::Salvage:
			Salvage(Ref, *Def);
			break;
		case EHoeItemAction::Install:
			Install(*Def);
			break;
		case EHoeItemAction::Extract:
			Extract(Ref, *Def);
			break;
		case EHoeItemAction::Upgrade:
			Upgrade(Ref, *Def);
			break;
	}
	AfterGearChange(TEXT("Gear"));
}

void UHoeInventoryComponent::SwapWeapons()
{
	ServerSwapWeapons();
}

void UHoeInventoryComponent::ServerSwapWeapons_Implementation()
{
	const FHoeGear& Other = GetGear(bSpareInHands ? EHoeGearPlace::Weapon : EHoeGearPlace::SpareWeapon);
	if (Other.IsEmpty() && GetWeaponInHands().IsEmpty())
	{
		AHoeCharacter::NotifyActorToast(GetOwner(), 198, 3.0f, FColor::Silver, TEXT("Оружия нет: наденьте его в сумке (I)"));
		return;
	}
	bSpareInHands = !bSpareInHands;
	const FHoeItemDef* Def = GetWeaponInHands().GetDef();
	UHoeAudioTactileSubsystem::NotifyActorFeedback(GetOwner(), EHoeSoundCue::ParryClang, EHoeTactileImpulse::None, 0.45f);
	AHoeCharacter::NotifyActorToast(GetOwner(), 198, 2.5f, FColor::Yellow, Def ? FHoeCraftLibrary::GetFullName(*Def) : FString(TEXT("Пустые руки")));
	AfterGearChange(nullptr);
}

FHoeGear UHoeInventoryComponent::Take(const FHoeItemRef& Ref)
{
	FHoeGear Result;
	switch (Ref.Store)
	{
		case EHoeItemStore::Bag:
			if (TryConsume(Ref.Id, 1))
			{
				Result.Id = Ref.Id;
			}
			break;
		case EHoeItemStore::Used:
			Result = UsedGear[Ref.Index];
			UsedGear.RemoveAt(Ref.Index);
			break;
		case EHoeItemStore::Worn:
			Result = Worn[Ref.Index];
			Worn[Ref.Index] = FHoeGear();
			break;
		default:
			break;
	}
	return Result;
}

void UHoeInventoryComponent::AddGear(const FHoeGear& Gear)
{
	if (Gear.IsEmpty())
	{
		return;
	}
	if (Gear.Wear > 0)
	{
		UsedGear.Add(Gear);
		Broadcast();
	}
	else
	{
		AddItem(Gear.Id, 1);
	}
}

void UHoeInventoryComponent::Equip(const FHoeItemRef& Ref, EHoeGearPlace Place)
{
	const FHoeItemDef* Def = FHoeCraftLibrary::Find(Ref.Id);
	const EHoeGearPlace Target = Place == EHoeGearPlace::Count ? FindPlaceFor(*Def) : Place;
	const int32 Index = static_cast<int32>(Target);
	if (!Worn.IsValidIndex(Index) || (Ref.Store == EHoeItemStore::Worn && Ref.Index == Index))
	{
		return;
	}
	const FHoeGear New = Take(Ref);
	const FHoeGear Old = Worn[Index];
	Worn[Index] = New;
	if (Ref.Store == EHoeItemStore::Worn)
	{
		// Основное и запасное оружие меняются местами.
		Worn[Ref.Index] = Old;
	}
	else
	{
		AddGear(Old);
	}
	// Надетое в пустые руки сразу в руках.
	if (Def->FitsPlace(EHoeGearPlace::Weapon) && GetWeaponInHands().IsEmpty())
	{
		bSpareInHands = Target == EHoeGearPlace::SpareWeapon;
	}
	UHoeAudioTactileSubsystem::NotifyActorFeedback(GetOwner(), EHoeSoundCue::TimberCreak, EHoeTactileImpulse::None, 0.4f);
}

void UHoeInventoryComponent::Use(const FHoeItemDef& Def)
{
	UHoeHealthComponent* Health = GetOwner()->FindComponentByClass<UHoeHealthComponent>();
	UHoeTaintComponent* Taint = GetOwner()->FindComponentByClass<UHoeTaintComponent>();
	const bool bHeals = Def.HealAmount > 0.0f && Health && Health->GetCurrent() < Health->GetMax();
	const bool bCleanses = Def.TaintCleanse > 0 && Taint && Taint->GetTaint() > 0;
	const bool bFeeds = Def.RegenBonusPct > 0.0f && (Def.RegenBonusPct > GetFoodRegenPct() || GetFoodSecondsLeft() < FHoeCraftLibrary::FoodSeconds * 0.5f);
	if (!bHeals && !bCleanses && !bFeeds)
	{
		AHoeCharacter::NotifyActorToast(GetOwner(), 156, 3.0f, FColor::Silver, TEXT("Сейчас это не поможет"));
		return;
	}
	if (!TryConsume(Def.Id, 1))
	{
		return;
	}
	TArray<FString> Effects;
	if (bHeals)
	{
		const float Before = Health->GetCurrent();
		Health->RestoreCurrentHealth(FMath::Min(Health->GetMax(), Before + Def.HealAmount));
		Effects.Add(FString::Printf(TEXT("здоровье +%.0f"), Health->GetCurrent() - Before));
	}
	if (bCleanses)
	{
		Taint->ReduceTaint(Def.TaintCleanse);
		Effects.Add(FString::Printf(TEXT("Тлен −%d"), Def.TaintCleanse));
	}
	if (bFeeds)
	{
		FoodRegenPct = Def.RegenBonusPct;
		FoodUntil = GetServerTime(GetWorld()) + FHoeCraftLibrary::FoodSeconds;
		Effects.Add(FString::Printf(TEXT("стамина +%.0f%% на 10 минут"), FoodRegenPct));
	}
	AHoeCharacter::NotifyActorToast(GetOwner(), 155, 3.5f, FColor::Green, FString::Printf(TEXT("%s: %s"), *Def.DisplayName, *FString::Join(Effects, TEXT(", "))));
}

void UHoeInventoryComponent::Drop(const FHoeItemRef& Ref, int32 Count)
{
	TArray<FHoeItemStack> Stacks;
	TArray<FHoeGear> Gear;
	if (Ref.Store == EHoeItemStore::Used)
	{
		Gear.Add(Take(Ref));
	}
	else if (TryConsume(Ref.Id, Count))
	{
		FHoeItemStack& Stack = Stacks.AddDefaulted_GetRef();
		Stack.Id = Ref.Id;
		Stack.Count = Count;
	}
	const AActor* OwnerActor = GetOwner();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	const FVector Feet = OwnerActor->GetActorLocation() + OwnerActor->GetActorForwardVector() * 70.0f - FVector(0.0, 0.0, 88.0);
	if (AHoeLootSatchel* Satchel = GetWorld()->SpawnActor<AHoeLootSatchel>(Feet, FRotator::ZeroRotator, Params))
	{
		const UHoeSocialEconomyComponent* Economy = OwnerActor->FindComponentByClass<UHoeSocialEconomyComponent>();
		Satchel->InitializeDroppedLoot(Economy ? Economy->GetCallsign() : FString(), Stacks, 0, false, Gear);
		// На ходу поезда и парома тюк остаётся на том полу, где его бросили.
		if (AActor* Floor = APawn::GetMovementBaseActor(Cast<APawn>(OwnerActor)); Floor && Floor->IsRootComponentMovable())
		{
			Satchel->AttachToActor(Floor, FAttachmentTransformRules::KeepWorldTransform);
		}
	}
}

void UHoeInventoryComponent::Salvage(const FHoeItemRef& Ref, const FHoeItemDef& Def)
{
	const int32 Wear = GetRefWear(Ref);
	Take(Ref);
	// Возвращается половина, из изношенной вещи меньше. Жила и лигатура не переживают разборки.
	const float Share = 0.5f * (Def.Durability > 0 ? 1.0f - 0.6f * FMath::Min(1.0f, static_cast<float>(Wear) / Def.Durability) : 1.0f);
	TArray<FString> Got;
	const auto Return = [this, &Got](FName Id, int32 Count)
	{
		if (Count > 0)
		{
			AddItem(Id, Count);
			Got.Add(FString::Printf(TEXT("%s %d"), *FHoeCraftLibrary::GetItemName(Id).ToLower(), Count));
		}
	};
	Return(FHoeCraftLibrary::BrassId(), FMath::Max(1, FMath::FloorToInt(Def.BrassCost * Share)));
	for (const TPair<FName, int32>& Cost : Def.RawCost)
	{
		if (Cost.Key != TEXT("LiveLigature") && Cost.Key != TEXT("OkovyeSeal"))
		{
			Return(Cost.Key, FMath::FloorToInt(Cost.Value * Share));
		}
	}
	AHoeCharacter::NotifyActorToast(GetOwner(), 155, 4.0f, FColor::Green, FString::Printf(TEXT("Разобрано: %s. Вернулось: %s"), *Def.DisplayName, *FString::Join(Got, TEXT(", "))));
}

void UHoeInventoryComponent::Install(const FHoeItemDef& Def)
{
	AActor* OwnerActor = GetOwner();
	TryConsume(FHoeCraftLibrary::BrassId(), UHoeCombatSettings::Get().InfirmaryBrassCost);
	TryConsume(Def.Id, 1);
	PutImplant(Def, INDEX_NONE);

	const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>();
	const int32 TaintGain = FMath::Max(0, Def.TaintGain - (Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::SurgicalSeam) ? 1 : 0));
	if (UHoeTaintComponent* Taint = OwnerActor->FindComponentByClass<UHoeTaintComponent>(); Taint && TaintGain > 0)
	{
		Taint->AddTaint(TaintGain);
	}
	if (UHoeMetricsLogger* Metrics = OwnerActor->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogItemCrafted(Def.Id, Def.DisplayName, true, GetEquippedImplantCount(), GetTotalVeinWeight());
	}
	if (UHoeVwsCompartmentComponent* Compartment = OwnerActor->FindComponentByClass<UHoeVwsCompartmentComponent>())
	{
		Compartment->SyncEarnedTrophiesFromCharacter();
	}
	UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::BrassAntlerRing, EHoeTactileImpulse::ParrySpark, 0.6f);
	AHoeCharacter::NotifyActorToast(OwnerActor, 155, 4.0f, FColor::Green,
		FString::Printf(TEXT("Вживлено: %s. Вес жилы %d из %d, Тлен +%d"), *Def.DisplayName, GetTotalVeinWeight(), GetMaxVeinWeight(), TaintGain));
}

void UHoeInventoryComponent::Extract(const FHoeItemRef& Ref, const FHoeItemDef& Def)
{
	TryConsume(FHoeCraftLibrary::BrassId(), UHoeCombatSettings::Get().InfirmaryBrassCost);
	Implants[Ref.Index] = NAME_None;
	AddItem(Ref.Id, 1);
	AHoeCharacter::NotifyActorToast(GetOwner(), 155, 4.0f, FColor::Green, FString::Printf(TEXT("Вынуто: %s. Имплант в сумке, Тлен остался"), *Def.DisplayName));
}

void UHoeInventoryComponent::Upgrade(const FHoeItemRef& Ref, const FHoeItemDef& Def)
{
	const FHoeItemDef& Next = *FHoeCraftLibrary::GetUpgrade(Def);
	for (const TPair<FName, int32>& Cost : FHoeCraftLibrary::GetUpgradeCost(Def, Next))
	{
		TryConsume(Cost.Key, Cost.Value);
	}
	if (Ref.Store == EHoeItemStore::Body)
	{
		Implants[Ref.Index] = Next.Id;
	}
	else
	{
		TryConsume(Def.Id, 1);
		AddItem(Next.Id, 1);
	}
	if (UHoeMasteryComponent* Mastery = GetOwner()->FindComponentByClass<UHoeMasteryComponent>())
	{
		const bool bTeaches = Mastery->GetProfessionTier(EHoeProfessionId::TinkerSurgeon) < FHoeCraftLibrary::GetGradeTeachCap(Next.Grade);
		Mastery->GrantProfessionXp(EHoeProfessionId::TinkerSurgeon, bTeaches ? 6 + 2 * static_cast<int32>(Next.Grade) : 1);
	}
	UHoeAudioTactileSubsystem::NotifyActorFeedback(GetOwner(), EHoeSoundCue::BrassAntlerRing, EHoeTactileImpulse::ParrySpark, 0.6f);
	AHoeCharacter::NotifyActorToast(GetOwner(), 155, 4.0f, FColor::Green, FString::Printf(TEXT("Улучшено: %s"), *FHoeCraftLibrary::GetFullName(Next)));
}

void UHoeInventoryComponent::WearGear(EHoeGearPlace Place, int32 Amount)
{
	const int32 Index = static_cast<int32>(Place);
	if (!GetOwner()->HasAuthority() || !Worn.IsValidIndex(Index) || Worn[Index].IsEmpty() || Worn[Index].IsBroken())
	{
		return;
	}
	FHoeGear& Gear = Worn[Index];
	const FHoeItemDef* Def = Gear.GetDef();
	if (!Def || Def->Durability <= 0)
	{
		return;
	}
	const int32 Before = Def->Durability - Gear.Wear;
	Gear.Wear = FMath::Min(Def->Durability, Gear.Wear + Amount);
	const int32 After = Def->Durability - Gear.Wear;
	if (After == 0)
	{
		AHoeCharacter::NotifyActorToast(GetOwner(), 156, 5.0f, FColor::Red, FString::Printf(TEXT("Сломано: %s. Чинят у верстака"), *Def->DisplayName));
		AfterGearChange(TEXT("GearBroken"));
	}
	else if (Before * 5 >= Def->Durability && After * 5 < Def->Durability)
	{
		AHoeCharacter::NotifyActorToast(GetOwner(), 156, 4.0f, FColor::Orange, FString::Printf(TEXT("Скоро сломается: %s"), *Def->DisplayName));
	}
	Broadcast();
}

void UHoeInventoryComponent::WearRandomArmour()
{
	TArray<EHoeGearPlace, TInlineAllocator<4>> Places;
	for (const EHoeGearPlace Place : { EHoeGearPlace::Head, EHoeGearPlace::Chest, EHoeGearPlace::Hands, EHoeGearPlace::Legs })
	{
		if (!GetGear(Place).IsEmpty() && !GetGear(Place).IsBroken())
		{
			Places.Add(Place);
		}
	}
	if (Places.Num() > 0)
	{
		WearGear(Places[FMath::RandRange(0, Places.Num() - 1)], 1);
	}
}

void UHoeInventoryComponent::GiveStarterKit()
{
	if (!GetOwner()->HasAuthority() || Worn.ContainsByPredicate([](const FHoeGear& Gear) { return !Gear.IsEmpty(); }))
	{
		return;
	}
	const auto Put = [this](EHoeGearPlace Place, const TCHAR* Pattern)
	{
		Worn[static_cast<int32>(Place)].Id = FHoeCraftLibrary::MakeGradeId(Pattern, EHoeItemGrade::Samovar);
	};
	Put(EHoeGearPlace::Weapon, TEXT("BaronSabre"));
	Put(EHoeGearPlace::SpareWeapon, TEXT("EmpireRifle"));
	Put(EHoeGearPlace::Shield, TEXT("BoilerShield"));
	Put(EHoeGearPlace::Chest, TEXT("CarverJacket"));
	Put(EHoeGearPlace::Legs, TEXT("TrackBoots"));
	AfterGearChange(nullptr);
}

TArray<FHoeGear> UHoeInventoryComponent::StripForLoot(FName ProtectedId, bool& bInOutProtectedSaved)
{
	TArray<FHoeGear> Lost;
	const auto Keep = [ProtectedId, &bInOutProtectedSaved](const FHoeGear& Gear)
	{
		if (bInOutProtectedSaved || (!ProtectedId.IsNone() && Gear.Id != ProtectedId))
		{
			return false;
		}
		bInOutProtectedSaved = true;
		return true;
	};
	for (FHoeGear& Gear : Worn)
	{
		if (!Gear.IsEmpty() && !Keep(Gear))
		{
			Lost.Add(Gear);
			Gear = FHoeGear();
		}
	}
	for (int32 Index = UsedGear.Num() - 1; Index >= 0; --Index)
	{
		if (!Keep(UsedGear[Index]))
		{
			Lost.Add(UsedGear[Index]);
			UsedGear.RemoveAt(Index);
		}
	}
	AfterGearChange(nullptr);
	return Lost;
}

void UHoeInventoryComponent::AfterGearChange(const TCHAR* Reason)
{
	Broadcast();
	AHoeCharacter* Character = Cast<AHoeCharacter>(GetOwner());
	if (!Character)
	{
		return;
	}
	if (UHoeCombatComponent* Combat = Character->FindComponentByClass<UHoeCombatComponent>())
	{
		Combat->RefreshWeapon();
	}
	Character->ApplyCameraAimState();
	Character->RefreshBodyVisuals();
	UHoePersistenceSubsystem* Persistence = Reason && UHoeCombatSettings::Get().bEnableAutoPersistence && GetWorld() ? GetWorld()->GetSubsystem<UHoePersistenceSubsystem>() : nullptr;
	if (Persistence)
	{
		Persistence->SaveCharacterSnapshot(Character, Reason);
	}
}

FHoeGearSnapshot UHoeInventoryComponent::GetGearSnapshot() const
{
	FHoeGearSnapshot Snapshot;
	Snapshot.Worn = Worn;
	Snapshot.Used = UsedGear;
	Snapshot.Implants = Implants;
	Snapshot.bSpareInHands = bSpareInHands;
	return Snapshot;
}

void UHoeInventoryComponent::RestoreSnapshot(const TArray<FHoeItemStack>& InItems, FName InSelectedRecipeId, const FHoeGearSnapshot* InGear)
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	Items.Reset();
	UsedGear.Reset();
	Implants.Reset();
	Worn.Reset();
	EnsureWornSized();
	bSpareInHands = false;
	FoodRegenPct = 0.0f;

	for (const FHoeItemStack& Stack : InItems)
	{
		if (Stack.Id.IsNone() || Stack.Count <= 0)
		{
			continue;
		}
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id);
		if (!InGear && Def && Def->bImplant && PutImplant(*Def, INDEX_NONE))
		{
			continue;
		}
		Items.Add(Stack);
	}
	if (InGear)
	{
		// Вещи, которых больше нет в каталоге, пропадают: держать место на теле они не должны.
		const auto IsKnownGear = [](const FHoeGear& Gear) { const FHoeItemDef* Def = Gear.GetDef(); return Def && Def->IsGear(); };
		for (int32 Index = 0; Index < FMath::Min(Worn.Num(), InGear->Worn.Num()); ++Index)
		{
			if (IsKnownGear(InGear->Worn[Index]) && InGear->Worn[Index].GetDef()->FitsPlace(static_cast<EHoeGearPlace>(Index)))
			{
				Worn[Index] = InGear->Worn[Index];
			}
		}
		UsedGear = InGear->Used.FilterByPredicate(IsKnownGear);
		// В старых профилях импланты шли подряд, без пустых гнёзд: тогда место ищется заново.
		for (int32 Index = 0; Index < InGear->Implants.Num(); ++Index)
		{
			const FHoeItemDef* Def = FHoeCraftLibrary::Find(InGear->Implants[Index]);
			if (Def && Def->bImplant)
			{
				PutImplant(*Def, Index);
			}
		}
		bSpareInHands = InGear->bSpareInHands;
	}
	else
	{
		GiveStarterKit();
	}
	SelectedRecipeId = FHoeCraftLibrary::Find(InSelectedRecipeId) ? InSelectedRecipeId : FName(TEXT("BrassRivets"));
	AfterGearChange(nullptr);
	UE_LOG(LogHoeGear, Log, TEXT("[HOE] Экипировка восстановлена: оружие %s, имплантов %d, броня %.0f%%, вес %.1f кг"),
		*GetWeaponInHands().Id.ToString(), GetEquippedImplantCount(), GetArmourPct(), GetGearLoad());
}
