#include "Economy/HoeEconomyLedgerSubsystem.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Zone/HoeShardSubsystem.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeEconLedger, Log, All);

namespace HoeEconLedger
{
	static const TCHAR* const Schema = TEXT("hoe-econ-ledger/1");

	/** Синтетические TxId теста дюпов (не пересекаются с реальным счётчиком менеджера). */
	constexpr int32 DupeTestTxBase = 900000000;

	struct FReasonRule
	{
		const TCHAR* Reason;
		EHoeWheelFlow Flow;
		const TCHAR* Source;
	};

	/**
	 * Разметка причин AddWheels/TrySpendWheels (docs/16 §3.3). Синхронизируйте с
	 * tools/economy-sim/economy_sim.py (FAUCETS/SINKS) при добавлении новой причины.
	 */
	static const FReasonRule ReasonRules[] =
	{
		// Краны
		{ TEXT("Сдача контракта кассы"),                 EHoeWheelFlow::Faucet,   TEXT("contract_payout") },
		{ TEXT("Укрощение публичного Явления"),          EHoeWheelFlow::Faucet,   TEXT("manifestation_primary") },
		{ TEXT("Содействие в публичном Явлении"),        EHoeWheelFlow::Faucet,   TEXT("manifestation_assist") },
		{ TEXT("Упокоение Узла-Хранителя [Класс IV]"),   EHoeWheelFlow::Faucet,   TEXT("boss_node_guardian") },
		{ TEXT("Пощада Паломника-Эхо"),                  EHoeWheelFlow::Faucet,   TEXT("echo_pilgrim_mercy") },
		{ TEXT("SeasonS1VeinSupply"),                    EHoeWheelFlow::Faucet,   TEXT("season_vein_supply") },
		{ TEXT("SeasonS1BrassSupply"),                   EHoeWheelFlow::Faucet,   TEXT("season_brass_supply") },
		{ TEXT("SeasonS1FinaleBonus"),                   EHoeWheelFlow::Faucet,   TEXT("season_finale_bonus") },
		{ TEXT("CaravanEscortPay"),                      EHoeWheelFlow::Faucet,   TEXT("caravan_escort") },
		{ TEXT("CaravanSabotageLoot"),                   EHoeWheelFlow::Faucet,   TEXT("caravan_sabotage") },
		{ TEXT("BloodBountyClaim"),                      EHoeWheelFlow::Faucet,   TEXT("blood_bounty") },
		// Стоки
		{ TEXT("Пошлина учреждения цеха"),               EHoeWheelFlow::Sink,     TEXT("guild_found_fee") },
		{ TEXT("GuildPlatformUpgrade"),                  EHoeWheelFlow::Sink,     TEXT("guild_platform_upgrade") },
		{ TEXT("Взнос в казну цеха"),                    EHoeWheelFlow::Sink,     TEXT("guild_treasury") },
		{ TEXT("Тариф почты-телеграфа"),                 EHoeWheelFlow::Sink,     TEXT("postage") },
		{ TEXT("SeasonS1BondContribution"),              EHoeWheelFlow::Sink,     TEXT("season_bond") },
		{ TEXT("SynodAtonementTithe"),                   EHoeWheelFlow::Sink,     TEXT("synod_tithe") },
		{ TEXT("ExpeditionInsurance"),                   EHoeWheelFlow::Sink,     TEXT("expedition_insurance") },
		{ TEXT("VwsStyleUnlock"),                        EHoeWheelFlow::Sink,     TEXT("vws_style_unlock") },
		// Переносы (деньги не рождаются и не сгорают в самом кошельке)
		{ TEXT("Покупка лота аукциона"),                 EHoeWheelFlow::Transfer, TEXT("auction_buy") },
		{ TEXT("Почта-телеграф"),                        EHoeWheelFlow::Transfer, TEXT("mail_claim") },
		{ TEXT("SeamFullLootDrop"),                      EHoeWheelFlow::Transfer, TEXT("pvp_drop") },
		{ TEXT("LootSatchelClaim"),                      EHoeWheelFlow::Transfer, TEXT("pvp_satchel") },
		// Возвраты
		{ TEXT("Возврат тарифа почты"),                  EHoeWheelFlow::Refund,   TEXT("postage_refund") },
		// Отладка
		{ TEXT("Debug C"),                               EHoeWheelFlow::Debug,    TEXT("debug_c") },
	};

	static FString ToJsonLine(const TSharedRef<FJsonObject>& Obj)
	{
		FString Out;
		TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
		FJsonSerializer::Serialize(Obj, Writer);
		return Out;
	}

