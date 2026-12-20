#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Sound/SoundBase.h"
#include "HoeAudioCatalogAsset.generated.h"

/**
 * Канонические звуковые сигналы «Пепельного бора» (спринт 18, этап F2.2 — docs/03 §8, §10, docs/12 §2).
 * Каждый слот может указывать на MetaSound Source (MSS_*), SoundCue или SoundWave в DA_AudioCatalog_Ashwood;
 * если слот не заполнен ассетом, UHoeAudioTactileSubsystem синтезирует чистый процедурный PCM-тембр на лету.
 */
UENUM(BlueprintType)
enum class EHoeSoundCue : uint8
{
	None              UMETA(DisplayName = "Нет"),
	ParryClang        UMETA(DisplayName = "Сталь: парирование в миг"),
	HeavyImpact       UMETA(DisplayName = "Сталь: тяжёлый удар"),
	GuardBreak        UMETA(DisplayName = "Сталь: пробой стойки / отдача"),
	BrassAntlerRing   UMETA(DisplayName = "Фауна: звон памяти латунных рогов"),
	SteamBurst        UMETA(DisplayName = "Пар: сброс шлюза / взрыв бочки"),
	StationBell       UMETA(DisplayName = "Станция: бронзовый колокол семафора"),
	TrainDepart       UMETA(DisplayName = "Поезд: гудок и ход Вечного Состава"),
	BellbirdChime     UMETA(DisplayName = "Фауна: станционный пересвист Звонарей"),
	FogChimeAlarm     UMETA(DisplayName = "Резонанс: звон тумана (Тревога)"),
	FogChimeManifest  UMETA(DisplayName = "Резонанс: аккорд Яви / прорыв Явления"),
	EchoMercyChime    UMETA(DisplayName = "Обряд: упокоение Паломника-Эхо"),
	TimberCreak       UMETA(DisplayName = "Среда: треск надломленной баррикады"),
	TimberShatter     UMETA(DisplayName = "Среда: пролом баррикады бора")
};

/**
 * Комфортные тактильные импульсы камеры без укачивания и дрейфа (docs/03 §10, docs/04 §2).
 */
UENUM(BlueprintType)
enum class EHoeTactileImpulse : uint8
{
	None              UMETA(DisplayName = "Нет"),
	ParrySpark        UMETA(DisplayName = "Парирование: фокус-сжатие FOV и звон"),
	HeavyStrike       UMETA(DisplayName = "Тяжёлый удар: выпад вперёд"),
	GuardBreak        UMETA(DisplayName = "Пробой / отдача: жёсткая встряска"),
	ResonanceTremor   UMETA(DisplayName = "Дрожь земли: Явление / пар / пролом / поезд")
};

/**
 * Каталог аудио-ассетов / MetaSounds вертикал-слайса «Пепельный бор» (спринт 18).
 * Путь по конвенции docs/09 §6: /Game/HOE/Audio/DA_AudioCatalog_Ashwood.
 */
UCLASS(BlueprintType)
class HOE_API UHoeAudioCatalogAsset : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Audio")
	TMap<EHoeSoundCue, TSoftObjectPtr<USoundBase>> SoundMap;

	/** Заполнить все канонические ключи EHoeSoundCue в редакторе для привязки MSS_* / SoundWave. */
	UFUNCTION(CallInEditor, BlueprintCallable, Category = "HOE|Audio")
	void PopulateDefaultSlots();

	USoundBase* ResolveSound(EHoeSoundCue Cue) const;
};
