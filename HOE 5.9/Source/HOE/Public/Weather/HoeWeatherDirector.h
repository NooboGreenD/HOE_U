#pragma once

#include "GameFramework/Actor.h"

// NB: сигнатура HTTP-коллбэка использует FHttpRequestPtr/FHttpResponsePtr —
// это typedef'ы из модуля HTTP, декларация метода требует этих заголовков.
// (Инклуды строго ДО .generated.h — UHT требует его последним.)
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Weather/HoeManifestationSite.h"

#include "HoeWeatherDirector.generated.h"

class APawn;
class UWorld;

/** Состояние зоны Резонанса (docs/02 §73, docs/04 §8 — «сердцебиение мира»). */
UENUM(BlueprintType)
enum class EHoeResonanceState : uint8
{
	Calm,     /**< Покой */
	Alarm,    /**< Тревога */
	Manifest  /**< Явь */
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FHoeOnResonanceChanged, EHoeResonanceState, NewState);

/**
 * Директор Резонанс-погоды и публичных «Явлений» (спринты 6, 14 — эпик E6; docs/04 §8, docs/07 §3).
 * Состояние идёт по часам мира AHoeWorldClock, вызванное вручную держится 10-20 минут:
 * - Покой: штатная гравитация (1.0), добыча нод ×1;
 * - Тревога: подкрепления с точек AHoeEnemySpawnPoint, повышенная отдача живой жилы (×1.5), нагрузка на швы при Тлене ≥25;
 * - Явь: открытие пар-шлюзов, аномальная гравитация Наследия, богатая добыча нод ×3 и запуск одного из 6 публичных «Явлений».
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

	/** Состояние в точке: у горящего огня-молельни (AHoeEmberPillar) держится Покой. */
	UFUNCTION(BlueprintPure, Category = "HOE|Weather")
	EHoeResonanceState GetStateAt(const FVector& Location) const;

	UFUNCTION(BlueprintPure, Category = "HOE|Weather")
	EHoeManifestationType GetActiveManifestation() const { return ActiveManifestation; }

	/** Русское имя состояния (HUD/логи). */
	static const TCHAR* GetStateName(EHoeResonanceState State);

	/** Синхронизация гравитации персонажей (Покой 1.0 / Явь 0.68 / купол Осколка 0.45) на сервере и клиентах. */
	static void RefreshCharacterGravity(UWorld* World);

	/** Переход к следующему состоянию по кругу (сервер). */
	void AdvanceState();

	/** Принудительно установить состояние Резонанса (сервер). */
	void ForceSetState(EHoeResonanceState NewState);

	/**
	 * Развернуть следующее из 6 публичных «Явлений» на точке карты (авто при Яви или по клавише O).
	 * PreferredAnchorPawn — вызвавший игрок: на карте без точек очаг встаёт перед ним, без него пропускается.
	 */
	AHoeManifestationSite* SpawnNextManifestation(APawn* PreferredAnchorPawn = nullptr, bool bForceReplaceExisting = false);

	void NotifyManifestationEnded(AHoeManifestationSite* EndedSite);

protected:
	virtual void BeginPlay() override;

private:
	// --- Сеть ---
	UFUNCTION(Server, Reliable)
	void ServerAdvanceState();

	UFUNCTION()
	void OnRep_State();

	UFUNCTION()
	void OnRep_ActiveManifestation();

	// --- Логика (сервер) ---
	void SetState(EHoeResonanceState NewState);
	void ApplyState();
	/** Раз в секунду: вернуть состояние по часам мира, когда вызванное вручную закончилось. */
	void FollowSchedule();
	/** Текущее состояние вызвано не расписанием: держать его положенное время. */
	void HoldState();
	void ApplyServerEffects();

	// --- Метасервер (docs/07 §4) ---
	void PollMetaServer();
	void OnMetaServerResponse(FHttpRequestPtr Request, FHttpResponsePtr Response, bool bWasSuccessful);

	UPROPERTY(ReplicatedUsing = OnRep_State)
	EHoeResonanceState CurrentState = EHoeResonanceState::Calm;

	UPROPERTY(ReplicatedUsing = OnRep_ActiveManifestation)
	EHoeManifestationType ActiveManifestation = EHoeManifestationType::None;

	TWeakObjectPtr<AHoeManifestationSite> ActiveSite;
	int32 NextManifestationIndex = 0;

	FTimerHandle ScheduleTimerHandle;
	double HoldUntil = 0.0;
	FTimerHandle PollTimerHandle;
	FTimerHandle GravityTimerHandle;
	double PollStartRealTime = 0.0;
};
