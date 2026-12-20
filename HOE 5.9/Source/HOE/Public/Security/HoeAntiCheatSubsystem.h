#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoeAntiCheatSubsystem.generated.h"

class AActor;
class ACharacter;
class APawn;
class FJsonObject;

/** Тип аномалии контура 1 (строковые имена — в jsonl/метриках, см. GetKindName). */
enum class EHoeAcKind : uint8
{
	Speed,          // средняя горизонтальная скорость выше порога (спидхак)
	Teleport,       // скачок позиции без легального телепорта
	Fly,            // устойчивый подъём без прыжка/импульса (флайхак)
	HarvestRate,    // удары по нодам чаще токен-бакета
	HarvestRange,   // удар по ноде дальше досягаемости оружия
	RpcRate,        // флуд серверных RPC (интеракт/UI/debug)
	InteractRange,  // интеракт с объектом вне досягаемости
	AimOrigin,      // клиентская точка прицела далеко от пешки
	EconRate,       // повтор экономической операции (ledger rate_limited)
	DebugRpc,       // debug-RPC плейтеста (info; при выключенном флаге — нарушение)
	Count
};

/** Что сервер сделал с аномалией. */
enum class EHoeAcAction : uint8
{
	Logged,     // только запись (Enforce выключен или мягкий сигнал)
	Corrected,  // позиция возвращена в последнюю валидную точку
	Rejected,   // RPC / удар / операция отклонены
	Clamped,    // параметр RPC заменён серверным значением
	Allowed     // разрешено, но помечено (debug-RPC при включённом флаге)
};

constexpr int32 HoeAcKindCount = static_cast<int32>(EHoeAcKind::Count);

/** Токен-бакет частоты (внутреннее состояние UHoeAntiCheatSubsystem). */
struct FHoeAcBucket
{
	float Tokens = -1.0f;
	double LastRefill = 0.0;
};

/** Сэмпл движения для окна скорости. */
struct FHoeAcMoveSample
{
	double Time = 0.0;
	double Dt = 0.0;
	float Horizontal = 0.0f;
	float Rise = 0.0f;
};

/** Состояние проверок одного игрока на сервере. */
struct FHoeAcPlayerTrack
{
	FString Name;
	bool bHasSample = false;
	FVector PrevLoc = FVector::ZeroVector;
	double PrevTime = 0.0;
	TWeakObjectPtr<const AActor> PrevBase;
	FVector PrevBaseLoc = FVector::ZeroVector;
	FVector LastGoodLoc = FVector::ZeroVector;
	bool bHasGood = false;
	double LastMovedTime = 0.0;
	double GraceUntil = 0.0;
	double LaunchUntil = 0.0;
	double LaunchHardUntil = 0.0;
	float LaunchSpeed = 0.0f;
	double BaseCarryUntil = 0.0;
	float BaseCarrySpeed = 0.0f;
	double SyntheticUntil = 0.0;
	int32 SpeedStrikes = 0;
	TArray<FHoeAcMoveSample> Window;
	FHoeAcBucket Harvest;
	FHoeAcBucket Interact;
	FHoeAcBucket Ui;
	FHoeAcBucket Debug;
	double LastLogTime[HoeAcKindCount] = {};
	int32 Suppressed[HoeAcKindCount] = {};
	int32 Counts[HoeAcKindCount] = {};
};

/** Канал токен-бакета серверных RPC игрока. */
enum class EHoeAcRpcChannel : uint8
{
	Interact,  // E-интеракт (кассы, станки, киоски, ноды)
	Ui,        // переключатели UI/курсоров, отчёты, сохранение
	Debug      // debug-RPC плейтеста
};

/**
 * Серверная валидация и анти-чит, контур 1 (Спринт 29 / F4.4, docs/16 §5; docs/05 §4 — «client = мнение»).
 *
 * Живёт только на авторитете (dedicated/listen/standalone), клиентам ничего не реплицирует.
 *  - Движение: сэмплер позиций игроков каждые SampleIntervalSeconds — скорость в окне SpeedWindowSeconds,
 *    телепорт (скачок за сэмпл), устойчивый подъём; движущаяся опора (поезд) вычитается, легальные телепорты
 *    (респавн) и импульсы (LaunchCharacter: рывок, толчок, крюк, отбойник) дают окно тишины.
 *    Коррекция при AntiCheat.Enforce: возврат в последнюю валидную точку (CMC разошлёт ClientAdjustPosition).
 *  - Добыча: токен-бакет и дистанция на игрока в AHoeResourceNode::OnWeaponHit.
 *  - RPC: токен-бакеты Interact/Ui/Debug + дистанция интеракта + санитизация клиентской точки прицела.
 *  - Экономика: отказы UHoeEconomyLedgerSubsystem::AdmitEconOp попадают сюда как econ_rate.
 *  - Телеметрия: Saved/AntiCheat/<session>.jsonl (hoe-anticheat/1) + секция "anticheat" в отчёте
 *    Saved/ShardTelemetry/<session>.json + поля anticheat_* в G3-метриках. Агрегатор: tools/anticheat/aggregate_anticheat.py.
 *  - Консоль: hoe.AC.Status, hoe.AC.Report, hoe.AC.Cheat <speed|teleport|harvest|rpc|aim|all> (синтетический чит, не Shipping).
 *  - Флаги (hoe.Flag.Set / -HoeFlag=): AntiCheat.Movement, .Harvest, .RpcRate, .AimOrigin, .Enforce, .DebugRpcs.
 */
