#pragma once

#include "CoreMinimal.h"
#include "HoeSeasonTypes.generated.h"

/**
 * 3 ролевых потока вклада игроков в сезонную провинциальную кампанию (docs/11 §4.3: кузнецы чинят,
 * резчики ведут, бойцы держат). Нейтральный тип ядра (Спринт 28 / F4.3): точки начисления в ядре
 * не знают, какой сезон активен — вклад уходит в UHoeSeasonSubsystem и дальше в плагин сезона.
 */
UENUM(BlueprintType)
enum class EHoeCampaignRoleTrack : uint8
{
	CraftAndLine    UMETA(DisplayName = "Кузнецы и Жестянщики (ремонт линии и крафт)"),
	ReconAndCaravan UMETA(DisplayName = "Резчики и Проводники (контракты, вехи и караваны)"),
	CombatAndSeam   UMETA(DisplayName = "Бойцы и Хранители (Явления и Узел-Хранитель)")
};

/** Режим управления контент-волнами (docs/16 §4.3). */
UENUM(BlueprintType)
enum class EHoeSeasonControlMode : uint8
{
	Schedule   UMETA(DisplayName = "По расписанию волн (ini)"),
	ForcedOn   UMETA(DisplayName = "Принудительно включён (консоль / -HoeSeason=)"),
	ForcedOff  UMETA(DisplayName = "Принудительно выключен (консоль / -HoeSeason=off)")
};

/** Одна контент-волна альфы/беты: какой Game Feature-плагин активен в каком окне UTC. */
USTRUCT(BlueprintType)
struct HOE_API FHoeContentWave
{
	GENERATED_BODY()

	/** Ключ волны для логов и телеметрии (Alpha_S1_Ashes, Beta_S1_Ashes, ...). */
	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FName WaveId = NAME_None;

	/** Имя Game Feature-плагина из HOE/Plugins/GameFeatures/ (например GF_Season1_Ashes). */
	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FString GameFeaturePlugin;

	/** Начало окна, ISO-8601 UTC ("2026-12-01T00:00:00Z"); пусто = открыта с начала времён. */
	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FString StartUtc;

	/** Конец окна, ISO-8601 UTC; пусто = без конца. */
	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FString EndUtc;

	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FString Note;
};

/** Серверный флаг фичи (docs/16 §4.4): значение из ini, переопределяется -HoeFlag= и hoe.Flag.Set. */
USTRUCT(BlueprintType)
struct HOE_API FHoeFeatureFlag
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FName Name = NAME_None;

	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, Category = "HOE|LiveOps")
	FString Note;
};
