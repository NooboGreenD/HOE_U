#pragma once

#include "GameFramework/Actor.h"
#include "Economy/HoeEconomyTypes.h"
#include "HoeRegionEconomyManager.generated.h"

class APawn;
class UHoeSocialEconomyComponent;

/**
 * Провинциальный менеджер MMO-экономики региона «Пепельный бор» (спринт 13, эпик E7):
 * - региональный аукцион по станциям (docs/04 §9: лоты, налог Синода 10%, телеграфная выручка продавцу);
 * - ремесленные цеха с общим складом, казной и двухэтапной проверкой имени (docs/04 §10-11, §13);
 * - маршрутизация рельсовых посылок и депеш с реальным временем пути (docs/04 §11, docs/05 §3-4);
 * - идемпотентный транзакционный журнал [ECON TX #N] против дюпов (docs/05 §4, §8, §10).
 */
UCLASS()
class HOE_API AHoeRegionEconomyManager : public AActor
{
	GENERATED_BODY()

public:
	AHoeRegionEconomyManager();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Найти или создать синглтон менеджера экономики в мире (спавн только на сервере). */
	static AHoeRegionEconomyManager* GetOrSpawn(UWorld* World);
	static const AHoeRegionEconomyManager* Find(const UWorld* World);

	const TArray<FHoeAuctionLot>& GetAuctionLots() const { return AuctionLots; }
	const TArray<FHoeGuildRecord>& GetGuilds() const { return Guilds; }
	const FHoeGuildRecord* FindGuildById(int32 InGuildId) const;

	/** Двухэтапная валидация названия цеха (docs/04 §13: длина и фильтр модерации). */
	static bool ValidateGuildName(const FString& CandidateName, FString& OutReason);

	// --- Серверные транзакции регионального аукциона ---
	bool TryBuyOrReclaimLot(APawn* BuyerPawn, FString& OutMessage);
	bool TryListPlayerItem(APawn* SellerPawn, FString& OutMessage);

	// --- Серверные транзакции цеха (создание / общий склад / цеховая платформа VWS) ---
	bool TryFoundGuild(APawn* ActorPawn, const FString& CandidateName, FString& OutMessage);
	const FHoeGuildRecord* FindMemberGuild(const UHoeSocialEconomyComponent& Member) const;
	bool TryGuildDeposit(APawn* MemberPawn, FString& OutMessage);
	bool TryGuildWithdraw(APawn* MemberPawn, FString& OutMessage);
	bool TryUpgradeGuildPlatform(APawn* MemberPawn, FString& OutMessage);

	// --- Серверные транзакции почты-телеграфа ---
	bool TrySendRailParcel(APawn* SenderPawn, FString& OutMessage);
	bool TryClaimPlayerMail(APawn* RecipientPawn, FString& OutMessage);

	// --- Идемпотентные счётчики и анти-повтор RPC (Спринт 27 / F4.2, docs/16 §3) ---
	/** Новый TxId: монотонно и не ниже максимума, уже виденного журналом (защита от отката счётчика). */
	int32 AllocateTxId();
	/** Новый MailId: не ниже максимума MailId, виденного журналом (включая восстановленные ящики). */
	int32 AllocateMailId();
	/** Вход в экономическую операцию игрока: false — повтор RPC чаще EconOpMinIntervalSeconds. Вложенные вызовы проходят. */
	bool BeginEconOp(const UHoeSocialEconomyComponent* Econ, const TCHAR* Op, FString& OutMessage);
	void EndEconOp();

	/** Расчёт реального времени пути депеши/посылки с учётом Резонанс-погоды и положения Вечного Состава. */
	float ComputeTransitDelaySeconds(bool bRailParcel) const;

	/** Сформировать сводку витрины аукциона и склада цеха для экранной карточки (клавиша P). */
	FString BuildShowcaseSummaryFor(const UHoeSocialEconomyComponent* PlayerEcon) const;

	// --- Снапшоты Persistence провинции (спринт 16, docs/05 §5) ---
	void GetCountersSnapshot(int32& OutNextLotId, int32& OutNextGuildId, int32& OutNextMailId, int32& OutNextTxId) const;
	void RestoreRegionSnapshot(
		const TArray<FHoeAuctionLot>& InLots,
		const TArray<FHoeGuildRecord>& InGuilds,
		int32 InNextLotId,
		int32 InNextGuildId,
		int32 InNextMailId,
		int32 InNextTxId);

protected:
	virtual void BeginPlay() override;

private:
	void SeedStationSupplyLots();
	FHoeGuildRecord* FindMemberGuildMutable(const UHoeSocialEconomyComponent& Member);
	UHoeSocialEconomyComponent* FindPlayerByCallsign(const FString& TargetCallsign) const;
	UHoeSocialEconomyComponent* FindAnotherPlayer(const UHoeSocialEconomyComponent* SenderEcon) const;
	static FString ResolveItemDisplayName(FName ItemId);

	UPROPERTY(Replicated)
	TArray<FHoeAuctionLot> AuctionLots;

	UPROPERTY(Replicated)
	TArray<FHoeGuildRecord> Guilds;

	int32 NextLotId = 1;
	int32 NextGuildId = 1;
	int32 NextMailId = 1;
	int32 NextTransactionId = 1000;

	/** Глубина вложенности экономической операции. */
	int32 EconOpDepth = 0;
};
