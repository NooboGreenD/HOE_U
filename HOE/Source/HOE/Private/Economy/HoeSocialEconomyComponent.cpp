#include "Economy/HoeSocialEconomyComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Contracts/HoeContractLibrary.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeEconomyLedgerSubsystem.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "World/HoeBiomeManager.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoePlayerEcon, Log, All);

namespace
{
	int32 EstimateMarketPriceWheels(const FHoeItemDef& Def)
	{
		int32 RawVal = Def.BrassCost * 6 + Def.VeinCost * 12 + Def.TaintGain * 4;
		for (const TPair<FName, int32>& Cost : Def.RawCost)
		{
			const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Cost.Key);
			RawVal += Raw ? Raw->PriceWheels * Cost.Value : 0;
		}
		int32 GradeBonus = 4;
		switch (Def.Grade)
		{
			case EHoeItemGrade::Samovar:      GradeBonus = 4; break;
			case EHoeItemGrade::Skilled:      GradeBonus = 8; break;
			case EHoeItemGrade::Guild:        GradeBonus = 14; break;
			case EHoeItemGrade::Ligature:     GradeBonus = 22; break;
			case EHoeItemGrade::SynodStamped: GradeBonus = 30; break;
			default: break;
		}
		return FMath::Max(10, RawVal + GradeBonus);
	}
}

UHoeSocialEconomyComponent::UHoeSocialEconomyComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeSocialEconomyComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeSocialEconomyComponent, Callsign);
	DOREPLIFETIME(UHoeSocialEconomyComponent, Wheels);
	DOREPLIFETIME(UHoeSocialEconomyComponent, GuildId);
	DOREPLIFETIME(UHoeSocialEconomyComponent, GuildName);
	DOREPLIFETIME(UHoeSocialEconomyComponent, OpMode);
	DOREPLIFETIME(UHoeSocialEconomyComponent, SelectedIndex);
	DOREPLIFETIME(UHoeSocialEconomyComponent, Inbox);
	DOREPLIFETIME(UHoeSocialEconomyComponent, SelectedContractCursor);
	DOREPLIFETIME(UHoeSocialEconomyComponent, ActiveContractId);
	DOREPLIFETIME(UHoeSocialEconomyComponent, ActiveContractProgress);
	DOREPLIFETIME(UHoeSocialEconomyComponent, CompletedContractsTotal);
}

void UHoeSocialEconomyComponent::EnsureWorldCallsignAssigned()
{
	if (!Callsign.IsEmpty())
	{
		return;
	}

	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	// Детерминированный слот в рамках текущего UWorld: игрок #1 в PIE всегда получает «Резонатор #1» (Resonator_1),
	// игрок #2 — «Резонатор #2» (Resonator_2), даже при многократных перезапусках PIE без закрытия редактора.
	TSet<int32> UsedIndices;
	if (UWorld* World = GetWorld())
	{
		for (TActorIterator<APawn> It(World); It; ++It)
		{
			const APawn* Pawn = *It;
			if (!Pawn || Pawn == OwnerActor)
			{
				continue;
			}
			if (const UHoeSocialEconomyComponent* OtherEcon = Pawn->FindComponentByClass<UHoeSocialEconomyComponent>())
			{
				const FString& OtherCallsign = OtherEcon->GetCallsign();
				FString Digits;
				for (TCHAR Ch : OtherCallsign)
				{
					if (FChar::IsDigit(Ch))
					{
						Digits.AppendChar(Ch);
					}
				}
				if (!Digits.IsEmpty())
				{
					UsedIndices.Add(FCString::Atoi(*Digits));
				}
			}
		}
	}

	int32 SlotIdx = 1;
	while (UsedIndices.Contains(SlotIdx))
	{
		++SlotIdx;
	}
	Callsign = FString::Printf(TEXT("Резонатор #%d"), SlotIdx);
}

FString UHoeSocialEconomyComponent::GetSlotSlug() const
{
	if (!PersistentSlotOverride.IsEmpty())
	{
		return PersistentSlotOverride;
	}
	FString Digits;
	for (TCHAR Ch : Callsign)
	{
		if (FChar::IsDigit(Ch))
		{
			Digits.AppendChar(Ch);
		}
	}
	if (!Digits.IsEmpty())
	{
		return FString::Printf(TEXT("Resonator_%s"), *Digits);
	}
	return FString();
}

