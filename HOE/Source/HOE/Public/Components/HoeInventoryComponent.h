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

/** Одна вещь экипировки со своим износом. Новая и целая вещь лежит в сумке обычной стопкой. */
USTRUCT(BlueprintType)
struct FHoeGear
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FName Id;
	UPROPERTY(BlueprintReadOnly) int32 Wear = 0;

	bool IsEmpty() const { return Id.IsNone(); }
	const FHoeItemDef* GetDef() const { return FHoeCraftLibrary::Find(Id); }
	/** Сломанная вещь не помогает, пока её не починят. */
	bool IsBroken() const;
};

UENUM()
enum class EHoeItemStore : uint8
{
	/** Стопка в сумке: целые вещи, детали, сырьё. */
	Bag,
	/** Ношеная вещь в сумке: место в списке. */
	Used,
	/** На теле: номер места EHoeGearPlace. */
	Worn,
	/** Вживлённый имплант: номер гнезда, см. FHoeCraftLibrary::GetSocketSlot. */
	Body
};

/** Адрес вещи игрока. Код сверяет сервер: пока запрос шёл, список мог сдвинуться. */
USTRUCT()
struct FHoeItemRef
{
	GENERATED_BODY()

	UPROPERTY() EHoeItemStore Store = EHoeItemStore::Bag;
	UPROPERTY() int32 Index = 0;
	UPROPERTY() FName Id;
};

UENUM()
enum class EHoeItemAction : uint8
{
	Equip,
	Unequip,
	Use,
	Drop,
	DropAll,
	/** У верстака. */
	Repair,
	Salvage,
	/** В лазарете. */
	Install,
	Extract,
	/** Притереть имплант или перебрать его в следующее качество: в сумке или прямо в теле. */
	Upgrade
};

/** Всё, что надето и вживлено: для сохранения профиля. */
struct FHoeGearSnapshot
{
	TArray<FHoeGear> Worn;
	TArray<FHoeGear> Used;
	TArray<FName> Implants;
	bool bSpareInHands = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FHoeOnInventoryChanged);

