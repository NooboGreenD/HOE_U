#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "HoeAntiCheatSettings.generated.h"

/**
 * Серверная валидация и анти-чит, контур 1 (Спринт 29 / F4.4, docs/16 §5, docs/05 §4).
 * Project Settings -> Game -> HOE AntiCheat; источник истины — [/Script/HOE.HoeAntiCheatSettings] в DefaultGame.ini.
 *
 * Пороги подобраны с запасом под сеть альфы (джиттер/пачки ServerMove), чтобы чистый плейтест давал 0 нарушений.
 * Рубильники без сборки — флаги фич UHoeSeasonSubsystem:
 *   AntiCheat.Movement · AntiCheat.Harvest · AntiCheat.RpcRate · AntiCheat.AimOrigin · AntiCheat.Enforce · AntiCheat.DebugRpcs
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "HOE AntiCheat"))
class HOE_API UHoeAntiCheatSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UHoeAntiCheatSettings& Get() { return *GetDefault<UHoeAntiCheatSettings>(); }

	/** Главный рубильник контура 1 (false = подсистема ничего не проверяет и не пишет). */
	UPROPERTY(EditAnywhere, Config, Category = "General")
	bool bEnabled = true;

	// --- Движение: скорость и телепорт ---

	/** Период сэмплера позиций игроков (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "0.05", ClampMax = "2.0"))
	float SampleIntervalSeconds = 0.25f;

	/** Окно усреднения скорости (сек): гасит пачки ServerMove после сетевых задержек. */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "0.5", ClampMax = "10.0"))
	float SpeedWindowSeconds = 2.0f;

	/** Максимальная легальная горизонтальная скорость пешком (см/с): спринт 600 (docs/04 §1). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "100.0"))
	float MaxGroundSpeedCm = 600.0f;

	/** Допуск к порогу скорости (множитель). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "1.0", ClampMax = "4.0"))
	float SpeedTolerance = 1.35f;

	/** Максимальная средняя скорость подъёма вне легального импульса (см/с): прыжок Z 420 + склоны. */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "100.0"))
	float MaxRiseSpeedCm = 900.0f;

	/** Скачок за один сэмпл, считающийся телепортом (см), если он же больше «порог скорости × (dt + простой)». */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "200.0"))
	float TeleportDistanceCm = 1500.0f;

	/** Сколько секунд «простоя» засчитываются как сетевой лаг перед скачком (см. TeleportDistanceCm). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "0.0", ClampMax = "10.0"))
	float LagCreditSeconds = 1.0f;

	/** Подряд идущих нарушений скорости до коррекции позиции (при AntiCheat.Enforce). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "1", ClampMax = "50"))
	int32 SpeedStrikesToCorrect = 3;

	/** Окно тишины после легального телепорта/респавна (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "0.0", ClampMax = "10.0"))
	float TeleportGraceSeconds = 1.0f;

	/** Окно после LaunchCharacter (рывок, толчок, крюк, отбойник поезда) — продлевается, пока персонаж в воздухе (сек). */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "0.0", ClampMax = "10.0"))
	float LaunchGraceSeconds = 1.5f;

	/** После схода с движущейся опоры (поезд) её скорость ещё столько секунд прибавляется к порогу. */
	UPROPERTY(EditAnywhere, Config, Category = "Movement", meta = (ClampMin = "0.0", ClampMax = "10.0"))
	float BaseCarrySeconds = 2.0f;

	// --- Добыча ---

	/** Токен-бакет добычи на игрока: устойчивый темп (ударов по ноде в секунду). */
	UPROPERTY(EditAnywhere, Config, Category = "Harvest", meta = (ClampMin = "0.1"))
	float HarvestPerSecond = 3.0f;

	/** Токен-бакет добычи: вместимость пачки. */
	UPROPERTY(EditAnywhere, Config, Category = "Harvest", meta = (ClampMin = "1.0"))
	float HarvestBurst = 6.0f;

	/** Предельная дистанция «игрок -> нода» для засчитанного удара (см): штуцер 45 м + запас. */
	UPROPERTY(EditAnywhere, Config, Category = "Harvest", meta = (ClampMin = "100.0"))
	float HarvestMaxDistanceCm = 5200.0f;

	// --- Частота серверных RPC ---

	/** E-интеракт (кассы, станки, киоски, ноды): темп и пачка. */
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "0.1"))
	float InteractPerSecond = 6.0f;
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "1.0"))
	float InteractBurst = 10.0f;

	/** Предельная дистанция «игрок -> интерактив» на сервере (см): клиентский поиск 300 + лаг. */
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "100.0"))
	float InteractMaxDistanceCm = 500.0f;

	/** Переключатели UI/курсоров (H, P, I, Z/R, ;, ., /, Enter): темп и пачка. */
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "0.1"))
	float UiPerSecond = 8.0f;
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "1.0"))
	float UiBurst = 12.0f;

	/** Debug-RPC плейтеста (C, X, спавны 1-9, U, J, O, L, «,», [, \, Insert, 0, BackSpace): темп и пачка. */
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "0.1"))
	float DebugPerSecond = 3.0f;
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "1.0"))
	float DebugBurst = 6.0f;

	/** Предельное смещение клиентской точки прицела от глаз пешки (см): камера 220 + плечо + лаг. */
	UPROPERTY(EditAnywhere, Config, Category = "RPC", meta = (ClampMin = "100.0"))
	float AimOriginMaxOffsetCm = 650.0f;

	// --- Телеметрия ---

	/** Не чаще одной строки jsonl на (игрок, тип аномалии) за столько секунд; остальное — счётчик suppressed. */
	UPROPERTY(EditAnywhere, Config, Category = "Telemetry", meta = (ClampMin = "0.0", ClampMax = "60.0"))
	float LogThrottleSeconds = 1.0f;
};
