#include "PvP/HoePvpTerritoryComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "PvP/HoeLootSatchel.h"
#include "World/HoeBiomeManager.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoePvp, Log, All);

UHoePvpTerritoryComponent::UHoePvpTerritoryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoePvpTerritoryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UHoePvpTerritoryComponent, CurrentSecurityRule);
	DOREPLIFETIME(UHoePvpTerritoryComponent, bPvpFlagged);
	DOREPLIFETIME(UHoePvpTerritoryComponent, bExpeditionInsured);
	DOREPLIFETIME(UHoePvpTerritoryComponent, BloodBountyWheels);
	DOREPLIFETIME(UHoePvpTerritoryComponent, DefeatTremorRemainingSec);
	DOREPLIFETIME(UHoePvpTerritoryComponent, ProtectedNodeItemId);
}

const TCHAR* UHoePvpTerritoryComponent::GetSecurityRuleLabel(EHoeZoneSecurityRule Rule)
{
	switch (Rule)
	{
		case EHoeZoneSecurityRule::SeamFullLoot:  return TEXT("ШОВ [FULL-LOOT PvP]");
		case EHoeZoneSecurityRule::FlaggedBorder: return TEXT("Пограничье");
		case EHoeZoneSecurityRule::PatronagePvE:
		default:                                  return TEXT("Покровительство PvE");
	}
}

void UHoePvpTerritoryComponent::BeginPlay()
{
	Super::BeginPlay();

	if (GetOwner() && GetOwner()->HasAuthority())
	{
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().SetTimer(
				TerritoryTimerHandle,
				this,
				&UHoePvpTerritoryComponent::TerritoryHeartbeatTick,
				1.0f,
				true);
		}
	}
}

void UHoePvpTerritoryComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(TerritoryTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void UHoePvpTerritoryComponent::TerritoryHeartbeatTick()
{
	AActor* OwnerActor = GetOwner();
	UWorld* World = GetWorld();
	if (!OwnerActor || !World || !OwnerActor->HasAuthority())
	{
		return;
	}

	if (DefeatTremorRemainingSec > 0.0f)
	{
		DefeatTremorRemainingSec = FMath::Max(0.0f, DefeatTremorRemainingSec - 1.0f);
	}

	// Определяем наиболее строгий правовой режим среди базового закона активного биома и локальных зон.
	EHoeZoneSecurityRule BestRule = AHoeBiomeManager::FindActiveProfile(World).BaseSecurityRule;
	const FVector Pos = OwnerActor->GetActorLocation();
	for (TActorIterator<AHoeZoneVolume> It(World); It; ++It)
	{
		const AHoeZoneVolume* Zone = *It;
		if (!Zone)
		{
			continue;
		}
		const double RadSq = FMath::Square(static_cast<double>(Zone->GetRadius()));
		if (FVector::DistSquared2D(Pos, Zone->GetActorLocation()) <= RadSq)
		{
			if (static_cast<uint8>(Zone->GetSecurityRule()) > static_cast<uint8>(BestRule))
			{
				BestRule = Zone->GetSecurityRule();
			}
		}
	}

	if (BestRule != CurrentSecurityRule)
	{
		const EHoeZoneSecurityRule PrevRule = CurrentSecurityRule;
		CurrentSecurityRule = BestRule;
		if (BestRule == EHoeZoneSecurityRule::SeamFullLoot)
		{
			UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::FogChimeManifest, EHoeTactileImpulse::ResonanceTremor, 0.9f);
			AHoeCharacter::NotifyActorToast(
				OwnerActor,
				220,
				5.5f,
				FColor::Red,
				TEXT("[ВХОД В РИСК-ЗОНУ «ШОВ»!] Принудительное PvP · Full-Loot (страховка НЕ действует, защищён 1 Узел) · Жила ×3!"));
		}
		else if (PrevRule == EHoeZoneSecurityRule::SeamFullLoot)
		{
			AHoeCharacter::NotifyActorToast(
				OwnerActor,
				220,
				3.5f,
				FColor::Green,
				TEXT("[Выход из Шва] Вы вернулись под закон провинции"));
		}
	}
}

