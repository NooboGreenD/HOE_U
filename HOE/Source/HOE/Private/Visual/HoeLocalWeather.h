#pragma once
#include "CoreMinimal.h"

class AHoeWorldClock;
class AActor;
class APlayerController;
class UDecalComponent;
class UStaticMeshComponent;

namespace HoeLocalWeather
{
    enum class EMode : uint8 { Auto, Sun, Cloud, Rain, Mist, Count };
    struct FState
    {
        EMode Mode = EMode::Auto;
        EMode Active = EMode::Sun;
        float Fog = 0, Spore = 0, Rain = 0, Wet = 0, Cover = 0, SunGain = 1, LastGain = 1;
        float Valley = 0, ProbeIn = 0, MillCheckIn = 0;
        bool bViolet = false, bRoof = false, bGround = false;
        FVector Ground = FVector::ZeroVector;
        TWeakObjectPtr<UStaticMeshComponent> Motes, Drops;
        TWeakObjectPtr<UDecalComponent> Soil;
        TArray<TWeakObjectPtr<AActor>> Drives;
#if !UE_BUILD_SHIPPING && !UE_BUILD_TEST
        static constexpr int32 Rates[] = {1, 10, 60, 0};
        bool bPanel = false;
        int32 SpeedIndex = 0;
        void Input(APlayerController* PC, AHoeWorldClock* Clock);
        FString Label() const;
#endif
    };
    FState& Get(UWorld* World);
    void Advance(AActor* Owner, APlayerController* PC, float Dt, float Fringe);
}
