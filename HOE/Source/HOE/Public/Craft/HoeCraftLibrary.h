#pragma once

#include "CoreMinimal.h"
#include "HoeCraftLibrary.generated.h"

/** Разделы каталога чертежей вертикал-слайса «Пепельный бор» (docs/04 §6, docs/07 §3: 60 предметов). */
UENUM(BlueprintType)
enum class EHoeCraftCategory : uint8
{
	Parts       UMETA(DisplayName = "Латунь и пар"),
	Weapons     UMETA(DisplayName = "Оружие бора"),
	Apparel     UMETA(DisplayName = "Оснастка резонатора"),
	Consumables UMETA(DisplayName = "Расходники и обереги"),
	StationKit  UMETA(DisplayName = "Узлы станции и рельс"),
	Implants    UMETA(DisplayName = "Нейро-импланты")
};

/** Анатомические слоты нейро-имплантов (docs/04 §5: глаза ×2, уши ×2, руки ×2, сердце ×1, позвоночник ×1; ноги ×2 добавлены решением D24). */
UENUM(BlueprintType)
enum class EHoeImplantSlot : uint8
{
	None  UMETA(DisplayName = "Нет"),
	Eyes  UMETA(DisplayName = "Глаза"),
	Ears  UMETA(DisplayName = "Уши"),
	Hands UMETA(DisplayName = "Руки"),
	Heart UMETA(DisplayName = "Сердце"),
	Spine UMETA(DisplayName = "Позвоночник"),
	Legs  UMETA(DisplayName = "Ноги")
};

/**
 * Качество вещи: 5 грейдов ремесла (docs/04 §6) и их понятные имена (docs/42 §2).
 * Обычное (самовар) → необычное (опытный) → редкое (цеховой) → эпическое (лигатурный) → легендарное (печатный). Уникальное: FHoeItemDef::bUnique.
 */
UENUM(BlueprintType)
enum class EHoeItemGrade : uint8
{
	Samovar      UMETA(DisplayName = "Самовар"),
	Skilled      UMETA(DisplayName = "Опытный"),
	Guild        UMETA(DisplayName = "Цеховой"),
	Ligature     UMETA(DisplayName = "Лигатурный"),
	SynodStamped UMETA(DisplayName = "Печатный Синода")
};

/** Виды оружия (docs/04 §2.2, docs/42 §3). */
UENUM(BlueprintType)
enum class EHoeWeaponKind : uint8
{
	None       UMETA(DisplayName = "Нет"),
	Sword      UMETA(DisplayName = "Меч"),
	Blade      UMETA(DisplayName = "Клинок"),
	TwoHanded  UMETA(DisplayName = "Двуручное"),
	Polearm    UMETA(DisplayName = "Древковое"),
	Staff      UMETA(DisplayName = "Посох"),
	Shield     UMETA(DisplayName = "Щит"),
	SteamRifle UMETA(DisplayName = "Пар-винтовка")
};

UENUM(BlueprintType)
enum class EHoeArmourClass : uint8
{
	None   UMETA(DisplayName = "Нет"),
	Light  UMETA(DisplayName = "Лёгкий"),
	Medium UMETA(DisplayName = "Средний"),
	Heavy  UMETA(DisplayName = "Тяжёлый")
};

/** Места экипировки на теле. Импланты живут отдельно: в слотах EHoeImplantSlot. */
UENUM(BlueprintType)
enum class EHoeGearPlace : uint8
{
	Weapon      UMETA(DisplayName = "Оружие"),
	SpareWeapon UMETA(DisplayName = "Запасное оружие"),
	Shield      UMETA(DisplayName = "Щит"),
	Head        UMETA(DisplayName = "Голова"),
	Chest       UMETA(DisplayName = "Торс"),
	Hands       UMETA(DisplayName = "Руки"),
	Legs        UMETA(DisplayName = "Ноги"),
	Count       UMETA(Hidden)
};

/** Особое свойство уникальной вещи. */
UENUM(BlueprintType)
enum class EHoeGearTrait : uint8
{
	None        UMETA(DisplayName = "Нет"),
	ThirdShot   UMETA(DisplayName = "Третий патрон в каморе"),
	SteamFrame  UMETA(DisplayName = "Вес доспеха не замедляет"),
	LiveSeam    UMETA(DisplayName = "Удар возвращает здоровье"),
	TaintEdge   UMETA(DisplayName = "Урон растёт вместе с Тленом"),
	Breaker     UMETA(DisplayName = "Тяжёлый удар сильнее на четверть"),
	ArkVoice    UMETA(DisplayName = "Волна бьёт дальше"),
	CarDoor     UMETA(DisplayName = "Блок вдвое дешевле")
};