void UHoePvpTerritoryComponent::TogglePvpFlag()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		ServerTogglePvpFlag_Implementation();
	}
	else
	{
		ServerTogglePvpFlag();
	}
}

void UHoePvpTerritoryComponent::ServerTogglePvpFlag_Implementation()
{
	bPvpFlagged = !bPvpFlagged;
	AActor* OwnerActor = GetOwner();
	UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::ParryClang, EHoeTactileImpulse::None, 0.5f);
	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		221,
		4.2f,
		bPvpFlagged ? FColor::Orange : FColor::Cyan,
		bPvpFlagged
			? TEXT("[Пограничный флаг ПОДНЯТ «←»] +20% добычи и наград · открыт согласный бой и саботаж караванов!")
			: TEXT("[Пограничный флаг СПУЩЕН «←»] В зонах Покровительства урон от игроков заблокирован"));
}

void UHoePvpTerritoryComponent::BuyInsuranceOrSelectProtectedNode()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		ServerBuyInsuranceOrSelectNode_Implementation();
	}
	else
	{
		ServerBuyInsuranceOrSelectNode();
	}
}

void UHoePvpTerritoryComponent::ServerBuyInsuranceOrSelectNode_Implementation()
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor)
	{
		return;
	}

	UHoeInventoryComponent* Inv = OwnerActor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeSocialEconomyComponent* Econ = OwnerActor->FindComponentByClass<UHoeSocialEconomyComponent>();

	// Выбираем/переключаем защищённый «Узел» (1 слот защиты в Шве по docs/04 §10) среди ремесленных вещей.
	if (Inv)
	{
		TArray<FName> Candidates;
		for (const FHoeItemStack& Stack : Inv->GetItemsSnapshot())
		{
			const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id);
			if (Stack.Count > 0 && Def)
			{
				Candidates.Add(Stack.Id);
			}
		}
		const FHoeGearSnapshot Gear = Inv->GetGearSnapshot();
		for (const TArray<FHoeGear>* List : { &Gear.Worn, &Gear.Used })
		{
			for (const FHoeGear& Item : *List)
			{
				if (!Item.IsEmpty())
				{
					Candidates.AddUnique(Item.Id);
				}
			}
		}
		if (Candidates.Num() > 0)
		{
			const int32 CurIdx = Candidates.IndexOfByKey(ProtectedNodeItemId);
			ProtectedNodeItemId = Candidates[(CurIdx + 1) % Candidates.Num()];
		}
	}

	const FHoeItemDef* ProtDef = FHoeCraftLibrary::Find(ProtectedNodeItemId);
	const FString ProtLabel = ProtDef ? ProtDef->DisplayName : TEXT("авто-выбор при гибели");

	if (!bExpeditionInsured && Econ)
	{
		if (Econ->TrySpendWheels(InsurancePolicyCostWheels, TEXT("ExpeditionInsurance")))
		{
			bExpeditionInsured = true;
			if (UHoeFactionComponent* Factions = OwnerActor->FindComponentByClass<UHoeFactionComponent>())
			{
				Factions->AddRep(UHoeFactionComponent::TinkersFactionId, 1);
			}
			UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::StationBell, EHoeTactileImpulse::None, 0.55f);
			AHoeCharacter::NotifyActorToast(
				OwnerActor,
				221,
				5.0f,
				FColor::Green,
				FString::Printf(
					TEXT("[Полис Жестянщиков оформлен · -%d колёс] Сумка защищена вне Шва | Узел Шва: «%s»"),
					InsurancePolicyCostWheels, *ProtLabel));
			return;
		}
	}

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		221,
		4.2f,
		bExpeditionInsured ? FColor::Green : FColor::Silver,
		FString::Printf(
			TEXT("[Страховка: %s | Узел защиты в Шве: «%s»] (полис стоит %d колёс, в Шве Full-Loot не страхуется)"),
			bExpeditionInsured ? TEXT("АКТИВНА") : TEXT("нет"),
			*ProtLabel,
			InsurancePolicyCostWheels));
}

