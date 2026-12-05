#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeContractBoard.generated.h"

class UStaticMeshComponent;

/** Тип контракта (спринт 10: активны Collect; Kill/Explore — эпики слайса). */
UENUM(BlueprintType)
enum class EHoeContractType : uint8
{
	Collect,
	Kill,
	Explore
};

/** Описание контракта (данные в defaults; миграция в DA — эпик слайса). */
USTRUCT(BlueprintType)
struct HOE_API FHoeContractDef
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly) FString Id;
	UPROPERTY(EditDefaultsOnly) FText Title;
	UPROPERTY(EditDefaultsOnly) EHoeContractType Type = EHoeContractType::Collect;
	UPROPERTY(EditDefaultsOnly) FName FactionId;
	UPROPERTY(EditDefaultsOnly, meta = (ClampMin = "0")) int32 RepGain = 3;
	UPROPERTY(EditDefaultsOnly, meta = (ClampMin = "0")) int32 RewardBrass = 0;
	UPROPERTY(EditDefaultsOnly, meta = (ClampMin = "0")) int32 RewardVein = 0;
	/** Денежная выплата в монетах Державы («колёсы», docs/04 §9, спринт 13). */
	UPROPERTY(EditDefaultsOnly, meta = (ClampMin = "0")) int32 RewardWheels = 25;
	UPROPERTY(EditDefaultsOnly, meta = (ClampMin = "0")) int32 RequireBrass = 0;
	UPROPERTY(EditDefaultsOnly, meta = (ClampMin = "0")) int32 RequireVein = 0;
};

/** Состояние договора игрока у кассы (сервер): INDEX_NONE = ничего не принято. */
USTRUCT()
struct HOE_API FHoeContractState
{
	GENERATED_BODY()

	UPROPERTY() int32 ContractIndex = INDEX_NONE;

	/** Последний сданный индекс — следующий контракт по кругу. */
	UPROPERTY() int32 LastCompletedIndex = -1;
};

/**
 * Касса контрактов (спринт 10; docs/04: «касса = первый контракт», вагон-таверна).
 * E: принять контракт -> сдать (Collect: списание ресурсов, награда, репутация фракции).
 */
UCLASS()
class HOE_API AHoeContractBoard : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeContractBoard();

	virtual void Interact(APawn* Interactor) override;

	/** Rumor-движок вагона-таверны (спринт 11, docs/11 §4.5): добавить контракт по слуху, если его ещё нет. */
	bool AddContractIfNew(const FHoeContractDef& NewContract);

	int32 GetContractCount() const { return Contracts.Num(); }

private:
	/** Рут — паттерн верстака: CreateDefaultSubobject прямо в RootComponent (у базы члена Root нет). */
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	/** Каталог контрактов доски (DA-миграция — эпик слайса). */
	UPROPERTY(EditDefaultsOnly, Category = "HOE|Contracts")
	TArray<FHoeContractDef> Contracts;

	/** Состояние по игрокам (ключ — имя PlayerState; только сервер). */
	TMap<FString, FHoeContractState> States;
};
