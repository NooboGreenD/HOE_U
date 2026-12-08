#include "UI/HoeBookPages.h"
#include "Craft/HoeRawMaterials.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeStaminaComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Contracts/HoeContractLibrary.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeAuctionKiosk.h"
#include "Economy/HoeGuildChest.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Economy/HoeTelegraphPost.h"
#include "Interaction/HoeContractBoard.h"
#include "Interaction/HoeCraftingBench.h"
#include "Interaction/HoeInteractable.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeCompartmentRack.h"
#include "Train/HoeTrainSegment.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Weather/HoeManifestationSite.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeManager.h"
#include "World/HoeEmberPillar.h"
#include "World/HoePulseSled.h"
#include "Interaction/HoeBench.h"
#include "World/HoeFerry.h"
#include "World/HoeHarvestPoint.h"
#include "World/HoeVeinCut.h"
#include "World/HoeWorldClock.h"

#include "Engine/World.h"
#include "EngineUtils.h"

namespace
{
	FString FormatCost(const FHoeItemDef& Def)
	{
		TArray<FString> Parts;
		if (Def.BrassCost > 0)
		{
			Parts.Add(FString::Printf(TEXT("латунь %d"), Def.BrassCost));
		}
		if (Def.VeinCost > 0)
		{
			Parts.Add(FString::Printf(TEXT("жила %d"), Def.VeinCost));
		}
		for (const TPair<FName, int32>& Cost : Def.RawCost)
		{
			const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Cost.Key);
			Parts.Add(FString::Printf(TEXT("%s %d"), Raw ? *FString(Raw->Name).ToLower() : *Cost.Key.ToString(), Cost.Value));
		}
		return FString::Join(Parts, TEXT(" · "));
	}

	constexpr double StandRangeCm = 300.0;

	template <typename T>
	T* FindStand(const AHoeCharacter& Character)
	{
		T* Best = nullptr;
		const UHoeInteractableRegistry* Registry = Character.GetWorld()->GetSubsystem<UHoeInteractableRegistry>();
		if (!Registry)
		{
			return Best;
		}
		double BestDistSq = FMath::Square(StandRangeCm);
		for (AHoeInteractable* Candidate : Registry->GetAllActive())
		{
			T* Stand = Cast<T>(Candidate);
			const double DistSq = Stand ? FVector::DistSquared(Stand->GetActorLocation(), Character.GetActorLocation()) : BestDistSq;
			if (DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				Best = Stand;
			}
		}
		return Best;
	}

	/** Кнопка, которая работает только у стойки. Сервер ещё раз проверит расстояние и условия. */
	FHoeBookAction StandAction(AHoeCharacter& Character, AHoeInteractable* Stand, const TCHAR* Label, const TCHAR* Where,
		EHoeEconomyOpMode Mode, FName Id = NAME_None, int32 Number = 0)
	{
		FHoeBookAction Action;
		Action.Label = Label;
		if (!Stand)
		{
			Action.Blocked = Where;
			return Action;
		}
		Action.Run = [WeakCharacter = MakeWeakObjectPtr(&Character), WeakStand = MakeWeakObjectPtr(Stand), Mode, Id, Number]()
		{
			if (WeakCharacter.IsValid() && WeakStand.IsValid())
			{
				WeakCharacter->ServerUseStand(WeakStand.Get(), Mode, Id, Number);
			}
		};
		return Action;
	}

	FHoeBookAction CharacterAction(AHoeCharacter& Character, const FString& Label, TFunction<void(AHoeCharacter&)> Function)
	{
		FHoeBookAction Action;
		Action.Label = Label;
		Action.Run = [WeakCharacter = MakeWeakObjectPtr(&Character), Function]()
		{
			if (WeakCharacter.IsValid())
			{
				Function(*WeakCharacter);
			}
		};
		return Action;
	}

	void AddHeader(FHoeBookContent& Page, const FString& Title)
	{
		FHoeBookRow& Row = Page.Rows.AddDefaulted_GetRef();
		Row.Title = Title;
		Row.bHeader = true;
	}

	void AddRow(FHoeBookContent& Page, FName Id, const FString& Title, const FString& Value, EHoeUiTone Tone = EHoeUiTone::Normal)
	{
		FHoeBookRow& Row = Page.Rows.AddDefaulted_GetRef();
		Row.Id = Id;
		Row.Title = Title;
		Row.Value = Value;
		Row.Tone = Tone;
	}

	/** Оставить прежний выбор, а если такой строки уже нет, взять первую. */
	void ResolveSelection(FHoeBookContent& Page, FName Wanted)
	{
		for (const FHoeBookRow& Row : Page.Rows)
		{
			if (!Row.bHeader && (Page.Selected.IsNone() || Row.Id == Wanted))
			{
				Page.Selected = Row.Id;
			}
		}
	}

	FName SlotRowId(EHoeImplantSlot Slot)
	{
		return FName(TEXT("slot"), static_cast<int32>(Slot) + 1);
	}

	FString ItemName(FName Id)
	{
		if (Id == FHoeCraftLibrary::BrassId())
		{
			return TEXT("Латунный лом");
		}
		if (Id == FHoeCraftLibrary::VeinId())
		{
			return TEXT("Живая жила");
		}
		if (Id == AHoeEmberPillar::CandleId())
		{
			return TEXT("Свеча Синода");
		}
		if (Id == AHoeFerry::TicketId())
		{
			return TEXT("Палубный билет на паром");
		}
		if (Id == AHoeFerry::TransferId())
		{
			return TEXT("Талон на пересадку");
		}
		if (Id == AHoeVeinCut::LicenceId())
		{
			return TEXT("Лицензия на срез: отметки");
		}
		if (Id == AHoeVeinCut::ForgedLicenceId())
		{
			return TEXT("Поддельная лицензия: отметки");
		}
		if (const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Id))
		{
			return Raw->Name;
		}
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
		return Def ? Def->DisplayName : Id.ToString();
	}

	FString DescribeItem(FName Id)
	{
		if (Id == AHoeFerry::TicketId())
		{
			return TEXT("Поморская пароходная компания, дорога через Пролив Пепла с пересадкой на Таможенном острове. Погасят при отходе.");
		}
		if (Id == AHoeFerry::TransferId())
		{
			return TEXT("Выдан на Таможенном острове вместо погашенного билета. Годен на любой паром с острова, в том числе на следующий рейс.");
		}
		if (Id == AHoeEmberPillar::CandleId())
		{
			return TEXT("Ставится в огонь-молельню на берегу озера Углей. Горящий огонь держит вокруг Покой. Продаётся на Свечном торге.");
		}
		if (Id == AHoeVeinCut::LicenceId())
		{
			return TEXT("Синод разрешает резать живую жилу. Один срез тратит одну отметку, чистый срез радует Синод. Режьте, пока жила тёмная.");
		}
		if (Id == AHoeVeinCut::ForgedLicenceId())
		{
			return TEXT("Отметки работы Резчиков. Каждый четвёртый раз подделку узнают: остаток отберут, выпишут штраф.");
		}
		if (const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Id))
		{
			return Raw->Text;
		}
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
		if (!Def)
		{
			return TEXT("Сырьё для верстака. Добывается ударом по залежи или клавишей E рядом с ней.");
		}
		FString Text = FString::Printf(TEXT("%s · %s"), FHoeCraftLibrary::GetCategoryName(Def->Category), FHoeCraftLibrary::GetGradeName(Def->Grade));
		if (Def->bImplant)
		{
			Text += FString::Printf(TEXT("\nИмплант: %s, вес жилы %d"), FHoeCraftLibrary::GetSlotName(Def->ImplantSlot), Def->VeinWeight);
		}
		if (!FMath::IsNearlyZero(Def->DamageBonusPct))
		{
			Text += FString::Printf(TEXT("\nУрон %+.0f%%"), Def->DamageBonusPct);
		}
		if (!FMath::IsNearlyZero(Def->RegenBonusPct))
		{
			Text += FString::Printf(TEXT("\nВосстановление стамины %+.0f%%"), Def->RegenBonusPct);
		}
		if (!Def->MasterNote.IsEmpty())
		{
			Text += TEXT("\n\n") + Def->MasterNote;
		}
		return Text;
	}

	void BuildCharacter(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		const UHoePvpTerritoryComponent& Pvp = *C.PvpTerritory;
		const int32 MaxVeinWeight = UHoeCombatSettings::Get().MaxVeinWeight + (C.Mastery->HasActiveTechnique(EHoeMasteryTechnique::CarverPact) ? 8 : 0);
		Page.Summary = C.Economy->GetCallsign();

		AddHeader(Page, TEXT("Тело"));
		AddRow(Page, "health", TEXT("Здоровье"), FString::Printf(TEXT("%.0f / %.0f"), C.Health->GetCurrent(), C.Health->GetMax()),
			C.Health->GetCurrent() < C.Health->GetMax() * 0.3f ? EHoeUiTone::Alarm : EHoeUiTone::Normal);
		AddRow(Page, "stamina", TEXT("Стамина"), FString::Printf(TEXT("до %.0f"), C.Stamina->GetMax()));
		AddRow(Page, "taint", TEXT("Тлен"), FString::Printf(TEXT("%d / %d"), C.Taint->GetTaint(), C.Taint->GetMaxTaint()),
			C.Taint->GetTaint() >= 25 ? EHoeUiTone::Vein : EHoeUiTone::Normal);

		AddHeader(Page, TEXT("Снаряжение"));
		AddRow(Page, "weapon", TEXT("Оружие"), UHoeCombatComponent::GetWeaponDisplayName(C.Combat->GetWeaponClass()));
		AddRow(Page, "tool", TEXT("Инструмент"), UHoeResonanceToolComponent::GetToolDisplayName(C.ResonanceTools->GetActiveTool()));
		AddRow(Page, "build", TEXT("Бонусы вещей"), FString::Printf(TEXT("урон %+.0f%%, стамина %+.0f%%"),
			C.Inventory->GetTotalDamageBonusPct(), C.Inventory->GetTotalRegenBonusPct()));

		AddHeader(Page, FString::Printf(TEXT("Импланты · вес жилы %d / %d"), C.Inventory->GetTotalVeinWeight(), MaxVeinWeight));
		for (const EHoeImplantSlot Slot : { EHoeImplantSlot::Eyes, EHoeImplantSlot::Ears, EHoeImplantSlot::Hands, EHoeImplantSlot::Heart, EHoeImplantSlot::Spine })
		{
			const int32 Used = C.Inventory->GetImplantCountInSlot(Slot);
			AddRow(Page, SlotRowId(Slot), FHoeCraftLibrary::GetSlotName(Slot),
				FString::Printf(TEXT("%d / %d"), Used, FHoeCraftLibrary::GetSlotMaxCount(Slot)), Used > 0 ? EHoeUiTone::Vein : EHoeUiTone::Muted);
		}

		AddHeader(Page, TEXT("Закон"));
		AddRow(Page, "flag", TEXT("Флаг PvP"), Pvp.IsPvpFlagged() ? TEXT("поднят") : TEXT("снят"), Pvp.IsPvpFlagged() ? EHoeUiTone::Alarm : EHoeUiTone::Normal);
		AddRow(Page, "insurance", TEXT("Страховка экспедиции"), Pvp.IsExpeditionInsured() ? TEXT("есть") : TEXT("нет"),
			Pvp.IsExpeditionInsured() ? EHoeUiTone::Good : EHoeUiTone::Muted);
		AddRow(Page, "bounty", TEXT("Кровяные"), FString::Printf(TEXT("%d колёс"), Pvp.GetBloodBountyWheels()),
			Pvp.GetBloodBountyWheels() > 0 ? EHoeUiTone::Alarm : EHoeUiTone::Muted);
		ResolveSelection(Page, Wanted);

		const FName Id = Page.Selected;
		if (Id == "health")
		{
			Page.DetailText = TEXT("Лечат лазарет в третьем вагоне, отдых в купе и молельня Синода.");
		}
		else if (Id == "stamina")
		{
			Page.DetailText = TEXT("Тратится на удары, блок, парирование, рывок и толчок.");
			if (C.VwsCompartment->HasActiveRestBuff())
			{
				Page.DetailText += FString::Printf(TEXT("\nТепло купе: ещё %d мин."), FMath::CeilToInt(C.VwsCompartment->GetRestBuffRemainingSec() / 60.0f));
			}
		}
		else if (Id == "taint")
		{
			Page.DetailText = FString::Printf(TEXT("%s\nУрон ×%.2f, восстановление стамины ×%.2f\n\nСнимают лазарет и молельня Синода."),
				C.Taint->GetThresholdLabel(), C.Taint->GetDamageMultiplier(), C.Taint->GetRegenMultiplier());
			FHoeBookAction Echo = CharacterAction(C, C.Taint->IsEchoPathActive() ? TEXT("Сойти с Пути Эхо") : TEXT("Встать на Путь Эхо"),
				[](AHoeCharacter& Target) { Target.Taint->RequestToggleEchoPath(); });
			if (!C.Taint->IsEchoPathActive() && C.Taint->GetTaint() < 100)
			{
				Echo.Blocked = TEXT("Нужен Тлен 100");
			}
			Page.Actions.Add(Echo);
		}
		else if (Id == "weapon")
		{
			Page.DetailText = TEXT("Левая кнопка мыши: лёгкий удар или выстрел.\nПравая: тяжёлый удар или перезарядка.");
			Page.Actions.Add(CharacterAction(C, TEXT("Сменить оружие"), [](AHoeCharacter& Target) { Target.Combat->CycleWeaponClass(); }));
		}
		else if (Id == "tool")
		{
			Page.DetailText = TEXT("Инструмент греется от работы и при перегреве отказывает.\nПрименить: средняя кнопка мыши.");
			Page.Actions.Add(CharacterAction(C, TEXT("Сменить инструмент"), [](AHoeCharacter& Target) { Target.ResonanceTools->CycleActiveTool(); }));
		}
		else if (Id == "build")
		{
			Page.DetailText = TEXT("Импланты складываются. Из оружия и оснастки считается только лучшая вещь.");
		}
		else if (Id == "flag")
		{
			Page.DetailText = FString::Printf(TEXT("Здесь действует: %s\n\nС поднятым флагом добыча и награды выше на 20%%, но на вас могут напасть другие игроки."),
				UHoePvpTerritoryComponent::GetSecurityRuleLabel(Pvp.GetCurrentSecurityRule()));
			Page.Actions.Add(CharacterAction(C, Pvp.IsPvpFlagged() ? TEXT("Снять флаг") : TEXT("Поднять флаг"),
				[](AHoeCharacter& Target) { Target.PvpTerritory->TogglePvpFlag(); }));
		}
		else if (Id == "insurance")
		{
			const FName Protected = Pvp.GetProtectedNodeItemId();
			const FString ProtectedName = Protected.IsNone() ? FString(TEXT("выберется сама")) : ItemName(Protected);
			Page.DetailText = FString::Printf(TEXT("Полис сохраняет сумку при гибели вне Шва.\nВ Шве сохраняется одна вещь: %s."), *ProtectedName);
			const FString Label = Pvp.IsExpeditionInsured() ? FString(TEXT("Сменить вещь для Шва"))
				: FString::Printf(TEXT("Оформить за %d колёс"), UHoePvpTerritoryComponent::InsurancePolicyCostWheels);
			FHoeBookAction Buy = CharacterAction(C, Label, [](AHoeCharacter& Target) { Target.PvpTerritory->BuyInsuranceOrSelectProtectedNode(); });
			if (!Pvp.IsExpeditionInsured() && C.Economy->GetWheels() < UHoePvpTerritoryComponent::InsurancePolicyCostWheels)
			{
				Buy.Blocked = TEXT("Не хватает колёс");
			}
			Page.Actions.Add(Buy);
		}
		else if (Id == "bounty")
		{
			Page.DetailText = TEXT("Награда за вашу голову. Растёт за нападения на других игроков, снимается в молельне Синода.");
		}
		else
		{
			for (const FHoeItemStack& Stack : C.Inventory->GetItemsSnapshot())
			{
				const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id);
				if (Def && Def->bImplant && Stack.Count > 0 && Id == SlotRowId(Def->ImplantSlot))
				{
					Page.DetailText += FString::Printf(TEXT("%s\nурон %+.0f%%, стамина %+.0f%%, вес жилы %d\n\n"),
						*Def->DisplayName, Def->DamageBonusPct, Def->RegenBonusPct, Def->VeinWeight);
				}
			}
			if (Page.DetailText.IsEmpty())
			{
				Page.DetailText = TEXT("Пусто. Импланты делают на верстаке: страница «Чертежи», раздел «Нейро-импланты».");
			}
		}
	}

	void BuildItems(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		Page.Summary = FString::Printf(TEXT("Колёсы: %d"), C.Economy->GetWheels());
		AddHeader(Page, TEXT("Сырьё"));
		AddRow(Page, FHoeCraftLibrary::BrassId(), ItemName(FHoeCraftLibrary::BrassId()), FString::FromInt(C.Inventory->CountOf(FHoeCraftLibrary::BrassId())));
		AddRow(Page, FHoeCraftLibrary::VeinId(), ItemName(FHoeCraftLibrary::VeinId()), FString::FromInt(C.Inventory->CountOf(FHoeCraftLibrary::VeinId())), EHoeUiTone::Vein);
		for (const FHoeRawMaterial& Raw : FHoeRawMaterials::GetAll())
		{
			if (const int32 Count = C.Inventory->CountOf(Raw.Id); Count > 0)
			{
				AddRow(Page, Raw.Id, Raw.Name, FString::FromInt(Count));
			}
		}
		for (const FName Id : { AHoeFerry::TicketId(), AHoeFerry::TransferId(), AHoeEmberPillar::CandleId(), AHoeVeinCut::LicenceId(), AHoeVeinCut::ForgedLicenceId() })
		{
			if (const int32 Count = C.Inventory->CountOf(Id); Count > 0)
			{
				AddRow(Page, Id, ItemName(Id), FString::FromInt(Count));
			}
		}
		for (int32 Index = 0; Index < FHoeCraftLibrary::CategoryCount; ++Index)
		{
			const EHoeCraftCategory Category = static_cast<EHoeCraftCategory>(Index);
			TArray<const FHoeItemDef*> Defs;
			FHoeCraftLibrary::GetRecipesByCategory(Category, Defs);
			Defs.RemoveAll([&C](const FHoeItemDef* Def) { return C.Inventory->CountOf(Def->Id) <= 0; });
			if (Defs.Num() > 0)
			{
				AddHeader(Page, FHoeCraftLibrary::GetCategoryName(Category));
			}
			for (const FHoeItemDef* Def : Defs)
			{
				AddRow(Page, Def->Id, Def->DisplayName, Def->bImplant ? FString(TEXT("вживлён")) : FString::FromInt(C.Inventory->CountOf(Def->Id)),
					Def->bImplant ? EHoeUiTone::Vein : EHoeUiTone::Normal);
			}
		}
		ResolveSelection(Page, Wanted);

		const FName Id = Page.Selected;
		Page.DetailTitle = ItemName(Id);
		Page.DetailText = DescribeItem(Id);
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Id);
		if (Def && Def->bImplant)
		{
			return;
		}
		Page.Actions.Add(StandAction(C, FindStand<AHoeAuctionKiosk>(C), TEXT("Выставить на торг"), TEXT("Подойдите к киоску аукциона"), EHoeEconomyOpMode::Contribute, Id));
		Page.Actions.Add(StandAction(C, FindStand<AHoeTelegraphPost>(C), TEXT("Отправить посылкой"), TEXT("Подойдите к почте-телеграфу"), EHoeEconomyOpMode::Contribute, Id));
		Page.Actions.Add(StandAction(C, FindStand<AHoeGuildChest>(C), TEXT("Сдать на склад цеха"), TEXT("Подойдите к сундуку цеха"), EHoeEconomyOpMode::Contribute, Id));
		if (C.Economy->GetGuildId() <= 0)
		{
			Page.Actions.Last().Blocked = TEXT("Сначала вступите в цех");
		}
		// Лом уходит связками по две штуки (UHoeSocialEconomyComponent::PickContributableItem).
		const int32 Need = Id == FHoeCraftLibrary::BrassId() ? 2 : 1;
		if (C.Inventory->CountOf(Id) < Need)
		{
			for (FHoeBookAction& Action : Page.Actions)
			{
				Action.Blocked = FString::Printf(TEXT("Нужно хотя бы %d"), Need);
			}
		}
	}

	void BuildRecipes(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		Page.Summary = FString::Printf(TEXT("Латунь %d · жила %d"), C.Inventory->CountOf(FHoeCraftLibrary::BrassId()), C.Inventory->CountOf(FHoeCraftLibrary::VeinId()));
		FString Reason;
		for (int32 Index = 0; Index < FHoeCraftLibrary::CategoryCount; ++Index)
		{
			const EHoeCraftCategory Category = static_cast<EHoeCraftCategory>(Index);
			AddHeader(Page, FHoeCraftLibrary::GetCategoryName(Category));
			TArray<const FHoeItemDef*> Defs;
			FHoeCraftLibrary::GetRecipesByCategory(Category, Defs);
			for (const FHoeItemDef* Def : Defs)
			{
				AddRow(Page, Def->Id, Def->DisplayName, FormatCost(*Def),
					C.Inventory->CanCraftRecipe(Def->Id, Reason) ? EHoeUiTone::Normal : EHoeUiTone::Muted);
			}
		}
		ResolveSelection(Page, Wanted.IsNone() ? C.Inventory->GetSelectedRecipeId() : Wanted);

		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Page.Selected);
		if (!Def)
		{
			return;
		}
		Page.DetailTitle = Def->DisplayName;
		Page.DetailText = DescribeItem(Def->Id) + TEXT("\n\nНужно: ") + FormatCost(*Def);
		if (Def->TaintGain > 0)
		{
			Page.DetailText += FString::Printf(TEXT("\nТлен +%d"), Def->TaintGain);
		}
		Page.DetailText += FString::Printf(TEXT("\nВ сумке: %d"), C.Inventory->CountOf(Def->Id));
		FHoeBookAction Make = StandAction(C, FindStand<AHoeCraftingBench>(C), Def->bImplant ? TEXT("Вживить") : TEXT("Сделать"),
			TEXT("Подойдите к верстаку"), EHoeEconomyOpMode::Acquire, Def->Id);
		if (!C.Inventory->CanCraftRecipe(Def->Id, Reason))
		{
			Make.Blocked = Reason;
		}
		Page.Actions.Add(Make);
	}

	void BuildContracts(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		const UHoeSocialEconomyComponent& Econ = *C.Economy;
		const bool bHasActive = !Econ.GetActiveContractId().IsEmpty();
		const FName ActiveId = bHasActive ? FName(*Econ.GetActiveContractId()) : NAME_None;
		const bool bReady = bHasActive && Econ.IsActiveContractReady(C.Inventory);
		Page.Summary = FString::Printf(TEXT("Сдано: %d"), Econ.GetCompletedContractsTotal());

		const TArray<FHoeContractDef> All = FHoeContractLibrary::GetAvailableContracts();
		const auto FindContract = [&All](FName Id)
		{
			return All.FindByPredicate([Id](const FHoeContractDef& Def) { return FName(*Def.Id) == Id; });
		};
		if (bHasActive)
		{
			AddHeader(Page, TEXT("Взятое задание"));
			// Слух из таверны знает только сервер: у клиента есть лишь его код и счёт.
			const FHoeContractDef* Active = FindContract(ActiveId);
			AddRow(Page, ActiveId, Active ? Active->Title.ToString() : FString(TEXT("Слух из таверны")), bReady ? TEXT("готово") : TEXT("в работе"), EHoeUiTone::Good);
		}
		for (const EHoeContractType Type : { EHoeContractType::Collect, EHoeContractType::Kill, EHoeContractType::Explore })
		{
			AddHeader(Page, FHoeContractLibrary::GetTypeLabel(Type));
			for (const FHoeContractDef& Def : All)
			{
				if (Def.Type == Type && FName(*Def.Id) != ActiveId)
				{
					AddRow(Page, FName(*Def.Id), Def.Title.ToString(), FString::Printf(TEXT("%d колёс"), Def.RewardWheels));
				}
			}
		}
		ResolveSelection(Page, Wanted);

		const bool bActiveSelected = bHasActive && Page.Selected == ActiveId;
		if (const FHoeContractDef* Def = FindContract(Page.Selected))
		{
			Page.DetailText = FString::Printf(TEXT("%s\n\nУсловие: %s\nНаграда: %s\nЗаказчик: %s"),
				*Def->Briefing,
				*FHoeContractLibrary::FormatRequirement(*Def, bActiveSelected ? Econ.GetActiveContractProgress() : 0, C.Inventory),
				*FHoeContractLibrary::FormatReward(*Def),
				*UHoeFactionComponent::GetFactionDisplayName(Def->FactionId).ToString());
		}
		else if (bActiveSelected)
		{
			Page.DetailText = FString::Printf(TEXT("Счёт: %d"), Econ.GetActiveContractProgress());
		}

		const TCHAR* Label = bActiveSelected ? TEXT("Сдать") : bHasActive ? TEXT("Взять вместо текущего") : TEXT("Взять");
		FHoeBookAction Action = StandAction(C, FindStand<AHoeContractBoard>(C), Label, TEXT("Подойдите к кассе контрактов"), EHoeEconomyOpMode::Acquire, Page.Selected);
		if (bActiveSelected && !bReady && FindContract(ActiveId))
		{
			Action.Blocked = TEXT("Ещё не выполнено");
		}
		else if (!bActiveSelected && bReady)
		{
			Action.Blocked = TEXT("Сначала сдайте готовое задание");
		}
		Page.Actions.Add(Action);
	}

	void BuildMastery(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		const UHoeMasteryComponent& Mastery = *C.Mastery;
		int32 ActiveCount = 0;
		FString Branch;
		for (int32 Index = 0; Index < UHoeMasteryComponent::ProfessionCount; ++Index)
		{
			const EHoeProfessionId Profession = static_cast<EHoeProfessionId>(Index);
			if (Branch != UHoeMasteryComponent::GetBranchName(Profession))
			{
				Branch = UHoeMasteryComponent::GetBranchName(Profession);
				AddHeader(Page, Branch);
			}
			const bool bActive = Mastery.HasActiveTechnique(UHoeMasteryComponent::GetTechniqueForProfession(Profession));
			ActiveCount += bActive ? 1 : 0;
			const int32 Tier = Mastery.GetProfessionTier(Profession);
			AddRow(Page, FName(TEXT("prof"), Index + 1), UHoeMasteryComponent::GetProfessionDisplayName(Profession),
				FString::Printf(TEXT("%d / %d%s"), Tier, UHoeMasteryComponent::MaxTier, bActive ? TEXT(" · в связке") : TEXT("")),
				bActive ? EHoeUiTone::Good : Tier >= UHoeMasteryComponent::UnlockTechniqueTier ? EHoeUiTone::Normal : EHoeUiTone::Muted);
		}
		Page.Summary = FString::Printf(TEXT("Техник в связке: %d / %d"), ActiveCount, UHoeMasteryComponent::ActiveSlotCount);
		ResolveSelection(Page, Wanted);

		const EHoeProfessionId Profession = static_cast<EHoeProfessionId>(FMath::Clamp(Page.Selected.GetNumber() - 1, 0, UHoeMasteryComponent::ProfessionCount - 1));
		const EHoeMasteryTechnique Technique = UHoeMasteryComponent::GetTechniqueForProfession(Profession);
		const bool bUnlocked = Mastery.GetProfessionTier(Profession) >= UHoeMasteryComponent::UnlockTechniqueTier;
		Page.DetailText = FString::Printf(TEXT("Техника «%s»\n%s\n\nОткрывается на %d-й ступени. Одновременно работают три техники."),
			UHoeMasteryComponent::GetTechniqueDisplayName(Technique), UHoeMasteryComponent::GetTechniqueEffectDesc(Technique), UHoeMasteryComponent::UnlockTechniqueTier);
		const TCHAR* Label = !bUnlocked ? TEXT("Тест: +10 ступеней") : Mastery.HasActiveTechnique(Technique) ? TEXT("Убрать из связки") : TEXT("Взять в связку");
		Page.Actions.Add(CharacterAction(C, Label, [Profession](AHoeCharacter& Target) { Target.Mastery->UseProfession(Profession); }));
	}

	void BuildAuction(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		Page.Summary = FString::Printf(TEXT("Колёсы: %d"), C.Economy->GetWheels());
		const AHoeRegionEconomyManager* Manager = AHoeRegionEconomyManager::Find(C.GetWorld());
		if (!Manager || Manager->GetAuctionLots().Num() == 0)
		{
			Page.DetailText = TEXT("Лотов нет. Свою вещь можно выставить на странице «Вещи», стоя у киоска аукциона.");
			return;
		}
		AddHeader(Page, TEXT("Лоты провинции"));
		for (const FHoeAuctionLot& Lot : Manager->GetAuctionLots())
		{
			const bool bOwn = Lot.SellerCallsign == C.Economy->GetCallsign();
			AddRow(Page, FName(TEXT("lot"), Lot.LotId + 1), FString::Printf(TEXT("%s ×%d"), *Lot.ItemDisplayName, Lot.Count),
				FString::Printf(TEXT("%d колёс"), Lot.PriceWheels),
				bOwn ? EHoeUiTone::Good : Lot.PriceWheels > C.Economy->GetWheels() ? EHoeUiTone::Muted : EHoeUiTone::Normal);
		}
		ResolveSelection(Page, Wanted);

		const int32 LotId = Page.Selected.GetNumber() - 1;
		const FHoeAuctionLot* Lot = Manager->GetAuctionLots().FindByPredicate([LotId](const FHoeAuctionLot& Item) { return Item.LotId == LotId; });
		if (!Lot)
		{
			return;
		}
		const bool bOwn = Lot->SellerCallsign == C.Economy->GetCallsign();
		Page.DetailText = FString::Printf(TEXT("%s\n\nПродавец: %s\nЦена: %d колёс"), *DescribeItem(Lot->ItemId), *Lot->SellerCallsign, Lot->PriceWheels);
		FHoeBookAction Buy = StandAction(C, FindStand<AHoeAuctionKiosk>(C), bOwn ? TEXT("Снять с торга") : TEXT("Купить"),
			TEXT("Подойдите к киоску аукциона"), EHoeEconomyOpMode::Acquire, NAME_None, LotId);
		if (!bOwn && Lot->PriceWheels > C.Economy->GetWheels())
		{
			Buy.Blocked = TEXT("Не хватает колёс");
		}
		Page.Actions.Add(Buy);
	}

	void BuildGuild(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		const AHoeRegionEconomyManager* Manager = AHoeRegionEconomyManager::Find(C.GetWorld());
		AHoeInteractable* Chest = FindStand<AHoeGuildChest>(C);
		const TCHAR* Where = TEXT("Подойдите к сундуку цеха");
		if (C.Economy->GetGuildId() <= 0)
		{
			const bool bExists = Manager && Manager->GetGuilds().Num() > 0;
			Page.DetailTitle = TEXT("Вы не в цехе");
			Page.DetailText = bExists
				? FString::Printf(TEXT("В провинции есть «%s». У цеха общий склад и казна."), *Manager->GetGuilds()[0].GuildName)
				: FString::Printf(TEXT("Цеха в провинции ещё нет. Учредить его стоит %d колёс, у вас %d."),
					UHoeCombatSettings::Get().GuildCreationCostWheels, C.Economy->GetWheels());
			Page.Actions.Add(StandAction(C, Chest, bExists ? TEXT("Вступить") : TEXT("Учредить цех"), Where, EHoeEconomyOpMode::Acquire));
			return;
		}
		Page.Summary = C.Economy->GetGuildName();
		const FHoeGuildRecord* Guild = Manager ? Manager->FindGuildById(C.Economy->GetGuildId()) : nullptr;
		if (!Guild)
		{
			return;
		}
		const FString About = FString::Printf(TEXT("Участников: %d\nКазна: %d колёс\nЦеховая платформа: ступень %d"),
			Guild->MemberCount, Guild->TreasuryWheels, Guild->PlatformTier);
		if (Guild->Storage.Num() == 0)
		{
			Page.DetailTitle = Guild->GuildName;
			Page.DetailText = About + TEXT("\n\nСклад пуст. Сдать вещь можно на странице «Вещи», стоя у сундука цеха.");
			return;
		}
		AddHeader(Page, TEXT("Склад"));
		for (const FHoeItemStack& Stack : Guild->Storage)
		{
			AddRow(Page, Stack.Id, ItemName(Stack.Id), FString::FromInt(Stack.Count));
		}
		ResolveSelection(Page, Wanted);
		Page.DetailText = DescribeItem(Page.Selected) + TEXT("\n\n") + About;
		Page.Actions.Add(StandAction(C, Chest, TEXT("Забрать одну"), Where, EHoeEconomyOpMode::Acquire, Page.Selected));
	}

	void BuildMail(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted)
	{
		const TArray<FHoeMailMessage>& Inbox = C.Economy->GetInboxSnapshot();
		Page.Summary = FString::Printf(TEXT("Пришло: %d · в пути: %d"), C.Economy->GetReadyMailCount(), C.Economy->GetInTransitMailCount());
		if (Inbox.Num() == 0)
		{
			Page.DetailText = TEXT("Писем нет. Посылку можно отправить на странице «Вещи», стоя у почты-телеграфа.");
			return;
		}
		AddHeader(Page, TEXT("Входящие"));
		for (const FHoeMailMessage& Mail : Inbox)
		{
			AddRow(Page, FName(TEXT("mail"), Mail.MailId + 1), Mail.Subject,
				Mail.bDelivered ? FString(TEXT("пришло")) : FString::Printf(TEXT("%d с"), FMath::CeilToInt(Mail.RemainingTransitSeconds)),
				Mail.bDelivered ? EHoeUiTone::Good : EHoeUiTone::Muted);
		}
		ResolveSelection(Page, Wanted);

		const int32 MailId = Page.Selected.GetNumber() - 1;
		if (const FHoeMailMessage* Mail = Inbox.FindByPredicate([MailId](const FHoeMailMessage& Item) { return Item.MailId == MailId; }))
		{
			Page.DetailText = FString::Printf(TEXT("От: %s\n%s"), *Mail->SenderCallsign,
				Mail->Kind == EHoeMailKind::RailParcel ? TEXT("Посылка по рельсам") : TEXT("Телеграмма"));
			if (Mail->AttachedItemCount > 0)
			{
				Page.DetailText += FString::Printf(TEXT("\nВложено: %s ×%d"), *Mail->AttachedItemName, Mail->AttachedItemCount);
			}
			if (Mail->AttachedWheels > 0)
			{
				Page.DetailText += FString::Printf(TEXT("\nВложено: %d колёс"), Mail->AttachedWheels);
			}
		}
		FHoeBookAction Claim = StandAction(C, FindStand<AHoeTelegraphPost>(C), TEXT("Забрать всё, что пришло"), TEXT("Подойдите к почте-телеграфу"), EHoeEconomyOpMode::Acquire);
		if (C.Economy->GetReadyMailCount() == 0)
		{
			Claim.Blocked = TEXT("Ещё в пути");
		}
		Page.Actions.Add(Claim);
	}

	void BuildWorld(FHoeBookContent& Page, AHoeCharacter& C, FName Wanted, const FString& District)
	{
		UWorld* World = C.GetWorld();
		const FHoeBiomeProfile& Biome = FHoeBiomeLibrary::GetProfile(AHoeBiomeManager::FindActiveBiome(World));
		Page.Summary = Biome.BiomeTitle.ToString();

		TActorIterator<AHoeWeatherDirector> WeatherIt(World);
		TActorIterator<AHoeTrainSegment> TrainIt(World);
		const AHoeWeatherDirector* Weather = WeatherIt ? *WeatherIt : nullptr;
		const AHoeTrainSegment* Train = TrainIt ? *TrainIt : nullptr;
		const EHoeResonanceState Resonance = Weather ? Weather->GetStateAt(C.GetActorLocation()) : EHoeResonanceState::Calm;

		AddHeader(Page, TEXT("Где вы"));
		AddRow(Page, "district", TEXT("Район"), District.IsEmpty() ? FString(TEXT("не размечен")) : District);
		AddRow(Page, "law", TEXT("Закон"), UHoePvpTerritoryComponent::GetSecurityRuleLabel(C.PvpTerritory->GetCurrentSecurityRule()),
			C.PvpTerritory->IsInSeamFullLoot() ? EHoeUiTone::Alarm : EHoeUiTone::Normal);
		const AHoeWorldClock* Clock = AHoeWorldClock::Find(World);
		if (Clock)
		{
			AddRow(Page, "time", AHoeWorldClock::GetDayPartName(Clock->GetDayPart()) + FString(TEXT(", ")) + Clock->FormatTime(), Clock->FormatDate());
		}
		AddRow(Page, "resonance", TEXT("Резонанс"), AHoeWeatherDirector::GetStateName(Resonance), Resonance == EHoeResonanceState::Calm ? EHoeUiTone::Normal : EHoeUiTone::Vein);
		int32 LitFires = 0;
		int32 AllFires = 0;
		AHoeEmberPillar::CountRing(World, LitFires, AllFires);
		if (AllFires > 0)
		{
			AddRow(Page, "ember", TEXT("Кольцо огней"), FString::Printf(TEXT("горит %d из %d"), LitFires, AllFires), LitFires == AllFires ? EHoeUiTone::Good : EHoeUiTone::Normal);
		}
		AddRow(Page, "season", TEXT("Сезонная кампания"), FString());

		AddHeader(Page, TEXT("Вечный Состав"));
		AddRow(Page, "train", TEXT("Поезд"), Train ? FString(AHoeTrainSegment::GetTrainStateName(Train->GetTrainState())) : FString(TEXT("не здесь")));
		AddRow(Page, "coupe", TEXT("Ваше купе"), FString::Printf(TEXT("трофеев %d / %d"), C.VwsCompartment->GetUnlockedTrophyCount(), UHoeVwsCompartmentComponent::TrophySlotCount));

		AddHeader(Page, TEXT("Репутация"));
		const FName Factions[] = { UHoeFactionComponent::TinkersFactionId, UHoeFactionComponent::SynodFactionId, UHoeFactionComponent::EternalTrainFactionId,
			UHoeFactionComponent::WheelEmpireFactionId, UHoeFactionComponent::CarversFactionId, UHoeFactionComponent::FreeBaroniesFactionId, UHoeFactionComponent::EchoBrethrenFactionId };
		for (const FName Faction : Factions)
		{
			const int32 Rep = C.Factions->GetRep(Faction);
			AddRow(Page, Faction, UHoeFactionComponent::GetFactionDisplayName(Faction).ToString(),
				FString::Printf(TEXT("%s · %+d"), *UHoeFactionComponent::GetStepName(C.Factions->GetStepIndex(Faction)).ToString(), Rep),
				Rep > 0 ? EHoeUiTone::Good : Rep < 0 ? EHoeUiTone::Alarm : EHoeUiTone::Muted);
		}
		ResolveSelection(Page, Wanted);

		const FName Id = Page.Selected;
		if (Id == "district")
		{
			Page.DetailTitle = District;
			Page.DetailText = Biome.GameplaySummary;
		}
		else if (Id == "time")
		{
			Page.DetailText = TEXT("Сутки идут два часа: день с 06:00 до 20:00 длится 70 минут, ночь 50. Неделя мира называется Мельницей, в ней 11 дней. ")
				TEXT("Вечером одиннадцатого дня Мельница подходит близко, и до рассвета Резонанс держится на ступень выше.");
		}
		else if (Id == "ember")
		{
			Page.DetailText = TEXT("Огни-молельни стоят по берегу озера Углей. Горящий огонь держит Покой на 230 м вокруг: там не выходят враги Тревоги, не сбоят швы, тяга обычная. ")
				TEXT("Огонь прогорает, в Тревогу и Явь быстрее. Свечу покупают на Свечном торге и ставят клавишей E. Если горят все огни, Покой накрывает и озеро.");
		}
		else if (Id == "law")
		{
			Page.DetailText = TEXT("Флаг PvP и страховка: страница «Персонаж».");
		}
		else if (Id == "resonance")
		{
			Page.DetailText = TEXT("Покой: обычный мир.\nТревога: врагов больше, жилы тоже.\nЯвь: лёгкая гравитация, тройная добыча и Явления.\n\n")
				TEXT("Днём Покой, с 23:00 до 03:00 Тревога. В прилив Мельницы раз в 11 дней ступень выше: ночью приходит Явь.");
			if (Clock)
			{
				Page.DetailText += TEXT("\n\nПрогноз: ") + Clock->FormatForecast() + TEXT(".");
			}
			if (Weather && Weather->GetActiveManifestation() != EHoeManifestationType::None)
			{
				Page.DetailText += FString::Printf(TEXT("\n\nСейчас идёт Явление: %s"), AHoeManifestationSite::GetTypeName(Weather->GetActiveManifestation()));
			}
		}
		else if (Id == "season")
		{
			bool bDone = false;
			Page.DetailText = UHoeSeasonSubsystem::BuildHudSnippet(World, bDone);
			Page.Actions.Add(CharacterAction(C, TEXT("Сдать припасы в кампанию"), [](AHoeCharacter& Target) { Target.RequestSeasonSupply(); }));
		}
		else if (Id == "train")
		{
			if (Train && !Train->GetStopTitle().IsEmpty())
			{
				Page.DetailText = FString::Printf(TEXT("Станция: %s\n\n"), *Train->GetStopTitle());
				if (!Train->GetDestination().IsEmpty())
				{
					Page.DetailText = FString::Printf(TEXT("Назначение: %s\n"), *Train->GetDestination()) + Page.DetailText;
				}
			}
			Page.DetailText += TEXT("Отправляют колокол на станции и рычаг хода в первом вагоне. Станцию выбирают на карте путей там же, на стене; без выбора направление задаёт стрелка у путей.");
		}
		else if (Id == "coupe")
		{
			Page.DetailText = FString::Printf(TEXT("Отделка: %s\nВ рундуке: латунь %d, жила %d"),
				UHoeVwsCompartmentComponent::GetStyleDisplayName(C.VwsCompartment->GetCompartmentStyle()), C.VwsCompartment->GetStashBrass(), C.VwsCompartment->GetStashVein());
			for (int32 Index = 0; Index < UHoeVwsCompartmentComponent::TrophySlotCount; ++Index)
			{
				if (C.VwsCompartment->GetTrophyMask() & (1 << Index))
				{
					Page.DetailText += FString::Printf(TEXT("\nТрофей: %s"), UHoeVwsCompartmentComponent::GetTrophyTitle(Index));
				}
			}
			AHoeInteractable* Rack = FindStand<AHoeCompartmentRack>(C);
			const TCHAR* Where = TEXT("Подойдите к своему купе");
			Page.Actions.Add(StandAction(C, Rack, TEXT("Отдохнуть и забрать припасы"), Where, EHoeEconomyOpMode::Acquire));
			Page.Actions.Add(StandAction(C, Rack, TEXT("Сложить припасы и сменить отделку"), Where, EHoeEconomyOpMode::Contribute));
		}
		else
		{
			Page.DetailText = FString::Printf(TEXT("Ступень %d из 25. Репутация растёт за задания и открывает чертежи."), C.Factions->GetStepIndex(Id) + 1);
		}
	}

	struct FHoeKeyHint
	{
		const TCHAR* Title;
		const TCHAR* Key;
	};

	void AddKeys(FHoeBookContent& Page, const TCHAR* Header, TConstArrayView<FHoeKeyHint> Keys, EHoeUiTone Tone)
	{
		AddHeader(Page, Header);
		for (const FHoeKeyHint& Key : Keys)
		{
			AddRow(Page, FName(TEXT("key"), Page.Rows.Num() + 1), Key.Title, Key.Key, Tone);
		}
	}

	void BuildKeys(FHoeBookContent& Page, FName Wanted)
	{
		static const FHoeKeyHint Fight[] = {
			{ TEXT("Ходьба"), TEXT("W A S D") }, { TEXT("Бег"), TEXT("левый Shift") }, { TEXT("Прыжок"), TEXT("пробел") }, { TEXT("Рывок"), TEXT("левый Ctrl") },
			{ TEXT("Лёгкий удар, выстрел"), TEXT("левая кнопка") }, { TEXT("Тяжёлый удар, перезарядка"), TEXT("правая кнопка") },
			{ TEXT("Блок, прицел винтовки"), TEXT("F") }, { TEXT("Парирование"), TEXT("Q") }, { TEXT("Толчок"), TEXT("G") },
			{ TEXT("Сменить оружие"), TEXT("Tab") }, { TEXT("Сменить инструмент"), TEXT("=") }, { TEXT("Применить инструмент"), TEXT("средняя кнопка или −") } };
		static const FHoeKeyHint Windows[] = {
			{ TEXT("Действие с предметом"), TEXT("E") }, { TEXT("Карта материка"), TEXT("M") }, { TEXT("Дорожная книга"), TEXT("F1") }, { TEXT("Отладочный экран"), TEXT("F2") } };
		static const FHoeKeyHint Test[] = {
			{ TEXT("Выдать сырьё"), TEXT("C") }, { TEXT("Прибавить Тлен"), TEXT("X") }, { TEXT("Следующая погода Резонанса"), TEXT("0") }, { TEXT("Явление"), TEXT("O") },
			{ TEXT("Враги"), TEXT("1 – 5") }, { TEXT("Обрыв, огонь, бочка, пар"), TEXT("6 – 9") },
			{ TEXT("Верстак"), TEXT("K") }, { TEXT("Аукцион, цех, почта"), TEXT("J") }, { TEXT("Касса контрактов"), TEXT("Y") }, { TEXT("Станция с поездом"), TEXT("U") },
			{ TEXT("Залежь латуни, жилы"), TEXT("N, F4") }, { TEXT("Веха разведки"), TEXT("L") }, { TEXT("Баррикада"), TEXT("\\") }, { TEXT("Существо: выбрать, поставить"), TEXT("], [") },
			{ TEXT("Молельня, Шов, караван, страж"), TEXT("Home, End, PgUp, Del") }, { TEXT("Купе"), TEXT("Backspace") }, { TEXT("Сменить биом"), TEXT("Insert") },
			{ TEXT("Сохранить, стереть профиль"), TEXT(";  и  '") } };
		AddKeys(Page, TEXT("Движение и бой"), Fight, EHoeUiTone::Normal);
		AddKeys(Page, TEXT("Мир и окна"), Windows, EHoeUiTone::Normal);
		AddKeys(Page, TEXT("Клавиши теста"), Test, EHoeUiTone::Muted);
		ResolveSelection(Page, Wanted);
		Page.DetailTitle = TEXT("Управление книгой");
		Page.DetailText = TEXT("Tab и Shift+Tab листают страницы.\nСтрелки вверх и вниз выбирают строку.\nE или Enter нажимает первую доступную кнопку.\nF1 или Esc закрывает книгу.\n\n"
			"Игра при открытой книге не останавливается. Если вас ударят, книга закроется сама.\n\nКлавиши теста нужны только для проверки, в готовой игре их не будет.");
	}
}

