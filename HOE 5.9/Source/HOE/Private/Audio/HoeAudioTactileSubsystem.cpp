#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Settings/HoeCombatSettings.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundWaveProcedural.h"
#include "UObject/Package.h"

namespace
{
	constexpr int32 HoeProcSampleRate = 22050;
}

bool UHoeAudioTactileSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld();
}

void UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(
	UWorld* World,
	EHoeSoundCue Cue,
	const FVector& WorldLocation,
	float VolumeScale,
	EHoeTactileImpulse Impulse,
	float ImpulseRadiusCm,
	float HearingRadiusCm)
{
	if (!World || (Cue == EHoeSoundCue::None && Impulse == EHoeTactileImpulse::None))
	{
		return;
	}

	const bool bGlobalCue = (HearingRadiusCm <= 0.0f);
	const float HearingSq = bGlobalCue ? 0.0f : FMath::Square(HearingRadiusCm);
	const float ImpulseSq = FMath::Square(FMath::Max(0.0f, ImpulseRadiusCm));

	const int32 NumPC = UGameplayStatics::GetNumPlayerControllers(World);
	for (int32 i = 0; i < NumPC; ++i)
	{
		APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
		APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		AHoeCharacter* HoeChar = Cast<AHoeCharacter>(Pawn);
		if (!HoeChar)
		{
			continue;
		}

		const float DistSq = FVector::DistSquared(HoeChar->GetActorLocation(), WorldLocation);
		if (!bGlobalCue && DistSq > HearingSq)
		{
			continue;
		}

		EHoeTactileImpulse PlayerImpulse = EHoeTactileImpulse::None;
		float EffectiveIntensity = FMath::Clamp(VolumeScale, 0.15f, 2.0f);
		if (Impulse != EHoeTactileImpulse::None && (bGlobalCue || DistSq <= ImpulseSq))
		{
			PlayerImpulse = Impulse;
			if (!bGlobalCue && ImpulseSq > 1.0f)
			{
				const float Atten = 1.0f - FMath::Clamp(FMath::Sqrt(DistSq) / ImpulseRadiusCm, 0.0f, 0.75f);
				EffectiveIntensity *= Atten;
			}
		}

		HoeChar->ClientPlayTactileAndSound(Cue, PlayerImpulse, WorldLocation, !bGlobalCue, EffectiveIntensity);
	}
}

void UHoeAudioTactileSubsystem::NotifyActorFeedback(
	AActor* TargetActor,
	EHoeSoundCue Cue,
	EHoeTactileImpulse Impulse,
	float Intensity)
{
	AHoeCharacter* HoeChar = Cast<AHoeCharacter>(TargetActor);
	if (!HoeChar)
	{
		return;
	}

	HoeChar->ClientPlayTactileAndSound(
		Cue,
		Impulse,
		HoeChar->GetActorLocation(),
		false,
		FMath::Clamp(Intensity, 0.15f, 2.0f));
}

UHoeAudioCatalogAsset* UHoeAudioTactileSubsystem::ResolveCatalog()
{
	if (CachedCatalog)
	{
		return CachedCatalog;
	}

	const UHoeCombatSettings& Settings = UHoeCombatSettings::Get();
	if (!Settings.AudioCatalogAsset.IsNull())
	{
		CachedCatalog = Settings.AudioCatalogAsset.LoadSynchronous();
		if (CachedCatalog)
		{
			return CachedCatalog;
		}
	}

	if (!bAttemptedDefaultCatalogLoad)
	{
		bAttemptedDefaultCatalogLoad = true;
		const FString PackagePath = TEXT("/Game/HOE/Audio/DA_AudioCatalog_Ashwood");
		if (FPackageName::DoesPackageExist(PackagePath))
		{
			CachedCatalog = LoadObject<UHoeAudioCatalogAsset>(
				nullptr,
				TEXT("/Game/HOE/Audio/DA_AudioCatalog_Ashwood.DA_AudioCatalog_Ashwood"));
		}
	}

	return CachedCatalog;
}

