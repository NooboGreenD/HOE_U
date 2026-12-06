#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "HoeVwsCompartmentComponent.generated.h"

/** Архитектурный кит отделки личного купе резонатора на «Вечном Составе» (VWS — docs/04 §11, спринт 24 / F3.6). */
UENUM(BlueprintType)
enum class EHoeCompartmentStyle : uint8
{
	AshwoodTimber  UMETA(DisplayName = "1. Смолёный тёс бора (база)"),
	SynodBrass     UMETA(DisplayName = "2. Литая латунь Синода (-8% нагрева контура)"),
	BaronyStone    UMETA(DisplayName = "3. Каменное подворье Баронств (+15% регена стамины)"),
	CarverVeinSilk UMETA(DisplayName = "4. Жильный бархат Резчиков (+8% выплат контрактов)")
};

/**
 * Персональный контур личного купе «Вечного Состава» (VWS — Virtual Wagon Shards, docs/04 §11, спринт 24 / F3.6):
 * - кастомизируемая отделка купе средневек+пар-китами (4 стиля Оковья);
 * - защищённый вагонный рундук (латунь и живая жила на борту Состава — не теряются при Full-Loot смерти в «Шве»);
 * - 4-слотовая трофейная полка подвигов резонатора (+3% престижа выплат за каждый трофей, до +12%);
 * - бафф отдыха «Тепло купе Состава» (15 мин: полное исцеление, снятие дрожи поражения и +15% восстановления стамины).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeVwsCompartmentComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	static constexpr int32 StyleUnlockCostWheels = 20;
	static constexpr int32 TrophySlotCount = 4;

	UHoeVwsCompartmentComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Взаимодействие с койкой/рундуком/полкой купе (учитывает режим [H]: Выдача+Отдых vs Вклад+Отделка). */
	bool TryInteractCompartment(FString& OutMessage, FColor& OutToastColor);

	/** Разблокировать памятный трофей на полке купе (0..3, сервер). */
	void UnlockTrophy(int32 TrophyIndex, const TCHAR* ReasonNote);

	/** Проверить и автоматически подтянуть заслуженные трофеи I и II по прогрессу персонажа (сервер). */
	void SyncEarnedTrophiesFromCharacter();

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	EHoeCompartmentStyle GetCompartmentStyle() const { return CompartmentStyle; }

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	int32 GetUnlockedStylesMask() const { return UnlockedStylesMask; }

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	int32 GetTrophyMask() const { return TrophyMask; }

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	int32 GetUnlockedTrophyCount() const;

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	int32 GetStashBrass() const { return StashBrass; }

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	int32 GetStashVein() const { return StashVein; }

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	bool HasActiveRestBuff() const { return RestBuffRemainingSec > 0.0f; }

	UFUNCTION(BlueprintPure, Category = "HOE|VWS")
	float GetRestBuffRemainingSec() const { return RestBuffRemainingSec; }

	/** Множитель регена стамины от отдыха в купе и кита отделки. */
	float GetCompartmentStaminaRegenMult() const;

	/** Множитель нагрева Резонанс-инструментов от латунного кита Синода. */
	float GetCompartmentToolHeatMult() const;

	/** Множитель вознаграждения контрактов от трофейной полки и бархатного кита Резчиков. */
	float GetCompartmentContractRewardMult() const;

	static const TCHAR* GetStyleDisplayName(EHoeCompartmentStyle Style);
	static const TCHAR* GetTrophyTitle(int32 TrophyIndex);

	FString BuildHudSnippet() const;

	// --- Снапшоты Persistence (спринт 24, docs/05 §5) ---
	void RestoreSnapshot(
		EHoeCompartmentStyle InStyle,
		int32 InUnlockedStylesMask,
		int32 InTrophyMask,
		int32 InStashBrass,
		int32 InStashVein);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void TickRestBuffCountdown();

	UPROPERTY(Replicated)
	EHoeCompartmentStyle CompartmentStyle = EHoeCompartmentStyle::AshwoodTimber;

	UPROPERTY(Replicated)
	int32 UnlockedStylesMask = 1;

	UPROPERTY(Replicated)
	int32 TrophyMask = 0;

	UPROPERTY(Replicated)
	int32 StashBrass = 0;

	UPROPERTY(Replicated)
	int32 StashVein = 0;

	UPROPERTY(Replicated)
	float RestBuffRemainingSec = 0.0f;

	FTimerHandle RestTimerHandle;
};
