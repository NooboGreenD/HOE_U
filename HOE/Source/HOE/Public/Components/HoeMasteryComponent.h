#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "HoeMasteryComponent.generated.h"

/** 12 канонических ремесленно-полевых профессий по 4 веткам мастерства (docs/04 §5, спринт 20 — F3.2: 100 тиров без уровней персонажа). */
UENUM(BlueprintType)
enum class EHoeProfessionId : uint8
{
	// Ветка «Клинок»
	Duelist         UMETA(DisplayName = "Клинок: Фехтовальщик"),
	Shieldbreaker   UMETA(DisplayName = "Клинок: Щитолом"),
	BeastHunter     UMETA(DisplayName = "Клинок: Зверобой"),
	// Ветка «Пар»
	Blacksmith      UMETA(DisplayName = "Пар: Кузнец"),
	Gunsmith        UMETA(DisplayName = "Пар: Стрелок-механик"),
	RailEngineer    UMETA(DisplayName = "Пар: Машинист"),
	// Ветка «Жила»
	TinkerSurgeon   UMETA(DisplayName = "Жила: Жестянщик"),
	VeinCarver      UMETA(DisplayName = "Жила: Проводник-резчик"),
	Apothecary      UMETA(DisplayName = "Жила: Аптекарь-травник"),
	// Ветка «Слово»
	Pathfinder      UMETA(DisplayName = "Слово: Следопыт"),
	CaravanCourier  UMETA(DisplayName = "Слово: Курьер-караванщик"),
	GuildSteward    UMETA(DisplayName = "Слово: Цеховой старшина")
};

/** 12 открываемых техник владения (открываются на 10-м тире профессии; одновременно активны до 3 слотов). */
UENUM(BlueprintType)
enum class EHoeMasteryTechnique : uint8
{
	None             UMETA(DisplayName = "Пустой слот"),
	ExecutionerEdge  UMETA(DisplayName = "Доводка лезвия"),
	IronShoulder     UMETA(DisplayName = "Железное плечо"),
	MercyTracker     UMETA(DisplayName = "Тропа Зверобоя"),
	TemperedSpring   UMETA(DisplayName = "Калёная рессора"),
	QuickBreech      UMETA(DisplayName = "Скорый затвор"),
	CoolManifold     UMETA(DisplayName = "Холодный коллектор"),
	SurgicalSeam     UMETA(DisplayName = "Чистый шов"),
	CarverPact       UMETA(DisplayName = "Клеймо Резчика"),
	SporeFilter      UMETA(DisplayName = "Угольный фильтр"),
	DeepEchoSense    UMETA(DisplayName = "Дальний звон"),
	RoadCharter      UMETA(DisplayName = "Подорожная грамота"),
	FreeMarketSeal   UMETA(DisplayName = "Печать старшины")
};

/**
 * Горизонтальная ось прогрессии без уровней персонажа (docs/04 §5, спринт 20 — F3.2):
 * 12 профессий × 100 тиров опыта по 4 веткам (Клинок / Пар / Жила / Слово) и связка из 3 активных техник.
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeMasteryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	static constexpr int32 ProfessionCount = 12;
	static constexpr int32 ActiveSlotCount = 3;
	static constexpr int32 XpPerTier = 10;
	static constexpr int32 MaxTier = 100;
	static constexpr int32 UnlockTechniqueTier = 10;

	UHoeMasteryComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Начислить опыт профессии за реальное игровое действие (сервер). */
	void GrantProfessionXp(EHoeProfessionId Profession, int32 XpAmount);

	/** Перелистнуть курсор выбора по 12 профессиям/техникам [→] (клиент -> сервер). */
	void CycleMasteryCursor();

	/** Экипировать выбранную технику в слот 1..3 (или пройти полевой практикум +10 тиров, если тир < 10) [↑] (клиент -> сервер). */
	void ActivateOrTrainSelected();

	/** То же для профессии, выбранной в окне (клиент -> сервер). */
	UFUNCTION(Server, Reliable)
	void UseProfession(EHoeProfessionId Profession);

	UFUNCTION(BlueprintPure, Category = "HOE|Mastery")
	int32 GetProfessionTier(EHoeProfessionId Profession) const;

	UFUNCTION(BlueprintPure, Category = "HOE|Mastery")
	bool HasActiveTechnique(EHoeMasteryTechnique Technique) const;

	int32 GetTotalTiersSum() const;
	FString BuildHudSummaryLine() const;

	static const TCHAR* GetBranchName(EHoeProfessionId Profession);
	static const TCHAR* GetProfessionDisplayName(EHoeProfessionId Profession);
	static EHoeMasteryTechnique GetTechniqueForProfession(EHoeProfessionId Profession);
	static const TCHAR* GetTechniqueDisplayName(EHoeMasteryTechnique Technique);
	static const TCHAR* GetTechniqueEffectDesc(EHoeMasteryTechnique Technique);

	// --- Снапшоты Persistence ---
	const TArray<int32>& GetXpSnapshot() const { return ProfessionXp; }
	const TArray<EHoeMasteryTechnique>& GetEquippedSnapshot() const { return EquippedTechniques; }
	void RestoreSnapshot(const TArray<int32>& InXp, const TArray<EHoeMasteryTechnique>& InEquipped);

protected:
	virtual void BeginPlay() override;

private:
	void EnsureArraysSized();

	UFUNCTION(Server, Reliable)
	void ServerCycleMasteryCursor();

	UFUNCTION(Server, Reliable)
	void ServerActivateOrTrainSelected();

	UPROPERTY(Replicated)
	TArray<int32> ProfessionXp;

	UPROPERTY(Replicated)
	TArray<EHoeMasteryTechnique> EquippedTechniques;

	UPROPERTY(Replicated)
	int32 SelectedCursor = 0;

	int32 NextEquipSlotIdx = 0;
};