void UHoeSocialEconomyComponent::BeginPlay()
{
	Super::BeginPlay();

	AActor* OwnerActor = GetOwner();
	if (OwnerActor && OwnerActor->HasAuthority())
	{
		EnsureWorldCallsignAssigned();

		if (Wheels <= 0)
		{
			Wheels = FMath::Max(0, UHoeCombatSettings::Get().StartingWheels);
		}

		// Журнал экономики (Спринт 27): стартовый паёк — база кошелька, не кран.
		if (UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this))
		{
			Ledger->RecordWalletBaseline(this, TEXT("start"));
		}

		if (UWorld* World = GetWorld())
		{
			AHoeRegionEconomyManager::GetOrSpawn(World);
		}
	}
}

void UHoeSocialEconomyComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	const AActor* OwnerActor = GetOwner();
	if (OwnerActor && OwnerActor->HasAuthority())
	{
		if (UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this))
		{
			Ledger->RecordWalletDetached(this);
		}
	}

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(MailTransitTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

const TCHAR* UHoeSocialEconomyComponent::GetOpModeLabel(EHoeEconomyOpMode Mode)
{
	switch (Mode)
	{
		case EHoeEconomyOpMode::Acquire:    return TEXT("Покупка / Выдача");
		case EHoeEconomyOpMode::Contribute: return TEXT("Выставить / Вложить / Отправить");
		default:                            return TEXT("—");
	}
}

int32 UHoeSocialEconomyComponent::GetReadyMailCount() const
{
	int32 Ready = 0;
	for (const FHoeMailMessage& M : Inbox)
	{
		if (M.bDelivered)
		{
			++Ready;
		}
	}
	return Ready;
}

int32 UHoeSocialEconomyComponent::GetInTransitMailCount() const
{
	int32 Transit = 0;
	for (const FHoeMailMessage& M : Inbox)
	{
		if (!M.bDelivered)
		{
			++Transit;
		}
	}
	return Transit;
}

int32 UHoeSocialEconomyComponent::GetPendingMailWheels(bool bDeliveredOnly) const
{
	int32 Total = 0;
	for (const FHoeMailMessage& Msg : Inbox)
	{
		if (!bDeliveredOnly || Msg.bDelivered)
		{
			Total += FMath::Max(0, Msg.AttachedWheels);
		}
	}
	return Total;
}

float UHoeSocialEconomyComponent::GetMinRemainingTransitSeconds() const
{
	float Best = 0.0f;
	bool bFound = false;
	for (const FHoeMailMessage& M : Inbox)
	{
		if (!M.bDelivered)
		{
			if (!bFound || M.RemainingTransitSeconds < Best)
			{
				Best = M.RemainingTransitSeconds;
				bFound = true;
			}
		}
	}
	return Best;
}

void UHoeSocialEconomyComponent::AddWheels(int32 Amount, const TCHAR* Reason)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	Wheels += Amount;
	UE_LOG(LogHoePlayerEcon, Log, TEXT("[HOE] %s: +%d колёс (%s) -> баланс %d"),
		*Callsign, Amount, Reason ? Reason : TEXT("начисление"), Wheels);

	if (UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this))
	{
		Ledger->RecordWalletDelta(this, Amount, Reason ? Reason : TEXT(""));
	}
}

bool UHoeSocialEconomyComponent::TrySpendWheels(int32 Amount, const TCHAR* Reason)
{
	if (Amount <= 0)
	{
		return true;
	}

	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Wheels < Amount)
	{
		return false;
	}

	Wheels -= Amount;
	UE_LOG(LogHoePlayerEcon, Log, TEXT("[HOE] %s: -%d колёс (%s) -> баланс %d"),
		*Callsign, Amount, Reason ? Reason : TEXT("списание"), Wheels);

	if (UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this))
	{
		Ledger->RecordWalletDelta(this, -Amount, Reason ? Reason : TEXT(""));
	}
	return true;
}

void UHoeSocialEconomyComponent::SetGuildMembership(int32 InGuildId, const FString& InGuildName)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	GuildId = InGuildId;
	GuildName = InGuildName;
}

void UHoeSocialEconomyComponent::ToggleOpMode()
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	OpMode = (OpMode == EHoeEconomyOpMode::Acquire)
		? EHoeEconomyOpMode::Contribute
		: EHoeEconomyOpMode::Acquire;
}