/**
 * Описание предмета/рецепта каталога «латунь + жила» (спринт 12, эпик E5).
 * Редактируется в UHoeCraftCatalogAsset (UDataAsset) и имеет полный C++ эталон: 60 предметов «латунь + жила», из них 20 имплантов, и изделия из сырья провинций.
 */
USTRUCT(BlueprintType)
struct HOE_API FHoeItemDef
{
	GENERATED_BODY()

	FHoeItemDef() = default;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	FName Id = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	FString DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	EHoeCraftCategory Category = EHoeCraftCategory::Parts;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	EHoeItemGrade Grade = EHoeItemGrade::Samovar;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0"))
	int32 BrassCost = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0"))
	int32 VeinCost = 0;

	/** Сырьё провинций (FHoeRawMaterials) и готовые детали из этого же каталога: код и сколько. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	TMap<FName, int32> RawCost;

	/** Прирост Тлена за ритуал/прошивку (docs/04 §7, docs/07 §3: в слайсе Тлен до 50). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0"))
	int32 TaintGain = 0;

	/** Бонус к урону в %: импланты складываются, у оружия считается только то, что в руках. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	float DamageBonusPct = 0.0f;

	/** Бонус к регену стамины в %: импланты и надетые доспехи складываются. У еды и питья действует FoodSeconds после применения. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	float RegenBonusPct = 0.0f;

	/** Нейро-имплант: занимает слот тела и даёт «вес жилы» (софт-потолок Синода 20, docs/04 §5). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	bool bImplant = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant"))
	EHoeImplantSlot ImplantSlot = EHoeImplantSlot::None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant", ClampMin = "0", ClampMax = "20"))
	int32 VeinWeight = 0;

	/** Притирка импланта: 0..MaxFit. Притёртый имплант не делают на верстаке, его доводят в лазарете. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant", ClampMin = "0", ClampMax = "3"))
	int32 Fit = 0;

	/** Импланты ног: скорость и высота прыжка в процентах, сколько килограммов снаряжения несёт сама нога. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant"))
	float MoveBonusPct = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant"))
	float JumpBonusPct = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant"))
	float CarryBonus = 0.0f;

	/** Фракционный допуск к чертежу (NAME_None = открыт всем; иначе ступень 0..24 в UHoeFactionComponent). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	FName RequiredFactionId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0", ClampMax = "24"))
	int32 MinFactionStep = 0;

	// --- Экипировка (docs/42) ---
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	EHoeWeaponKind WeaponKind = EHoeWeaponKind::None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	EHoeArmourClass ArmourClass = EHoeArmourClass::None;

	/** Куда надевают доспех: Head, Chest, Hands или Legs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	EHoeGearPlace ArmourPlace = EHoeGearPlace::Chest;

	/** Сколько процентов урона снимает доспех. У щита: на сколько процентов дешевле блок. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	float Armour = 0.0f;

	/** Вес в килограммах: лишний вес замедляет и удорожает рывок. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	float Load = 0.0f;

	/** Прочность новой вещи. 0: не изнашивается. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	int32 Durability = 0;

	/** Модель на теле: /Game/HOE/Art/Character/Gear/SM_Gear_<Look>. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	FName Look = NAME_None;

	/** Образец: общий код вещей, которые отличаются только качеством. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	FName Pattern = NAME_None;

	/** Уникальная вещь: одна на человека, с особым свойством. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	bool bUnique = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Gear")
	EHoeGearTrait Trait = EHoeGearTrait::None;

	/** Ступень мастера: Кузнец для вещей, Жестянщик для имплантов. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0", ClampMax = "100"))
	int32 MinCraftTier = 0;

	/** Применение расходника: сколько вернёт здоровья и снимет Тлена. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Use")
	float HealAmount = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Use")
	int32 TaintCleanse = 0;

	bool IsWeapon() const { return WeaponKind != EHoeWeaponKind::None; }
	bool IsArmour() const { return ArmourClass != EHoeArmourClass::None; }
	bool IsGear() const { return IsWeapon() || IsArmour(); }
	bool IsUsable() const { return Category == EHoeCraftCategory::Consumables && (HealAmount > 0.0f || TaintCleanse > 0 || RegenBonusPct > 0.0f); }
	bool FitsPlace(EHoeGearPlace Place) const;

	/** Ремарка мастера на листе чертежа (docs/11 §7). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	FString MasterNote;
};

/**
 * Каталог крафта «латунь + жила» (спринты 8, 12):
 * читает UHoeCraftCatalogAsset из Project Settings -> HOE Combat -> Craft (если задан),
 * иначе использует встроенный C++ эталон на 60 предметов (40 ремесленных + 20 нейро-имплантов).
 */
class HOE_API FHoeCraftLibrary
{
public:
	/** Базовые ресурсы добычи (не рецепты). */
	static FName BrassId() { return TEXT("BrassScrap"); }
	static FName VeinId() { return TEXT("VeinLiving"); }

