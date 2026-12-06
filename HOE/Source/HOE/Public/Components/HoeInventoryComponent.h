#pragma once

#include "Components/ActorComponent.h"
#include "Craft/HoeCraftLibrary.h"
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
 * Инвентарь и контур сборки имплантов (спринты 8, 12 — эпик E5):
 * ресурсы (латунь/жила), 60 рецептов каталога, 8 слотов тела и софт-потолок «веса жилы» (20).
 * Сервер-авторитет: добавления/траты/прошивка на сервере, клиентам — реплика TArray + активного чертежа.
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

	/** Проверить все условия крафта/прошивки (ресурсы, слот тела, вес жилы ≤20, порог Тлена слайса, лицензия фракции). */
	bool CanCraftRecipe(FName RecipeId, FString& OutFailureReason) const;

	/** Скрафтить по рецепту (сервер): списать ресурсы, выдать предмет/имплант, Тлен +N, лог метрик KPI. */
	bool TryCraft(FName RecipeId, FString* OutFailureReason = nullptr);

	/** Выбрать активный чертёж для крафта на верстаке (клавиши Z/R). */
	void SetSelectedRecipeId(FName NewRecipeId);

	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	FName GetSelectedRecipeId() const { return SelectedRecipeId; }

	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 CountOf(FName Id) const;

	bool HasAtLeast(FName Id, int32 Amount) const;

	/** Суммарный бонус билда (импланты + лучшее ремесленное оружие): % урона. */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	float GetTotalDamageBonusPct() const;

	/** Суммарный бонус билда (импланты + лучшая оснастка/фонарь): % регена стамины. */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	float GetTotalRegenBonusPct() const;

	/** Число вживлённых нейро-имплантов (макс. 8 по слотам тела, docs/04 §5). */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 GetEquippedImplantCount() const;

	/** Число вживлённых имплантов в конкретной анатомической группе. */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 GetImplantCountInSlot(EHoeImplantSlot Slot) const;

	/** Суммарный «вес жилы» установленных имплантов (софт-потолок Синода = 20, docs/04 §5). */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 GetTotalVeinWeight() const;

	/** Число скрафченных видов предметов в инвентаре (без базового сырья латунь/жила). */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 GetDistinctItemCount() const;

	// --- Снапшоты Persistence (спринт 16, docs/05 §5) ---
	const TArray<FHoeItemStack>& GetItemsSnapshot() const { return Items; }
	void RestoreSnapshot(const TArray<FHoeItemStack>& InItems, FName InSelectedRecipeId);

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_Items();

	UFUNCTION()
	void OnRep_SelectedRecipe();

	void Broadcast();

	UPROPERTY(ReplicatedUsing = OnRep_Items)
	TArray<FHoeItemStack> Items;

	UPROPERTY(ReplicatedUsing = OnRep_SelectedRecipe)
	FName SelectedRecipeId = TEXT("BrassRivets");
};