void UHoeSocialEconomyComponent::SetSelectedIndex(int32 NewIndex)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	SelectedIndex = FMath::Max(0, NewIndex);
}

void UHoeSocialEconomyComponent::EnqueueIncomingMail(const FHoeMailMessage& Mail)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	// Идемпотентность MailId (Спринт 27): повтор того же письма в ящик не кладётся.
	if (UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this))
	{
		if (!Ledger->AdmitMailEnqueue(this, Mail))
		{
			return;
		}
	}

	FHoeMailMessage Copy = Mail;
	if (Copy.RemainingTransitSeconds <= 0.0f)
	{
		Copy.RemainingTransitSeconds = 0.0f;
		Copy.bDelivered = true;
	}
	Inbox.Add(Copy);

	if (!Copy.bDelivered)
	{
		StartTransitTimerIfNeeded();
	}
	else
	{
		OnRep_Inbox();
	}
}

void UHoeSocialEconomyComponent::StartTransitTimerIfNeeded()
{
	UWorld* World = GetWorld();
	if (!World || World->GetTimerManager().IsTimerActive(MailTransitTimerHandle))
	{
		return;
	}

	World->GetTimerManager().SetTimer(
		MailTransitTimerHandle,
		this,
		&UHoeSocialEconomyComponent::TickMailTransit,
		1.0f,
		true);
}

void UHoeSocialEconomyComponent::TickMailTransit()
{
	bool bAnyStillInTransit = false;
	bool bAnyNewlyArrived = false;

	for (FHoeMailMessage& M : Inbox)
	{
		if (!M.bDelivered)
		{
			M.RemainingTransitSeconds = FMath::Max(0.0f, M.RemainingTransitSeconds - 1.0f);
			if (M.RemainingTransitSeconds <= 0.0f)
			{
				M.bDelivered = true;
				bAnyNewlyArrived = true;
				UE_LOG(LogHoePlayerEcon, Log, TEXT("[HOE] Почта прибыла адресату %s: «%s» (колёс %d, предмет %s x%d)"),
					*Callsign, *M.Subject, M.AttachedWheels, *M.AttachedItemId.ToString(), M.AttachedItemCount);
			}
			else
			{
				bAnyStillInTransit = true;
			}
		}
	}

	if (bAnyNewlyArrived)
	{
		// В listen-server / standalone PIE OnRep на хосте сам не зовётся — вызываем явно.
		OnRep_Inbox();
	}

	if (!bAnyStillInTransit)
	{
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().ClearTimer(MailTransitTimerHandle);
		}
	}
}

int32 UHoeSocialEconomyComponent::ClaimReadyMail(
	UHoeInventoryComponent* Inventory,
	int32& OutClaimedWheels,
	int32& OutClaimedItems,
	FString& OutSummary)
{
	OutClaimedWheels = 0;
	OutClaimedItems = 0;
	OutSummary.Reset();

	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || !Inventory)
	{
		return 0;
	}

	int32 ClaimedMessages = 0;
	FString LastSubject;
	UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this);

	for (int32 i = Inbox.Num() - 1; i >= 0; --i)
	{
		if (!Inbox[i].bDelivered)
		{
			continue;
		}

		// Атомарно изымаем запись из ящика ДО выдачи наград (защита от повторного чтения / дюпа, docs/05 §10).
		const FHoeMailMessage Msg = Inbox[i];
		Inbox.RemoveAt(i);

		// Письмо выдаётся не более одного раза за сессию (повтор после отката/гонки только изымается).
		if (Ledger && !Ledger->TryConsumeMailClaim(this, Msg))
		{
			continue;
		}
		++ClaimedMessages;
		LastSubject = Msg.Subject;

		if (Msg.AttachedWheels > 0)
		{
			AddWheels(Msg.AttachedWheels, TEXT("Почта-телеграф"));
			OutClaimedWheels += Msg.AttachedWheels;
		}

		if (!Msg.AttachedItemId.IsNone() && Msg.AttachedItemCount > 0)
		{
			Inventory->AddItem(Msg.AttachedItemId, Msg.AttachedItemCount);
			OutClaimedItems += Msg.AttachedItemCount;
		}
	}

	LastNotifiedDeliveredCount = GetReadyMailCount();

	if (ClaimedMessages > 0)
	{
		OutSummary = FString::Printf(
			TEXT("Почта-телеграф: получено писем %d («%s») -> +%d колёс, предметов +%d"),
			ClaimedMessages, *LastSubject, OutClaimedWheels, OutClaimedItems);

		if (UHoeMetricsLogger* Metrics = OwnerActor->FindComponentByClass<UHoeMetricsLogger>())
		{
			Metrics->LogEconomyEvent(TEXT("MAIL_CLAIM"), OutClaimedWheels);
		}
	}

	return ClaimedMessages;
}

