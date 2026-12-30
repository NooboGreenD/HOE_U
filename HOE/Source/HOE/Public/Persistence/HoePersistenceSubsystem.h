#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoePersistenceSubsystem.generated.h"

class AHoeCharacter;
class AHoeRegionEconomyManager;
class FJsonObject;

/**
 * Серверная подсистема сохранения персонажа и провинции (спринт 16, F2.2 — docs/05 §3, §5):
 * - JSONB-снапшоты персонажей в `HOE/Saved/Persistence/characters/<SlotSlug>.json`
 *   (инвентарь и вживлённые импланты, Тлен, 25 ступеней репутации 7 фракций, колёсы, цех, почта, контракты);
 * - снапшот провинции в `HOE/Saved/Persistence/region_ashwood.json`
 *   (лоты аукциона «Пепельного бора», учреждённые цеха, общие склады, казна, счётчики транзакций `[ECON TX #N]`);
 * - опциональная асинхронная HTTP-репликация в Persistence/Metaserver (`UHoeCombatSettings::PersistenceServerUrl`,
 *   совместима с `tools/weather-mock/main.go`).
 */
UCLASS()
class HOE_API UHoePersistenceSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Deinitialize() override;

	/** Загрузить сохранённый профиль персонажа (вызывается на сервере в BeginPlay персонажа). */
	bool LoadCharacterSnapshot(AHoeCharacter* Character);

	/** Сохранить JSONB-снапшот персонажа на диск (и в HTTP-бэкенд, если настроен URL). */
	bool SaveCharacterSnapshot(const AHoeCharacter* Character, const TCHAR* Reason = TEXT("Auto"));

	/**
	 * Собрать JSONB-снапшот персонажа (`hoe_character_v1`) в памяти, без записи на диск.
	 * Спринт 30: тот же объект уходит в метасервер как полезная нагрузка межпроцессного handoff.
	 */
	TSharedPtr<FJsonObject> BuildCharacterSnapshotObject(const AHoeCharacter* Character, const TCHAR* Reason, FString* OutSlotSlug = nullptr);

	/** Применить снапшот `hoe_character_v1` к персонажу (диск, handoff-токен метасервера). SourceLabel — для лога. */
	bool ApplyCharacterSnapshotObject(AHoeCharacter* Character, const TSharedPtr<FJsonObject>& Root, const TCHAR* SourceLabel);

	/** Полный сброс («вайп») профиля конкретного персонажа для чистого прогона плейтеста. */
	bool WipeCharacterSnapshot(AHoeCharacter* Character);

	/** Загрузить сохранённое состояние региональной экономики «Пепельного бора» (сервер). */
	bool LoadRegionSnapshot(AHoeRegionEconomyManager* Manager);

	/** Сохранить состояние региональной экономики «Пепельного бора» (сервер). */
	bool SaveRegionSnapshot(const AHoeRegionEconomyManager* Manager, const TCHAR* Reason = TEXT("Auto"));

	/** Сохранить всех активных персонажей и регион мира разом. */
	void SaveAllActiveSnapshots(const TCHAR* Reason = TEXT("WorldFlush"));

	static FString GetPersistenceRootDir();
	static FString GetCharacterFilePath(const FString& SlotSlug);
	static FString GetRegionFilePath();
	static bool ReadGuildReservations(const FString& CurrentSlot, TMultiMap<int32, FString>& OutProfiles, bool& bAlreadyMember);

private:
	void PostSnapshotToBackendAsync(const FString& EndpointSuffix, const FString& JsonPayload) const;
};
