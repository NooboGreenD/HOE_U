#include "Economy/HoeSocialEconomyComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoePlayerEcon, Log, All);

namespace
{
	int32 GNextResonatorSerial = 1;

	int32 EstimateMarketPriceWheels(const FHoeItemDef& Def)
	{
		const int32 RawVal = Def.BrassCost * 6 + Def.VeinCost * 12 + Def.TaintGain * 4;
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
}

void UHoeSocialEconomyComponent::BeginPlay()
{
	Super::BeginPlay();

	AActor* OwnerActor = GetOwner();
	if (OwnerActor && OwnerActor->HasAuthority())
	{
		if (Callsign.IsEmpty())
		{
			Callsign = FString::Printf(TEXT("Резонатор #%d"), GNextResonatorSerial++);
		}

		Wheels = FMath::Max(0, UHoeCombatSettings::Get().StartingWheels);

		if (UWorld* World = GetWorld())
		{
			AHoeRegionEconomyManager::GetOrSpawn(World);
		}
	}
}

void UHoeSocialEconomyComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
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

	for (int32 i = Inbox.Num() - 1; i >= 0; --i)
	{
		if (!Inbox[i].bDelivered)
		{
			continue;
		}

		// Атомарно изымаем запись из ящика ДО выдачи наград (защита от повторного чтения / дюпа, docs/05 §10).
		const FHoeMailMessage Msg = Inbox[i];
		Inbox.RemoveAt(i);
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

	// 1) Приоритет — выбранный игроком в Z/R чертёж, если такой ремесленный предмет есть в сумке (импланты вживлены и не продаются).
	const FName SelectedId = Inventory->GetSelectedRecipeId();
	if (!SelectedId.IsNone() && Inventory->CountOf(SelectedId) > 0)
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
		if (!Def.bImplant && Inventory->CountOf(Def.Id) > 0)
		{
			OutItemId = Def.Id;
			OutCount = 1;
			OutDisplayName = Def.DisplayName;
			OutSuggestedPriceWheels = EstimateMarketPriceWheels(Def);
			return true;
		}
	}

	// 3) Сырьё: срез живой жилы (скоропорт 48 ч, docs/04 §9) или связка латуни.
	if (Inventory->CountOf(FHoeCraftLibrary::VeinId()) >= 1)
	{
		OutItemId = FHoeCraftLibrary::VeinId();
		OutCount = 1;
		OutDisplayName = TEXT("Живая жила (свежий срез 48ч)");
		OutSuggestedPriceWheels = 15;
		return true;
	}

	if (Inventory->CountOf(FHoeCraftLibrary::BrassId()) >= 2)
	{
		OutItemId = FHoeCraftLibrary::BrassId();
		OutCount = 2;
		OutDisplayName = TEXT("Латунный лом (связка ×2)");
		OutSuggestedPriceWheels = 12;
		return true;
	}

	return false;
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
		const APawn* Pawn = Cast<APawn>(GetOwner());
		if (Pawn && Pawn->IsLocallyControlled() && GEngine)
		{
			GEngine->AddOnScreenDebugMessage(172, 5.0f, FColor::Cyan,
				FString::Printf(TEXT("[ПОЧТА-ТЕЛЕГРАФ] Доставлено отправлений: %d — забери на телеграфе (E)!"), ReadyNow));
		}
	}
	LastNotifiedDeliveredCount = ReadyNow;
}
