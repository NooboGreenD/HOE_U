#pragma once

#include "GameFramework/Actor.h"

// NB: сигнатура HTTP-коллбэка использует FHttpRequestPtr/FHttpResponsePtr —
// это typedef'ы из модуля HTTP, декларация метода требует этих заголовков.
// (Инклуды строго ДО .generated.h — UHT требует его последним.)
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"

#include "HoeWeatherDirector.generated.h"

/** Состояние зоны Резонанса (docs/02 §73 — «сердцебиение мира»). */
UENUM(BlueprintType)
enum class EHoeResonanceState : uint8
{
	Calm,     /**< Покой */
	Alarm,    /**< Тревога */
	Manifest  /**< Явь */
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FHoeOnResonanceChanged, EHoeResonanceState, NewState);

/**
 * Резонанс-погода прототипа (спринт 6, docs/07 §4): переключение состояний
 * зоны без рестарта. Сервер-авторитет: логика и эффекты — на сервере,
 * клиентам состояние реплицируется (OnRep).
 *
 * Источник состояния (docs/02 §73: цикл Мельницы, действия игроков, триггеры):
 * - авто-цикл (по умолчанию): Покой 20 с -> Тревога 15 с -> Явь 10 с;
 * - метасервер-мок (MetaServerUrl): HTTP-опрос 1 Гц, RTT логируется (цель гейта < 200 мс);
 * - ручная клавиша 0 (RPC на сервер).
 *
 * Эффекты прототипа: Тревога — спавн +1 Walker каждому игроку (спавн-таблица
 * серого бокса); Явь — «зона просыпается»: открытие всех пар-шлюзов через
 * реестр интерактивов. Спавн-таблицы полные и Niagara-визуалы — следующий шаг.
 */
UCLASS()
class HOE_API AHoeWeatherDirector : public AActor
{
	GENERATED_BODY()

public:
	AHoeWeatherDirector();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Weather")
	FHoeOnResonanceChanged OnResonanceChanged;

	UFUNCTION(BlueprintPure, Category = "HOE|Weather")
	EHoeResonanceState GetState() const { return CurrentState; }

	/** Русское имя состояния (HUD/логи). */
	static const TCHAR* GetStateName(EHoeResonanceState State);

	/** Переход к следующему состоянию по кругу (сервер). */
	void AdvanceState();

protected:
	virtual void BeginPlay() override;

private:
	// --- Сеть ---
	UFUNCTION(Server, Reliable)
	void ServerAdvanceState();

	UFUNCTION()
	void OnRep_State();

	// --- Логика (сервер) ---
	void SetState(EHoeResonanceState NewState);
	void ApplyState();
	void ScheduleCycleTimer();
	void ApplyServerEffects();

	// --- Метасервер (docs/07 §4) ---
	void PollMetaServer();
	void OnMetaServerResponse(FHttpRequestPtr Request, FHttpResponsePtr Response, bool bWasSuccessful);

	UPROPERTY(ReplicatedUsing = OnRep_State)
	EHoeResonanceState CurrentState = EHoeResonanceState::Calm;

	FTimerHandle CycleTimerHandle;
	FTimerHandle PollTimerHandle;
	double PollStartRealTime = 0.0;
};