FString FHoeBookContent::MakeSignature() const
{
	FString Out = Summary + TEXT("|") + Selected.ToString() + TEXT("|") + DetailTitle + TEXT("|") + DetailText;
	for (const FHoeBookRow& Row : Rows)
	{
		Out += TEXT("|") + Row.Id.ToString() + TEXT("|") + Row.Title + TEXT("|") + Row.Value + TEXT("|") + FString::FromInt(static_cast<int32>(Row.Tone));
	}
	for (const FHoeBookAction& Action : Actions)
	{
		Out += TEXT("|") + Action.Label + TEXT("|") + Action.Blocked;
	}
	return Out;
}

const TCHAR* HoeBook::GetPageTitle(EHoeBookPage Page)
{
	switch (Page)
	{
		case EHoeBookPage::Character: return TEXT("Персонаж");
		case EHoeBookPage::Items:     return TEXT("Вещи");
		case EHoeBookPage::Recipes:   return TEXT("Чертежи");
		case EHoeBookPage::Contracts: return TEXT("Задания");
		case EHoeBookPage::Mastery:   return TEXT("Мастерство");
		case EHoeBookPage::Auction:   return TEXT("Торг");
		case EHoeBookPage::Guild:     return TEXT("Цех");
		case EHoeBookPage::Mail:      return TEXT("Почта");
		case EHoeBookPage::World:     return TEXT("Мир");
		case EHoeBookPage::Keys:      return TEXT("Клавиши");
		default:                      return TEXT("");
	}
}

