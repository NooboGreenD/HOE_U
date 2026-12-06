#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "HoeShardSettings.generated.h"

/** Статическая зона шарда: полоса мира по оси X, обслуживаемая одним dedicated-процессом (Спринт 30, docs/16 §6). */
USTRUCT(BlueprintType)
struct HOE_API FHoeShardZoneDef
{
	GENERATED_BODY()

	/** Имя зоны (латиница/цифры/_/-): ключ реестра метасервера и аргумента `-HoeShardZone=`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shard")
	FName Name;

	/** Нижняя граница полосы (см, включительно). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shard")
	float MinX = -1000000.0f;

	/** Верхняя граница полосы (см, исключительно). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shard")
	float MaxX = 1000000.0f;

	/** Адрес, который зона объявляет метасерверу для ClientTravel (переопределяется `-HoeShardHost=`). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shard")
	FString Host = TEXT("127.0.0.1");

	/** UDP-порт процесса (переопределяется `-port=`). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shard")
	int32 Port = 7777;

	/** Точка входа для свежего логина, если PlayerStart карты лежит вне полосы зоны. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shard")
	FVector SpawnPoint = FVector::ZeroVector;
};

/**
 * Топология шарда, Спринт 30 / F4.5 (docs/16 §6, docs/05 §2–3, QUICKSTART_SHARD_TOPOLOGY).
 * Project Settings -> Game -> HOE Shard Topology; источник истины — [/Script/HOE.HoeShardSettings] в DefaultGame.ini.
 *
 * Режим включается только аргументом процесса `-HoeShardZone=<Name>` на dedicated/listen-сервере —
 * без него поведение игры (PIE, одиночный сервер) не меняется.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "HOE Shard Topology"))
class HOE_API UHoeShardSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UHoeShardSettings& Get() { return *GetDefault<UHoeShardSettings>(); }

	/** Базовый URL метасервера (`tools/metaserver`, `go run .`). Переопределяется `-HoeMetaServer=`. */
	UPROPERTY(EditAnywhere, Config, Category = "Metaserver")
	FString MetaServerUrl = TEXT("http://127.0.0.1:8080");

	/** Таймаут HTTP-запросов к метасерверу (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Metaserver", meta = (ClampMin = "0.5", ClampMax = "15.0"))
	float HttpTimeoutSeconds = 3.0f;

	/** Статические зоны (полосы по X, без перекрытий). */
	UPROPERTY(EditAnywhere, Config, Category = "Zones")
	TArray<FHoeShardZoneDef> Zones;

	/** Зона-владелец регионального снапшота экономики (аукцион, цеха, казна): только она пишет region_ashwood.json. */
	UPROPERTY(EditAnywhere, Config, Category = "Zones")
	FName RegionOwnerZone = TEXT("West");

	/** Гистерезис границы (см): handoff, только когда игрок ушёл за край полосы дальше этого — без «пинг-понга». */
	UPROPERTY(EditAnywhere, Config, Category = "Handoff", meta = (ClampMin = "0.0", ClampMax = "5000.0"))
	float HandoffHysteresisCm = 400.0f;

	/** Период проверки позиций игроков (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Handoff", meta = (ClampMin = "0.05", ClampMax = "5.0"))
	float PollIntervalSeconds = 0.25f;

	/** Пауза после прибытия, в течение которой игрок не уходит обратно (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Handoff", meta = (ClampMin = "0.0", ClampMax = "120.0"))
	float ArrivalGraceSeconds = 3.0f;

	/** Повтор после неудачной попытки handoff (граница «закрыта») (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Handoff", meta = (ClampMin = "0.5", ClampMax = "120.0"))
	float RetrySeconds = 5.0f;

	/** Отступ при откате игрока внутрь своей полосы, если соседняя зона недоступна (см). */
	UPROPERTY(EditAnywhere, Config, Category = "Handoff", meta = (ClampMin = "50.0", ClampMax = "2000.0"))
	float PushBackInsetCm = 150.0f;

	/** Heartbeat зоны в реестр метасервера (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Metaserver", meta = (ClampMin = "1.0", ClampMax = "60.0"))
	float HeartbeatSeconds = 5.0f;

	/** Отправка батча вклада кампании и потоков колёс (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Metaserver", meta = (ClampMin = "1.0", ClampMax = "120.0"))
	float ReportSeconds = 5.0f;

	/** Опрос общего прогресса кампании шарда (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Metaserver", meta = (ClampMin = "2.0", ClampMax = "300.0"))
	float CampaignPollSeconds = 10.0f;

	/** Порог реальных клиентских соединений на шард, после которого пора пересмотреть Iris (QUICKSTART_IRIS). */
	UPROPERTY(EditAnywhere, Config, Category = "Iris", meta = (ClampMin = "1", ClampMax = "1000"))
	int32 IrisReviewClientThreshold = 20;
};
