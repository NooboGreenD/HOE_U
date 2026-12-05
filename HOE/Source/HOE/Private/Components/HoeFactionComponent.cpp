#include "Components/HoeFactionComponent.h"

#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeFactions, Log, All);

const FName UHoeFactionComponent::TinkersFactionId = TEXT("TinkersGuild");
const FName UHoeFactionComponent::SynodFactionId = TEXT("LatunSynod");
const FName UHoeFactionComponent::EternalTrainFactionId = TEXT("EternalTrain");

UHoeFactionComponent::UHoeFactionComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeFactionComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UHoeFactionComponent, Factions);
}

void UHoeFactionComponent::EnsureEntry(FName FactionId)
{
	for (const FFactionRep& Entry : Factions)
	{
		if (Entry.FactionId == FactionId)
		{
			return;
		}
	}
	FFactionRep NewEntry;
	NewEntry.FactionId = FactionId;
	NewEntry.Rep = 0;
	Factions.Add(NewEntry);
}

void UHoeFactionComponent::AddRep(FName FactionId, int32 Delta)
{
	// Сервер-авторитет: репутация меняется только на сервере.
	AActor* Owner = GetOwner();
	if (!Owner || !Owner->HasAuthority() || FactionId.IsNone() || Delta == 0)
	{
		return;
	}

	EnsureEntry(FactionId);
	for (FFactionRep& Entry : Factions)
	{
		if (Entry.FactionId == FactionId)
		{
			Entry.Rep = FMath::Clamp(Entry.Rep + Delta, -100, 100);
			UE_LOG(LogHoeFactions, Log, TEXT("[HOE] Репутация %s: %+d -> %d (ступень %d)"),
				*GetFactionDisplayName(FactionId).ToString(), Entry.Rep - Delta, Entry.Rep, GetStepIndex(FactionId));
		}
	}
}

int32 UHoeFactionComponent::GetRep(FName FactionId) const
{
	for (const FFactionRep& Entry : Factions)
	{
		if (Entry.FactionId == FactionId)
		{
			return Entry.Rep;
		}
	}
	return 0;
}

int32 UHoeFactionComponent::GetStepIndex(FName FactionId) const
{
	// 25 ступеней (docs/04 §3): равномерное разбиение −100..+100.
	return FMath::Clamp((GetRep(FactionId) + 100) * 25 / 200, 0, 24);
}

FText UHoeFactionComponent::GetStepName(int32 StepIndex)
{
	// Плейсхолдеры — финальные ранги сводятся с docs/04 в эпике контрактов слайса.
	if (StepIndex < 5)  return FText::FromString(TEXT("Изгой"));
	if (StepIndex < 10) return FText::FromString(TEXT("Настороженный"));
	if (StepIndex < 15) return FText::FromString(TEXT("Нейтральный"));
	if (StepIndex < 20) return FText::FromString(TEXT("Проверенный"));
	return FText::FromString(TEXT("Свой"));
}

FText UHoeFactionComponent::GetFactionDisplayName(FName FactionId)
{
	if (FactionId == TinkersFactionId)      return FText::FromString(TEXT("Жестянщики"));
	if (FactionId == SynodFactionId)        return FText::FromString(TEXT("Латунный Синод"));
	if (FactionId == EternalTrainFactionId) return FText::FromString(TEXT("Вечный Состав"));
	return FText::FromString(FactionId.ToString());
}

void UHoeFactionComponent::OnRep_Factions()
{
}

FString UHoeFactionComponent::BuildHudSummaryLine() const
{
	auto FormatFaction = [this](FName Id) -> FString
	{
		const int32 RepVal = GetRep(Id);
		const int32 Step = GetStepIndex(Id);
		return FString::Printf(TEXT("%s %+d [%s, ст.%d]"),
			*GetFactionDisplayName(Id).ToString(),
			RepVal,
			*GetStepName(Step).ToString(),
			Step);
	};

	FString Line = FString::Printf(TEXT("Репутация: %s · %s"),
		*FormatFaction(TinkersFactionId),
		*FormatFaction(SynodFactionId));

	for (const FFactionRep& Entry : Factions)
	{
		if (Entry.FactionId != TinkersFactionId && Entry.FactionId != SynodFactionId && !Entry.FactionId.IsNone())
		{
			Line += FString::Printf(TEXT(" · %s"), *FormatFaction(Entry.FactionId));
		}
	}
	return Line;
}