FHoeBookContent HoeBook::Build(EHoeBookPage Page, AHoeCharacter& Character, FName Selected, const FString& District)
{
	FHoeBookContent Content;
	switch (Page)
	{
		case EHoeBookPage::Character: BuildCharacter(Content, Character, Selected); break;
		case EHoeBookPage::Items:     BuildItems(Content, Character, Selected); break;
		case EHoeBookPage::Recipes:   BuildRecipes(Content, Character, Selected); break;
		case EHoeBookPage::Contracts: BuildContracts(Content, Character, Selected); break;
		case EHoeBookPage::Mastery:   BuildMastery(Content, Character, Selected); break;
		case EHoeBookPage::Auction:   BuildAuction(Content, Character, Selected); break;
		case EHoeBookPage::Guild:     BuildGuild(Content, Character, Selected); break;
		case EHoeBookPage::Mail:      BuildMail(Content, Character, Selected); break;
		case EHoeBookPage::World:     BuildWorld(Content, Character, Selected, District); break;
		default:                      BuildKeys(Content, Selected); break;
	}
	if (Content.DetailTitle.IsEmpty())
	{
		const FHoeBookRow* Row = Content.Rows.FindByPredicate([&Content](const FHoeBookRow& Item) { return !Item.bHeader && Item.Id == Content.Selected; });
		Content.DetailTitle = Row ? Row->Title : FString(GetPageTitle(Page));
	}
	return Content;
}