bool UHoeSocialEconomyComponent::PickContributableItem(
	const UHoeInventoryComponent* Inventory,
	FName& OutItemId,
	int32& OutCount,
	FString& OutDisplayName,
	int32& OutSuggestedPriceWheels) const
{
	if (!Inventory)
	{
		return false;
	}

	// 0) Вещь выбрана в окне: отдаём только её.
	if (const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(ContributeItemId))
	{
		OutItemId = Raw->Id;
		OutCount = 1;
		OutDisplayName = Raw->Name;
		OutSuggestedPriceWheels = Raw->PriceWheels;
		return Inventory->CountOf(Raw->Id) > 0;
	}
	const bool bRawChosen = ContributeItemId == FHoeCraftLibrary::VeinId() || ContributeItemId == FHoeCraftLibrary::BrassId();
	if (!ContributeItemId.IsNone() && !bRawChosen)
	{
		const FHoeItemDef* Chosen = FHoeCraftLibrary::Find(ContributeItemId);
		if (!Chosen || Chosen->bImplant || Inventory->CountOf(ContributeItemId) <= 0)
		{
			return false;
		}
		OutItemId = Chosen->Id;
		OutCount = 1;
		OutDisplayName = Chosen->DisplayName;
		OutSuggestedPriceWheels = EstimateMarketPriceWheels(*Chosen);
		return true;
	}

	// 1) Приоритет — выбранный игроком в Z/R чертёж, если такой ремесленный предмет есть в сумке (импланты вживлены и не продаются).
	const FName SelectedId = Inventory->GetSelectedRecipeId();
	if (!bRawChosen && !SelectedId.IsNone() && Inventory->CountOf(SelectedId) > 0)
	{
		if (const FHoeItemDef* SelectedDef = FHoeCraftLibrary::Find(SelectedId))
		{
			if (!SelectedDef->bImplant)
			{
				OutItemId = SelectedDef->Id;
				OutCount = 1;
				OutDisplayName = SelectedDef->DisplayName;
				OutSuggestedPriceWheels = EstimateMarketPriceWheels(*SelectedDef);
				return true;
			}
		}
	}

	// 2) Любой другой скрафченный не-имплант в инвентаре.
	for (const FHoeItemDef& Def : FHoeCraftLibrary::GetAll())
	{
		if (!bRawChosen && !Def.bImplant && Inventory->CountOf(Def.Id) > 0)
		{
			OutItemId = Def.Id;
			OutCount = 1;
			OutDisplayName = Def.DisplayName;
			OutSuggestedPriceWheels = EstimateMarketPriceWheels(Def);
			return true;
		}
	}

	// 3) Сырьё: срез живой жилы (скоропорт 48 ч, docs/04 §9) или связка латуни.
	if (ContributeItemId != FHoeCraftLibrary::BrassId() && Inventory->CountOf(FHoeCraftLibrary::VeinId()) >= 1)
	{
		OutItemId = FHoeCraftLibrary::VeinId();
		OutCount = 1;
		OutDisplayName = TEXT("Живая жила (свежий срез 48ч)");
		OutSuggestedPriceWheels = 15;
		return true;
	}

	if (ContributeItemId != FHoeCraftLibrary::VeinId() && Inventory->CountOf(FHoeCraftLibrary::BrassId()) >= 2)
	{
		OutItemId = FHoeCraftLibrary::BrassId();
		OutCount = 2;
		OutDisplayName = TEXT("Латунный лом (связка ×2)");
		OutSuggestedPriceWheels = 12;
		return true;
	}

	return false;
}

