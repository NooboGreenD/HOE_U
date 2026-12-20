#pragma once

#include "CoreMinimal.h"
#include "LiveOps/HoeSeasonTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "Zone/HoeShardSettings.h"
#include "HoeShardSubsystem.generated.h"

class AController;
class AHoeCharacter;
class APawn;
class APlayerController;
class FJsonObject;

/** Серверный трек игрока в топологии шарда. */
struct FHoeShardPlayerTrack
{
	/** Стабильный ID игрока между процессами (`?HoePlayerId=` в URL, иначе слот Resonator_N). */
	FString PlayerId;
	/** Токен входящего handoff из URL (`?HoeHandoff=`), до claim. */
	FString PendingToken;
	TWeakObjectPtr<APawn> Pawn;
	double ArrivedAt = 0.0;
	double LastAttemptAt = -1000.0;
	bool bPawnReadyHandled = false;
	/** Снапшот ушёл в метасервер, ждём ClientTravel: позиция заморожена, EndPlay-сейв подавлен. */
	bool bHandoffOut = false;
	/** Ждём ответа claim от метасервера. */
	bool bClaimInFlight = false;
};

/**
 * Топология шарда, Спринт 30 / F4.5 (docs/16 §6, docs/05 §2–3): статическое зонирование 2+ dedicated-процессов
 * по полосам оси X и межпроцессный handoff игрока через метасервер (`tools/metaserver`).
 *
 * Поток handoff: игрок ушёл за край своей полосы (+гистерезис) -> снапшот `hoe_character_v1` + точка прибытия
 * -> POST /handoff/begin -> одноразовый токен + адрес соседа -> ClientTravel("host:port?HoeHandoff=..&HoePlayerId=..")
 * -> сосед в InitNewPlayer/RestartPlayer делает POST /handoff/claim -> применяет снапшот, ставит на точку прибытия.
 * Сосед недоступен или метасервер молчит -> «граница закрыта»: игрок откатывается внутрь своей полосы.
 *
 * Вне режима (`-HoeShardZone=` не задан, PIE, клиент) подсистема пассивна, все статические хуки — no-op.
 */
UCLASS()
class HOE_API UHoeShardSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	static UHoeShardSubsystem* Get(const UObject* WorldContext);

	/** Режим топологии активен в этом мире (сервер с `-HoeShardZone=`, зона найдена в UHoeShardSettings::Zones). */
	static bool IsTopologyActive(const UObject* WorldContext);
	/** Эта зона пишет региональный снапшот (true вне режима топологии). */
	static bool IsRegionAuthority(const UObject* WorldContext);
	/** Пешка ушла в другой процесс: её EndPlay-сейв подавляется (снапшот уже отдан в handoff). */
	static bool ShouldSuppressEndPlaySave(const APawn* Pawn);

	/** Хук LiveOps: вклад в кампанию сезона суммируется и уходит в метасервер батчем. */
	static void ReportCampaignContribution(UWorld* World, EHoeCampaignRoleTrack Track, int32 Points);
	/** Хук журнала колёс: поток (faucet/sink/transfer/refund/debug) суммируется и уходит в метасервер батчем. */
	static void ReportWheelFlow(UWorld* World, const TCHAR* FlowName, int32 Delta);

	// --- Хуки AHoeGameMode ---
	void OnPlayerLogin(APlayerController* PC, const FString& Options);
	void OnPlayerPawnReady(APlayerController* PC);
	void OnPlayerLogout(AController* Exiting);

	// --- Диагностика (hoe.Shard.*) ---
	FString BuildStatusReport() const;
	/** Перебросить игрока(ов) за границу соседней зоны (тест handoff без ручной беготни). -1 = все. */
	int32 DebugPushAcrossBorder(int32 PlayerIndex);

	bool IsActive() const { return bActive; }
	FName GetLocalZoneName() const { return LocalZone.Name; }

private:
	const FHoeShardZoneDef* FindZoneForX(float X) const;
	const FHoeShardZoneDef* FindNeighbourZone(float DirectionSign) const;
	FString MakeUrl(const TCHAR* Path) const;
	void PostJson(const TCHAR* Path, const TSharedRef<FJsonObject>& Body, TFunction<void(int32, TSharedPtr<FJsonObject>)> OnDone) const;
	void PostRaw(const TCHAR* Path, const FString& Body, TFunction<void(int32, TSharedPtr<FJsonObject>)> OnDone) const;
	void GetJson(const TCHAR* Path, TFunction<void(int32, TSharedPtr<FJsonObject>)> OnDone) const;

	void Heartbeat();
	void PollPlayers();
	void FlushReport();
	void PollCampaign();
	void PingPongTick();

	void BeginHandoff(APlayerController* PC, FHoeShardPlayerTrack& Track, const FHoeShardZoneDef& Target);
	void AbortHandoff(APlayerController* PC, const FString& Why);
	void ClaimHandoff(APlayerController* PC, AHoeCharacter* Character);
	void FinishArrival(APlayerController* PC, AHoeCharacter* Character, const TSharedPtr<FJsonObject>& Snapshot, const TSharedPtr<FJsonObject>& Arrival, int32 LatencyMs);
	void LoadFromDisk(AHoeCharacter* Character, const TCHAR* Why);
	void FreezePawn(APawn* Pawn, bool bFreeze) const;
	void PushInsideOwnZone(APawn* Pawn) const;
	void Toast(APawn* Pawn, int32 Key, const FColor& Color, const FString& Message) const;
	int32 CountPlayers() const;
	FHoeShardPlayerTrack* FindTrack(const APlayerController* PC);

	static FString SanitizeId(const FString& In);
	static const TCHAR* TrackKey(EHoeCampaignRoleTrack Track);

	bool bActive = false;
	FHoeShardZoneDef LocalZone;
	FString AdvertiseHost;
	int32 AdvertisePort = 7777;
	FString MetaServerUrl;
	FString InstanceId;
	float PingPongSeconds = 0.0f;

	TMap<TWeakObjectPtr<APlayerController>, FHoeShardPlayerTrack> Players;
	TArray<TWeakObjectPtr<const APawn>> HandedOffPawns;

	// Батч отчётов в метасервер (идемпотентно по seq: ретрай того же тела не удваивает вклад).
	TMap<FString, int64> PendingCampaign;
	TMap<FString, int64> PendingWheels;
	FString InFlightReportBody;
	int64 ReportSeq = 0;
	bool bReportInFlight = false;

	// Счётчики процесса (hoe.Shard.Status, лог раз в минуту).
	int32 HandoffsOut = 0;
	int32 HandoffsIn = 0;
	int32 HandoffsAborted = 0;
	int32 ClaimsFailed = 0;
	int32 ArrivalLatencySumMs = 0;
	int32 PeakPlayers = 0;
	bool bIrisReviewLogged = false;
	bool bMetaServerOnline = false;
	int64 ShardCampaignTotal = 0;
	FString ShardCampaignByZone;

	FTimerHandle PollTimer;
	FTimerHandle HeartbeatTimer;
	FTimerHandle ReportTimer;
	FTimerHandle CampaignTimer;
	FTimerHandle PingPongTimer;
};