EHoeBookPage HoeBook::GetStandPage(const AHoeInteractable& Stand)
{
	if (const AHoeCraftingBench* Bench = Cast<AHoeCraftingBench>(&Stand))
	{
		return Bench->HasFixedRecipe() ? EHoeBookPage::Count : EHoeBookPage::Recipes;
	}
	return Stand.IsA<AHoeContractBoard>() ? EHoeBookPage::Contracts
		: Stand.IsA<AHoeAuctionKiosk>() ? EHoeBookPage::Auction
		: Stand.IsA<AHoeGuildChest>() ? EHoeBookPage::Guild
		: Stand.IsA<AHoeTelegraphPost>() ? EHoeBookPage::Mail
		: EHoeBookPage::Count;
}

FString HoeBook::GetPrompt(const AHoeInteractable& Target)
{
	static const TMap<FName, const TCHAR*> Prompts = {
		{ "HoeCraftingBench", TEXT("Верстак") },
		{ "HoeContractBoard", TEXT("Касса контрактов") },
		{ "HoeAuctionKiosk", TEXT("Аукцион") },
		{ "HoeGuildChest", TEXT("Сундук цеха") },
		{ "HoeTelegraphPost", TEXT("Почта-телеграф") },
		{ "HoeCompartmentRack", TEXT("Купе: отдохнуть") },
		{ "HoeGuildPlatformAnvil", TEXT("Цеховая платформа") },
		{ "HoeInfirmaryTable", TEXT("Лазарет: лечиться") },
		{ "HoeTavernCounter", TEXT("Таверна: послушать слухи") },
		{ "HoeRailSwitch", TEXT("Перевести стрелку") },
		{ "HoeStationSignal", TEXT("Колокол станции") },
		{ "HoeTrainControlLever", TEXT("Рычаг хода") },
		{ "HoeDriverSeat", TEXT("Сесть за регулятор") },
		{ "HoeTrainMap", TEXT("Карта путей: выбрать станцию") },
		{ "HoeFerryMap", TEXT("Карта пролива: где сейчас паромы") },
		{ "HoeResourceNodeVein", TEXT("Добыть жилу") },
		{ "HoeResourceNode", TEXT("Добыть латунь") },
		{ "HoeSteamBarrel", TEXT("Взорвать бочку") },
		{ "HoeSteamVent", TEXT("Открыть пар") },
		{ "HoeSynodShrine", TEXT("Молельня: снять Тлен") },
		{ "HoeEmberPillar", TEXT("Огонь-молельня: поставить свечу") },
		{ "HoeCandleStall", TEXT("Купить свечу Синода: 6 колёс") },
		{ "HoeLicenceDesk", TEXT("Купить лицензию на срез жилы") },
		{ "HoeLootSatchel", TEXT("Забрать тюк") },
		{ "HoeSupplyCaravan", TEXT("Караван") },
		{ "HoeSurveyBeacon", TEXT("Снять промер вехи") },
		{ "HoeManifestationSite", TEXT("Очаг Явления") },
		{ "HoeCampaignChronicleBoard", TEXT("Летопись кампании") },
		{ "HoeBellbirdPerch", TEXT("Слушать звонарей") },
		{ "HoeEchoMercyInteractable", TEXT("Обряд милосердия") },
		{ "HoeGuardianConduitPylon", TEXT("Перебить контур стража") },
	};
	if (const AHoeHarvestPoint* Point = Cast<AHoeHarvestPoint>(&Target))
	{
		return Point->GetPromptText();
	}
	if (const AHoeVeinCut* Cut = Cast<AHoeVeinCut>(&Target))
	{
		return Cut->GetCutsLeft() <= 0 ? TEXT("Жила зарастает") : Cut->IsQuiet() ? TEXT("Резать жилу") : TEXT("Жила горит: ждите, пока погаснет");
	}
	if (const AHoeFerryStop* Booth = Cast<AHoeFerryStop>(&Target))
	{
		return Booth->GetPromptText();
	}
	if (const AHoeBench* Bench = Cast<AHoeBench>(&Target))
	{
		return Bench->GetPromptText();
	}
	if (const AHoePulseSledStop* Stop = Cast<AHoePulseSledStop>(&Target))
	{
		if (Stop->bCableway)
		{
			return Stop->IsSqueezed() ? FString(TEXT("Явь: канатка стоит")) : FString::Printf(TEXT("Канатка: ехать, %d колёс"), AHoePulseSledStop::TollWheels);
		}
		return Stop->IsSqueezed() ? FString(TEXT("Явь: туннель сжался"))
			: Stop->IsPulseLeaving() ? FString::Printf(TEXT("Пульс-сани: ехать, %d колёс"), AHoePulseSledStop::TollWheels)
			: FString::Printf(TEXT("Пульс идёт сюда, повернёт через %d с"), FMath::CeilToInt(Stop->GetSecondsToTurn()));
	}
	if (const AHoePulseSled* Sled = Cast<AHoePulseSled>(&Target))
	{
		return Sled->IsHooked() ? TEXT("Ждите следующую волну") : Sled->IsWaveBright() ? TEXT("Цепляй волну!") : TEXT("Темно: ждите волну");
	}
	for (const UClass* Class = Target.GetClass(); Class; Class = Class->GetSuperClass())
	{
		if (const TCHAR* const* Found = Prompts.Find(Class->GetFName()))
		{
			return *Found;
		}
	}
	return TEXT("Использовать");
}

FLinearColor HoeBook::GetToneColor(EHoeUiTone Tone)
{
	switch (Tone)
	{
		case EHoeUiTone::Muted: return FLinearColor(0.36f, 0.33f, 0.28f);
		case EHoeUiTone::Good:  return FLinearColor(0.95f, 0.62f, 0.20f);
		case EHoeUiTone::Vein:  return FLinearColor(0.20f, 0.75f, 0.80f);
		case EHoeUiTone::Alarm: return FLinearColor(0.90f, 0.14f, 0.09f);
		default:                return FLinearColor(0.80f, 0.74f, 0.62f);
	}
}