	static UWorld* FindAuthorityGameWorld()
	{
		if (!GEngine)
		{
			return nullptr;
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType != EWorldType::PIE && Ctx.WorldType != EWorldType::Game)
			{
				continue;
			}
			UWorld* World = Ctx.World();  // метод, не поле
			if (World && World->GetNetMode() != NM_Client)
			{
				return World;
			}
		}
		return nullptr;
	}

	static UHoeEconomyLedgerSubsystem* FindAuthorityLedger()
	{
		UWorld* World = FindAuthorityGameWorld();
		return World ? UHoeEconomyLedgerSubsystem::Get(World) : nullptr;
	}

	static void ConsoleReport()
	{
		if (UHoeEconomyLedgerSubsystem* Ledger = FindAuthorityLedger())
		{
			Ledger->WriteReport(TEXT("console"));
			return;
		}
		UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON LEDGER] hoe.Econ.Report: нет серверного мира с включённым журналом (PIE/сервер, без -HoeNoEconLedger)"));
	}

	static void ConsoleAudit()
	{
		if (UHoeEconomyLedgerSubsystem* Ledger = FindAuthorityLedger())
		{
			const int32 Drift = Ledger->RunAudit(TEXT("console"));
			UE_LOG(LogHoeEconLedger, Display, TEXT("[ECON LEDGER] hoe.Econ.Audit: расхождений %d (%s)"), Drift, Drift == 0 ? TEXT("PASS") : TEXT("FAIL"));
			return;
		}
		UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON LEDGER] hoe.Econ.Audit: нет серверного мира с включённым журналом"));
	}

	static void ConsoleDupeTest()
	{
		UWorld* World = FindAuthorityGameWorld();
		UHoeEconomyLedgerSubsystem* Ledger = World ? UHoeEconomyLedgerSubsystem::Get(World) : nullptr;
		if (!Ledger)
		{
			UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON LEDGER] hoe.Econ.DupeTest: нет серверного мира с включённым журналом"));
			return;
		}

		UHoeSocialEconomyComponent* Wallet = nullptr;
		for (TActorIterator<APawn> It(World); It; ++It)
		{
			if (UHoeSocialEconomyComponent* Econ = It->FindComponentByClass<UHoeSocialEconomyComponent>())
			{
				Wallet = Econ;
				if (It->IsPlayerControlled())
				{
					break;
				}
			}
		}

		FString Summary;
		const bool bPass = Wallet ? Ledger->RunDupeTest(Wallet, Summary) : false;
		if (!Wallet)
		{
			Summary = TEXT("нет пешки с UHoeSocialEconomyComponent");
		}
		UE_LOG(LogHoeEconLedger, Display, TEXT("[ECON LEDGER] hoe.Econ.DupeTest: %s — %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Summary);
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 8.0f, bPass ? FColor::Green : FColor::Red,
				FString::Printf(TEXT("[ECON] DupeTest %s: %s"), bPass ? TEXT("PASS") : TEXT("FAIL"), *Summary));
		}
	}

	static FAutoConsoleCommand CCmdEconReport(
		TEXT("hoe.Econ.Report"),
		TEXT("Сводка кранов/стоков «колёс» за сессию в лог и строкой report в Saved/EconomyLedger/."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleReport));

	static FAutoConsoleCommand CCmdEconAudit(
		TEXT("hoe.Econ.Audit"),
		TEXT("Аудит дрейфа: ожидаемые кошельки и почта игроков против фактических (0 расхождений = PASS)."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleAudit));

	static FAutoConsoleCommand CCmdEconDupeTest(
		TEXT("hoe.Econ.DupeTest"),
		TEXT("Тест дюп-атак на кошельке игрока: повтор TxId, повтор письма, повтор RPC в одном кадре, аудит (+1 отладочное колесо)."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleDupeTest));
}

bool UHoeEconomyLedgerSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	if (!World)
	{
		return false;
	}
	return World->WorldType == EWorldType::Game
		|| World->WorldType == EWorldType::PIE;
}

void UHoeEconomyLedgerSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	bEnabled = UHoeCombatSettings::Get().bEnableEconomyLedger
		&& !FParse::Param(FCommandLine::Get(), TEXT("HoeNoEconLedger"));
	bClosed = false;
	SessionStartReal = FPlatformTime::Seconds();
	SessionId = FString::Printf(TEXT("%s_%s"),
		*FDateTime::UtcNow().ToString(TEXT("%Y%m%d_%H%M%S")),
		*FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8).ToLower());
	// Файл создаётся лениво при первой записи: клиентские миры PIE журнал не пишут.
}

void UHoeEconomyLedgerSubsystem::Deinitialize()
{
	if (bEnabled && !bClosed && !LedgerPath.IsEmpty())
	{
		RunAudit(TEXT("session_end"));
		WriteReport(TEXT("session_end"));

		TSharedRef<FJsonObject> End = MakeLine(TEXT("session_end"));
		End->SetNumberField(TEXT("duration_sec"), FPlatformTime::Seconds() - SessionStartReal);
		End->SetNumberField(TEXT("tx_count"), TxCount);
		End->SetNumberField(TEXT("last_audit_drift"), LastAuditDrift);
		WriteLine(End);

		UE_LOG(LogHoeEconLedger, Log, TEXT("[ECON LEDGER] Журнал сессии %s закрыт: %s"), *SessionId, *LedgerPath);
	}
	bClosed = true;
	Wallets.Reset();
	LastEconOpReal.Reset();
	Super::Deinitialize();
}

UHoeEconomyLedgerSubsystem* UHoeEconomyLedgerSubsystem::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	if (!World || World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}
	UHoeEconomyLedgerSubsystem* Ledger = World->GetSubsystem<UHoeEconomyLedgerSubsystem>();
	return (Ledger && Ledger->bEnabled && !Ledger->bClosed) ? Ledger : nullptr;
}

EHoeWheelFlow UHoeEconomyLedgerSubsystem::ClassifyReason(const FString& Reason, FString& OutSource)
{
	for (const HoeEconLedger::FReasonRule& Rule : HoeEconLedger::ReasonRules)
	{
		if (Reason.Equals(Rule.Reason, ESearchCase::CaseSensitive))
		{
			OutSource = Rule.Source;
			return Rule.Flow;
		}
	}
	if (Reason.StartsWith(TEXT("DupeTest")))
	{
		OutSource = TEXT("dupe_test");
		return EHoeWheelFlow::Debug;
	}
	OutSource = TEXT("unclassified");
	return EHoeWheelFlow::Unclassified;
}