	/** Активный каталог: Data Asset (если подключён и непуст) либо эталон GetDefaultCatalog(). */
	static const TArray<FHoeItemDef>& GetAll();

	/** Встроенный C++ эталон: 60 предметов слайса (40 ремесло + 20 имплантов) и изделия из сырья провинций запада. */
	static const TArray<FHoeItemDef>& GetDefaultCatalog();

	static const FHoeItemDef* Find(FName Id);

	/** bWithFitted: вместе с притёртыми имплантами. Чертежей у них нет, но в сумке они лежат. */
	static void GetRecipesByCategory(EHoeCraftCategory Category, TArray<const FHoeItemDef*>& OutRecipes, bool bWithFitted = false);

	static const TCHAR* GetCategoryName(EHoeCraftCategory Category);
	static const TCHAR* GetSlotName(EHoeImplantSlot Slot);
	static int32 GetSlotMaxCount(EHoeImplantSlot Slot);
	/** Гнёзда тела по порядку. В паре первым идёт правое: так же пронумерованы модели _0 и _1. */
	static EHoeImplantSlot GetSocketSlot(int32 Socket);
	/** Имя грейда у мастеров: «самовар», «цеховой». */
	static const TCHAR* GetGradeName(EHoeItemGrade Grade);
	/** Имя качества для игрока: «обычное», «легендарное», «уникальное». */
	static const TCHAR* GetQualityName(const FHoeItemDef& Def);
	static const TCHAR* GetQualityName(EHoeItemGrade Grade);
	static const TCHAR* GetWeaponKindName(EHoeWeaponKind Kind);
	static const TCHAR* GetArmourClassName(EHoeArmourClass Class);
	static const TCHAR* GetPlaceName(EHoeGearPlace Place);
	static const TCHAR* GetTraitText(EHoeGearTrait Trait);
	/** Имя вещи, детали или сырья. */
	static FString GetItemName(FName Id);
	/** Имя вместе с качеством, если оно у вещи есть: «Палаш Синода, редкое». */
	static FString GetFullName(const FHoeItemDef& Def);
	/** Код той же вещи другого качества. */
	static FName MakeGradeId(FName Pattern, EHoeItemGrade Grade);
	static const FHoeItemDef* FindGrade(FName Pattern, EHoeItemGrade Grade);
	/** Чем станет имплант после улучшения: следующая притирка, после последней следующее качество. Нечем: nullptr. */
	static const FHoeItemDef* GetUpgrade(const FHoeItemDef& Def);
	/** Что уйдёт на улучшение, вместе с латунью и жилой. */
	static TMap<FName, int32> GetUpgradeCost(const FHoeItemDef& Def, const FHoeItemDef& Next);
	/** Ступень мастера, с которой берутся за грейд, и ступень, после которой он уже почти не учит. */
	static int32 GetGradeCraftTier(EHoeItemGrade Grade);
	static int32 GetGradeTeachCap(EHoeItemGrade Grade);

	static constexpr int32 UniqueCraftTier = 90;
	/** Еда и питьё держатся десять минут. */
	static constexpr float FoodSeconds = 600.0f;
	static constexpr int32 GradeCount = 5;
	static constexpr int32 PlaceCount = static_cast<int32>(EHoeGearPlace::Count);

	static constexpr int32 CategoryCount = 6;
	static constexpr int32 TotalBodySlots = 10;
	static constexpr int32 MaxFit = 3;

private:
	/** Детали, образцы фракций всех качеств и уникальные вещи (HoeGearCatalog.cpp). */
	static void AddGearCatalog(TArray<FHoeItemDef>& Catalog);
};
