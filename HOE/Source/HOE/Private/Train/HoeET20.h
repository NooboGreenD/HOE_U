#pragma once

#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"

// A pitch includes the articulation. Deck ends are inset 350 cm at each end.
// Position zero is the passenger entrance, not the locomotive.
namespace HoeET20
{
    constexpr int32 Coaches = 18;
    constexpr float Coach = 5280.f;
    constexpr float Tender = Coach;
    constexpr float Engine = Coach;
    constexpr float Joint = 700.f;
    constexpr float StopShift = -350.f; // register the Hall with the western platform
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
        if (Role == AHoeTrainCar::LocomotiveRole) return TEXT("City_HL01");
        if (Role == AHoeTrainCar::TenderRole) return TEXT("City_Tender");
        // The home station is served by the Hall. One train, one roster of services.
        static const TCHAR* const Types[] = {
            TEXT("City_Hall"), TEXT("City_Power"), TEXT("City_Workshop"), TEXT("City_Forge"), TEXT("City_Post"), TEXT("City_Freight"),
            TEXT("City_Market"), TEXT("City_Rows"), TEXT("City_Auction"), TEXT("City_Exchange"), TEXT("City_Clinic"), TEXT("City_Ward"),
            TEXT("City_Commons"), TEXT("City_Library"), TEXT("City_Sleeper"), TEXT("City_Dining"), TEXT("City_Habitat"), TEXT("City_Tail"),
        };
        static_assert(UE_ARRAY_COUNT(Types)==Coaches);
        return Types[FMath::Clamp(Role,0,Coaches-1)];
    }

    inline UStaticMesh* Mesh(const TCHAR* Part)
    {
        const FString Name = FString::Printf(TEXT("SM_ET20_%s"), Part);
        return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/HOE/Art/ET20/%s.%s"), *Name, *Name));
    }
}