UCLASS()
class HOE_API UHoeAntiCheatSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** Активная подсистема мира-авторитета или nullptr (клиент, выключено в ini). */
	static UHoeAntiCheatSubsystem* Get(const UObject* WorldContext);

	// --- Хуки геймплея (все статические, null-safe, на клиенте — no-op) ---

	/** Легальный телепорт пешки сервером (респавн, телепорт сценария): сброс базы сравнения + окно тишины. */
	static void NotifyLegalTeleport(APawn* Pawn, const TCHAR* Reason);
	/** Легальный импульс (AHoeCharacter::LaunchCharacter): окно повышенного порога, пока персонаж в воздухе. */
	static void NotifyLegalLaunch(APawn* Pawn, const FVector& LaunchVelocity, bool bXYOverride);
	/** Удар/интеракт по ресурсной ноде; false = удар не засчитывается. */
	static bool AdmitHarvest(APawn* Pawn, const AActor* Node);
	/** Частота серверного RPC игрока; false = RPC отклонён. */
	static bool AdmitRpc(APawn* Pawn, EHoeAcRpcChannel Channel, const TCHAR* RpcName);
	/** ServerInteract: частота + дистанция до цели; false = отклонён. */
	static bool AdmitInteract(APawn* Pawn, const AActor* Target);
	/** Debug-RPC плейтеста: флаг AntiCheat.DebugRpcs + частота; false = отклонён. */
	static bool AdmitDebugRpc(APawn* Pawn, const TCHAR* RpcName);
	/** Клиентская точка прицела: дальше AimOriginMaxOffsetCm от глаз пешки -> серверная точка глаз. */
	static FVector SanitizeAimOrigin(APawn* Pawn, const FVector& ClientOrigin, const TCHAR* RpcName);
	/** Отказ AdmitEconOp (ledger): запись econ_rate в телеметрию анти-чита. */
	static void ReportEconRateLimited(const AActor* WalletOwner, const TCHAR* Op, double SinceLastMs);

	// --- Отчёты ---

	/** Секция "anticheat" для отчёта шард-телеметрии. */
	void FillReport(FJsonObject& Out) const;
	/** Поля anticheat_* для G3-метрик (вне авторитета — нули). */
	static void FillMetrics(const UObject* WorldContext, FJsonObject& Out);
	FString BuildStatusReport() const;
	/** Записать сводную строку "summary" в jsonl немедленно. */
	void WriteSummaryLine(const TCHAR* Reason);
	/** Синтетический чит для проверки детекторов (не Shipping): speed|teleport|harvest|rpc|aim|all. */
	FString RunSyntheticCheat(const FString& Which);

	static const TCHAR* GetKindName(EHoeAcKind Kind);
	static const TCHAR* GetSeverityName(EHoeAcKind Kind, EHoeAcAction Action);
	static const TCHAR* GetActionName(EHoeAcAction Action);

	int32 GetHardViolations() const { return HardViolations; }
	/** Сессия анти-чита была открыта в этом мире (счётчики валидны и после Deinitialize). */
	bool HasSession() const { return !SessionId.IsEmpty(); }

private:
	void SampleMovement();
	void CheckCharacter(ACharacter* Char, FHoeAcPlayerTrack& Track, double Now);
	void ResetBaseline(FHoeAcPlayerTrack& Track, const FVector& Loc, double Now, const AActor* Base, const FVector& BaseLoc) const;
	void CorrectPosition(ACharacter* Char, FHoeAcPlayerTrack& Track, double Now, EHoeAcKind Kind);
	FHoeAcPlayerTrack& FindOrAddTrack(APawn* Pawn);
	bool ConsumeToken(FHoeAcBucket& Bucket, float PerSecond, float Burst) const;
	void RecordAnomaly(APawn* Pawn, FHoeAcPlayerTrack* Track, EHoeAcKind Kind, EHoeAcAction Action, double Value, double Limit, const FString& Note);
	void WriteLine(const TSharedRef<FJsonObject>& Line);
	TSharedRef<FJsonObject> MakeLine(const TCHAR* Type) const;
	void FillCounters(FJsonObject& Out) const;
	double NowSeconds() const;

	static bool IsChecked(const APawn* Pawn);
	static bool Flag(const TCHAR* Name, bool bDefault = true);

	bool bActive = false;
	FString SessionId;
	FString Role;
	FString MapName;
	FString StartedUtc;
	FString LogPath;
	double SessionStartReal = 0.0;
	double LastSummaryReal = 0.0;
	double PlayerSeconds = 0.0;
	int32 PeakPlayers = 0;

	TMap<TWeakObjectPtr<APawn>, FHoeAcPlayerTrack> Tracks;
	int32 KindTotals[HoeAcKindCount] = {};
	int32 HardViolations = 0;
	int32 SoftEvents = 0;
	int32 InfoEvents = 0;
	int32 SyntheticEvents = 0;
	int32 Corrections = 0;
	int32 Rejections = 0;
	int32 LinesWritten = 0;
	int32 LinesSuppressed = 0;

	FTimerHandle SampleTimer;
};
