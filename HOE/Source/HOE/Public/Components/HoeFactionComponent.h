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

	/** Канон docs/02 §6/§6.2/§6.7: идентификаторы фракций слайса и хаба. */
	static const FName TinkersFactionId;      // «Жестянщики»
	static const FName SynodFactionId;        // «Латунный Синод»
	static const FName EternalTrainFactionId; // «Вечный Состав» (дорожная артель хаба)

	/** Сервер: изменить репутацию фракции (кламп −100..+100). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Factions")
	void AddRep(FName FactionId, int32 Delta);

	int32 GetRep(FName FactionId) const;

	/** Ступень 0..24 = ((Rep+100) * 25) / 200. */
	int32 GetStepIndex(FName FactionId) const;

	/** Плейсхолдер-ранги ступеней (сводится с docs/04 в эпике контрактов). */
	static FText GetStepName(int32 StepIndex);

	static FText GetFactionDisplayName(FName FactionId);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	UPROPERTY(ReplicatedUsing = OnRep_Factions)
	TArray<FFactionRep> Factions;

	UFUNCTION()
	void OnRep_Factions();

private:
	void EnsureEntry(FName FactionId);
	void DrawDebugHud() const;
};