const TCHAR* UHoeEconomyLedgerSubsystem::FlowName(EHoeWheelFlow Flow)
{
	switch (Flow)
	{
		case EHoeWheelFlow::Faucet:       return TEXT("faucet");
		case EHoeWheelFlow::Sink:         return TEXT("sink");
		case EHoeWheelFlow::Transfer:     return TEXT("transfer");
		case EHoeWheelFlow::Refund:       return TEXT("refund");
		case EHoeWheelFlow::Debug:        return TEXT("debug");
		case EHoeWheelFlow::Baseline:     return TEXT("baseline");
		default:                          return TEXT("unclassified");
	}
}

FString UHoeEconomyLedgerSubsystem::GetLedgerDir() const
{
	return FPaths::ProjectSavedDir() / TEXT("EconomyLedger");
}

TSharedRef<FJsonObject> UHoeEconomyLedgerSubsystem::MakeLine(const TCHAR* Kind)
{
	TSharedRef<FJsonObject> Line = MakeShared<FJsonObject>();
	Line->SetStringField(TEXT("kind"), Kind);
	Line->SetNumberField(TEXT("entry"), static_cast<double>(NextEntry++));
	Line->SetStringField(TEXT("session"), SessionId);
	Line->SetNumberField(TEXT("t"), FMath::RoundToDouble((FPlatformTime::Seconds() - SessionStartReal) * 1000.0) / 1000.0);
	return Line;
}

void UHoeEconomyLedgerSubsystem::WriteLine(const TSharedRef<FJsonObject>& Line)
{
	if (!bEnabled || bClosed)
	{
		return;
	}

	if (LedgerPath.IsEmpty())
	{
		const FString Dir = GetLedgerDir();
		IFileManager::Get().MakeDirectory(*Dir, true);
		LedgerPath = Dir / (SessionId + TEXT(".jsonl"));

		const UWorld* World = GetWorld();
		MapName = World ? World->GetMapName() : FString();

		TSharedRef<FJsonObject> Header = MakeShared<FJsonObject>();
		Header->SetStringField(TEXT("kind"), TEXT("session_start"));
		Header->SetNumberField(TEXT("entry"), 0);
		Header->SetStringField(TEXT("schema"), HoeEconLedger::Schema);
		Header->SetStringField(TEXT("session"), SessionId);
		Header->SetStringField(TEXT("started_utc"), FDateTime::UtcNow().ToIso8601());
		Header->SetStringField(TEXT("map"), MapName);
		Header->SetStringField(TEXT("region"), TEXT("AshPine"));
		Header->SetNumberField(TEXT("net_mode"), World ? static_cast<int32>(World->GetNetMode()) : -1);
		const UHoeCombatSettings& S = UHoeCombatSettings::Get();
		TSharedRef<FJsonObject> Knobs = MakeShared<FJsonObject>();
		Knobs->SetNumberField(TEXT("starting_wheels"), S.StartingWheels);
		Knobs->SetNumberField(TEXT("auction_tax_pct"), S.AuctionTaxPct);
		Knobs->SetNumberField(TEXT("guild_creation_cost"), S.GuildCreationCostWheels);
		Knobs->SetNumberField(TEXT("guild_treasury_contribution"), S.GuildTreasuryContributionWheels);
		Knobs->SetNumberField(TEXT("guild_platform_upgrade_per_tier"), S.GuildPlatformUpgradeCostPerTier);
		Knobs->SetNumberField(TEXT("postage"), S.TelegraphPostageWheels);
		Knobs->SetNumberField(TEXT("econ_op_min_interval_sec"), S.EconOpMinIntervalSeconds);
		Header->SetObjectField(TEXT("knobs"), Knobs);

		FFileHelper::SaveStringToFile(HoeEconLedger::ToJsonLine(Header) + TEXT("\n"), *LedgerPath,
			FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
		UE_LOG(LogHoeEconLedger, Log, TEXT("[ECON LEDGER] Журнал экономики сессии %s: %s"), *SessionId, *LedgerPath);
	}

	// Построчная дозапись: строка на событие переживает крэш процесса (docs/05 §10 «журнал до применения»).
	FFileHelper::SaveStringToFile(HoeEconLedger::ToJsonLine(Line) + TEXT("\n"), *LedgerPath,
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
}

FHoeWalletTrack& UHoeEconomyLedgerSubsystem::TrackFor(const UHoeSocialEconomyComponent* Wallet)
{
	const TWeakObjectPtr<const UHoeSocialEconomyComponent> Key(Wallet);
	if (FHoeWalletTrack* Found = Wallets.Find(Key))
	{
		return *Found;
	}
	FHoeWalletTrack& NewTrack = Wallets.Add(Key);
	NewTrack.Callsign = Wallet ? Wallet->GetCallsign() : FString();
	NewTrack.ExpectedWheels = Wallet ? Wallet->GetWheels() : 0;
	NewTrack.ExpectedMailWheels = Wallet ? Wallet->GetPendingMailWheels(false) : 0;
	return NewTrack;
}

void UHoeEconomyLedgerSubsystem::RecordWalletBaseline(const UHoeSocialEconomyComponent* Wallet, const TCHAR* Reason)
{
	if (!bEnabled || bClosed || !Wallet)
	{
		return;
	}

	const bool bKnown = Wallets.Contains(TWeakObjectPtr<const UHoeSocialEconomyComponent>(Wallet));
	FHoeWalletTrack& Track = TrackFor(Wallet);
	const int64 PrevExpected = bKnown ? Track.ExpectedWheels + Track.ExpectedMailWheels : 0;

	Track.Callsign = Wallet->GetCallsign();
	Track.ExpectedWheels = Wallet->GetWheels();
	Track.ExpectedMailWheels = Wallet->GetPendingMailWheels(false);
	Track.bDetached = false;

	const int64 Delta = (Track.ExpectedWheels + Track.ExpectedMailWheels) - PrevExpected;
	BaselineTotal += Delta;

	// Письма восстановленного ящика: их MailId уже «видены», повторная доставка того же письма — повтор.
	for (const FHoeMailMessage& Mail : Wallet->GetInboxSnapshot())
	{
		if (Mail.MailId > 0)
		{
			SeenMailSignatures.Add(Mail.MailId, MailSignature(Mail));
			MaxSeenMailId = FMath::Max(MaxSeenMailId, Mail.MailId);
		}
	}

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("baseline"));
	Line->SetStringField(TEXT("wallet"), Track.Callsign);
	Line->SetStringField(TEXT("reason"), Reason ? Reason : TEXT("baseline"));
	Line->SetStringField(TEXT("flow"), FlowName(EHoeWheelFlow::Baseline));
	Line->SetNumberField(TEXT("wheels"), static_cast<double>(Track.ExpectedWheels));
	Line->SetNumberField(TEXT("mail_wheels"), static_cast<double>(Track.ExpectedMailWheels));
	Line->SetNumberField(TEXT("delta"), static_cast<double>(Delta));
	WriteLine(Line);
}

void UHoeEconomyLedgerSubsystem::RecordWalletDelta(const UHoeSocialEconomyComponent* Wallet, int32 Delta, const TCHAR* Reason)
{
	if (!bEnabled || bClosed || !Wallet || Delta == 0)
	{
		return;
	}

	const bool bKnown = Wallets.Contains(TWeakObjectPtr<const UHoeSocialEconomyComponent>(Wallet));
	FHoeWalletTrack& Track = TrackFor(Wallet);  // новый кошелёк берёт базу из факта (уже после изменения)
	if (bKnown)
	{
		Track.ExpectedWheels += Delta;
	}

	const FString ReasonStr = Reason ? Reason : TEXT("");
	FString Source;
	const EHoeWheelFlow Flow = ClassifyReason(ReasonStr, Source);
	const int64 Abs = FMath::Abs(static_cast<int64>(Delta));

	switch (Flow)
	{
		case EHoeWheelFlow::Faucet:
			FaucetTotal += Delta;
			FaucetBySource.FindOrAdd(Source) += Delta;
			break;
		case EHoeWheelFlow::Sink:
			SinkTotal += -Delta;
			SinkBySource.FindOrAdd(Source) += -Delta;
			break;
		case EHoeWheelFlow::Refund:
			RefundTotal += Delta;
			break;
		case EHoeWheelFlow::Debug:
			DebugTotal += Delta;
			break;
		case EHoeWheelFlow::Transfer:
			if (Delta > 0) { TransferInTotal += Abs; } else { TransferOutTotal += Abs; }
			break;
		default:
			++UnclassifiedCount;
			UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON LEDGER] Неразмеченная причина движения колёс «%s» (%d) — добавьте в ReasonRules"),
				*ReasonStr, Delta);
			break;
	}

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("wallet"));
	Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
	Line->SetNumberField(TEXT("delta"), Delta);
	Line->SetStringField(TEXT("reason"), ReasonStr);
	Line->SetStringField(TEXT("flow"), FlowName(Flow));
	Line->SetStringField(TEXT("source"), Source);
	Line->SetNumberField(TEXT("balance"), Wallet->GetWheels());
	Line->SetNumberField(TEXT("expected"), static_cast<double>(Track.ExpectedWheels));
	WriteLine(Line);

	// Спринт 30 / F4.5: сводка потоков колёс региона по всем процессам шарда (GET /economy метасервера).
	UHoeShardSubsystem::ReportWheelFlow(GetWorld(), FlowName(Flow), Delta);
}

