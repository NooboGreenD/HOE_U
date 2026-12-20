#pragma once

#include "CoreMinimal.h"
#include "Audio/HoeAudioCatalogAsset.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoeAudioTactileSubsystem.generated.h"

class AActor;
class UHoeAudioCatalogAsset;

/**
 * Аудио-тактильная подсистема мира «Пепельного бора» (спринт 18, этап F2.2 — docs/03 §8, §10, docs/04 §2):
 * 1) На сервере рассылает пространственные звуки и тактильные импульсы камеры ближайшим игрокам
 *    через ненагруженный клиентский RPC на AHoeCharacter (0 лишних сетевых акторов/каналов);
 * 2) На клиенте ищет ассет в UHoeAudioCatalogAsset (/Game/HOE/Audio/DA_AudioCatalog_Ashwood),
 *    передаёт параметры MetaSounds (HoeIntensity, HoeResonancePhase), а при пустом слоте —
 *    мгновенно воспроизводит синтезированный процедурный PCM-тембр через USoundWaveProcedural.
 */
UCLASS()
class HOE_API UHoeAudioTactileSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;

	/**
	 * Сервер/Standalone: разослать пространственный звук (и опциональную дрожь камеры в радиусе ImpulseRadiusCm)
	 * всем подключённым игрокам в радиусе HearingRadiusCm (<= 0 = слышно по всей зоне, например «Звон тумана»).
	 */
	static void BroadcastSpatialFeedback(
		UWorld* World,
		EHoeSoundCue Cue,
		const FVector& WorldLocation,
		float VolumeScale = 1.0f,
		EHoeTactileImpulse Impulse = EHoeTactileImpulse::None,
		float ImpulseRadiusCm = 850.0f,
		float HearingRadiusCm = 4500.0f);

	/** Сервер/Standalone: персональный звуковой и тактильный отклик конкретному игроку. */
	static void NotifyActorFeedback(
		AActor* TargetActor,
		EHoeSoundCue Cue,
		EHoeTactileImpulse Impulse,
		float Intensity = 1.0f);

	/** Клиент: локальное воспроизведение звука (MetaSound из DA или процедурный синтез). */
	void PlayLocalCue(EHoeSoundCue Cue, const FVector& WorldLocation, bool bSpatial3D, float VolumeScale = 1.0f);

private:
	UHoeAudioCatalogAsset* ResolveCatalog();
	const TArray<uint8>& GetOrBuildProceduralPcm(EHoeSoundCue Cue, float& OutDurationSec);
	static void BuildWaveformPcm(EHoeSoundCue Cue, TArray<uint8>& OutBytes, float& OutDurationSec);

	UPROPERTY(Transient)
	TObjectPtr<UHoeAudioCatalogAsset> CachedCatalog;

	bool bAttemptedDefaultCatalogLoad = false;

	TMap<EHoeSoundCue, TArray<uint8>> CachedPcmBuffers;
	TMap<EHoeSoundCue, float> CachedPcmDurations;
};
