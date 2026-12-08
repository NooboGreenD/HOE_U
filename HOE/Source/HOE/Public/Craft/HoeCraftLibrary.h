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

/** Анатомические слоты нейро-имплантов (docs/04 §5: глаза ×2, уши ×2, руки ×2, сердце ×1, позвоночник ×1 = 8 слотов). */
UENUM(BlueprintType)
enum class EHoeImplantSlot : uint8
{
	None  UMETA(DisplayName = "Нет"),
	Eyes  UMETA(DisplayName = "Глаза"),
	Ears  UMETA(DisplayName = "Уши"),
	Hands UMETA(DisplayName = "Руки"),
	Heart UMETA(DisplayName = "Сердце"),
	Spine UMETA(DisplayName = "Позвоночник")
};

/** 5 грейдов ремесла (docs/04 §6): Самовар → Опытный → Цеховой → Лигатурный → Печатный Синода. */
UENUM(BlueprintType)
enum class EHoeItemGrade : uint8
{
	Samovar      UMETA(DisplayName = "Самовар"),
	Skilled      UMETA(DisplayName = "Опытный"),
	Guild        UMETA(DisplayName = "Цеховой"),
	Ligature     UMETA(DisplayName = "Лигатурный"),
	SynodStamped UMETA(DisplayName = "Печатный Синода")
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

	/** Сырьё провинций (FHoeRawMaterials): код и сколько. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	TMap<FName, int32> RawCost;

	/** Прирост Тлена за ритуал/прошивку (docs/04 §7, docs/07 §3: в слайсе Тлен до 50). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0"))
	int32 TaintGain = 0;

	/** Пассивный бонус к урону в % (импланты суммируются; оружие — лучшее в инвентаре). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	float DamageBonusPct = 0.0f;

	/** Пассивный бонус к регену стамины в % (импланты суммируются; оснастка — лучшая в инвентаре). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	float RegenBonusPct = 0.0f;

	/** Нейро-имплант: занимает слот тела и даёт «вес жилы» (софт-потолок Синода 20, docs/04 §5). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	bool bImplant = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant"))
	EHoeImplantSlot ImplantSlot = EHoeImplantSlot::None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (EditCondition = "bImplant", ClampMin = "0", ClampMax = "20"))
	int32 VeinWeight = 0;

	/** Фракционный допуск к чертежу (NAME_None = открыт всем; иначе ступень 0..24 в UHoeFactionComponent). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	FName RequiredFactionId = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Craft", meta = (ClampMin = "0", ClampMax = "24"))
	int32 MinFactionStep = 0;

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

	static void GetRecipesByCategory(EHoeCraftCategory Category, TArray<const FHoeItemDef*>& OutRecipes);

	static const TCHAR* GetCategoryName(EHoeCraftCategory Category);
	static const TCHAR* GetSlotName(EHoeImplantSlot Slot);
	static int32 GetSlotMaxCount(EHoeImplantSlot Slot);
	static const TCHAR* GetGradeName(EHoeItemGrade Grade);

	static constexpr int32 CategoryCount = 6;
	static constexpr int32 TotalBodySlots = 8;
};