void UHoeEconomyLedgerSubsystem::RecordWalletDetached(const UHoeSocialEconomyComponent* Wallet)
{
	if (!bEnabled || bClosed || !Wallet)
	{
		return;
	}
	FHoeWalletTrack* Track = Wallets.Find(TWeakObjectPtr<const UHoeSocialEconomyComponent>(Wallet));
	if (!Track || Track->bDetached)
	{
		return;
	}

	const int64 ActualWheels = Wallet->GetWheels();
	const int64 ActualMail = Wallet->GetPendingMailWheels(false);
	const int64 Drift = (ActualWheels - Track->ExpectedWheels) + (ActualMail - Track->ExpectedMailWheels);
	Track->bDetached = true;

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("detach"));
	Line->SetStringField(TEXT("wallet"), Track->Callsign);
	Line->SetNumberField(TEXT("wheels"), static_cast<double>(ActualWheels));
	Line->SetNumberField(TEXT("mail_wheels"), static_cast<double>(ActualMail));
	Line->SetNumberField(TEXT("drift"), static_cast<double>(Drift));
	WriteLine(Line);

	if (Drift != 0)
	{
		UE_LOG(LogHoeEconLedger, Error, TEXT("[ECON DRIFT] %s при выходе: дрейф %lld колёс (кошелёк %lld/%lld, почта %lld/%lld)"),
			*Track->Callsign, Drift, ActualWheels, Track->ExpectedWheels, ActualMail, Track->ExpectedMailWheels);
	}
}

FString UHoeEconomyLedgerSubsystem::MailSignature(const FHoeMailMessage& Mail)
{
	return FString::Printf(TEXT("%d|%d|%s|%s|%d|%s|%d"),
		Mail.MailId, static_cast<int32>(Mail.Kind), *Mail.SenderCallsign, *Mail.Subject,
		Mail.AttachedWheels, *Mail.AttachedItemId.ToString(), Mail.AttachedItemCount);
}