void UHoeSocialEconomyComponent::CycleContractCursor()
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	const TArray<FHoeContractDef> All = FHoeContractLibrary::GetAvailableContracts();
	if (All.Num() == 0)
	{
		return;
	}

	SelectedContractCursor = (SelectedContractCursor + 1) % All.Num();
	const FHoeContractDef& Chosen = All[SelectedContractCursor];
	const UHoeInventoryComponent* Inv = OwnerActor->FindComponentByClass<UHoeInventoryComponent>();

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		159,
		4.2f,
		FColor::Yellow,
		FString::Printf(TEXT("[Ведомость %d/%d · %s · %s]: «%s» — %s | %s"),
			SelectedContractCursor + 1,
			All.Num(),
			FHoeContractLibrary::GetTypeLabel(Chosen.Type),
			*UHoeFactionComponent::GetFactionDisplayName(Chosen.FactionId).ToString(),
			*Chosen.Title.ToString(),
			*FHoeContractLibrary::FormatRequirement(Chosen, 0, Inv),
			*FHoeContractLibrary::FormatReward(Chosen)));
}

void UHoeSocialEconomyComponent::SelectContract(FName ContractId)
{
	const int32 Index = FHoeContractLibrary::GetAvailableContracts().IndexOfByPredicate(
		[ContractId](const FHoeContractDef& Def) { return FName(*Def.Id) == ContractId; });
	if (GetOwner() && GetOwner()->HasAuthority() && Index != INDEX_NONE)
	{
		SelectedContractCursor = Index;
	}
}

