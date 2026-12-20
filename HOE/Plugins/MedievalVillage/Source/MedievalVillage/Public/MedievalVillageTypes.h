#pragma once

#include "CoreMinimal.h"
#include "MedievalVillageTypes.generated.h"

/** Keep numeric values synchronized with MedievalVillage::Layout::EFormat. */
UENUM(BlueprintType)
enum class EVillageSettlementFormat : uint8
{
    VillageRing = 0 UMETA(DisplayName = "Village | Ring / palisade"),
    VillageStation = 1 UMETA(DisplayName = "Village | Railway station / linear"),
    VillageClearing = 2 UMETA(DisplayName = "Village | Forest clearing"),
    VillageRiver = 3 UMETA(DisplayName = "Village | River / timber landing"),
    VillageMarsh = 4 UMETA(DisplayName = "Village | Marsh / polygonal boardwalk"),
    VillageHill = 5 UMETA(DisplayName = "Village | Hill / mill hamlet"),
    TownGrid = 6 UMETA(DisplayName = "Town | Grid / market square"),
    TownFort = 7 UMETA(DisplayName = "Town | Fortress / station"),
    TownMarket = 8 UMETA(DisplayName = "Town | Caravan / square market"),
    TownIndustrial = 9 UMETA(DisplayName = "Town | Industrial / factory grid"),
    CityGrid = 10 UMETA(DisplayName = "City | Grid / civic plaza"),
    CityRadial = 11 UMETA(DisplayName = "City | Radial / eight spokes"),
    CityConcentric = 12 UMETA(DisplayName = "City | Concentric / triple walls"),
    CityCanal = 13 UMETA(DisplayName = "City | Canal fan / harbor"),
    CityIslands = 14 UMETA(DisplayName = "City | Islands / two waterways"),
    CityTerraces = 15 UMETA(DisplayName = "City | Terraces / vertical"),
    CityTwoShores = 16 UMETA(DisplayName = "City | Two shores / bridge"),
    CityGlacier = 17 UMETA(DisplayName = "City | Glacier / parallel trenches"),
    CityCapital = 18 UMETA(DisplayName = "City | Capital / rings and spokes"),
    CityHarbor = 19 UMETA(DisplayName = "City | Harbor / two levels"),
    CityShrineRing = 20 UMETA(DisplayName = "City | Shrine ring / sixteen chapels"),
    TownDunes = 21 UMETA(DisplayName = "Town | Dunes / ring galleries"),
    TownMushroom = 22 UMETA(DisplayName = "Town | Lowlands / Echo village"),
    TownKapishcheRing = 23 UMETA(DisplayName = "Town | Ember Shrine / pilgrim ring"),
    TownKapishcheCamps = 24 UMETA(DisplayName = "Town | Ember Shrine / three camps"),
    TownDunesCaravan = 25 UMETA(DisplayName = "Town | Dunes / caravanserai"),
    TownLowlandsBoiling = 26 UMETA(DisplayName = "Town | Lowlands / boiling works"),
    TownBaronyCastle = 27 UMETA(DisplayName = "Town | Barony / castle and posad"),
    TownBaronyCove = 28 UMETA(DisplayName = "Town | Barony / pirate cove"),
    TownSteppeRing = 29 UMETA(DisplayName = "Town | Steppe / kopna ring"),
    VillageSteppeFort = 30 UMETA(DisplayName = "Village | Steppe / fortress station"),
    VillageMarshPump = 31 UMETA(DisplayName = "Village | Marsh / pump station"),
    CityOkoCathedral = 32 UMETA(DisplayName = "City | Oko / cathedral islands"),
    CityCrossingDyuker = 33 UMETA(DisplayName = "City | Crossing / dyuker customs"),
    TownCrossingFerry = 34 UMETA(DisplayName = "Town | Crossing / five-island ferry chain"),
    CityCapitalVertical = 35 UMETA(DisplayName = "City | Valt / vertical capital"),
    TownGovernorate = 36 UMETA(DisplayName = "Town | Governorate / parade grid"),
    CityGovernorateFactory = 37 UMETA(DisplayName = "City | Governorate / factory and quarry"),
    VillageSteppeMill = 38 UMETA(DisplayName = "Village | Steppe / mill hamlet"),
    CityWaltConcentric = 39 UMETA(DisplayName = "Large city | Valt A / concentric bastions"),
    CityPristanFan = 40 UMETA(DisplayName = "Large city | Pristan A / canal fan")
};

/** District 0 is the first district; Auto preserves format-specific defaults. */
UENUM(BlueprintType)
enum class EVillageDistrictType : uint8
{
    Auto = 0 UMETA(DisplayName = "Auto / format default"),
    Residential = 1 UMETA(DisplayName = "Residential"),
    Market = 2 UMETA(DisplayName = "Market"),
    Industrial = 3 UMETA(DisplayName = "Industrial"),
    Noble = 4 UMETA(DisplayName = "Noble"),
    Poor = 5 UMETA(DisplayName = "Poor"),
    Religious = 6 UMETA(DisplayName = "Religious"),
    Harbor = 7 UMETA(DisplayName = "Harbor"),
    Military = 8 UMETA(DisplayName = "Military")
};

/** Automatic architecture varies deterministically by district, format and seed. */
UENUM(BlueprintType)
enum class EVillageArchitectureStyle : uint8
{
    Auto = 0 UMETA(DisplayName = "Auto / district and seed"),
    Medieval = 1 UMETA(DisplayName = "Medieval / plaster and tile"),
    TimberFrame = 2 UMETA(DisplayName = "Timber-frame / half timbering"),
    Gothic = 3 UMETA(DisplayName = "Gothic / stone and slate"),
    Steampunk = 4 UMETA(DisplayName = "Steampunk / metal and brass")
};

UENUM(BlueprintType)
enum class EVillageLandscapeMode : uint8
{
    None = 0 UMETA(DisplayName = "None / preserve flat layout"),
    Snap = 1 UMETA(DisplayName = "Snap / keep upright"),
    Conform = 2 UMETA(DisplayName = "Conform / slope-aware")
};

UENUM(BlueprintType)
enum class EVillageDeformationMode : uint8
{
    None = 0 UMETA(DisplayName = "None / do not edit Landscape"),
    Roads = 1 UMETA(DisplayName = "Roads"),
    RoadsAndStream = 2 UMETA(DisplayName = "Roads and stream"),
    BuildingPads = 3 UMETA(DisplayName = "Building pads"),
    RoadsPadsAndStream = 4 UMETA(DisplayName = "Roads, building pads and stream"),
    FlattenSettlement = 5 UMETA(DisplayName = "Flatten settlement"),
    StreamOnly = 6 UMETA(DisplayName = "Stream only")
};