bool UHoeEconomyLedgerSubsystem::AdmitMailEnqueue(const UHoeSocialEconomyComponent* Wallet, const FHoeMailMessage& Mail)
{
	if (!bEnabled || bClosed || !Wallet)
	{
		return true;
	}

	FHoeWalletTrack& Track = TrackFor(Wallet);  // вызывается ДО постановки в ящик: новая база = состояние до письма

	if (Mail.MailId > 0)
	{
		const FString Signature = MailSignature(Mail);
		if (const FString* Existing = SeenMailSignatures.Find(Mail.MailId))
		{
			if (*Existing == Signature)
			{
				// Повтор того же письма (повторная доставка / повтор RPC / откат снапшота) — не кладём.
				++MailReplayRejected;
				TSharedRef<FJsonObject> Line = MakeLine(TEXT("mail_replay_rejected"));
				Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
				Line->SetNumberField(TEXT("mail_id"), Mail.MailId);
				Line->SetNumberField(TEXT("wheels"), Mail.AttachedWheels);
				Line->SetBoolField(TEXT("already_claimed"), ClaimedMailIds.Contains(Mail.MailId));
				WriteLine(Line);
				UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON DUP] Повтор письма #%d для %s отклонён (колёс %d)"),
					Mail.MailId, *Wallet->GetCallsign(), Mail.AttachedWheels);
				return false;
			}

			// Тот же MailId, другое содержимое — рассинхрон счётчика. Письмо не теряем, но это FAIL агрегатора.
			++MailCollisions;
			TSharedRef<FJsonObject> Line = MakeLine(TEXT("mail_id_collision"));
			Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
			Line->SetNumberField(TEXT("mail_id"), Mail.MailId);
			WriteLine(Line);
			UE_LOG(LogHoeEconLedger, Error, TEXT("[ECON DUP] Коллизия MailId #%d (другое содержимое) — счётчик почты рассинхронизирован"), Mail.MailId);
		}
		SeenMailSignatures.Add(Mail.MailId, Signature);
		MaxSeenMailId = FMath::Max(MaxSeenMailId, Mail.MailId);
	}

	Track.ExpectedMailWheels += Mail.AttachedWheels;

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("mail_enqueue"));
	Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
	Line->SetNumberField(TEXT("mail_id"), Mail.MailId);
	Line->SetNumberField(TEXT("kind_id"), static_cast<int32>(Mail.Kind));
	Line->SetStringField(TEXT("sender"), Mail.SenderCallsign);
	Line->SetNumberField(TEXT("wheels"), Mail.AttachedWheels);
	Line->SetStringField(TEXT("item"), Mail.AttachedItemId.ToString());
	Line->SetNumberField(TEXT("count"), Mail.AttachedItemCount);
	Line->SetNumberField(TEXT("transit_sec"), Mail.RemainingTransitSeconds);
	WriteLine(Line);
	return true;
}

bool UHoeEconomyLedgerSubsystem::TryConsumeMailClaim(const UHoeSocialEconomyComponent* Wallet, const FHoeMailMessage& Mail)
{
	if (!bEnabled || bClosed || !Wallet)
	{
		return true;
	}

	if (Mail.MailId > 0 && ClaimedMailIds.Contains(Mail.MailId))
	{
		// Письмо уже изъято из ящика вызывающим кодом: ожидаемая почта тоже его теряет, кошелёк — нет.
		if (FHoeWalletTrack* Known = Wallets.Find(TWeakObjectPtr<const UHoeSocialEconomyComponent>(Wallet)))
		{
			Known->ExpectedMailWheels -= Mail.AttachedWheels;
		}
		++MailReplayRejected;
		TSharedRef<FJsonObject> Line = MakeLine(TEXT("mail_claim_rejected"));
		Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
		Line->SetNumberField(TEXT("mail_id"), Mail.MailId);
		Line->SetNumberField(TEXT("wheels"), Mail.AttachedWheels);
		WriteLine(Line);
		UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON DUP] Письмо #%d уже выдавалось — повторная выдача %s отклонена"),
			Mail.MailId, *Wallet->GetCallsign());
		return false;
	}

	const bool bKnown = Wallets.Contains(TWeakObjectPtr<const UHoeSocialEconomyComponent>(Wallet));
	FHoeWalletTrack& Track = TrackFor(Wallet);  // вызывается ПОСЛЕ изъятия из ящика: новая база уже без письма
	if (bKnown)
	{
		Track.ExpectedMailWheels -= Mail.AttachedWheels;
	}
	if (Mail.MailId > 0)
	{
		ClaimedMailIds.Add(Mail.MailId);
	}

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("mail_claim"));
	Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
	Line->SetNumberField(TEXT("mail_id"), Mail.MailId);
	Line->SetNumberField(TEXT("wheels"), Mail.AttachedWheels);
	Line->SetStringField(TEXT("item"), Mail.AttachedItemId.ToString());
	Line->SetNumberField(TEXT("count"), Mail.AttachedItemCount);
	WriteLine(Line);
	return true;
}