void UHoeAudioTactileSubsystem::PlayLocalCue(EHoeSoundCue Cue, const FVector& WorldLocation, bool bSpatial3D, float VolumeScale)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || Cue == EHoeSoundCue::None)
	{
		return;
	}

	const float MasterVol = UHoeCombatSettings::Get().MasterProceduralSfxVolume;
	if (MasterVol <= 0.001f)
	{
		return;
	}

	const float FinalVolume = FMath::Clamp(MasterVol * VolumeScale, 0.02f, 1.5f);

	int32 ResonancePhase = 0;
	if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
			UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
	{
		ResonancePhase = static_cast<int32>(Weather->GetState());
	}

	// 1) Приоритет: ассет из DA_AudioCatalog_Ashwood (поддерживает MetaSound Source с параметрами).
	if (UHoeAudioCatalogAsset* Catalog = ResolveCatalog())
	{
		if (USoundBase* AssetSound = Catalog->ResolveSound(Cue))
		{
			UAudioComponent* AudioComp = bSpatial3D
				? UGameplayStatics::SpawnSoundAtLocation(World, AssetSound, WorldLocation, FRotator::ZeroRotator, FinalVolume, 1.0f)
				: UGameplayStatics::SpawnSound2D(World, AssetSound, FinalVolume, 1.0f);
			if (AudioComp)
			{
				AudioComp->SetFloatParameter(TEXT("HoeIntensity"), FMath::Clamp(VolumeScale, 0.1f, 2.0f));
				AudioComp->SetIntParameter(TEXT("HoeResonancePhase"), ResonancePhase);
			}
			return;
		}
	}

	// 2) Автономный процедурный синтез (0 бинарных .uasset, работает сразу из C++).
	float DurationSec = 0.3f;
	const TArray<uint8>& PcmBytes = GetOrBuildProceduralPcm(Cue, DurationSec);
	if (PcmBytes.Num() == 0)
	{
		return;
	}

	USoundWaveProcedural* ProcWave = NewObject<USoundWaveProcedural>(GetTransientPackage());
	if (!ProcWave)
	{
		return;
	}

	ProcWave->SetSampleRate(HoeProcSampleRate);
	ProcWave->NumChannels = 1;
	ProcWave->Duration = DurationSec;
	ProcWave->SoundGroup = SOUNDGROUP_Default;
	ProcWave->bLooping = false;
	ProcWave->bProcedural = true;
	ProcWave->QueueAudio(PcmBytes.GetData(), PcmBytes.Num());

	if (bSpatial3D)
	{
		UGameplayStatics::PlaySoundAtLocation(World, ProcWave, WorldLocation, FinalVolume, 1.0f);
	}
	else
	{
		UGameplayStatics::PlaySound2D(World, ProcWave, FinalVolume, 1.0f);
	}
}

const TArray<uint8>& UHoeAudioTactileSubsystem::GetOrBuildProceduralPcm(EHoeSoundCue Cue, float& OutDurationSec)
{
	if (const TArray<uint8>* Existing = CachedPcmBuffers.Find(Cue))
	{
		const float* ExistingDur = CachedPcmDurations.Find(Cue);
		OutDurationSec = ExistingDur ? *ExistingDur : 0.3f;
		return *Existing;
	}

	TArray<uint8>& Built = CachedPcmBuffers.Add(Cue);
	float Dur = 0.3f;
	BuildWaveformPcm(Cue, Built, Dur);
	CachedPcmDurations.Add(Cue, Dur);
	OutDurationSec = Dur;
	return Built;
}

