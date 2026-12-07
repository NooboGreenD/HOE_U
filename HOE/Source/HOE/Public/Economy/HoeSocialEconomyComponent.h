#pragma once

#include "Components/ActorComponent.h"
#include "Economy/HoeEconomyTypes.h"
#include "HoeSocialEconomyComponent.generated.h"

class AActor;
class UHoeFactionComponent;
class UHoeInventoryComponent;

/**
 * Персональный контур MMO-экономики и социальности игрока (спринт 13, эпик E7):
 * - кошелёк монет Державы («колёсы», docs/04 §9);
 * - членство в ремесленном цехе (docs/04 §10-11);
 * - входящий ящик «Почты-телеграфа» с реальным временем пути по рельсам (docs/04 §11, docs/05 §3);
 * - выбранный режим операции киосков (H) и курсор витрины аукциона/склада (P).
 * Все изменения строго сервер-авторитетны.
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeSocialEconomyComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeSocialEconomyComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	int32 GetWheels() const { return Wheels; }

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	const FString& GetCallsign() const { return Callsign; }

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	int32 GetGuildId() const { return GuildId; }

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	const FString& GetGuildName() const { return GuildName; }

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	EHoeEconomyOpMode GetOpMode() const { return OpMode; }

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	int32 GetSelectedIndex() const { return SelectedIndex; }

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	int32 GetReadyMailCount() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	int32 GetInTransitMailCount() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	float GetMinRemainingTransitSeconds() const;

	/** Сумма колёс во входящей почте (bDeliveredOnly — только прибывшие); аудит журнала экономики, Спринт 27. */
	int32 GetPendingMailWheels(bool bDeliveredOnly = false) const;

	static const TCHAR* GetOpModeLabel(EHoeEconomyOpMode Mode);

	// --- Серверные транзакционные операции ---
	void AddWheels(int32 Amount, const TCHAR* Reason);
	bool TrySpendWheels(int32 Amount, const TCHAR* Reason);
	void SetGuildMembership(int32 InGuildId, const FString& InGuildName);
	void ToggleOpMode();
	void SetSelectedIndex(int32 NewIndex);

	/** Поставить входящую телеграмму или рельсовую посылку в доставку (сервер). */
	void EnqueueIncomingMail(const FHoeMailMessage& Mail);

	/** Забрать все прибывшие отправления со стойки телеграфа (сервер). */
	int32 ClaimReadyMail(UHoeInventoryComponent* Inventory, int32& OutClaimedWheels, int32& OutClaimedItems, FString& OutSummary);

	/** Выбрать предмет/сырьё из сумки игрока для выставления на торги / вклада в цех / посылки (без вживлённых имплантов). */
	bool PickContributableItem(
		const UHoeInventoryComponent* Inventory,
		FName& OutItemId,
		int32& OutCount,
		FString& OutDisplayName,
		int32& OutSuggestedPriceWheels) const;

	// --- Контур контрактов «Пепельного бора» (спринт 14, эпик E3: 30 контрактов Collect / Kill / Explore) ---
	void CycleContractCursor();

	/** Поставить выбор кассы на контракт с этим кодом (сервер). */
	void SelectContract(FName ContractId);

	/** Какую вещь отдаёт игрок в текущем действии окна (сервер). NAME_None: выбрать как раньше. */
	void SetContributeItem(FName ItemId) { ContributeItemId = ItemId; }
	void InteractWithContractBoard(UHoeInventoryComponent* Inventory, UHoeFactionComponent* Factions);
	bool NotifyEnemyKilled(const AActor* DeadEnemy);
	bool NotifyLandmarkSurveyed(FName LandmarkTag, bool bUniversalFieldBeacon, const FString& LandmarkTitle);
	bool IsActiveContractReady(const UHoeInventoryComponent* Inventory) const;
	FString BuildContractHudLine(const UHoeInventoryComponent* Inventory) const;

	// --- Идентификация слота и снапшоты Persistence (спринт 16, docs/05 §5) ---
	void EnsureWorldCallsignAssigned();
	FString GetSlotSlug() const;
	/**
	 * Спринт 30 / F4.5: стабильный слот persistence между процессами шарда (`Player_<HoePlayerId>`).
	 * Позывной «Резонатор #N» остаётся локальным для мира; слот файла/метасервера берётся отсюда, если задан.
	 */
	void SetPersistentSlotOverride(const FString& InSlotSlug) { PersistentSlotOverride = InSlotSlug; }
	bool HasPersistentSlotOverride() const { return !PersistentSlotOverride.IsEmpty(); }
	const TArray<FHoeMailMessage>& GetInboxSnapshot() const { return Inbox; }
	const FString& GetActiveContractId() const { return ActiveContractId; }
	int32 GetActiveContractProgress() const { return ActiveContractProgress; }
	int32 GetCompletedContractsTotal() const { return CompletedContractsTotal; }
	int32 GetSelectedContractCursor() const { return SelectedContractCursor; }
	void RestoreSnapshot(
		int32 InWheels,
		int32 InGuildId,
		const FString& InGuildName,
		const FString& InActiveContractId,
		int32 InActiveContractProgress,
		int32 InCompletedTotal,
		int32 InContractCursor,
		const TArray<FHoeMailMessage>& InInbox);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void TickMailTransit();
	void StartTransitTimerIfNeeded();

	UFUNCTION()
	void OnRep_Wheels();

	UFUNCTION()
	void OnRep_Guild();

	UFUNCTION()
	void OnRep_Inbox();

	UPROPERTY(Replicated)
	FString Callsign;

	/** Серверный слот persistence (Спринт 30), не реплицируется. */
	FString PersistentSlotOverride;

	UPROPERTY(ReplicatedUsing = OnRep_Wheels)
	int32 Wheels = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Guild)
	int32 GuildId = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Guild)
	FString GuildName;

	UPROPERTY(Replicated)
	EHoeEconomyOpMode OpMode = EHoeEconomyOpMode::Acquire;

	UPROPERTY(Replicated)
	int32 SelectedIndex = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Inbox)
	TArray<FHoeMailMessage> Inbox;

	UPROPERTY(Replicated)
	int32 SelectedContractCursor = 0;

	UPROPERTY(Replicated)
	FString ActiveContractId;

	UPROPERTY(Replicated)
	int32 ActiveContractProgress = 0;

	UPROPERTY(Replicated)
	int32 CompletedContractsTotal = 0;

	FName ContributeItemId;
	int32 LastNotifiedDeliveredCount = 0;
	FTimerHandle MailTransitTimerHandle;
};