bool UHoeEconomyLedgerSubsystem::RecordTx(const FHoeLedgerTx& Tx)
{
	if (!bEnabled || bClosed)
	{
		return true;
	}

	if (Tx.TxId <= 0 || SeenTxIds.Contains(Tx.TxId))
	{
		++DupRejected;
		TSharedRef<FJsonObject> Line = MakeLine(TEXT("dup_rejected"));
		Line->SetNumberField(TEXT("tx_id"), Tx.TxId);
		Line->SetStringField(TEXT("type"), Tx.Type);
		Line->SetStringField(TEXT("actor"), Tx.Actor);
		WriteLine(Line);
		UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON DUP] Повтор транзакции #%d (%s) отклонён"), Tx.TxId, *Tx.Type);
		return false;
	}

	SeenTxIds.Add(Tx.TxId);
	if (Tx.TxId < HoeEconLedger::DupeTestTxBase)
	{
		MaxSeenTxId = FMath::Max(MaxSeenTxId, Tx.TxId);
	}
	++TxCount;

	if (Tx.FaucetWheels > 0)
	{
		FaucetTotal += Tx.FaucetWheels;
		FaucetBySource.FindOrAdd(Tx.Type.ToLower()) += Tx.FaucetWheels;
	}
	if (Tx.SinkWheels > 0)
	{
		SinkTotal += Tx.SinkWheels;
		SinkBySource.FindOrAdd(Tx.Type.ToLower()) += Tx.SinkWheels;
	}
	if (Tx.DebugWheels > 0)
	{
		DebugTotal += Tx.DebugWheels;
	}

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("tx"));
	Line->SetNumberField(TEXT("tx_id"), Tx.TxId);
	Line->SetStringField(TEXT("type"), Tx.Type);
	Line->SetStringField(TEXT("actor"), Tx.Actor);
	if (!Tx.Counterparty.IsEmpty()) { Line->SetStringField(TEXT("counterparty"), Tx.Counterparty); }
	if (!Tx.Guild.IsEmpty())        { Line->SetStringField(TEXT("guild"), Tx.Guild); }
	if (!Tx.ItemId.IsNone())        { Line->SetStringField(TEXT("item"), Tx.ItemId.ToString()); }
	if (Tx.ItemCount != 0)          { Line->SetNumberField(TEXT("count"), Tx.ItemCount); }
	if (Tx.LotId > 0)               { Line->SetNumberField(TEXT("lot_id"), Tx.LotId); }
	if (Tx.MailId > 0)              { Line->SetNumberField(TEXT("mail_id"), Tx.MailId); }
	Line->SetNumberField(TEXT("gross"), Tx.WheelsGross);
	Line->SetNumberField(TEXT("faucet"), Tx.FaucetWheels);
	Line->SetNumberField(TEXT("sink"), Tx.SinkWheels);
	Line->SetNumberField(TEXT("debug"), Tx.DebugWheels);
	Line->SetNumberField(TEXT("escrow"), Tx.EscrowWheels);
	if (!Tx.Note.IsEmpty())         { Line->SetStringField(TEXT("note"), Tx.Note); }
	WriteLine(Line);
	return true;
}

bool UHoeEconomyLedgerSubsystem::AdmitEconOp(const UHoeSocialEconomyComponent* Wallet, const TCHAR* Op)
{
	if (!bEnabled || bClosed || !Wallet)
	{
		return true;
	}

	const float MinInterval = UHoeCombatSettings::Get().EconOpMinIntervalSeconds;
	const double Now = FPlatformTime::Seconds();
	const TWeakObjectPtr<const UHoeSocialEconomyComponent> Key(Wallet);
	if (const double* Last = LastEconOpReal.Find(Key))
	{
		const double Since = Now - *Last;
		if (MinInterval > 0.0f && Since < MinInterval)
		{
			++RateLimited;
			TSharedRef<FJsonObject> Line = MakeLine(TEXT("rate_limited"));
			Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
			Line->SetStringField(TEXT("op"), Op ? Op : TEXT(""));
			Line->SetNumberField(TEXT("since_last_ms"), FMath::RoundToDouble(Since * 1000.0));
			WriteLine(Line);
			// Спринт 29 / F4.4: отказ дублируется в телеметрию анти-чита (econ_rate, мягкий сигнал).
			UHoeAntiCheatSubsystem::ReportEconRateLimited(Wallet->GetOwner(), Op, Since * 1000.0);
			UE_LOG(LogHoeEconLedger, Warning, TEXT("[ECON DUP] %s: операция %s через %.0f мс после предыдущей — отклонена (порог %.0f мс)"),
				*Wallet->GetCallsign(), Op ? Op : TEXT("?"), Since * 1000.0, MinInterval * 1000.0f);
			return false;
		}
	}
	LastEconOpReal.Add(Key, Now);
	return true;
}

int32 UHoeEconomyLedgerSubsystem::RunAudit(const TCHAR* Reason)
{
	if (!bEnabled || bClosed)
	{
		return 0;
	}

	int32 Checked = 0;
	int32 Drifts = 0;
	TArray<TSharedPtr<FJsonValue>> DriftArray;

	for (auto& Pair : Wallets)
	{
		const UHoeSocialEconomyComponent* Wallet = Pair.Key.Get();
		FHoeWalletTrack& Track = Pair.Value;
		if (!Wallet || Track.bDetached)
		{
			continue;
		}
		++Checked;
		const int64 ActualWheels = Wallet->GetWheels();
		const int64 ActualMail = Wallet->GetPendingMailWheels(false);
		if (ActualWheels != Track.ExpectedWheels || ActualMail != Track.ExpectedMailWheels)
		{
			++Drifts;
			TSharedRef<FJsonObject> D = MakeShared<FJsonObject>();
			D->SetStringField(TEXT("wallet"), Track.Callsign);
			D->SetNumberField(TEXT("expected"), static_cast<double>(Track.ExpectedWheels));
			D->SetNumberField(TEXT("actual"), static_cast<double>(ActualWheels));
			D->SetNumberField(TEXT("expected_mail"), static_cast<double>(Track.ExpectedMailWheels));
			D->SetNumberField(TEXT("actual_mail"), static_cast<double>(ActualMail));
			DriftArray.Add(MakeShared<FJsonValueObject>(D));
			UE_LOG(LogHoeEconLedger, Error, TEXT("[ECON DRIFT] %s: кошелёк %lld (ожидалось %lld), почта %lld (ожидалось %lld) — изменение в обход AddWheels/TrySpendWheels?"),
				*Track.Callsign, ActualWheels, Track.ExpectedWheels, ActualMail, Track.ExpectedMailWheels);
		}
	}

	LastAuditDrift = Drifts;

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("audit"));
	Line->SetStringField(TEXT("reason"), Reason ? Reason : TEXT("audit"));
	Line->SetNumberField(TEXT("wallets"), Checked);
	Line->SetNumberField(TEXT("drift_count"), Drifts);
	Line->SetArrayField(TEXT("drifts"), DriftArray);
	WriteLine(Line);
	return Drifts;
}

