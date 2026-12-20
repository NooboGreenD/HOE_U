#include "Audio/HoeAudioCatalogAsset.h"

void UHoeAudioCatalogAsset::PopulateDefaultSlots()
{
#if WITH_EDITOR
	Modify();
#endif
	const EHoeSoundCue AllCues[] = {
		EHoeSoundCue::ParryClang,
		EHoeSoundCue::HeavyImpact,
		EHoeSoundCue::GuardBreak,
		EHoeSoundCue::BrassAntlerRing,
		EHoeSoundCue::SteamBurst,
		EHoeSoundCue::StationBell,
		EHoeSoundCue::TrainDepart,
		EHoeSoundCue::BellbirdChime,
		EHoeSoundCue::FogChimeAlarm,
		EHoeSoundCue::FogChimeManifest,
		EHoeSoundCue::EchoMercyChime,
		EHoeSoundCue::TimberCreak,
		EHoeSoundCue::TimberShatter
	};

	for (const EHoeSoundCue Cue : AllCues)
	{
		if (!SoundMap.Contains(Cue))
		{
			SoundMap.Add(Cue, TSoftObjectPtr<USoundBase>());
		}
	}

	MarkPackageDirty();
}

USoundBase* UHoeAudioCatalogAsset::ResolveSound(EHoeSoundCue Cue) const
{
	if (const TSoftObjectPtr<USoundBase>* Found = SoundMap.Find(Cue))
	{
		if (!Found->IsNull())
		{
			return Found->LoadSynchronous();
		}
	}
	return nullptr;
}
