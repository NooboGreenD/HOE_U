#pragma once

#include "CoreMinimal.h"
#include "HoeContractLibrary.generated.h"

class AActor;
class UHoeInventoryComponent;

/** Тип контракта кассы и ведомостей «Пепельного бора» (docs/04 §3, docs/11 §4.1, эпик E3). */
UENUM(BlueprintType)
enum class EHoeContractType : uint8
{
	Collect UMETA(DisplayName = "Сбор и поставка"),
	Kill    UMETA(DisplayName = "Зачистка и дозор"),
	Explore UMETA(DisplayName = "Разведка вех (Чутьё)")
};

/**
 * Описание одного контракта «Пепельного бора» (эпик E3: 30 контрактов в UHoeContractCatalogAsset + слухи таверны).
 * Поддерживает три рабочих контура:
 * - Collect: сдача сырья (BrassScrap / VeinLiving) и/или ремесленного изделия (RequireItemId);
 * - Kill: серверный отстрел/упокоение целей по архетипу врага (или через мир: обрыв/бочка/пар);
 * - Explore: диегетический промер межевых вех бора («Чутьё металла» без маркеров на стене).
 */
USTRUCT(BlueprintType)
struct HOE_API FHoeContractDef
{
	GENERATED_BODY()

	FHoeContractDef() = default;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts")
	FString Id;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts")
	FText Title;

	/** Ремесленная сводка заказа без маркеров на стене (docs/11 §4.1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts")
	FString Briefing;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts")
	EHoeContractType Type = EHoeContractType::Collect;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts")
	FName FactionId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts", meta = (ClampMin = "0"))
	int32 RepGain = 4;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts", meta = (ClampMin = "0"))
	int32 RewardBrass = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts", meta = (ClampMin = "0"))
	int32 RewardVein = 0;

	/** Денежная выплата в монетах Державы («колёсы», docs/04 §9). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts", meta = (ClampMin = "0"))
	int32 RewardWheels = 30;

	// --- Условия Collect ---
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Collect", meta = (ClampMin = "0"))
	int32 RequireBrass = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Collect", meta = (ClampMin = "0"))
	int32 RequireVein = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Collect")
	FName RequireItemId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Collect", meta = (ClampMin = "0"))
	int32 RequireItemCount = 0;

	// --- Условия Kill ---
	/** NAME_None = любая враждебная цель; иначе "Walker", "Pressurer" или "Shieldbearer". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Kill")
	FName TargetEnemyTag = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Kill", meta = (ClampMin = "0"))
	int32 KillCount = 0;

	// --- Условия Explore ---
	/** NAME_None = любая межевая веха; иначе "ShardWoods", "PitchKiln" или "ShrineLake". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Explore")
	FName TargetLandmarkTag = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Contracts|Explore", meta = (ClampMin = "0"))
	int32 ExploreCount = 0;

	static FHoeContractDef MakeCollectRaw(
		const TCHAR* InId,
		const TCHAR* InTitle,
		FName InFactionId,
		int32 InRequireBrass,
		int32 InRequireVein,
		int32 InRewardWheels,
		int32 InRepGain,
		int32 InRewardBrass,
		int32 InRewardVein,
		const TCHAR* InBriefing);

	static FHoeContractDef MakeCollectItem(
		const TCHAR* InId,
		const TCHAR* InTitle,
		FName InFactionId,
		FName InRequireItemId,
		int32 InRequireItemCount,
		int32 InRewardWheels,
		int32 InRepGain,
		int32 InRewardBrass,
		int32 InRewardVein,
		const TCHAR* InBriefing);

	static FHoeContractDef MakeKill(
		const TCHAR* InId,
		const TCHAR* InTitle,
		FName InFactionId,
		FName InTargetEnemyTag,
		int32 InKillCount,
		int32 InRewardWheels,
		int32 InRepGain,
		int32 InRewardBrass,
		int32 InRewardVein,
		const TCHAR* InBriefing);

	static FHoeContractDef MakeExplore(
		const TCHAR* InId,
		const TCHAR* InTitle,
		FName InFactionId,
		FName InLandmarkTag,
		int32 InExploreCount,
		int32 InRewardWheels,
		int32 InRepGain,
		int32 InRewardBrass,
		int32 InRewardVein,
		const TCHAR* InBriefing);
};

/**
 * Единый реестр контрактов «Пепельного бора» (спринт 14, эпик E3):
 * - читает UHoeContractCatalogAsset из UHoeCombatSettings, если подключён;
 * - иначе отдаёт встроенный канонический каталог из 30 контрактов (10 Collect + 10 Kill + 10 Explore);
 * - принимает процедурные слуховые контракты из вагона-таверны (AHoeTavernCounter).
 */
struct HOE_API FHoeContractLibrary
{
	/** Полный список доступных контрактов (каталог 30 шт. + открытые слухи таверны). */
	static TArray<FHoeContractDef> GetAvailableContracts();

	/** Базовый каталог без динамических слухов (30 контрактов или DataAsset). */
	static const TArray<FHoeContractDef>& GetBaseCatalog();

	/** Заполнить массив эталонными 30 контрактами «Пепельного бора». */
	static void BuildDefaultCatalog(TArray<FHoeContractDef>& OutContracts);

	/** Найти контракт по строковому Id (включая открытые слухи таверны). */
	static bool FindById(const FString& ContractId, FHoeContractDef& OutContract, int32* OutZeroBasedIndex = nullptr);

	/** Зарегистрировать процедурный контракт из слуха таверны (возвращает true, если добавлен впервые). */
	static bool RegisterRumorContract(const FHoeContractDef& NewContract);

	static const TCHAR* GetTypeLabel(EHoeContractType Type);
	static FString GetEnemyTagLabel(FName EnemyTag);
	static FString GetLandmarkTagLabel(FName LandmarkTag);

	/** Сформировать читаемое описание условия контракта (с учётом прогресса или сумки). */
	static FString FormatRequirement(const FHoeContractDef& Contract, int32 CurrentProgress, const UHoeInventoryComponent* Inventory = nullptr);

	/** Сформировать короткую строку выплаты по контракту. */
	static FString FormatReward(const FHoeContractDef& Contract);

	/** Проверить, подходит ли убитый враг под фильтр Kill-контракта. */
	static bool MatchesEnemyTarget(const AActor* DeadEnemy, FName TargetEnemyTag);

	/** Готов ли контракт к сдаче на кассе прямо сейчас. */
	static bool IsReadyToTurnIn(const FHoeContractDef& Contract, int32 CurrentProgress, const UHoeInventoryComponent* Inventory);
};