void UHoeEconomyLedgerSubsystem::WriteReport(const TCHAR* Reason)
{
	if (!bEnabled || bClosed)
	{
		return;
	}

	const int64 SinkNet = SinkTotal - RefundTotal;
	const double Ratio = FaucetTotal > 0 ? static_cast<double>(SinkNet) / static_cast<double>(FaucetTotal) : 0.0;

	int64 LiveSupply = 0;
	int32 LiveWallets = 0;
	for (const auto& Pair : Wallets)
	{
		if (const UHoeSocialEconomyComponent* Wallet = Pair.Key.Get())
		{
			if (!Pair.Value.bDetached)
			{
				LiveSupply += Wallet->GetWheels() + Wallet->GetPendingMailWheels(false);
				++LiveWallets;
			}
		}
	}

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("report"));
	Line->SetStringField(TEXT("reason"), Reason ? Reason : TEXT("report"));
	Line->SetNumberField(TEXT("faucet_total"), static_cast<double>(FaucetTotal));
	Line->SetNumberField(TEXT("sink_total"), static_cast<double>(SinkTotal));
	Line->SetNumberField(TEXT("refund_total"), static_cast<double>(RefundTotal));
	Line->SetNumberField(TEXT("debug_total"), static_cast<double>(DebugTotal));
	Line->SetNumberField(TEXT("baseline_total"), static_cast<double>(BaselineTotal));
	Line->SetNumberField(TEXT("transfer_in_total"), static_cast<double>(TransferInTotal));
	Line->SetNumberField(TEXT("transfer_out_total"), static_cast<double>(TransferOutTotal));
	Line->SetNumberField(TEXT("sink_to_faucet_ratio"), FMath::RoundToDouble(Ratio * 1000.0) / 1000.0);
	Line->SetNumberField(TEXT("live_wallets"), LiveWallets);
	Line->SetNumberField(TEXT("live_supply"), static_cast<double>(LiveSupply));
	Line->SetNumberField(TEXT("tx_count"), TxCount);
	Line->SetNumberField(TEXT("dup_rejected"), DupRejected);
	Line->SetNumberField(TEXT("mail_replay_rejected"), MailReplayRejected);
	Line->SetNumberField(TEXT("mail_id_collisions"), MailCollisions);
	Line->SetNumberField(TEXT("rate_limited"), RateLimited);
	Line->SetNumberField(TEXT("unclassified"), UnclassifiedCount);
	Line->SetNumberField(TEXT("last_audit_drift"), LastAuditDrift);

	TSharedRef<FJsonObject> Faucets = MakeShared<FJsonObject>();
	for (const auto& P : FaucetBySource) { Faucets->SetNumberField(P.Key, static_cast<double>(P.Value)); }
	TSharedRef<FJsonObject> Sinks = MakeShared<FJsonObject>();
	for (const auto& P : SinkBySource) { Sinks->SetNumberField(P.Key, static_cast<double>(P.Value)); }
	Line->SetObjectField(TEXT("faucets"), Faucets);
	Line->SetObjectField(TEXT("sinks"), Sinks);
	WriteLine(Line);

	UE_LOG(LogHoeEconLedger, Display,
		TEXT("[ECON LEDGER] Отчёт (%s): краны %lld, стоки %lld (возвраты %lld), сток/кран %.2f, отладка %lld, кошельков %d, масса %lld, TX %d, дюпов отклонено %d/%d, коллизий %d, rate-limit %d, неразмечено %d, дрейф %d"),
		Reason ? Reason : TEXT("report"), FaucetTotal, SinkTotal, RefundTotal, Ratio, DebugTotal, LiveWallets, LiveSupply,
		TxCount, DupRejected, MailReplayRejected, MailCollisions, RateLimited, UnclassifiedCount, LastAuditDrift);
	UE_LOG(LogHoeEconLedger, Display, TEXT("[ECON LEDGER] Файл: %s"), LedgerPath.IsEmpty() ? TEXT("(ещё не создан)") : *LedgerPath);
}

