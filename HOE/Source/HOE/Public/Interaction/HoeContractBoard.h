#pragma once

#include "Interaction/HoeInteractable.h"
#include "Contracts/HoeContractLibrary.h"
#include "HoeContractBoard.generated.h"

class UStaticMeshComponent;

/**
 * Касса контрактов (спринты 10, 14 — эпик E3; docs/04 §3, docs/11 §4.1).
 * E: принять выбранный в [I] контракт из каталога (30 контрактов DA/C++ + слухи таверны)
 *    либо сдать выполненный Collect / Kill / Explore контракт и получить колёсы, ресурсы и репутацию.
 */
UCLASS()
class HOE_API AHoeContractBoard : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeContractBoard();

	virtual void Interact(APawn* Interactor) override;

	/** Rumor-движок вагона-таверны (спринт 11, docs/11 §4.5): открыть контракт по слуху в общей описи касс. */
	bool AddContractIfNew(const FHoeContractDef& NewContract);

	int32 GetContractCount() const;

private:
	/** Рут — паттерн верстака: CreateDefaultSubobject прямо в RootComponent (у базы члена Root нет). */
	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;
};