/**
 * Сумка, экипировка и импланты (docs/42). Это три разных хранилища:
 * сумка (стопки и ношеные вещи), семь мест экипировки на теле и восемь слотов имплантов с «весом жилы».
 * Экипировку надевают где угодно, чинят и разбирают у верстака. Импланты вживляют и вынимают только в лазарете.
 * Все изменения делает сервер, клиентам приходят списки.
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
    bool TryQuarryTransaction(bool bSort);

	/** Списать, если хватает (сервер). */
	bool TryConsume(FName Id, int32 Amount);

	/** Проверить условия крафта: сырьё и детали, ступень мастера, репутация фракции, уникальная вещь одна на человека. */
	bool CanCraftRecipe(FName RecipeId, FString& OutFailureReason) const;

	/** Только право на чертёж: ступень мастера, репутация, единственность. Сырьё не смотрит. */
	bool HasCraftRights(const FHoeItemDef& Def, FString& OutFailureReason) const;

	/** Скрафтить по рецепту (сервер): списать ресурсы, положить вещь или имплант в сумку, дать опыт мастеру. */
	bool TryCraft(FName RecipeId, FString* OutFailureReason = nullptr);

	/** Выбрать активный чертёж для крафта на верстаке (клавиши Z/R). */
	void SetSelectedRecipeId(FName NewRecipeId);

	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	FName GetSelectedRecipeId() const { return SelectedRecipeId; }

	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	int32 CountOf(FName Id) const;

	bool HasAtLeast(FName Id, int32 Amount) const;

	// --- Экипировка и импланты (docs/42) ---

	/** Сделать что-то с вещью. С клиента уходит на сервер. */
	void RequestAction(EHoeItemAction Action, const FHoeItemRef& Ref, EHoeGearPlace Place = EHoeGearPlace::Count);

	/** Можно ли, и если нет, то почему. Тем же правилом пользуются окно и сервер. */
	bool CanDo(EHoeItemAction Action, const FHoeItemRef& Ref, EHoeGearPlace Place, FString& OutReason) const;

	/** Взять в руки другое оружие: основное или запасное. */
	void SwapWeapons();

	const FHoeGear& GetGear(EHoeGearPlace Place) const;
	const TArray<FHoeGear>& GetUsedGear() const { return UsedGear; }
	/** По гнёздам тела, в пустом гнезде NAME_None. До первого вживления список может быть пустым. */
	const TArray<FName>& GetImplants() const { return Implants; }
	FName GetImplant(int32 Socket) const { return Implants.IsValidIndex(Socket) ? Implants[Socket] : NAME_None; }
	/** Надбавка имплантов ног к высоте прыжка, проценты. */
	float GetJumpBonusPct() const;
	bool IsSpareInHands() const { return bSpareInHands; }
	/** Оружие в руках. Пусто: кулаки. */
	const FHoeGear& GetWeaponInHands() const { return GetGear(bSpareInHands ? EHoeGearPlace::SpareWeapon : EHoeGearPlace::Weapon); }
	/** Щит в руке: только вместе с мечом, клинком или пустой рукой и только целый. */
	const FHoeItemDef* GetShieldInHands() const;
	bool HasTrait(EHoeGearTrait Trait) const;

	/** Место, куда вещь встанет сама. Count, если её не надевают. */
	EHoeGearPlace FindPlaceFor(const FHoeItemDef& Def) const;

	/** Сколько процентов урона снимают доспехи. */
	float GetArmourPct() const;
	float GetGearLoad() const;
	float GetMoveSpeedMultiplier() const;
	float GetDodgeCostMultiplier() const;
	float GetFoodRegenPct() const;
	float GetFoodSecondsLeft() const;

	/** Износ (сервер): вещь в этом месте потеряла прочность. */
	void WearGear(EHoeGearPlace Place, int32 Amount);
	/** Удар пришёлся в доспех: изнашивается случайная надетая часть. */
	void WearRandomArmour();

	static int32 GetRepairBrass(const FHoeGear& Gear);
	int32 GetMaxVeinWeight() const;

	/** Первая экипировка новичка (сервер). Ничего не делает, если на теле уже что-то есть. */
	void GiveStarterKit();

	/** Снять всё для тюка погибшего в Шве, кроме защищённой вещи (сервер). Импланты остаются в теле. */
	TArray<FHoeGear> StripForLoot(FName ProtectedId, bool& bInOutProtectedSaved);
	void AddGear(const FHoeGear& Gear);

	/** Суммарный бонус (импланты + оружие в руках): % урона. */
	UFUNCTION(BlueprintPure, Category = "HOE|Inventory")
	float GetTotalDamageBonusPct() const;

	/** Суммарный бонус (импланты + надетые доспехи + еда): % регена стамины. */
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
	FHoeGearSnapshot GetGearSnapshot() const;
	/** Профиль без InGear записан до появления экипировки: импланты из его сумки уже были в теле. */
	void RestoreSnapshot(const TArray<FHoeItemStack>& InItems, FName InSelectedRecipeId, const FHoeGearSnapshot* InGear = nullptr);

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_Items();

	UFUNCTION()
	void OnRep_SelectedRecipe();

	void Broadcast();

	UFUNCTION(Server, Reliable)
	void ServerItemAction(EHoeItemAction Action, FHoeItemRef Ref, EHoeGearPlace Place);

	UFUNCTION(Server, Reliable)
	void ServerSwapWeapons();

	void Equip(const FHoeItemRef& Ref, EHoeGearPlace Place);
	void Use(const FHoeItemDef& Def);
	void Drop(const FHoeItemRef& Ref, int32 Count);
	void Salvage(const FHoeItemRef& Ref, const FHoeItemDef& Def);
	void Install(const FHoeItemDef& Def);
	void Extract(const FHoeItemRef& Ref, const FHoeItemDef& Def);
	void Upgrade(const FHoeItemRef& Ref, const FHoeItemDef& Def);
	/** Вставить имплант в гнездо Wanted, а если оно чужое или занято, в первое свободное. */
	bool PutImplant(const FHoeItemDef& Def, int32 Wanted);
	int32 FindFreeSocket(EHoeImplantSlot Slot) const;
	float SumImplants(float FHoeItemDef::* Field) const;
	/** Сколько килограммов снаряжения мешают двигаться. */
	float GetExtraLoad() const;
	/** Вынуть вещь из хранилища. Из стопки берётся одна штука. */
	FHoeGear Take(const FHoeItemRef& Ref);
	bool IsRefValid(const FHoeItemRef& Ref) const;
	int32 GetRefWear(const FHoeItemRef& Ref) const;
	bool OwnsUnique(FName Id) const;
	bool IsStandNear(TSubclassOf<class AHoeInteractable> StandClass) const;
	void AfterGearChange(const TCHAR* Reason);
	void EnsureWornSized();

	UPROPERTY(ReplicatedUsing = OnRep_Items)
	TArray<FHoeItemStack> Items;

	/** По одному на каждое место EHoeGearPlace. */
	UPROPERTY(ReplicatedUsing = OnRep_Items)
	TArray<FHoeGear> Worn;

	UPROPERTY(ReplicatedUsing = OnRep_Items)
	TArray<FHoeGear> UsedGear;

	UPROPERTY(ReplicatedUsing = OnRep_Items)
	TArray<FName> Implants;

	UPROPERTY(ReplicatedUsing = OnRep_Items)
	bool bSpareInHands = false;

	UPROPERTY(Replicated)
	float FoodRegenPct = 0.0f;

	/** Время мира на сервере, когда еда перестанет действовать. */
	UPROPERTY(Replicated)
	double FoodUntil = 0.0;

	UPROPERTY(ReplicatedUsing = OnRep_SelectedRecipe)
	FName SelectedRecipeId = TEXT("BrassRivets");
};