bool UHoePvpTerritoryComponent::AllowIncomingPlayerDamage(AHoeCharacter* AttackerChar)
{
	AActor* OwnerActor = GetOwner();
	if (!AttackerChar || AttackerChar == OwnerActor)
	{
		return true;
	}

	// 1. В Риск-зоне «Шов» — честное принудительное PvP для всех.
	if (CurrentSecurityRule == EHoeZoneSecurityRule::SeamFullLoot)
	{
		return true;
	}

	UHoePvpTerritoryComponent* AttackerPvp = AttackerChar->FindComponentByClass<UHoePvpTerritoryComponent>();
	if (AttackerPvp && AttackerPvp->IsInSeamFullLoot())
	{
		return true;
	}

	// 2. Охота на «красных» (носители Кровяных тарифов или анафемы Пути Эхо) разрешена везде.
	const UHoeTaintComponent* MyTaint = OwnerActor ? OwnerActor->FindComponentByClass<UHoeTaintComponent>() : nullptr;
	if (BloodBountyWheels > 0 || (MyTaint && MyTaint->IsEchoPathActive()))
	{
		return true;
	}

	// 3. Обоюдный Пограничный флаг [←] — честная дуэль/стычка по согласию.
	const bool bAttackerFlagged = AttackerPvp && AttackerPvp->IsPvpFlagged();
	if (bPvpFlagged && bAttackerFlagged)
	{
		return true;
	}

	// 4. В Пограничье флагнутый агрессор может напасть, но платит Кровяной тариф (docs/04 §10).
	if (CurrentSecurityRule == EHoeZoneSecurityRule::FlaggedBorder && bAttackerFlagged && AttackerPvp)
	{
		AttackerPvp->AddBloodBounty(35, TEXT("Нападение в Пограничье"));
		if (UHoeFactionComponent* AttackerFac = AttackerChar->FindComponentByClass<UHoeFactionComponent>())
		{
			AttackerFac->AddRep(UHoeFactionComponent::WheelEmpireFactionId, -8);
			AttackerFac->AddRep(UHoeFactionComponent::SynodFactionId, -6);
		}
		return true;
	}

	AHoeCharacter::NotifyActorToast(
		AttackerChar,
		223,
		2.5f,
		FColor::Silver,
		TEXT("[Зона Покровительства] PvP выключено — поднимите обоюдный флаг [←] или выйдите к Шву [End]"));
	return false;
}

void UHoePvpTerritoryComponent::AddBloodBounty(int32 ExtraWheels, const TCHAR* Reason)
{
	if (ExtraWheels <= 0)
	{
		return;
	}
	BloodBountyWheels = FMath::Clamp(BloodBountyWheels + ExtraWheels, 0, 500);
	AHoeCharacter::NotifyActorToast(
		GetOwner(),
		223,
		4.2f,
		FColor::Red,
		FString::Printf(TEXT("[КРОВЯНОЙ ТАРИФ +%d -> %d колёс!] %s (охота открыта)"),
			ExtraWheels, BloodBountyWheels, Reason ? Reason : TEXT("Агрессия")));
}

void UHoePvpTerritoryComponent::ClearBloodBountyAndTremor()
{
	BloodBountyWheels = 0;
	DefeatTremorRemainingSec = 0.0f;
}