bool UHoeEconomyLedgerSubsystem::RunDupeTest(UHoeSocialEconomyComponent* Wallet, FString& OutSummary)
{
	APawn* Pawn = Wallet ? Cast<APawn>(Wallet->GetOwner()) : nullptr;
	AHoeRegionEconomyManager* Manager = AHoeRegionEconomyManager::GetOrSpawn(GetWorld());
	if (!bEnabled || bClosed || !Wallet || !Pawn || !Manager)
	{
		OutSummary = TEXT("нет журнала, кошелька, пешки или менеджера экономики");
		return false;
	}

	TArray<TSharedPtr<FJsonValue>> Checks;
	int32 Failed = 0;
	auto AddCheck = [&Checks, &Failed](const TCHAR* Name, bool bPass, const FString& Detail)
	{
		TSharedRef<FJsonObject> C = MakeShared<FJsonObject>();
		C->SetStringField(TEXT("name"), Name);
		C->SetBoolField(TEXT("pass"), bPass);
		C->SetStringField(TEXT("detail"), Detail);
		Checks.Add(MakeShared<FJsonValueObject>(C));
		if (!bPass)
		{
			++Failed;
		}
	};

	// 1. Повтор транзакции с тем же TxId (повтор RPC / повторное применение после отката) отклоняется.
	static int32 ProbeSerial = 0;
	FHoeLedgerTx Probe;
	Probe.TxId = HoeEconLedger::DupeTestTxBase + (++ProbeSerial);
	while (SeenTxIds.Contains(Probe.TxId))
	{
		Probe.TxId = HoeEconLedger::DupeTestTxBase + (++ProbeSerial);
	}
	Probe.Type = TEXT("DUPE_TEST_PROBE");
	Probe.Actor = Wallet->GetCallsign();
	const bool bFirstTx = RecordTx(Probe);
	const bool bSecondTx = RecordTx(Probe);
	AddCheck(TEXT("tx_replay_rejected"), bFirstTx && !bSecondTx,
		FString::Printf(TEXT("TxId %d: первая запись %d, повтор %d"), Probe.TxId, bFirstTx ? 1 : 0, bSecondTx ? 1 : 0));

	// 2. Двойная доставка одного письма (повтор пересылки) кладёт его в ящик один раз.
	FHoeMailMessage Seed;
	Seed.MailId = Manager->AllocateMailId();
	Seed.Kind = EHoeMailKind::TelegraphWire;
	Seed.SenderCallsign = TEXT("DupeTest");
	Seed.Subject = FString::Printf(TEXT("DupeTest seed #%d"), Seed.MailId);
	Seed.AttachedWheels = 1;
	Seed.RemainingTransitSeconds = 0.0f;
	Seed.bDelivered = true;

	FHoeLedgerTx SeedTx;
	SeedTx.TxId = Manager->AllocateTxId();
	SeedTx.Type = TEXT("DUPE_TEST_SEED");
	SeedTx.Actor = Wallet->GetCallsign();
	SeedTx.MailId = Seed.MailId;
	SeedTx.DebugWheels = 1;
	SeedTx.EscrowWheels = 1;
	RecordTx(SeedTx);

	const int32 ReadyBefore = Wallet->GetReadyMailCount();
	Wallet->EnqueueIncomingMail(Seed);
	Wallet->EnqueueIncomingMail(Seed);
	const int32 ReadyAfter = Wallet->GetReadyMailCount();
	AddCheck(TEXT("mail_double_delivery_rejected"), ReadyAfter == ReadyBefore + 1,
		FString::Printf(TEXT("готовых писем %d -> %d (ожидалось +1)"), ReadyBefore, ReadyAfter));

	// 3. Получение почты выдаёт ровно сумму готовых писем.
	LastEconOpReal.Remove(TWeakObjectPtr<const UHoeSocialEconomyComponent>(Wallet));
	const int32 ReadyWheels = Wallet->GetPendingMailWheels(true);
	const int32 WheelsBefore = Wallet->GetWheels();
	FString ClaimMsg;
	const bool bClaim1 = Manager->TryClaimPlayerMail(Pawn, ClaimMsg);
	const int32 WheelsAfter1 = Wallet->GetWheels();
	AddCheck(TEXT("mail_claim_exact"), bClaim1 && (WheelsAfter1 - WheelsBefore) == ReadyWheels,
		FString::Printf(TEXT("кошелёк %d -> %d, готово в почте было %d"), WheelsBefore, WheelsAfter1, ReadyWheels));

	// 4. Повтор того же RPC в том же кадре (спам E / повтор пакета) отклоняется анти-повтором.
	FString ClaimMsg2;
	const bool bClaim2 = Manager->TryClaimPlayerMail(Pawn, ClaimMsg2);
	AddCheck(TEXT("rpc_replay_same_frame_rejected"), !bClaim2 && Wallet->GetWheels() == WheelsAfter1,
		FString::Printf(TEXT("повтор: успех %d, кошелёк %d"), bClaim2 ? 1 : 0, Wallet->GetWheels()));

	// 5. Повторная доставка уже выданного письма (откат снапшота / гонка) не создаёт денег.
	const int32 ReadyBeforeReplay = Wallet->GetReadyMailCount();
	Wallet->EnqueueIncomingMail(Seed);
	const bool bClaimAgain = TryConsumeMailClaim(Wallet, Seed);
	AddCheck(TEXT("claimed_mail_replay_rejected"), Wallet->GetReadyMailCount() == ReadyBeforeReplay && !bClaimAgain,
		FString::Printf(TEXT("готовых писем %d -> %d, повторная выдача %d"), ReadyBeforeReplay, Wallet->GetReadyMailCount(), bClaimAgain ? 1 : 0));

	// 6. Аудит: ни одного расхождения ожидаемых и фактических кошельков/почты.
	const int32 Drift = RunAudit(TEXT("dupe_test"));
	AddCheck(TEXT("audit_zero_drift"), Drift == 0, FString::Printf(TEXT("расхождений %d"), Drift));

	const bool bPass = (Failed == 0);
	TSharedRef<FJsonObject> Line = MakeLine(TEXT("dupe_test"));
	Line->SetStringField(TEXT("wallet"), Wallet->GetCallsign());
	Line->SetBoolField(TEXT("pass"), bPass);
	Line->SetNumberField(TEXT("failed"), Failed);
	Line->SetArrayField(TEXT("checks"), Checks);
	WriteLine(Line);

	OutSummary = FString::Printf(TEXT("%d/%d проверок пройдено (кошелёк %s, журнал %s)"),
		Checks.Num() - Failed, Checks.Num(), *Wallet->GetCallsign(), *FPaths::GetCleanFilename(LedgerPath));
	return bPass;
}
