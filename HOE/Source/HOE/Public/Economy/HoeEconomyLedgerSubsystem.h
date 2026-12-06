#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Economy/HoeEconomyTypes.h"
#include "HoeEconomyLedgerSubsystem.generated.h"

class FJsonObject;
class UHoeSocialEconomyComponent;

/** Класс денежного потока «колёс» (Спринт 27 / F4.2, docs/16 §3.3). */
enum class EHoeWheelFlow : uint8
{
	Faucet,        // кран: деньги рождаются (контракты, Явления, боссы, сезон, караваны)
	Sink,          // сток: деньги исчезают из оборота (пошлины, тарифы, налог, страховка, казна цеха)
	Transfer,      // перенос между кошельками/почтой/сумкой (покупка лота, получение почты, PvP-сумка)
	Refund,        // возврат ранее списанного стока (уменьшает стоки)
	Debug,         // отладочная выдача (C, DupeTest) — вне баланса
	Baseline,      // стартовый паёк / восстановление снапшота — база, не кран
	Unclassified   // причина не размечена — агрегатор считает ошибкой разметки
};

/** Структурированная экономическая транзакция региона для JSONL-журнала (дублирует строку [ECON TX #N]). */
struct FHoeLedgerTx
{
	int32 TxId = 0;
	FString Type;
	FString Actor;
	FString Counterparty;
	FString Guild;
	FName ItemId = NAME_None;
	int32 ItemCount = 0;
	int32 LotId = 0;
	int32 MailId = 0;
	int32 WheelsGross = 0;     // сумма сделки (цена лота, пошлина, тариф, взнос)
	int32 FaucetWheels = 0;    // деньги, рождённые сделкой вне кошельков (курьерский расчёт за скоропорт)
	int32 SinkWheels = 0;      // деньги, сгоревшие в сделке вне кошельков (налог Синода, станционный лот, потерянная выручка)
	int32 DebugWheels = 0;     // отладочные деньги (DupeTest)
	int32 EscrowWheels = 0;    // деньги, ушедшие в почту (выручка продавцу)
	FString Note;
};

/** Ожидаемое состояние кошелька для аудита дрейфа (кошелёк + колёса во входящей почте). */
struct FHoeWalletTrack
{
	FString Callsign;
	int64 ExpectedWheels = 0;
	int64 ExpectedMailWheels = 0;
	bool bDetached = false;
};

/**
 * Машиночитаемый журнал экономики региона (Спринт 27 / F4.2, docs/16 §3).
 *
 * - Каждое движение «колёс» через UHoeSocialEconomyComponent::AddWheels/TrySpendWheels, каждая
 *   [ECON TX #N] менеджера региона и каждое письмо почты пишутся строкой JSON в
 *   Saved/EconomyLedger/<YYYYMMDD_HHMMSS>_<guid8>.jsonl (схема hoe-econ-ledger/1).
 * - Идемпотентность: повтор TxId отклоняется; письмо с тем же MailId и тем же содержимым — повтор
 *   (отклоняется), с другим содержимым — коллизия счётчика (принимается, но помечается FAIL-маркером);
 *   письмо выдаётся не более одного раза за сессию.
 * - Анти-повтор RPC: экономическая операция одного игрока не чаще EconOpMinIntervalSeconds.
 * - Аудит дрейфа: ожидаемые кошелёк и почта каждого игрока сверяются с фактическими.
 * - Консоль: hoe.Econ.Report, hoe.Econ.Audit, hoe.Econ.DupeTest. Отключение: -HoeNoEconLedger.
 */
