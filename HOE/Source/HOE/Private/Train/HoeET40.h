#pragma once

#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"

// A pitch includes the articulation. Deck ends are inset 120 cm at each end.
// Position zero is the passenger entrance, not the locomotive.
namespace HoeET40
{
    constexpr int32 Coaches = 38;
    constexpr float Coach = 2640.f;
    constexpr float Tender = 1680.f;
    constexpr float Engine = 3600.f;
    constexpr float Joint = 240.f;
    constexpr float StopShift = 235.f; // tender transverse stairs at the W05 boardwalk
    static_assert(Coach * Coaches + Tender + Engine == 105600.f);

    inline bool West(const UWorld* World)
    {
        return World && World->GetMapName().EndsWith(TEXT("Province_West"));
    }

    inline bool Active(const AHoeTrainSegment* Segment)
    {
        static const bool Legacy = FParse::Param(FCommandLine::Get(), TEXT("HOELegacyTrain"));
        return !Legacy && Segment && West(Segment->GetWorld());
    }

    constexpr float Pitch(int32 Role)
    {
        return Role == AHoeTrainCar::LocomotiveRole ? Engine : Role == AHoeTrainCar::TenderRole ? Tender : Coach;
    }

    constexpr float Offset(int32 Role)
    {
        if (Role == AHoeTrainCar::LocomotiveRole) return Coach / 2 + Tender + Engine / 2;
        if (Role == AHoeTrainCar::TenderRole) return (Coach + Tender) / 2;
        return -Role * Coach;
    }

    inline const TCHAR* Shell(int32 Role)
    {
        if (Role == AHoeTrainCar::LocomotiveRole) return TEXT("HL01");
        if (Role == AHoeTrainCar::TenderRole) return TEXT("Power");
        if (Role == Coaches-1) return TEXT("Tail");
        static const TCHAR* const Types[] = { TEXT("Arcade"), TEXT("Hall"), TEXT("Clinic"), TEXT("Foundry"),
            TEXT("Habitat"), TEXT("Court"), TEXT("Garden"), TEXT("Tower") };
        return Types[Role < 4 ? Role : 4 + Role % 4];
    }

    inline UStaticMesh* Mesh(const TCHAR* Part)
    {
        const FString Name = FString::Printf(TEXT("SM_ET40_%s"), Part);
        return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/HOE/Art/ET40/%s.%s"), *Name, *Name));
    }
}