void UHoeSocialEconomyComponent::InteractWithContractBoard(
	UHoeInventoryComponent* Inventory,
	UHoeFactionComponent* Factions)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || !Inventory || !Factions)
	{
		return;
	}

	const TArray<FHoeContractDef> All = FHoeContractLibrary::GetAvailableContracts();
	if (All.Num() == 0)
	{
		return;
	}

	SelectedContractCursor = FMath::Clamp(SelectedContractCursor, 0, All.Num() - 1);

	// 1) Активного договора нет — принимаем выбранный в [I] контракт.
	if (ActiveContractId.IsEmpty())
	{
		const FHoeContractDef& Chosen = All[SelectedContractCursor];
		ActiveContractId = Chosen.Id;
		ActiveContractProgress = 0;

		UE_LOG(LogHoePlayerEcon, Log, TEXT("[HOE] %s принял контракт %s (%s, %s)"),
			*Callsign, *Chosen.Id, FHoeContractLibrary::GetTypeLabel(Chosen.Type),
			*UHoeFactionComponent::GetFactionDisplayName(Chosen.FactionId).ToString());

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			159,
			4.8f,
			FColor::Yellow,
			FString::Printf(TEXT("Принят #%d/%d [%s]: «%s» — %s (%s)"),
				SelectedContractCursor + 1,
				All.Num(),
				FHoeContractLibrary::GetTypeLabel(Chosen.Type),
				*Chosen.Title.ToString(),
				*FHoeContractLibrary::FormatRequirement(Chosen, 0, Inventory),
				*Chosen.Briefing));
		return;
	}

	// 2) Есть активный договор — проверяем готовность к сдаче.
	FHoeContractDef ActiveDef;
	int32 ActiveIndex = 0;
	if (!FHoeContractLibrary::FindById(ActiveContractId, ActiveDef, &ActiveIndex))
	{
		ActiveContractId.Reset();
		ActiveContractProgress = 0;
		return;
	}

	if (FHoeContractLibrary::IsReadyToTurnIn(ActiveDef, ActiveContractProgress, Inventory))
	{
		if (ActiveDef.Type == EHoeContractType::Collect)
		{
			if (!ActiveDef.RequireItemId.IsNone() && ActiveDef.RequireItemCount > 0)
			{
				Inventory->TryConsume(ActiveDef.RequireItemId, ActiveDef.RequireItemCount);
			}
			if (ActiveDef.RequireBrass > 0)
			{
				Inventory->TryConsume(FHoeCraftLibrary::BrassId(), ActiveDef.RequireBrass);
			}
			if (ActiveDef.RequireVein > 0)
			{
				Inventory->TryConsume(FHoeCraftLibrary::VeinId(), ActiveDef.RequireVein);
			}
		}

		if (ActiveDef.RewardBrass > 0)
		{
			Inventory->AddItem(FHoeCraftLibrary::BrassId(), ActiveDef.RewardBrass);
		}
		if (ActiveDef.RewardVein > 0)
		{
			Inventory->AddItem(FHoeCraftLibrary::VeinId(), ActiveDef.RewardVein);
		}
		int32 ActualPaidWheels = ActiveDef.RewardWheels;
		if (ActualPaidWheels > 0)
		{
			float ContractMult = 1.0f;
			if (const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
			{
				if (Mastery->HasActiveTechnique(EHoeMasteryTechnique::RoadCharter))
				{
					ContractMult += 0.25f;
				}
			}
			if (const UHoePvpTerritoryComponent* Pvp = OwnerActor->FindComponentByClass<UHoePvpTerritoryComponent>())
			{
				if (Pvp->IsPvpFlagged())
				{
					ContractMult += 0.20f;
				}
			}
			if (const UHoeVwsCompartmentComponent* VwsComp = OwnerActor->FindComponentByClass<UHoeVwsCompartmentComponent>())
			{
				ContractMult *= VwsComp->GetCompartmentContractRewardMult();
			}
			if (const UWorld* EconWorld = GetWorld())
			{
				ContractMult *= AHoeBiomeManager::FindActiveProfile(EconWorld).ContractRewardMult;
			}
			ActualPaidWheels = FMath::RoundToInt(static_cast<float>(ActualPaidWheels) * ContractMult);
			AddWheels(ActualPaidWheels, TEXT("Сдача контракта кассы"));
		}
		if (UHoeMasteryComponent* MutMastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
		{
			MutMastery->GrantProfessionXp(EHoeProfessionId::CaravanCourier, 15);
		}
		if (!ActiveDef.FactionId.IsNone() && ActiveDef.RepGain > 0)
		{
			Factions->AddRep(ActiveDef.FactionId, ActiveDef.RepGain);
		}

		++CompletedContractsTotal;
		if (UHoeVwsCompartmentComponent* MutVws = OwnerActor->FindComponentByClass<UHoeVwsCompartmentComponent>())
		{
			MutVws->SyncEarnedTrophiesFromCharacter();
		}
		if (UWorld* CampWorld = GetWorld())
		{
			UHoeSeasonSubsystem::AddContribution(CampWorld, Cast<APawn>(OwnerActor), EHoeCampaignRoleTrack::ReconAndCaravan, 25, TEXT("Контракт кассы"), true);
		}
		const int32 NewStep = Factions->GetStepIndex(ActiveDef.FactionId);
		const FString RankTitle = UHoeFactionComponent::GetStepName(NewStep).ToString();

		if (UHoeMetricsLogger* Metrics = OwnerActor->FindComponentByClass<UHoeMetricsLogger>())
		{
			Metrics->LogContractCompleted(static_cast<uint8>(ActiveDef.Type), ActiveDef.FactionId, ActiveDef.RepGain, NewStep);
		}

		UE_LOG(LogHoePlayerEcon, Log, TEXT("[HOE] %s сдал контракт %s (всего %d): колёс +%d, репутация %s +%d -> ст.%d (%s)"),
			*Callsign, *ActiveDef.Id, CompletedContractsTotal, ActiveDef.RewardWheels,
			*UHoeFactionComponent::GetFactionDisplayName(ActiveDef.FactionId).ToString(),
			ActiveDef.RepGain, NewStep, *RankTitle);

		ActiveContractId.Reset();
		ActiveContractProgress = 0;
		SelectedContractCursor = (ActiveIndex + 1) % All.Num();

		if (UHoeCombatSettings::Get().bEnableAutoPersistence)
		{
			if (UWorld* World = GetWorld())
			{
				if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
				{
					Persist->SaveCharacterSnapshot(Cast<AHoeCharacter>(OwnerActor), TEXT("ContractCompleted"));
				}
			}
		}

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			159,
			5.0f,
			FColor::Green,
			FString::Printf(TEXT("Сдано (%d): «%s» -> %s [ранг: %s, ст.%d]"),
				CompletedContractsTotal,
				*ActiveDef.Title.ToString(),
				*FHoeContractLibrary::FormatReward(ActiveDef),
				*RankTitle,
				NewStep));
		return;
	}

	// 3) Контракт ещё не выполнен: если игрок перелистнул [I] на другой заказ, переоформляем его без штрафа.
	const FHoeContractDef& CursorDef = All[SelectedContractCursor];
	if (CursorDef.Id != ActiveDef.Id)
	{
		ActiveContractId = CursorDef.Id;
		ActiveContractProgress = 0;

		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			159,
			4.5f,
			FColor::Yellow,
			FString::Printf(TEXT("Переоформлено на #%d/%d [%s]: «%s» — %s"),
				SelectedContractCursor + 1,
				All.Num(),
				FHoeContractLibrary::GetTypeLabel(CursorDef.Type),
				*CursorDef.Title.ToString(),
				*FHoeContractLibrary::FormatRequirement(CursorDef, 0, Inventory)));
		return;
	}

	// Иначе напоминаем текущий прогресс.
	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		160,
		4.0f,
		FColor::Orange,
		FString::Printf(TEXT("В работе: «%s» — %s (или выбери другой в [I] и нажми [E])"),
			*ActiveDef.Title.ToString(),
			*FHoeContractLibrary::FormatRequirement(ActiveDef, ActiveContractProgress, Inventory)));
}