void UHoePvpTerritoryComponent::HandleOwnerDeathConsequences(const FVector& DeathLocation, AHoeCharacter* KillerPlayer)
{
	AActor* OwnerActor = GetOwner();
	UWorld* World = GetWorld();
	if (!OwnerActor || !World || !OwnerActor->HasAuthority())
	{
		return;
	}

	UHoeInventoryComponent* Inv = OwnerActor->FindComponentByClass<UHoeInventoryComponent>();
	UHoeSocialEconomyComponent* Econ = OwnerActor->FindComponentByClass<UHoeSocialEconomyComponent>();
	const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>();
	const FString MyCallsign = Econ ? Econ->GetCallsign() : TEXT("Резонатор");

	// 1. Выплата Кровяных охотнику, если погиб разыскиваемый агрессор.
	if (KillerPlayer && KillerPlayer != OwnerActor && BloodBountyWheels > 0)
	{
		const int32 BountyPaid = BloodBountyWheels;
		BloodBountyWheels = 0;
		if (UHoeSocialEconomyComponent* KillerEcon = KillerPlayer->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			KillerEcon->AddWheels(BountyPaid, TEXT("BloodBountyClaim"));
		}
		if (UHoeFactionComponent* KillerFac = KillerPlayer->FindComponentByClass<UHoeFactionComponent>())
		{
			KillerFac->AddRep(UHoeFactionComponent::WheelEmpireFactionId, 4);
			KillerFac->AddRep(UHoeFactionComponent::SynodFactionId, 3);
		}
		if (UHoeMasteryComponent* KillerMastery = KillerPlayer->FindComponentByClass<UHoeMasteryComponent>())
		{
			KillerMastery->GrantProfessionXp(EHoeProfessionId::Duelist, 25);
		}
		AHoeCharacter::NotifyActorToast(
			KillerPlayer,
			224,
			4.8f,
			FColor::Yellow,
			FString::Printf(TEXT("[Охота за головами!] Получено +%d кровяных колёс за устранение «%s»"), BountyPaid, *MyCallsign));
	}

	// 2. Риск-зона «Шов»: честный Full-Loot (кроме вживлённых имплантов и 1 защищённого «Узла» — docs/04 §10, §13).
	if (CurrentSecurityRule == EHoeZoneSecurityRule::SeamFullLoot && Inv)
	{
		TArray<FHoeItemStack> Dropped;
		bool bProtectedSaved = false;
		// Надетое падает вместе с сумкой. Вживлённые импланты лежат не в сумке и остаются в теле.
		const TArray<FHoeGear> LostGear = Inv->StripForLoot(ProtectedNodeItemId, bProtectedSaved);
		const TArray<FHoeItemStack> Snapshot = Inv->GetItemsSnapshot();

		for (const FHoeItemStack& Stack : Snapshot)
		{
			if (Stack.Id.IsNone() || Stack.Count <= 0)
			{
				continue;
			}
			const FHoeItemDef* Def = FHoeCraftLibrary::Find(Stack.Id);

			int32 DropCount = Stack.Count;
			const bool bIsChosenProtected = (!ProtectedNodeItemId.IsNone() && Stack.Id == ProtectedNodeItemId);
			const bool bAutoProtectCrafted = (ProtectedNodeItemId.IsNone() && Def != nullptr);
			if (!bProtectedSaved && (bIsChosenProtected || bAutoProtectCrafted))
			{
				bProtectedSaved = true;
				DropCount -= 1; // 1 предмет в защищённом «Узле» уцелел!
			}

			if (DropCount > 0 && Inv->TryConsume(Stack.Id, DropCount))
			{
				FHoeItemStack DStack;
				DStack.Id = Stack.Id;
				DStack.Count = DropCount;
				Dropped.Add(DStack);
			}
		}

		int32 DroppedCoins = 0;
		if (Econ && Econ->GetWheels() >= 4)
		{
			DroppedCoins = Econ->GetWheels() / 4;
			Econ->TrySpendWheels(DroppedCoins, TEXT("SeamFullLootDrop"));
		}

		if (Dropped.Num() > 0 || LostGear.Num() > 0 || DroppedCoins > 0)
		{
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			SpawnParams.ObjectFlags |= RF_Transient;
			if (AHoeLootSatchel* Satchel = World->SpawnActor<AHoeLootSatchel>(DeathLocation, FRotator::ZeroRotator, SpawnParams))
			{
				Satchel->InitializeDroppedLoot(MyCallsign, Dropped, DroppedCoins, true, LostGear);
			}
		}

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			224,
			5.5f,
			FColor::Red,
			TEXT("[ГИБЕЛЬ В ШВЕ · FULL LOOT!] На месте смерти упал походный тюк [E] (импланты и 1 Узел сохранены)"));
		return;
	}

	// 3. Гибель вне Шва: проверяем Экспедиционный полис Жестянщиков.
	if (bExpeditionInsured)
	{
		bExpeditionInsured = false;
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			224,
			4.8f,
			FColor::Green,
			TEXT("[Страховка Жестянщиков сработала!] Сумка и выносливость сохранены, полис погашен"));
		return;
	}

	// 4. Без страховки вне Шва: сумка надрывается (30% сырой латуни/жилы падает в тюк + 45 с «дрожь гибели», docs/04 §4).
	TArray<FHoeItemStack> TornBagDrop;
	if (Inv)
	{
		TArray<FName> RawIds = { FHoeCraftLibrary::BrassId(), FHoeCraftLibrary::VeinId() };
		for (const FHoeRawMaterial& Raw : FHoeRawMaterials::GetAll())
		{
			RawIds.Add(Raw.Id);
		}
		for (const FName RawId : RawIds)
		{
			const int32 Have = Inv->CountOf(RawId);
			const int32 Lose = (Have >= 3) ? FMath::Max(1, Have / 3) : 0;
			if (Lose > 0 && Inv->TryConsume(RawId, Lose))
			{
				FHoeItemStack DStack;
				DStack.Id = RawId;
				DStack.Count = Lose;
				TornBagDrop.Add(DStack);
			}
		}
	}

	if (TornBagDrop.Num() > 0)
	{
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		SpawnParams.ObjectFlags |= RF_Transient;
		if (AHoeLootSatchel* Satchel = World->SpawnActor<AHoeLootSatchel>(DeathLocation, FRotator::ZeroRotator, SpawnParams))
		{
			Satchel->InitializeDroppedLoot(MyCallsign, TornBagDrop, 0, false);
		}
	}

	const bool bHasSporeFilter = Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::SporeFilter);
	if (!bHasSporeFilter)
	{
		DefeatTremorRemainingSec = 45.0f;
	}

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		224,
		4.5f,
		FColor::Orange,
		TornBagDrop.Num() > 0
			? TEXT("[Сумка надорвалась!] Часть руды/жилы просыпалась в тюк [E] (оформляй полис [PgDn]!)")
			: TEXT("[Дрожь поражения 45 с] Реген стамины -20% (снимается в лазарете или у святилища Синода)"));
}

FString UHoePvpTerritoryComponent::BuildHudSummaryLine() const
{
	return FString::Printf(
		TEXT("Территория: %s | [←] Флаг PvP: %s | [PgDn] Полис: %s%s%s"),
		GetSecurityRuleLabel(CurrentSecurityRule),
		bPvpFlagged ? TEXT("ВКЛ (+20%)") : TEXT("выкл"),
		bExpeditionInsured ? TEXT("АКТИВЕН") : TEXT("нет"),
		BloodBountyWheels > 0 ? *FString::Printf(TEXT(" | Кровяные: %dк!"), BloodBountyWheels) : TEXT(""),
		DefeatTremorRemainingSec > 0.0f ? *FString::Printf(TEXT(" | Дрожь %.0fс"), DefeatTremorRemainingSec) : TEXT(""));
}

void UHoePvpTerritoryComponent::RestoreSnapshot(bool bInFlagged, bool bInInsured, int32 InBounty, FName InProtectedId)
{
	bPvpFlagged = bInFlagged;
	bExpeditionInsured = bInInsured;
	BloodBountyWheels = FMath::Clamp(InBounty, 0, 500);
	ProtectedNodeItemId = InProtectedId;
}
