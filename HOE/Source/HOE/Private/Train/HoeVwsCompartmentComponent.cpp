#include "Train/HoeVwsCompartmentComponent.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "PvP/HoePvpTerritoryComponent.h"

#include "Engine/World.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeVws, Log, All);

UHoeVwsCompartmentComponent::UHoeVwsCompartmentComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeVwsCompartmentComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeVwsCompartmentComponent, CompartmentStyle);
	DOREPLIFETIME(UHoeVwsCompartmentComponent, UnlockedStylesMask);
	DOREPLIFETIME(UHoeVwsCompartmentComponent, TrophyMask);
	DOREPLIFETIME(UHoeVwsCompartmentComponent, StashBrass);
	DOREPLIFETIME(UHoeVwsCompartmentComponent, StashVein);
	DOREPLIFETIME(UHoeVwsCompartmentComponent, RestBuffRemainingSec);
}

void UHoeVwsCompartmentComponent::BeginPlay()
{
	Super::BeginPlay();

	AActor* CompOwner = GetOwner();
	if (CompOwner && CompOwner->HasAuthority())
	{
		if (UWorld* CompWorld = GetWorld())
		{
			CompWorld->GetTimerManager().SetTimer(
				RestTimerHandle,
				this,
				&UHoeVwsCompartmentComponent::TickRestBuffCountdown,
				2.0f,
				true);
		}
	}
}

void UHoeVwsCompartmentComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* CompWorld = GetWorld())
	{
		CompWorld->GetTimerManager().ClearTimer(RestTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void UHoeVwsCompartmentComponent::TickRestBuffCountdown()
{
	if (RestBuffRemainingSec > 0.0f)
	{
		RestBuffRemainingSec = FMath::Max(0.0f, RestBuffRemainingSec - 2.0f);
	}
}

const TCHAR* UHoeVwsCompartmentComponent::GetStyleDisplayName(EHoeCompartmentStyle Style)
{
	switch (Style)
	{
		case EHoeCompartmentStyle::SynodBrass:     return TEXT("Латунь Синода (−8% нагрева)");
		case EHoeCompartmentStyle::BaronyStone:    return TEXT("Камень Баронств (+15% регена)");
		case EHoeCompartmentStyle::CarverVeinSilk: return TEXT("Бархат Резчиков (+8% контрактов)");
		case EHoeCompartmentStyle::AshwoodTimber:
		default:                                   return TEXT("Смолёный тёс бора");
	}
}

const TCHAR* UHoeVwsCompartmentComponent::GetTrophyTitle(int32 TrophyIndex)
{
	switch (TrophyIndex)
	{
		case 0:  return TEXT("Перо Звонаря (Подрядчик Оковья)");
		case 1:  return TEXT("Рог Латунника (Мастер швов и промысла)");
		case 2:  return TEXT("Ядро Узла-Хранителя [Класс IV]");
		default: return TEXT("Печать «Первого Вдоха» [Сезон S1]");
	}
}

int32 UHoeVwsCompartmentComponent::GetUnlockedTrophyCount() const
{
	int32 Count = 0;
	for (int32 Bit = 0; Bit < TrophySlotCount; ++Bit)
	{
		if ((TrophyMask & (1 << Bit)) != 0)
		{
			++Count;
		}
	}
	return Count;
}

float UHoeVwsCompartmentComponent::GetCompartmentStaminaRegenMult() const
{
	float Mult = 1.0f;
	if (RestBuffRemainingSec > 0.0f)
	{
		Mult *= 1.15f;
	}
	if (CompartmentStyle == EHoeCompartmentStyle::BaronyStone)
	{
		Mult *= 1.15f;
	}
	return Mult;
}

float UHoeVwsCompartmentComponent::GetCompartmentToolHeatMult() const
{
	return (CompartmentStyle == EHoeCompartmentStyle::SynodBrass) ? 0.92f : 1.0f;
}

float UHoeVwsCompartmentComponent::GetCompartmentContractRewardMult() const
{
	float Mult = 1.0f + static_cast<float>(GetUnlockedTrophyCount()) * 0.03f;
	if (CompartmentStyle == EHoeCompartmentStyle::CarverVeinSilk)
	{
		Mult *= 1.08f;
	}
	return Mult;
}

void UHoeVwsCompartmentComponent::UnlockTrophy(int32 TrophyIndex, const TCHAR* ReasonNote)
{
	AActor* CompOwner = GetOwner();
	if (!CompOwner || !CompOwner->HasAuthority() || TrophyIndex < 0 || TrophyIndex >= TrophySlotCount)
	{
		return;
	}

	const int32 Bit = (1 << TrophyIndex);
	if ((TrophyMask & Bit) != 0)
	{
		return;
	}

	TrophyMask |= Bit;
	UE_LOG(LogHoeVws, Log, TEXT("[VWS] Трофей #%d открыт (%s): %s"),
		TrophyIndex + 1, GetTrophyTitle(TrophyIndex), ReasonNote ? ReasonNote : TEXT("Milestone"));

	AHoeCharacter::NotifyActorToast(
		CompOwner,
		252,
		5.2f,
		FColor::Yellow,
		FString::Printf(TEXT("[КУПЕ VWS · НОВЫЙ ТРОФЕЙ %d/4] %s (+3%% престижа контрактов!)"),
			GetUnlockedTrophyCount(),
			GetTrophyTitle(TrophyIndex)));

	if (UWorld* CompWorld = GetWorld())
	{
		if (UHoePersistenceSubsystem* Persist = CompWorld->GetSubsystem<UHoePersistenceSubsystem>())
		{
			if (const AHoeCharacter* CharOwner = Cast<AHoeCharacter>(CompOwner))
			{
				Persist->SaveCharacterSnapshot(CharOwner, TEXT("VwsTrophyUnlocked"));
			}
		}
	}
}

void UHoeVwsCompartmentComponent::SyncEarnedTrophiesFromCharacter()
{
	AActor* CompOwner = GetOwner();
	if (!CompOwner || !CompOwner->HasAuthority())
	{
		return;
	}

	const UHoeSocialEconomyComponent* EconComp = CompOwner->FindComponentByClass<UHoeSocialEconomyComponent>();
	const UHoeInventoryComponent* InvComp = CompOwner->FindComponentByClass<UHoeInventoryComponent>();
	const UHoeMasteryComponent* MasteryComp = CompOwner->FindComponentByClass<UHoeMasteryComponent>();

	if (EconComp && EconComp->GetCompletedContractsTotal() >= 2)
	{
		UnlockTrophy(0, TEXT("ContractsMilestone"));
	}

	bool bMasteryMilestone = (InvComp && InvComp->GetEquippedImplantCount() >= 3);
	if (!bMasteryMilestone && MasteryComp)
	{
		for (int32 Idx = 0; Idx < UHoeMasteryComponent::ProfessionCount; ++Idx)
		{
			if (MasteryComp->GetProfessionTier(static_cast<EHoeProfessionId>(Idx)) >= 10)
			{
				bMasteryMilestone = true;
				break;
			}
		}
	}
	if (bMasteryMilestone)
	{
		UnlockTrophy(1, TEXT("MasteryOrImplantMilestone"));
	}
}

bool UHoeVwsCompartmentComponent::TryInteractCompartment(FString& OutMessage, FColor& OutToastColor)
{
	AActor* CompOwner = GetOwner();
	if (!CompOwner || !CompOwner->HasAuthority())
	{
		return false;
	}

	SyncEarnedTrophiesFromCharacter();

	UHoeSocialEconomyComponent* EconComp = CompOwner->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* InvComp = CompOwner->FindComponentByClass<UHoeInventoryComponent>();
	UHoeHealthComponent* HealthComp = CompOwner->FindComponentByClass<UHoeHealthComponent>();
	UHoePvpTerritoryComponent* PvpComp = CompOwner->FindComponentByClass<UHoePvpTerritoryComponent>();
	UHoeMasteryComponent* MasteryComp = CompOwner->FindComponentByClass<UHoeMasteryComponent>();
	UHoeMetricsLogger* MetricsComp = CompOwner->FindComponentByClass<UHoeMetricsLogger>();

	const EHoeEconomyOpMode Mode = EconComp ? EconComp->GetOpMode() : EHoeEconomyOpMode::Acquire;

	if (Mode == EHoeEconomyOpMode::Contribute)
	{
		// 1) Складываем часть полевого сырья в защищённый рундук купе (сохраняется даже при смерти в «Шве»).
		int32 DepositedBrass = 0;
		int32 DepositedVein = 0;
		if (InvComp)
		{
			const int32 CurBrass = InvComp->CountOf(FHoeCraftLibrary::BrassId());
			const int32 CurVein = InvComp->CountOf(FHoeCraftLibrary::VeinId());
			DepositedBrass = FMath::Min(2, CurBrass);
			DepositedVein = FMath::Min(1, CurVein);
			if (DepositedBrass > 0 && InvComp->TryConsume(FHoeCraftLibrary::BrassId(), DepositedBrass))
			{
				StashBrass += DepositedBrass;
			}
			else
			{
				DepositedBrass = 0;
			}
			if (DepositedVein > 0 && InvComp->TryConsume(FHoeCraftLibrary::VeinId(), DepositedVein))
			{
				StashVein += DepositedVein;
			}
			else
			{
				DepositedVein = 0;
			}
		}

		// 2) Переключаем или выкупаем следующий кит отделки купе (20 колёс за новый стиль).
		const int32 NextStyleIdx = (static_cast<int32>(CompartmentStyle) + 1) % 4;
		const int32 StyleBit = (1 << NextStyleIdx);
		FString StyleActionNote;
		if ((UnlockedStylesMask & StyleBit) != 0)
		{
			CompartmentStyle = static_cast<EHoeCompartmentStyle>(NextStyleIdx);
			StyleActionNote = FString::Printf(TEXT("отделка -> «%s»"), GetStyleDisplayName(CompartmentStyle));
		}
		else if (EconComp && EconComp->TrySpendWheels(StyleUnlockCostWheels, TEXT("VwsStyleUnlock")))
		{
			UnlockedStylesMask |= StyleBit;
			CompartmentStyle = static_cast<EHoeCompartmentStyle>(NextStyleIdx);
			StyleActionNote = FString::Printf(TEXT("куплен кит «%s» (−%d колёс)"), GetStyleDisplayName(CompartmentStyle), StyleUnlockCostWheels);
			if (MasteryComp)
			{
				MasteryComp->GrantProfessionXp(EHoeProfessionId::GuildSteward, 14);
			}
			if (MetricsComp)
			{
				MetricsComp->LogEconomyEvent(TEXT("VwsStyleUnlock"), -StyleUnlockCostWheels);
			}
		}
		else
		{
			StyleActionNote = FString::Printf(TEXT("кит «%s» (нужно %d колёс для покупки)"), GetStyleDisplayName(CompartmentStyle), StyleUnlockCostWheels);
		}

		OutToastColor = FColor::Cyan;
		OutMessage = FString::Printf(
			TEXT("[КУПЕ VWS · ВКЛАД] В рундук: +%dл/+%dж (сейф: %dл/%dж, защищён от Шва) | %s | Трофеи: %d/4"),
			DepositedBrass,
			DepositedVein,
			StashBrass,
			StashVein,
			*StyleActionNote,
			GetUnlockedTrophyCount());
	}
	else
	{
		// Режим Выдача + Отдых: лечим резонатора, даём 15-минутный бафф «Тепло купе» и возвращаем припасы из рундука.
		if (HealthComp && HealthComp->IsAlive())
		{
			HealthComp->ResetHealth();
		}
		if (PvpComp)
		{
			PvpComp->ClearBloodBountyAndTremor();
		}
		RestBuffRemainingSec = 900.0f;

		int32 WithdrawnBrass = 0;
		int32 WithdrawnVein = 0;
		if (InvComp && (StashBrass > 0 || StashVein > 0))
		{
			WithdrawnBrass = StashBrass;
			WithdrawnVein = StashVein;
			if (WithdrawnBrass > 0)
			{
				InvComp->AddItem(FHoeCraftLibrary::BrassId(), WithdrawnBrass);
			}
			if (WithdrawnVein > 0)
			{
				InvComp->AddItem(FHoeCraftLibrary::VeinId(), WithdrawnVein);
			}
			StashBrass = 0;
			StashVein = 0;
		}

		OutToastColor = FColor::Green;
		OutMessage = FString::Printf(
			TEXT("[КУПЕ VWS · ОТДЫХ] HP 100%% · Бафф «Тепло Состава» 15 мин (+15%% регена) | Из рундука: +%dл/+%dж | Кит: %s | Трофеи: %d/4 ([H] вклад/стиль)"),
			WithdrawnBrass,
			WithdrawnVein,
			GetStyleDisplayName(CompartmentStyle),
			GetUnlockedTrophyCount());
	}

	if (UWorld* CompWorld = GetWorld())
	{
		UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
			CompWorld,
			EHoeSoundCue::EchoMercyChime,
			CompOwner->GetActorLocation(),
			0.75f);
		if (UHoePersistenceSubsystem* Persist = CompWorld->GetSubsystem<UHoePersistenceSubsystem>())
		{
			if (const AHoeCharacter* CharOwner = Cast<AHoeCharacter>(CompOwner))
			{
				Persist->SaveCharacterSnapshot(CharOwner, TEXT("VwsInteract"));
			}
		}
	}

	return true;
}

FString UHoeVwsCompartmentComponent::BuildHudSnippet() const
{
	return FString::Printf(
		TEXT("Купе VWS [Bksp]: %s · сейф %dл/%dж · троф. %d/4%s"),
		GetStyleDisplayName(CompartmentStyle),
		StashBrass,
		StashVein,
		GetUnlockedTrophyCount(),
		RestBuffRemainingSec > 0.0f ? TEXT(" [ТЕПЛО +15%]") : TEXT(""));
}

void UHoeVwsCompartmentComponent::RestoreSnapshot(
	EHoeCompartmentStyle InStyle,
	int32 InUnlockedStylesMask,
	int32 InTrophyMask,
	int32 InStashBrass,
	int32 InStashVein)
{
	AActor* CompOwner = GetOwner();
	if (!CompOwner || !CompOwner->HasAuthority())
	{
		return;
	}

	CompartmentStyle = InStyle;
	UnlockedStylesMask = FMath::Max(1, InUnlockedStylesMask | 1);
	TrophyMask = FMath::Clamp(InTrophyMask, 0, (1 << TrophySlotCount) - 1);
	StashBrass = FMath::Max(0, InStashBrass);
	StashVein = FMath::Max(0, InStashVein);
}
