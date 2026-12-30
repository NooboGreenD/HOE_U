#pragma once

#include "CoreMinimal.h"
#include "Components/HoeInventoryComponent.h"
#include "HoeEconomyTypes.generated.h"

/** Режим взаимодействия игрока с киосками экономики (переключается клавишей H). */
UENUM(BlueprintType)
enum class EHoeEconomyOpMode : uint8
{
	Acquire    UMETA(DisplayName = "Покупка / Выдача"),
	Contribute UMETA(DisplayName = "Выставить / Вложить / Отправить")
};

/** Канал доставки почты-телеграфа (docs/04 §11, docs/05 §3: реальное время пути по рельсам). */
UENUM(BlueprintType)
enum class EHoeMailKind : uint8
{
	TelegraphWire UMETA(DisplayName = "Телеграмма по проводу"),
	RailParcel    UMETA(DisplayName = "Посылка по рельсам")
};

/** Лот провинциального аукциона региона «Пепельный бор» (docs/04 §9: региональный, не глобальный). */
USTRUCT(BlueprintType)
struct HOE_API FHoeAuctionLot
{
	GENERATED_BODY()

	FHoeAuctionLot() = default;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 LotId = 0;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FName RegionId = TEXT("AshPine");

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString SellerCallsign;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FName ItemId = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString ItemDisplayName;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 Count = 1;

	/** Цена лота в монетах Державы («колёсах», docs/04 §9). */
	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 PriceWheels = 10;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	bool bStationSupply = false;
};

/** Запись ремесленного цеха с общим складом и казной (docs/04 §10-11, docs/07 §3). */
USTRUCT(BlueprintType)
struct HOE_API FHoeGuildRecord
{
	GENERATED_BODY()

	FHoeGuildRecord() = default;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 GuildId = 0;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString GuildName;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString FounderCallsign;

	// Для новых цехов G01. Старые записи сохраняют прежнее членство.
	UPROPERTY(NotReplicated)
	FString FounderSlot;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 MemberCount = 1;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 TreasuryWheels = 0;

	/** Уровень модернизации цеховой платформы на «Вечном Составе» (1..3, спринт 24 / F3.6). */
	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 PlatformTier = 1;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	TArray<FHoeItemStack> Storage;
};

/** Письмо-телеграмма или рельсовая посылка во входящем ящике игрока (docs/04 §11). */
USTRUCT(BlueprintType)
struct HOE_API FHoeMailMessage
{
	GENERATED_BODY()

	FHoeMailMessage() = default;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 MailId = 0;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	EHoeMailKind Kind = EHoeMailKind::TelegraphWire;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString SenderCallsign;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString Subject;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FName AttachedItemId = NAME_None;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	FString AttachedItemName;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 AttachedItemCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	int32 AttachedWheels = 0;

	/** Остаток реального времени пути (сек): тикает на сервере только пока письмо в пути. */
	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	float RemainingTransitSeconds = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "HOE|Economy")
	bool bDelivered = false;
};