void UHoeAudioTactileSubsystem::BuildWaveformPcm(EHoeSoundCue Cue, TArray<uint8>& OutBytes, float& OutDurationSec)
{
	switch (Cue)
	{
		case EHoeSoundCue::ParryClang:       OutDurationSec = 0.30f; break;
		case EHoeSoundCue::HeavyImpact:      OutDurationSec = 0.24f; break;
		case EHoeSoundCue::GuardBreak:       OutDurationSec = 0.38f; break;
		case EHoeSoundCue::BrassAntlerRing:  OutDurationSec = 0.46f; break;
		case EHoeSoundCue::SteamBurst:       OutDurationSec = 0.55f; break;
		case EHoeSoundCue::StationBell:      OutDurationSec = 0.85f; break;
		case EHoeSoundCue::TrainDepart:      OutDurationSec = 0.90f; break;
		case EHoeSoundCue::BellbirdChime:    OutDurationSec = 0.48f; break;
		case EHoeSoundCue::FogChimeAlarm:    OutDurationSec = 1.10f; break;
		case EHoeSoundCue::FogChimeManifest: OutDurationSec = 1.25f; break;
		case EHoeSoundCue::EchoMercyChime:   OutDurationSec = 0.78f; break;
		case EHoeSoundCue::TimberCreak:      OutDurationSec = 0.28f; break;
		case EHoeSoundCue::TimberShatter:    OutDurationSec = 0.44f; break;
		default:                             OutDurationSec = 0.20f; break;
	}

	const int32 NumSamples = FMath::Max(256, FMath::RoundToInt(OutDurationSec * static_cast<float>(HoeProcSampleRate)));
	OutBytes.SetNumUninitialized(NumSamples * sizeof(int16));
	int16* Samples = reinterpret_cast<int16*>(OutBytes.GetData());

	uint32 Lfsr = 0xACE1u + static_cast<uint32>(Cue) * 7919u;
	float LowpassState = 0.0f;

	for (int32 i = 0; i < NumSamples; ++i)
	{
		const float T = static_cast<float>(i) / static_cast<float>(HoeProcSampleRate);
		const float TwoPi = 2.0f * PI;

		// Детерминированный псевдошум [-1..1] для пара, удара и щепок.
		Lfsr ^= (Lfsr << 13);
		Lfsr ^= (Lfsr >> 17);
		Lfsr ^= (Lfsr << 5);
		const float Noise = (static_cast<float>(Lfsr & 0xFFFFu) / 32768.0f) - 1.0f;

		float Val = 0.0f;
		switch (Cue)
		{
			case EHoeSoundCue::ParryClang:
			{
				// Чистый стальной звон парирования: негармонические обертоны клинка + короткий высеченный щелчок.
				const float Env = FMath::Exp(-T * 13.5f);
				const float Spark = FMath::Exp(-T * 110.0f) * Noise * 0.45f;
				Val = Env * (0.48f * FMath::Sin(TwoPi * 1480.0f * T)
					+ 0.34f * FMath::Sin(TwoPi * 2215.0f * T)
					+ 0.22f * FMath::Sin(TwoPi * 3560.0f * T)) + Spark;
				break;
			}
			case EHoeSoundCue::HeavyImpact:
			{
				const float SubEnv = FMath::Exp(-T * 20.0f);
				const float EdgeEnv = FMath::Exp(-T * 42.0f);
				Val = SubEnv * 0.72f * FMath::Sin(TwoPi * (105.0f - 45.0f * T) * T)
					+ EdgeEnv * (0.28f * FMath::Sin(TwoPi * 490.0f * T) + 0.25f * Noise);
				break;
			}
			case EHoeSoundCue::GuardBreak:
			{
				const float Env = FMath::Exp(-T * 9.5f);
				const float SweepFreq = FMath::Max(90.0f, 310.0f - 420.0f * T);
				Val = Env * (0.58f * FMath::Sin(TwoPi * SweepFreq * T)
					+ 0.26f * FMath::Sin(TwoPi * (SweepFreq * 1.42f) * T)
					+ FMath::Exp(-T * 26.0f) * Noise * 0.35f);
				break;
			}
			case EHoeSoundCue::BrassAntlerRing:
			{
				// «Латунные рога помнят удар»: поющая латунь с лёгким вибрато Резонанса.
				const float Env = FMath::Exp(-T * 7.2f);
				const float Vib = 1.0f + 0.008f * FMath::Sin(TwoPi * 14.0f * T);
				Val = Env * (0.46f * FMath::Sin(TwoPi * 660.0f * Vib * T)
					+ 0.32f * FMath::Sin(TwoPi * 992.0f * Vib * T)
					+ 0.20f * FMath::Sin(TwoPi * 1328.0f * T));
				break;
			}
			case EHoeSoundCue::SteamBurst:
			{
				// Шипящий выброс котлового пара (сглаженный шум с резкой атакой).
				const float Attack = FMath::Min(1.0f, T / 0.025f);
				const float Env = Attack * FMath::Exp(-T * 5.2f);
				LowpassState = LowpassState * 0.55f + Noise * 0.45f;
				const float HighHiss = Noise - LowpassState;
				Val = Env * (0.78f * HighHiss + 0.22f * FMath::Sin(TwoPi * 145.0f * T) * FMath::Exp(-T * 14.0f));
				break;
			}
			case EHoeSoundCue::StationBell:
			{
				// Тёплый бронзовый колокол семафора «Бор-Пассажа».
				const float Env = FMath::Exp(-T * 4.2f);
				Val = Env * (0.52f * FMath::Sin(TwoPi * 523.25f * T)
					+ 0.28f * FMath::Sin(TwoPi * 1046.5f * T)
					+ 0.18f * FMath::Sin(TwoPi * 1582.0f * T) * FMath::Exp(-T * 6.0f));
				break;
			}
			case EHoeSoundCue::TrainDepart:
			{
				// Двухтонный паровой гудок квинтой + пыхтение поршня.
				const float WhistleEnv = FMath::Clamp(T / 0.06f, 0.0f, 1.0f) * FMath::Exp(-FMath::Max(0.0f, T - 0.18f) * 3.8f);
				const float Chug = FMath::Exp(-FMath::Fmod(T, 0.22f) * 18.0f) * Noise * 0.32f;
				Val = WhistleEnv * (0.44f * FMath::Sin(TwoPi * 392.0f * T) + 0.34f * FMath::Sin(TwoPi * 587.3f * T)) + Chug;
				break;
			}
			case EHoeSoundCue::BellbirdChime:
			{
				// Двухнотный станционный код птиц-Звонарей (D6 -> G6).
				const bool bSecondNote = (T >= 0.21f);
				const float LocalT = bSecondNote ? (T - 0.21f) : T;
				const float Freq = bSecondNote ? 1568.0f : 1174.7f;
				const float Env = FMath::Min(1.0f, LocalT / 0.012f) * FMath::Exp(-LocalT * 11.0f);
				Val = Env * (0.65f * FMath::Sin(TwoPi * Freq * T) + 0.22f * FMath::Sin(TwoPi * Freq * 2.0f * T));
				break;
			}
			case EHoeSoundCue::FogChimeAlarm:
			{
				// «Звон тумана» при входе в Тревогу: низкий гул Мельницы + холодная тритон-гармоника.
				const float Attack = FMath::Min(1.0f, T / 0.14f);
				const float Env = Attack * FMath::Exp(-T * 2.4f);
				Val = Env * (0.48f * FMath::Sin(TwoPi * 110.0f * T)
					+ 0.28f * FMath::Sin(TwoPi * 155.6f * T)
					+ 0.24f * FMath::Sin(TwoPi * 622.3f * T));
				break;
			}
			case EHoeSoundCue::FogChimeManifest:
			{
				// Прорыв «Яви» / открытие мирового «Явления»: глубокий суббас Ковчега и холодный циан-перезвон.
				const float Attack = FMath::Min(1.0f, T / 0.10f);
				const float Env = Attack * FMath::Exp(-T * 2.1f);
				Val = Env * (0.50f * FMath::Sin(TwoPi * 82.4f * T)
					+ 0.26f * FMath::Sin(TwoPi * 247.0f * T)
					+ 0.24f * FMath::Sin(TwoPi * 740.0f * (1.0f + 0.01f * FMath::Sin(TwoPi * 7.0f * T)) * T));
				break;
			}
			case EHoeSoundCue::EchoMercyChime:
			{
				// Тёплый консонансный аккорд снятия ошейника Паломника-Эхо (G4-B4-D5).
				const float Attack = FMath::Min(1.0f, T / 0.04f);
				const float Env = Attack * FMath::Exp(-T * 3.8f);
				Val = Env * (0.40f * FMath::Sin(TwoPi * 392.0f * T)
					+ 0.32f * FMath::Sin(TwoPi * 493.88f * T)
					+ 0.28f * FMath::Sin(TwoPi * 587.33f * T));
				break;
			}
			case EHoeSoundCue::TimberCreak:
			{
				const float Env = FMath::Exp(-T * 14.0f);
				LowpassState = LowpassState * 0.78f + Noise * 0.22f;
				Val = Env * (0.55f * FMath::Sin(TwoPi * 165.0f * T) + 0.45f * LowpassState);
				break;
			}
			case EHoeSoundCue::TimberShatter:
			default:
			{
				// Тройной каскад треска досок и глухой удар бруса.
				const float Crack1 = FMath::Exp(-T * 26.0f);
				const float Crack2 = (T > 0.07f) ? FMath::Exp(-(T - 0.07f) * 32.0f) * 0.75f : 0.0f;
				const float Crack3 = (T > 0.15f) ? FMath::Exp(-(T - 0.15f) * 28.0f) * 0.55f : 0.0f;
				LowpassState = LowpassState * 0.65f + Noise * 0.35f;
				Val = (Crack1 + Crack2 + Crack3) * (0.62f * LowpassState + 0.38f * FMath::Sin(TwoPi * 135.0f * T));
				break;
			}
		}

		// Плавный анти-клик фейд на последних 6 мс.
		const float Remaining = OutDurationSec - T;
		if (Remaining < 0.006f)
		{
			Val *= FMath::Clamp(Remaining / 0.006f, 0.0f, 1.0f);
		}

		const int32 Clamped = FMath::Clamp(FMath::RoundToInt(Val * 24000.0f), -32767, 32767);
		Samples[i] = static_cast<int16>(Clamped);
	}
}
