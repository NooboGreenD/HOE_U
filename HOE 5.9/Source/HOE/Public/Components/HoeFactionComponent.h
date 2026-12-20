#pragma once

#include "Components/ActorComponent.h"
#include "HoeFactionComponent.generated.h"

/** Реплицируемая запись репутации одной фракции (сервер-авторитет). */
USTRUCT()
struct HOE_API FFactionRep
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly)
	FName FactionId = NAME_None;

	UPROPERTY(EditDefaultsOnly)
	int32 Rep = 0;
};

/**
 * Репутация фракций (спринт 10, docs/04 §3: 7 фракций × 25 ступеней;
 * в слайсе активны две — «Жестянщики» и «Латунный Синод»).
 * Репутация = доступ к контрактам, чертежам, лицензиям, зонам.
 * Изменение — только серверный AddRep; клиент читает реплицируемый массив.
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeFactionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeFactionComponent();

	/** Канон docs/02 §6.1–6.7: все 7 фракций мира «Звёздный Тлен». */
	static const FName TinkersFactionId;      // «Жестянщики» (§6.3)
	static const FName SynodFactionId;        // «Латунный Синод» (§6.2)
	static const FName EternalTrainFactionId; // «Вечный Состав» (§6.7)
	static const FName WheelEmpireFactionId;  // «Держава Колёс» (§6.1)
	static const FName CarversFactionId;      // «Резчики» (§6.4)
	static const FName FreeBaroniesFactionId; // «Вольные Баронства» (§6.5)
	static const FName EchoBrethrenFactionId; // «Эхо-братства» (§6.6)

	/** Сервер: изменить репутацию фракции (кламп −100..+100). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Factions")
	void AddRep(FName FactionId, int32 Delta);

	int32 GetRep(FName FactionId) const;

	/** Ступень 0..24 = ((Rep+100) * 25) / 200 (docs/11 §4.2: 25 ступеней = 5 глав × 5 ступеней). */
	int32 GetStepIndex(FName FactionId) const;

	/** Канонический ранг ступени 0..24 (5 глав × 5 ступеней; спринт 14, эпик E3). */
	static FText GetStepName(int32 StepIndex);

	static FText GetFactionDisplayName(FName FactionId);

	/** Строка репутации для локального Canvas-HUD конкретного игрока (изолирована по вьюпортам в PIE). */
	FString BuildHudSummaryLine() const;

	// --- Снапшоты Persistence (спринт 16, docs/05 §5) ---
	const TArray<FFactionRep>& GetFactionsSnapshot() const { return Factions; }
	void RestoreSnapshot(const TArray<FFactionRep>& InFactions);

protected:
	UPROPERTY(ReplicatedUsing = OnRep_Factions)
	TArray<FFactionRep> Factions;

	UFUNCTION()
	void OnRep_Factions();

private:
	void EnsureEntry(FName FactionId);
};