bool UHoeSocialEconomyComponent::NotifyEnemyKilled(const AActor* DeadEnemy)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || ActiveContractId.IsEmpty() || !DeadEnemy)
	{
		return false;
	}

	FHoeContractDef ActiveDef;
	if (!FHoeContractLibrary::FindById(ActiveContractId, ActiveDef) || ActiveDef.Type != EHoeContractType::Kill)
	{
		return false;
	}

	if (!FHoeContractLibrary::MatchesEnemyTarget(DeadEnemy, ActiveDef.TargetEnemyTag))
	{
		return false;
	}

	const int32 Target = FMath::Max(1, ActiveDef.KillCount);
	if (ActiveContractProgress >= Target)
	{
		return false;
	}

	++ActiveContractProgress;
	const bool bDone = (ActiveContractProgress >= Target);

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		175,
		4.0f,
		bDone ? FColor::Green : FColor::Yellow,
		bDone
			? FString::Printf(TEXT("[Контракт готов!] «%s» (%d/%d) — вернись к кассе [E]!"),
				*ActiveDef.Title.ToString(), ActiveContractProgress, Target)
			: FString::Printf(TEXT("[Контракт · Зачистка] «%s»: %d/%d"),
				*ActiveDef.Title.ToString(), ActiveContractProgress, Target));

	return true;
}

bool UHoeSocialEconomyComponent::NotifyLandmarkSurveyed(FName LandmarkTag, bool bUniversalFieldBeacon, const FString& LandmarkTitle)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || ActiveContractId.IsEmpty())
	{
		return false;
	}

	FHoeContractDef ActiveDef;
	if (!FHoeContractLibrary::FindById(ActiveContractId, ActiveDef) || ActiveDef.Type != EHoeContractType::Explore)
	{
		return false;
	}

	const bool bTagMatches = ActiveDef.TargetLandmarkTag.IsNone()
		|| bUniversalFieldBeacon
		|| ActiveDef.TargetLandmarkTag == LandmarkTag;
	if (!bTagMatches)
	{
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			176,
			3.8f,
			FColor::Orange,
			FString::Printf(TEXT("[Чутьё · %s] Веха проверена, но контракт «%s» ждёт: %s"),
				*LandmarkTitle,
				*ActiveDef.Title.ToString(),
				*FHoeContractLibrary::GetLandmarkTagLabel(ActiveDef.TargetLandmarkTag)));
		return true;
	}

	const int32 Target = FMath::Max(1, ActiveDef.ExploreCount);
	if (ActiveContractProgress >= Target)
	{
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			176,
			3.2f,
			FColor::Green,
			FString::Printf(TEXT("[Чутьё] Промер по «%s» уже завершён (%d/%d) — сдай на кассе [E]!"),
				*ActiveDef.Title.ToString(), ActiveContractProgress, Target));
		return true;
	}

	++ActiveContractProgress;
	const bool bDone = (ActiveContractProgress >= Target);

	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		176,
		4.2f,
		bDone ? FColor::Green : FColor::Cyan,
		bDone
			? FString::Printf(TEXT("[Чутьё · Контракт готов!] «%s» (%d/%d, %s) — сдай на кассе [E]!"),
				*ActiveDef.Title.ToString(), ActiveContractProgress, Target, *LandmarkTitle)
			: FString::Printf(TEXT("[Чутьё · Промер засчитан] «%s»: %d/%d (%s)"),
				*ActiveDef.Title.ToString(), ActiveContractProgress, Target, *LandmarkTitle));

	return true;
}