UCLASS()
class HOE_API UHoeEconomyLedgerSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Журнал авторитарного мира объекта (nullptr на клиенте и в редакторе). */
	static UHoeEconomyLedgerSubsystem* Get(const UObject* WorldContextObject);

	/** Разметка причины движения «колёс» (таблица docs/16 §3.3). OutSource — короткий ключ источника. */
	static EHoeWheelFlow ClassifyReason(const FString& Reason, FString& OutSource);
	static const TCHAR* FlowName(EHoeWheelFlow Flow);

	// --- Кошельки ---
	void RecordWalletBaseline(const UHoeSocialEconomyComponent* Wallet, const TCHAR* Reason);
	void RecordWalletDelta(const UHoeSocialEconomyComponent* Wallet, int32 Delta, const TCHAR* Reason);
	void RecordWalletDetached(const UHoeSocialEconomyComponent* Wallet);

	// --- Почта: идемпотентность MailId ---
	/** false — повтор того же письма (не класть в ящик). */
	bool AdmitMailEnqueue(const UHoeSocialEconomyComponent* Wallet, const FHoeMailMessage& Mail);
	/** false — письмо уже выдавалось (не выдавать повторно). */
	bool TryConsumeMailClaim(const UHoeSocialEconomyComponent* Wallet, const FHoeMailMessage& Mail);
	int32 GetMaxSeenMailId() const { return MaxSeenMailId; }

	// --- Транзакции региона ---
	/** false — TxId уже применялся (повтор отклонён, в журнал пишется dup_rejected). */
	bool RecordTx(const FHoeLedgerTx& Tx);
	int32 GetMaxSeenTxId() const { return MaxSeenTxId; }

	/** Анти-повтор RPC: false, если игрок шлёт экономическую операцию чаще EconOpMinIntervalSeconds. */
	bool AdmitEconOp(const UHoeSocialEconomyComponent* Wallet, const TCHAR* Op);

	// --- Отчёты и проверки ---
	/** Сверка ожидаемых и фактических кошельков/почты; возвращает число расхождений. */
	int32 RunAudit(const TCHAR* Reason);
	/** Сводка кранов/стоков в лог и строкой report в журнал. */
	void WriteReport(const TCHAR* Reason);
	/** Внутриигровой тест дюп-атак на кошельке игрока (повтор TxId, повтор письма, повтор RPC, аудит). */
	bool RunDupeTest(UHoeSocialEconomyComponent* Wallet, FString& OutSummary);

	bool IsEnabled() const { return bEnabled; }
	const FString& GetSessionId() const { return SessionId; }

private:
	void WriteLine(const TSharedRef<FJsonObject>& Line);
	TSharedRef<FJsonObject> MakeLine(const TCHAR* Kind);
	FHoeWalletTrack& TrackFor(const UHoeSocialEconomyComponent* Wallet);
	static FString MailSignature(const FHoeMailMessage& Mail);
	FString GetLedgerDir() const;

	bool bEnabled = false;
	bool bClosed = false;
	FString SessionId;
	FString LedgerPath;
	FString MapName;
	int64 NextEntry = 1;
	double SessionStartReal = 0.0;

	TMap<TWeakObjectPtr<const UHoeSocialEconomyComponent>, FHoeWalletTrack> Wallets;
	TMap<TWeakObjectPtr<const UHoeSocialEconomyComponent>, double> LastEconOpReal;

	TSet<int32> SeenTxIds;
	TMap<int32, FString> SeenMailSignatures;
	TSet<int32> ClaimedMailIds;
	int32 MaxSeenTxId = 0;
	int32 MaxSeenMailId = 0;

	// Итоги сессии (колёса).
	TMap<FString, int64> FaucetBySource;
	TMap<FString, int64> SinkBySource;
	int64 FaucetTotal = 0;
	int64 SinkTotal = 0;
	int64 RefundTotal = 0;
	int64 DebugTotal = 0;
	int64 TransferOutTotal = 0;
	int64 TransferInTotal = 0;
	int64 BaselineTotal = 0;
	int32 TxCount = 0;
	int32 DupRejected = 0;
	int32 MailReplayRejected = 0;
	int32 MailCollisions = 0;
	int32 RateLimited = 0;
	int32 UnclassifiedCount = 0;
	int32 LastAuditDrift = 0;
};
