#pragma once

#include "Components/ActorComponent.h"
#include "HoeInventoryComponent.generated.h"

/** Стопка предметов прототипа (реплицируется сервером). */
USTRUCT(BlueprintType)
struct FHoeItemStack
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FName Id;
	UPROPERTY(BlueprintReadOnly) int32 Count = 0;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FHoeOnInventoryChanged);

/**
 * Инвентарь прототипа (спринт 8): ресурсы (латунь/жила) + скрафченные предметы.
 * Сервер-авторитет: добавления/траты на сервере, клиентам — реплика TArray.
 * Импланты суммируются в бонус билда (docs/07 §2: Тлен-шкала влияет на билд).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeInventoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeInventoryComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Inventory")
	FHoeOnInventoryChanged OnInventoryChanged;

	/** Добавить предмет/ресурс (сервер). */
	void AddItem(FName Id, int32 Amount);

	/** Списать, если хватает (сервер). */
	bool TryConsume(FName Id, int32 Amount);

	/** Скрафтить по рецепту (сервер): списать ресурсы, выдать предмет, Тлен +N. */
	bool TryCraft(FName RecipeId);

	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 CountOf(FName Id) const;

	bool HasAtLeast(FName Id, int32 Amount) const;

	/** Суммарный бонус имплантов: % урона. */
	float GetTotalDamageBonusPct() const;
	/** Суммарный бонус имплантов: % регена стамины. */
	float GetTotalRegenBonusPct() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 GetDistinctItemCount() const { return Items.Num(); }

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_Items();

	void Broadcast();

	UPROPERTY(ReplicatedUsing = OnRep_Items)
	TArray<FHoeItemStack> Items;
};