bool UHoeSocialEconomyComponent::IsActiveContractReady(const UHoeInventoryComponent* Inventory) const
{
	if (ActiveContractId.IsEmpty())
	{
		return false;
	}
	FHoeContractDef ActiveDef;
	if (!FHoeContractLibrary::FindById(ActiveContractId, ActiveDef))
	{
		return false;
	}
	return FHoeContractLibrary::IsReadyToTurnIn(ActiveDef, ActiveContractProgress, Inventory);
}

FString UHoeSocialEconomyComponent::BuildContractHudLine(const UHoeInventoryComponent* Inventory) const
{
	const TArray<FHoeContractDef> All = FHoeContractLibrary::GetAvailableContracts();
	if (All.Num() == 0)
	{
		return TEXT("Контракты: каталог пуст");
	}

	if (!ActiveContractId.IsEmpty())
	{
		FHoeContractDef ActiveDef;
		int32 ActiveIdx = 0;
		if (FHoeContractLibrary::FindById(ActiveContractId, ActiveDef, &ActiveIdx))
		{
			const bool bReady = FHoeContractLibrary::IsReadyToTurnIn(ActiveDef, ActiveContractProgress, Inventory);
			return FString::Printf(TEXT("Контракт #%d/%d [%s]: «%s» (%s)%s · сдано: %d"),
				ActiveIdx + 1,
				All.Num(),
				FHoeContractLibrary::GetTypeLabel(ActiveDef.Type),
				*ActiveDef.Title.ToString(),
				*FHoeContractLibrary::FormatRequirement(ActiveDef, ActiveContractProgress, Inventory),
				bReady ? TEXT(" [ГОТОВО -> касса E]") : TEXT(""),
				CompletedContractsTotal);
		}
		return FString::Printf(TEXT("Контракт (слух): %s · прогресс %d · сдано: %d"),
			*ActiveContractId, ActiveContractProgress, CompletedContractsTotal);
	}

	const int32 Idx = FMath::Clamp(SelectedContractCursor, 0, All.Num() - 1);
	const FHoeContractDef& Preview = All[Idx];
	return FString::Printf(TEXT("Ведомость [I] #%d/%d (%s): «%s» — касса [E] · сдано: %d"),
		Idx + 1,
		All.Num(),
		FHoeContractLibrary::GetTypeLabel(Preview.Type),
		*Preview.Title.ToString(),
		CompletedContractsTotal);
}

void UHoeSocialEconomyComponent::OnRep_Wheels()
{
}

void UHoeSocialEconomyComponent::OnRep_Guild()
{
}

void UHoeSocialEconomyComponent::OnRep_Inbox()
{
	const int32 ReadyNow = GetReadyMailCount();
	if (ReadyNow > LastNotifiedDeliveredCount)
	{
		AHoeCharacter::NotifyActorToast(
			GetOwner(),
			172,
			5.0f,
			FColor::Cyan,
			FString::Printf(TEXT("[ПОЧТА-ТЕЛЕГРАФ] Доставлено отправлений: %d — забери на телеграфе (E)!"), ReadyNow));
	}
	LastNotifiedDeliveredCount = ReadyNow;
}

void UHoeSocialEconomyComponent::RestoreSnapshot(
	int32 InWheels,
	int32 InGuildId,
	const FString& InGuildName,
	const FString& InActiveContractId,
	int32 InActiveContractProgress,
	int32 InCompletedTotal,
	int32 InContractCursor,
	const TArray<FHoeMailMessage>& InInbox)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	Wheels = FMath::Max(0, InWheels);
	GuildId = FMath::Max(0, InGuildId);
	GuildName = InGuildName;
	ActiveContractId = InActiveContractId;
	ActiveContractProgress = FMath::Max(0, InActiveContractProgress);
	CompletedContractsTotal = FMath::Max(0, InCompletedTotal);
	SelectedContractCursor = FMath::Max(0, InContractCursor);
	Inbox = InInbox;
	LastNotifiedDeliveredCount = GetReadyMailCount();
	StartTransitTimerIfNeeded();

	// Восстановление снапшота — новая база кошелька и почты в журнале (не кран и не дюп).
	if (UHoeEconomyLedgerSubsystem* Ledger = UHoeEconomyLedgerSubsystem::Get(this))
	{
		Ledger->RecordWalletBaseline(this, TEXT("restore"));
	}
}
