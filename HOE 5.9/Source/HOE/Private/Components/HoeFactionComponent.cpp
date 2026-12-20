#include "Components/HoeFactionComponent.h"

#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeFactions, Log, All);

const FName UHoeFactionComponent::TinkersFactionId = TEXT("TinkersGuild");
const FName UHoeFactionComponent::SynodFactionId = TEXT("LatunSynod");
const FName UHoeFactionComponent::EternalTrainFactionId = TEXT("EternalTrain");
const FName UHoeFactionComponent::WheelEmpireFactionId = TEXT("WheelEmpire");
const FName UHoeFactionComponent::CarversFactionId = TEXT("Carvers");
const FName UHoeFactionComponent::FreeBaroniesFactionId = TEXT("FreeBaronies");
const FName UHoeFactionComponent::EchoBrethrenFactionId = TEXT("EchoBrethren");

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

	// Дипломатическое трение канона (docs/02 §6, спринт 22 — F3.4): крупные услуги одной силе отзываются у соперника.
	if (Delta >= 5)
	{
		FName RivalFaction = NAME_None;
		if (FactionId == EchoBrethrenFactionId)       RivalFaction = SynodFactionId;
		else if (FactionId == SynodFactionId)         RivalFaction = EchoBrethrenFactionId;
		else if (FactionId == CarversFactionId)       RivalFaction = SynodFactionId;
		else if (FactionId == WheelEmpireFactionId)   RivalFaction = FreeBaroniesFactionId;
		else if (FactionId == FreeBaroniesFactionId)  RivalFaction = WheelEmpireFactionId;

		if (!RivalFaction.IsNone())
		{
			EnsureEntry(RivalFaction);
			for (FFactionRep& Entry : Factions)
			{
				if (Entry.FactionId == RivalFaction)
				{
					Entry.Rep = FMath::Clamp(Entry.Rep - 1, -100, 100);
				}
			}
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
	// 25 ступеней репутации = 5 глав × 5 ступеней (docs/04 §3, docs/11 §4.2, спринт 14 — эпик E3):
	// Глава I (0..4) Отчуждение | Глава II (5..9) Настороженность | Глава III (10..14) Договор (12 = старт Подрядчик, 13 = Лицензиат)
	// Глава IV (15..19) Цеховое доверие | Глава V (20..24) Внутренний круг.
	static const TCHAR* const StepNames[25] =
	{
		TEXT("Клеймёный"),         // 0  (I.1)
		TEXT("Опальный"),          // 1  (I.2)
		TEXT("Отлучённый"),        // 2  (I.3)
		TEXT("Подзорный"),         // 3  (I.4)
		TEXT("Штрафник"),          // 4  (I.5)
		TEXT("Пришлый"),           // 5  (II.1)
		TEXT("Поденщик"),          // 6  (II.2)
		TEXT("Досмотренный"),      // 7  (II.3)
		TEXT("Порученный"),        // 8  (II.4)
		TEXT("Попутчик"),          // 9  (II.5)
		TEXT("Вольнонаёмный"),     // 10 (III.1)
		TEXT("Сдельщик"),          // 11 (III.2)
		TEXT("Подрядчик"),         // 12 (III.3 — старт Rep=0)
		TEXT("Лицензиат"),         // 13 (III.4 — лицензия чертежей фракций)
		TEXT("Присяжный"),         // 14 (III.5)
		TEXT("Подмастерье круга"), // 15 (IV.1)
		TEXT("Уставщик"),          // 16 (IV.2)
		TEXT("Смотритель шва"),    // 17 (IV.3)
		TEXT("Старшина артели"),   // 18 (IV.4)
		TEXT("Хранитель печати"),  // 19 (IV.5)
		TEXT("Мастер клейма"),     // 20 (V.1)
		TEXT("Советник депо"),     // 21 (V.2)
		TEXT("Казначей линии"),    // 22 (V.3)
		TEXT("Столп промысла"),    // 23 (V.4)
		TEXT("Голос фракции")      // 24 (V.5)
	};
	return FText::FromString(StepNames[FMath::Clamp(StepIndex, 0, 24)]);
}

FText UHoeFactionComponent::GetFactionDisplayName(FName FactionId)
{
	if (FactionId == TinkersFactionId)      return FText::FromString(TEXT("Жестянщики"));
	if (FactionId == SynodFactionId)        return FText::FromString(TEXT("Латунный Синод"));
	if (FactionId == EternalTrainFactionId) return FText::FromString(TEXT("Вечный Состав"));
	if (FactionId == WheelEmpireFactionId)  return FText::FromString(TEXT("Держава Колёс"));
	if (FactionId == CarversFactionId)      return FText::FromString(TEXT("Резчики"));
	if (FactionId == FreeBaroniesFactionId) return FText::FromString(TEXT("Вольные Баронства"));
	if (FactionId == EchoBrethrenFactionId) return FText::FromString(TEXT("Эхо-братства"));
	return FText::FromString(FactionId.ToString());
}

void UHoeFactionComponent::OnRep_Factions()
{
}

void UHoeFactionComponent::RestoreSnapshot(const TArray<FFactionRep>& InFactions)
{
	const AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	Factions.Reset();
	for (const FFactionRep& Entry : InFactions)
	{
		if (!Entry.FactionId.IsNone())
		{
			FFactionRep Clamped;
			Clamped.FactionId = Entry.FactionId;
			Clamped.Rep = FMath::Clamp(Entry.Rep, -100, 100);
			Factions.Add(Clamped);
		}
	}
	EnsureEntry(TinkersFactionId);
	EnsureEntry(SynodFactionId);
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
