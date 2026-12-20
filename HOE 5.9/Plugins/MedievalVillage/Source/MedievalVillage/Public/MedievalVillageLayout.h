#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <vector>

// This header deliberately depends only on the C++ standard library. It is the
// same layout kernel used by the Unreal PCG element and the standalone tests.
namespace MedievalVillage::Layout
{
    struct FVector3
    {
        float X = 0.0f;
        float Y = 0.0f;
        float Z = 0.0f;
    };

    enum class ERole : std::uint8_t
    {
        Ground, Road, Plaza, House, Wall, Roof, Timber, Door, Window,
        Tower, TowerWall, TowerRoof, Well, WellBase, WellPost, WellRoof, WellWater,
        Tree, Trunk, Canopy, Fence, FencePost, Prop, Crate, Barrel,
        CityWall, CityGate, CityTower, DistrictPlaza, Landmark, Rail, RailSleeper,
        Water, Bridge, Dock, MarketStall, Chapel, Industrial, Civic, Vein, CanalBank, Terrace, FenceRail,
        Station, Platform, Crane, Kiln, Field, Boardwalk, Mast, Ferry, FireRedoubt, Spire, Mill, Mine, Hospital,
        VeinRoot, Ice, Lake, Island, Stilt, Mushroom, MetalCore, Cistern, Oko, DistrictGround, HouseFloor, HouseRoof,
        Facade, FacadeUpper, SideWall, Gable, Foundation, InteriorFloor, InteriorCeiling, Stair, Partition,
        Table, Chair, Bed, Hearth, Chimney, Sign, Awning, Balcony, Lantern, Bench, Banner, Paving,
        Shed, YardFence, Planter, Garden, WoodPile, Cart, MarketGoods, Fountain, Bollard, NoticeBoard,
        HayBale, Sack, Shelf, Rug, Pottery, RoofDormer, RoofVent, WallTorch, StreetCurb, StreetPaving, StreetLantern, StreetBench, YardDeck, YardSupport, Count
    };

    // Keep these numeric values synchronized with EVillageSettlementFormat (the reflected Unreal enum).
    enum class EFormat : std::uint8_t
    {
        VillageRing = 0, VillageStation = 1, VillageClearing = 2, VillageRiver = 3,
        VillageMarsh = 4, VillageHill = 5, TownGrid = 6, TownFort = 7, TownMarket = 8,
        TownIndustrial = 9, CityGrid = 10, CityRadial = 11, CityConcentric = 12,
        CityCanal = 13, CityIslands = 14, CityTerraces = 15, CityTwoShores = 16,
        CityGlacier = 17, CityCapital = 18, CityHarbor = 19, CityShrineRing = 20,
        TownDunes = 21, TownMushroom = 22,
        TownKapishcheRing = 23, TownKapishcheCamps = 24, TownDunesCaravan = 25, TownLowlandsBoiling = 26,
        TownBaronyCastle = 27, TownBaronyCove = 28, TownSteppeRing = 29, VillageSteppeFort = 30,
        VillageMarshPump = 31, CityOkoCathedral = 32, CityCrossingDyuker = 33, TownCrossingFerry = 34,
        CityCapitalVertical = 35, TownGovernorate = 36, CityGovernorateFactory = 37, VillageSteppeMill = 38,
        CityWaltConcentric = 39, CityPristanFan = 40, Count
    };

    // Values are kept in sync with the reflected enums in MedievalVillageTypes.h.
    enum class EDistrictType : std::uint8_t
    {
        Auto = 0, Residential, Market, Industrial, Noble, Poor, Religious, Harbor, Military, Count
    };

    enum class EArchitectureStyle : std::uint8_t
    {
        Auto = 0, Medieval, TimberFrame, Gothic, Steampunk, Count
    };

    enum class ELandscapeMode : std::uint8_t
    {
        None = 0, Snap, Conform, Count
    };

    enum class EDeformationMode : std::uint8_t
    {
        None = 0, Roads, RoadsAndStream, BuildingPads, RoadsPadsAndStream, FlattenSettlement, StreamOnly, Count
    };

    struct FPath
    {
        std::vector<FVector3> Points;
        bool bClosed = false;
    };

    struct FSettings
    {
        int HouseCount = -1;
        int TreeCount = 24;
        float Radius = -1.0f;
        float HouseScale = 1.0f;
        float TreeScale = 1.0f;
        float TowerScale = 1.0f;
        float WellScale = 1.0f;
        float FenceScale = 1.0f;
        int Seed = 1337;
        bool bGround = true;
        bool bRoads = true;
        bool bTower = true;
        bool bWell = true;
        bool bTrees = true;
        bool bFences = true;
        bool bProps = true;
        bool bDetails = true;
        bool bInteriors = true;
        bool bStreetDetails = true;
        float SettlementDensity = 1.0f;
        float DetailDensity = 1.0f;
        bool bCourtyards = true;
        bool bStreetFurniture = true;
        bool bInteriorClutter = true;
        bool bRoofDetails = true;
        bool bRoofMeshCustom = false;
        EArchitectureStyle ArchitectureStyle = EArchitectureStyle::Auto;
        bool bWallMeshCustom = false;
        bool bHouseWhole = false;
        bool bTowerWhole = false;
        bool bWellWhole = false;
        bool bTreeWhole = false;
        bool bFenceWhole = false;
        EFormat Format = EFormat::VillageRing;
        int DistrictCount = 0;
        int CityFloors = 3;
        float StreetWidth = 180.0f;
        float LayoutJitter = 1.0f;
        bool bCityWalls = true;
        bool bCityLandmarks = true;
        bool bWater = true;
        bool bRail = true;
        bool bVeins = true;
        bool bLandmarkWhole = false;
        bool bStationWhole = false;
        bool bCraneWhole = false;
        bool bKilnWhole = false;
        bool bMastWhole = false;
        bool bFireRedoubtWhole = false;
        bool bSpireWhole = false;
        bool bMillWhole = false;
        bool bMineWhole = false;
        bool bHospitalWhole = false;
        bool bUseStreetSplines = false;
        bool bUseStreetSpline2 = false;
        bool bUseStreetSpline3 = false;
        bool bUseStreamSpline = false;
        bool bReplaceProceduralRoads = false;
        bool bReplaceProceduralWater = false;
        bool bStreamBridges = true;
        bool bHistoricalLayout = false;
        bool bAlignHousesToStreets = true;
        bool bRealisticHouseScale = true;
        bool bHideGroundOnLandscape = true;
        ELandscapeMode LandscapeMode = ELandscapeMode::None;
        float LandscapeOffset = 0.0f;
        float LandscapeSampleStep = 150.0f;
        float MaxSlopeDegrees = 18.0f;
        float SplineSampleStep = 250.0f;
        float StreamWidth = 220.0f;
        float StreamDepth = 100.0f;
        float StreamBankWidth = 60.0f;
        float HousePathClearance = 100.0f;
        EDeformationMode DeformationMode = EDeformationMode::None;
        float DeformationBlendWidth = 400.0f;
        float BuildingPadRadius = 300.0f;
        float FlattenHeightOffset = 0.0f;
        std::array<EDistrictType, 8> DistrictTypes{};
        std::array<bool, 8> DistrictHouseMeshes{};
        std::array<bool, 4> HouseVariants{};
        bool bHouseFloorWhole = false;
        bool bHouseRoofWhole = false;
        // Local-space bounds of the effective wall/road meshes; defaults are the 100 cm engine cube.
        FVector3 CityWallMeshSize{100.0f, 100.0f, 100.0f};
        FVector3 CityWallMeshCenter;
        FVector3 RoadMeshSize{100.0f, 100.0f, 100.0f};
        FVector3 RoadMeshCenter;
        bool bCityWallMeshCustom = false;
        bool bRoadMeshCustom = false;
        std::vector<FPath> Streets;
        FPath Stream;
    };

    struct FItem
    {
        ERole Role = ERole::Count;
        FVector3 Location;
        FVector3 Scale{1.0f, 1.0f, 1.0f};
        float Pitch = 0.0f;
        float Yaw = 0.0f;
        float Roll = 0.0f;
        int Seed = 0;
        int District = 0;
        int HouseIndex = -1;
        FVector3 HouseAnchor{};
        int HouseVariant = 0;
        EDistrictType DistrictType = EDistrictType::Residential;
        bool bSplineGenerated = false;
        FVector3 TerrainNormal{0.0f, 0.0f, 1.0f};
        float SplineOffset = 0.0f;
        // Explicit visual endpoints survive mesh-pivot compensation and non-uniform mesh scaling.
        bool bHasSegment = false;
        FVector3 SegmentA{};
        FVector3 SegmentB{};
        float SegmentWidth = 0.0f;
        float SegmentHeight = 0.0f;
        bool bTerrainProjected = false;
        bool bWallModule = false;
        EArchitectureStyle Architecture = EArchitectureStyle::Medieval;
        bool bYardDressing = false;
        bool bDressingFromSpline = false;
        bool bDressingFromPlaza = false;
        FVector3 DressingAnchor{};
    };

    inline constexpr float Pi = 3.14159265358979323846f;
    inline constexpr float LargeCityRadius = 337500.0f;
    inline constexpr float LargeCityThreshold = 112500.0f;
    inline constexpr int LargeCityHouseLimit = 2400;
    inline constexpr float WaltAspect = 0.82f;

    inline bool IsLargeCityFormat(EFormat Format)
    {
        return Format == EFormat::CityWaltConcentric || Format == EFormat::CityPristanFan;
    }

    inline bool IsWaltLarge(EFormat Format)
    {
        return Format == EFormat::CityConcentric || Format == EFormat::CityWaltConcentric;
    }

    inline bool IsPristanLarge(EFormat Format)
    {
        return Format == EFormat::CityCanal || Format == EFormat::CityPristanFan;
    }

    inline bool IsLargeCity(const FSettings& S)
    {
        return IsLargeCityFormat(S.Format) || ((IsWaltLarge(S.Format) || IsPristanLarge(S.Format)) && S.Radius >= LargeCityThreshold);
    }

    inline int ClampInt(int Value, int Min, int Max)
    {
        return Value < Min ? Min : (Value > Max ? Max : Value);
    }

    inline float ClampFloat(float Value, float Min, float Max)
    {
        return Value < Min ? Min : (Value > Max ? Max : Value);
    }

    inline float Finite(float Value, float Default)
    {
        return std::isfinite(Value) ? Value : Default;
    }

    inline bool IsVillage(EFormat Format)
    {
        return Format <= EFormat::VillageHill || Format == EFormat::VillageSteppeFort ||
            Format == EFormat::VillageMarshPump || Format == EFormat::VillageSteppeMill;
    }

    inline bool IsTown(EFormat Format)
    {
        return Format == EFormat::TownGrid || Format == EFormat::TownFort || Format == EFormat::TownMarket ||
            Format == EFormat::TownIndustrial || Format == EFormat::TownDunes || Format == EFormat::TownMushroom ||
            Format == EFormat::TownKapishcheRing || Format == EFormat::TownKapishcheCamps || Format == EFormat::TownDunesCaravan ||
            Format == EFormat::TownLowlandsBoiling || Format == EFormat::TownBaronyCastle || Format == EFormat::TownBaronyCove ||
            Format == EFormat::TownSteppeRing || Format == EFormat::TownCrossingFerry || Format == EFormat::TownGovernorate;
    }

    inline bool IsCity(EFormat Format)
    {
        return !IsVillage(Format) && !IsTown(Format) && Format < EFormat::Count;
    }

    inline int DefaultHouses(EFormat Format, float Radius = -1.0f)
    {
        if (IsLargeCityFormat(Format) || ((IsWaltLarge(Format) || IsPristanLarge(Format)) && Radius >= LargeCityThreshold))
        {
            const float R = Radius < 0.0f ? LargeCityRadius : Radius;
            const float Ratio = R / LargeCityRadius;
            float Val = std::floor(1200.0f * Ratio * Ratio + 0.5f);
            if (IsPristanLarge(Format)) Val = std::min(Val, 1020.0f);
            return ClampInt(static_cast<int>(Val), 160, LargeCityHouseLimit);
        }
        switch (Format)
        {
            case EFormat::VillageRing: return 36;
            case EFormat::VillageStation: return 24;
            case EFormat::VillageHill: case EFormat::VillageSteppeMill: return 20;
            case EFormat::VillageSteppeFort: case EFormat::VillageMarshPump: return 32;
            case EFormat::VillageClearing: return 22;
            case EFormat::VillageRiver: return 28;
            case EFormat::VillageMarsh: return 32;
            case EFormat::TownGrid: return 112;
            case EFormat::TownFort: case EFormat::TownMarket: case EFormat::TownIndustrial: return 80;
            case EFormat::TownDunesCaravan: return 48;
            case EFormat::TownCrossingFerry: return 56;
            case EFormat::TownKapishcheRing: case EFormat::TownLowlandsBoiling: case EFormat::TownGovernorate: return 48;
            case EFormat::TownKapishcheCamps: case EFormat::TownBaronyCove: return 24;
            case EFormat::TownBaronyCastle: return 32;
            case EFormat::TownSteppeRing: return 112;
            case EFormat::CityCapital: return 104;
            case EFormat::CityCapitalVertical: return 96;
            case EFormat::CityShrineRing: return 48;
            case EFormat::TownDunes: return 40;
            case EFormat::TownMushroom: return 48;
            case EFormat::CityGrid: return 160;
            case EFormat::CityCrossingDyuker: return 96;
            case EFormat::CityGovernorateFactory: return 112;
            case EFormat::CityRadial: return 128;
            case EFormat::CityOkoCathedral: return 80;
            case EFormat::CityConcentric: return 140;
            case EFormat::CityIslands: case EFormat::CityTerraces: return 96;
            case EFormat::CityCanal: case EFormat::CityHarbor: return 64;
            case EFormat::CityTwoShores: return 58;
            case EFormat::CityGlacier: return 56;
            default: return 48;
        }
    }

    inline float DefaultRadius(EFormat Format)
    {
        // The 1890-2240 uu blocks need four and a half times the old ring:
        // band gaps stay solver-tight while the settlement grows with them.
        if (Format == EFormat::VillageHill || Format == EFormat::VillageSteppeMill || Format == EFormat::VillageMarsh) return 16200.0f;
        if (IsVillage(Format)) return 8100.0f;
        // The steppe ring needs deeper bands than the other towns: seven
        // rings of wide blocks with solver gaps fit in this radius.
        if (Format == EFormat::TownSteppeRing) return 24000.0f;
        if (IsTown(Format)) return 14400.0f;
        if (IsLargeCityFormat(Format)) return LargeCityRadius;
        if (Format == EFormat::CityCapital || Format == EFormat::CityCapitalVertical) return 29250.0f;
        return 22500.0f;
    }

    inline int DefaultDistricts(EFormat Format)
    {
        switch (Format)
        {
            case EFormat::CityGrid: case EFormat::CityCanal: case EFormat::CityIslands: case EFormat::CityShrineRing:
            case EFormat::CityOkoCathedral: case EFormat::CityCapitalVertical: case EFormat::CityGovernorateFactory: return 4;
            case EFormat::CityRadial: case EFormat::CityCapital: return 8;
            case EFormat::CityConcentric: case EFormat::CityTerraces: case EFormat::CityGlacier: case EFormat::CityHarbor:
            case EFormat::CityWaltConcentric: case EFormat::CityPristanFan: return 3;
            case EFormat::CityTwoShores: case EFormat::TownBaronyCastle: case EFormat::TownGovernorate: case EFormat::CityCrossingDyuker: return 2;
            case EFormat::TownKapishcheCamps: return 3;
            case EFormat::TownCrossingFerry: return 5;
            case EFormat::TownSteppeRing: return 8;
            case EFormat::TownGrid: case EFormat::TownFort: case EFormat::TownMarket: case EFormat::TownIndustrial: return 2;
            default: return 0;
        }
    }

    inline int FloorsFor(const FSettings& S)
    {
        return IsVillage(S.Format) ? 1 : (IsTown(S.Format) ? 2 : S.CityFloors);
    }

    inline bool UsesWater(EFormat Format)
    {
        return Format == EFormat::VillageRiver || Format == EFormat::VillageMarsh || Format == EFormat::CityCanal ||
            Format == EFormat::CityIslands || Format == EFormat::CityTwoShores || Format == EFormat::CityGlacier || Format == EFormat::CityHarbor ||
            Format == EFormat::CityTerraces || Format == EFormat::CityShrineRing || Format == EFormat::TownKapishcheRing ||
            Format == EFormat::TownKapishcheCamps || Format == EFormat::TownBaronyCastle || Format == EFormat::TownBaronyCove ||
            Format == EFormat::VillageMarshPump || Format == EFormat::CityOkoCathedral || Format == EFormat::CityCrossingDyuker ||
            Format == EFormat::TownCrossingFerry || Format == EFormat::TownGovernorate || Format == EFormat::CityGovernorateFactory ||
            Format == EFormat::CityConcentric || Format == EFormat::CityCapitalVertical || IsLargeCityFormat(Format);
    }

    inline bool UsesRail(EFormat Format)
    {
        return Format == EFormat::VillageStation || Format == EFormat::TownFort || Format == EFormat::TownIndustrial ||
            Format == EFormat::CityGrid || Format == EFormat::CityCapital || Format == EFormat::CityHarbor ||
            Format == EFormat::VillageRiver || Format == EFormat::TownDunes || Format == EFormat::TownLowlandsBoiling ||
            Format == EFormat::TownKapishcheRing || Format == EFormat::TownKapishcheCamps || Format == EFormat::TownSteppeRing ||
            Format == EFormat::VillageSteppeFort || Format == EFormat::VillageMarshPump || Format == EFormat::CityShrineRing ||
            Format == EFormat::CityOkoCathedral || Format == EFormat::CityCrossingDyuker || Format == EFormat::TownCrossingFerry ||
            Format == EFormat::CityCapitalVertical || Format == EFormat::TownGovernorate || Format == EFormat::CityGovernorateFactory ||
            Format == EFormat::CityCanal || Format == EFormat::CityIslands || Format == EFormat::CityPristanFan;
    }

    inline bool UsesMarket(EFormat Format)
    {
        return Format == EFormat::TownMarket || Format == EFormat::TownGrid || Format == EFormat::CityGrid ||
            Format == EFormat::CityRadial || Format == EFormat::CityCanal || Format == EFormat::CityHarbor || Format == EFormat::CityCapital ||
            Format == EFormat::TownKapishcheRing || Format == EFormat::TownKapishcheCamps || Format == EFormat::TownDunesCaravan ||
            Format == EFormat::TownBaronyCastle || Format == EFormat::TownBaronyCove || Format == EFormat::TownSteppeRing ||
            Format == EFormat::TownGovernorate || Format == EFormat::CityIslands || Format == EFormat::CityCapitalVertical || Format == EFormat::CityOkoCathedral || IsLargeCityFormat(Format);
    }

    inline bool IsMillHamlet(EFormat Format)
    {
        return Format == EFormat::VillageSteppeMill;
    }

    inline bool IsLowlands(EFormat Format)
    {
        return Format == EFormat::TownMushroom || Format == EFormat::TownLowlandsBoiling;
    }

    inline bool IsCapital(EFormat Format)
    {
        return Format == EFormat::CityCapital || Format == EFormat::CityCapitalVertical;
    }

    inline bool IsPristan(EFormat Format)
    {
        return Format == EFormat::CityCanal || Format == EFormat::CityIslands || Format == EFormat::CityHarbor || Format == EFormat::CityPristanFan;
    }

    inline bool HasGenericWalls(EFormat Format)
    {
        return Format == EFormat::TownFort || Format == EFormat::CityGrid ||
            Format == EFormat::CityRadial || Format == EFormat::CityConcentric || IsCapital(Format) || IsLargeCityFormat(Format);
    }

    inline bool HasSpecialLandmark(EFormat Format)
    {
        return Format == EFormat::VillageSteppeMill || Format == EFormat::TownDunes ||
            Format == EFormat::TownKapishcheRing || Format == EFormat::TownKapishcheCamps || Format == EFormat::TownSteppeRing ||
            Format == EFormat::CityShrineRing || Format == EFormat::CityOkoCathedral || Format == EFormat::CityCrossingDyuker ||
            Format == EFormat::TownCrossingFerry || Format == EFormat::CityGovernorateFactory || Format == EFormat::VillageMarshPump ||
            Format == EFormat::TownDunesCaravan || Format == EFormat::TownLowlandsBoiling || Format == EFormat::TownBaronyCove ||
            Format == EFormat::TownGovernorate || Format == EFormat::CityTwoShores || Format == EFormat::CityGlacier || Format == EFormat::CityIslands || Format == EFormat::CityCapitalVertical || Format == EFormat::CityRadial || IsLargeCityFormat(Format);
    }

    inline bool HasWell(EFormat Format)
    {
        return Format == EFormat::VillageClearing || Format == EFormat::VillageHill || IsMillHamlet(Format) || Format == EFormat::VillageSteppeFort;
    }

    inline int SteppeRings(int Houses)
    {
        // Deeper bands for the wider 24000 uu steppe ring: four to five
        // rings keep the 2240 uu blocks a solver gap apart.
        const int Desired = Houses >= 72 ? 7 : Houses >= 48 ? 5 : Houses >= 32 ? 4 : 3;
        return Houses < Desired ? (Houses < 1 ? 1 : Houses) : Desired;
    }

    inline int CapitalTiers(int Districts)
    {
        return ClampInt(Districts > 0 ? Districts : 4, 2, 5);
    }

    inline FSettings Sanitize(FSettings Settings)
    {
        if (Settings.Format >= EFormat::Count) Settings.Format = EFormat::VillageRing;
        if ((IsWaltLarge(Settings.Format) || IsPristanLarge(Settings.Format)) && Settings.HouseCount > 160 && Settings.Radius < 0.0f) Settings.Radius = LargeCityRadius;
        Settings.Radius = !std::isfinite(Settings.Radius) || Settings.Radius < 0.0f ? DefaultRadius(Settings.Format) : ClampFloat(Settings.Radius, 1000.0f, LargeCityRadius);
        Settings.HouseCount = Settings.HouseCount < 0 ? DefaultHouses(Settings.Format, Settings.Radius) : ClampInt(Settings.HouseCount, 0, IsLargeCity(Settings) ? LargeCityHouseLimit : 160);
        Settings.TreeCount = ClampInt(Settings.TreeCount, 0, 100);
        Settings.HouseScale = ClampFloat(Finite(Settings.HouseScale, 1.0f), 0.5f, 2.0f);
        Settings.TreeScale = ClampFloat(Finite(Settings.TreeScale, 1.0f), 0.5f, 2.0f);
        Settings.TowerScale = ClampFloat(Finite(Settings.TowerScale, 1.0f), 0.5f, 2.0f);
        Settings.WellScale = ClampFloat(Finite(Settings.WellScale, 1.0f), 0.5f, 2.0f);
        Settings.FenceScale = ClampFloat(Finite(Settings.FenceScale, 1.0f), 0.5f, 2.0f);
        Settings.DistrictCount = Settings.DistrictCount <= 0 ? DefaultDistricts(Settings.Format) : ClampInt(Settings.DistrictCount, 0, 8);
        Settings.CityFloors = ClampInt(Settings.CityFloors, 1, 8);
        Settings.StreetWidth = ClampFloat(Finite(Settings.StreetWidth, 180.0f), 80.0f, 600.0f);
        Settings.LayoutJitter = ClampFloat(Finite(Settings.LayoutJitter, 1.0f), 0.0f, 1.0f);
        Settings.SettlementDensity = ClampFloat(Finite(Settings.SettlementDensity, 1.0f), 0.0f, 2.0f);
        Settings.DetailDensity = ClampFloat(Finite(Settings.DetailDensity, 1.0f), 0.0f, 2.0f);
        if (Settings.LandscapeMode >= ELandscapeMode::Count) Settings.LandscapeMode = ELandscapeMode::None;
        if (Settings.DeformationMode >= EDeformationMode::Count) Settings.DeformationMode = EDeformationMode::None;
        if (Settings.ArchitectureStyle >= EArchitectureStyle::Count) Settings.ArchitectureStyle = EArchitectureStyle::Auto;
        Settings.LandscapeOffset = ClampFloat(Finite(Settings.LandscapeOffset, 0.0f), -10000.0f, 10000.0f);
        Settings.LandscapeSampleStep = ClampFloat(Finite(Settings.LandscapeSampleStep, 150.0f), 25.0f, 2000.0f);
        Settings.MaxSlopeDegrees = ClampFloat(Finite(Settings.MaxSlopeDegrees, 18.0f), 0.0f, 60.0f);
        Settings.SplineSampleStep = ClampFloat(Finite(Settings.SplineSampleStep, 250.0f), 25.0f, 2000.0f);
        Settings.StreamWidth = ClampFloat(Finite(Settings.StreamWidth, 220.0f), 50.0f, 1500.0f);
        Settings.StreamDepth = ClampFloat(Finite(Settings.StreamDepth, 100.0f), 0.0f, 1000.0f);
        Settings.StreamBankWidth = ClampFloat(Finite(Settings.StreamBankWidth, 60.0f), 20.0f, 300.0f);
        Settings.HousePathClearance = ClampFloat(Finite(Settings.HousePathClearance, 100.0f), 0.0f, 1000.0f);
        Settings.DeformationBlendWidth = ClampFloat(Finite(Settings.DeformationBlendWidth, 400.0f), 0.0f, 3000.0f);
        Settings.BuildingPadRadius = ClampFloat(Finite(Settings.BuildingPadRadius, 300.0f), 0.0f, 1500.0f);
        Settings.FlattenHeightOffset = ClampFloat(Finite(Settings.FlattenHeightOffset, 0.0f), -5000.0f, 5000.0f);
        const auto MeshSize = [](FVector3 Size)
        {
            const auto Axis = [](float Value) { return ClampFloat(Finite(Value, 100.0f), 1.0f, 100000.0f); };
            return FVector3{Axis(Size.X), Axis(Size.Y), Axis(Size.Z)};
        };
        const auto MeshCenter = [](FVector3 Center)
        {
            return FVector3{ClampFloat(Finite(Center.X, 0.0f), -100000.0f, 100000.0f), ClampFloat(Finite(Center.Y, 0.0f), -100000.0f, 100000.0f), ClampFloat(Finite(Center.Z, 0.0f), -100000.0f, 100000.0f)};
        };
        Settings.CityWallMeshSize = MeshSize(Settings.CityWallMeshSize); Settings.CityWallMeshCenter = MeshCenter(Settings.CityWallMeshCenter);
        Settings.RoadMeshSize = MeshSize(Settings.RoadMeshSize); Settings.RoadMeshCenter = MeshCenter(Settings.RoadMeshCenter);
        for (EDistrictType& Type : Settings.DistrictTypes) if (Type >= EDistrictType::Count) Type = EDistrictType::Auto;
        return Settings;
    }

    inline std::uint32_t Mix(std::uint32_t Value)
    {
        Value ^= Value >> 16;
        Value *= 0x7feb352du;
        Value ^= Value >> 15;
        Value *= 0x846ca68bu;
        return Value ^ (Value >> 16);
    }

    inline std::uint32_t Hash(int Seed, int Index)
    {
        return Mix(static_cast<std::uint32_t>(Seed) ^ (static_cast<std::uint32_t>(Index) + 0x9e3779b9u + (static_cast<std::uint32_t>(Seed) << 6) + (static_cast<std::uint32_t>(Seed) >> 2)));
    }

    inline int PointSeed(int Seed, int Index)
    {
        const std::uint32_t Value = Hash(Seed, Index);
        return static_cast<int>(Value & 0x7fffffffu);
    }

    inline float Unit(int Seed, int Index)
    {
        return static_cast<float>(Hash(Seed, Index) & 0x00ffffffu) / 16777215.0f;
    }

    inline FVector3 RotateLocal(const FVector3& Position, float Yaw)
    {
        const float Radians = Yaw * Pi / 180.0f;
        const float C = std::cos(Radians);
        const float S = std::sin(Radians);
        return {Position.X * C - Position.Y * S, Position.X * S + Position.Y * C, Position.Z};
    }

    inline FVector3 Add(const FVector3& A, const FVector3& B)
    {
        return {A.X + B.X, A.Y + B.Y, A.Z + B.Z};
    }

    inline float EffectiveHouseScale(const FSettings& Settings, int RingCount, float RingRadius)
    {
        if (RingCount <= 1)
        {
            return Settings.bRealisticHouseScale && Settings.HouseScale < 1.0f ? 1.0f : Settings.HouseScale;
        }
        const float Available = (2.0f * Pi * RingRadius / static_cast<float>(RingCount)) / 420.0f;
        const float Minimum = Settings.bRealisticHouseScale ? 1.0f : 0.5f;
        return ClampFloat(Settings.HouseScale, Minimum, Available < Minimum ? Minimum : Available);
    }

    inline bool HasWholeHouse(const FSettings& S, int Index, int District);

    struct FPlot
    {
        FVector3 Center;
        float Yaw = 0.0f;
        float Scale = 1.0f;
        int District = 0;
    };

    template <typename TEmit>
    inline void BuildHouse(const FSettings& S, const FPlot& Plot, int Index, TEmit&& EmitItem, int District = -1);

    template <typename TEmit>
    inline void BuildVillageRing(const FSettings& InSettings, TEmit&& Emit)
    {
        const FSettings S = Sanitize(InSettings);
        int Serial = 0;
        const auto EmitItem = [&](ERole Role, const FVector3& Location, const FVector3& Scale, float Pitch = 0.0f, float Yaw = 0.0f, float Roll = 0.0f, int HouseIndex = -1, const FVector3& HouseAnchor = {})
        {
            Emit(FItem{Role, Location, Scale, Pitch, Yaw, Roll, PointSeed(S.Seed, Serial), 0, HouseIndex, HouseAnchor});
            ++Serial;
        };

        const auto EmitLocal = [&](ERole Role, const FVector3& Center, float Yaw, const FVector3& Local, const FVector3& Scale, float Pitch = 0.0f, float LocalYaw = 0.0f, float Roll = 0.0f)
        {
            EmitItem(Role, Add(Center, RotateLocal(Local, Yaw)), Scale, Pitch, Yaw + LocalYaw, Roll);
        };

        if (S.bGround)
        {
            EmitItem(ERole::Ground, {0.0f, 0.0f, -10.0f}, {S.Radius * 5.4f / 100.0f, S.Radius * 5.4f / 100.0f, 0.20f});
        }

        if (S.bRoads)
        {
            EmitItem(ERole::Road, {0.0f, 0.0f, 2.0f}, {S.Radius * 1.78f / 100.0f, S.StreetWidth / 100.0f, 0.10f});
            EmitItem(ERole::Road, {0.0f, 0.0f, 2.0f}, {S.StreetWidth / 100.0f, S.Radius * 1.78f / 100.0f, 0.10f});
            EmitItem(ERole::Plaza, {0.0f, 0.0f, 4.0f}, {28.0f, 28.0f, 0.12f});
        }

        // Arc-fill rings: each ring hosts as many 2240 uu fronts as its
        // circumference allows, so the rows line the ring streets like the
        // reference circular town. The three-quarter-step phase keeps the
        // inner row clear of the gate tower and leaves the cross-road
        // corridors open on every axis.
        int RingCountTotal = 0;
        for (int Index = 0; Index < S.HouseCount;)
        {
            const int Ring = RingCountTotal;
            const float RingRadius = S.Radius * (Ring == 0 ? 1.03f : (Ring == 1 ? 1.58f : 2.10f + 0.40f * static_cast<float>(Ring - 2)));
            // Arcs must keep the yard dressing deterministic: the inner
            // ring holds 16 fronts (3276 uu step) and outer rings 20
            // (4021 uu step), the envelopes that stay seed-stable.
            const float RingGap = Ring == 0 ? 1000.0f : 1700.0f;
            const int Capacity = std::max(1, static_cast<int>(2.0f * Pi * RingRadius / (2240.0f + RingGap)));
            const int RingCount = std::min(Capacity, S.HouseCount - Index);
            const float Step = 360.0f / static_cast<float>(RingCount);
            for (int RingIndex = 0; RingIndex < RingCount; ++RingIndex, ++Index)
            {
                const float Angle = 0.75f * Step + Step * static_cast<float>(RingIndex);
                const float Radians = Angle * Pi / 180.0f;
                const float Jitter = (Unit(S.Seed, 1000 + Index) - 0.5f) * S.Radius * 0.025f * S.LayoutJitter;
                const FVector3 Center{std::cos(Radians) * (RingRadius + Jitter), std::sin(Radians) * (RingRadius + Jitter), 0.0f};
                const float Facing = Angle + 180.0f;
                const float Scale = EffectiveHouseScale(S, RingCount, RingRadius);
                const auto EmitHouse = [&](ERole Role, const FVector3& Location, const FVector3& ItemScale, float Pitch, float Yaw, float Roll, int District, int HouseIndex, const FVector3& Anchor)
                {
                    (void)District;
                    EmitItem(Role, Location, ItemScale, Pitch, Yaw, Roll, HouseIndex, Anchor);
                };
                BuildHouse(S, FPlot{Center, Facing, Scale, 0}, Index, EmitHouse, 0);
            }
            ++RingCountTotal;
        }

        if (S.bWell)
        {
            const FVector3 Well{0.0f, 0.0f, 0.0f};
            if (S.bWellWhole)
            {
                EmitItem(ERole::Well, Well, {S.WellScale, S.WellScale, S.WellScale});
            }
            else
            {
                EmitItem(ERole::WellBase, {0.0f, 0.0f, 45.0f * S.WellScale}, {1.8f * S.WellScale, 1.8f * S.WellScale, 0.9f * S.WellScale});
                EmitItem(ERole::WellWater, {0.0f, 0.0f, 92.0f * S.WellScale}, {1.2f * S.WellScale, 1.2f * S.WellScale, 0.08f * S.WellScale});
                EmitItem(ERole::WellPost, {-60.0f * S.WellScale, 0.0f, 135.0f * S.WellScale}, {0.2f * S.WellScale, 0.2f * S.WellScale, 2.7f * S.WellScale});
                EmitItem(ERole::WellPost, {60.0f * S.WellScale, 0.0f, 135.0f * S.WellScale}, {0.2f * S.WellScale, 0.2f * S.WellScale, 2.7f * S.WellScale});
                EmitItem(ERole::WellRoof, {0.0f, 0.0f, 270.0f * S.WellScale}, {2.4f * S.WellScale, 2.4f * S.WellScale, 1.1f * S.WellScale});
            }
        }

        if (S.bTower)
        {
            const FVector3 Tower{S.Radius * 1.05f, 0.0f, 0.0f};
            if (S.bTowerWhole)
            {
                EmitItem(ERole::Tower, Tower, {S.TowerScale, S.TowerScale, S.TowerScale}, 0.0f, 180.0f);
            }
            else
            {
                EmitItem(ERole::TowerWall, {Tower.X, 0.0f, 300.0f * S.TowerScale}, {2.8f * S.TowerScale, 2.8f * S.TowerScale, 6.0f * S.TowerScale}, 0.0f, 180.0f);
                EmitItem(ERole::TowerRoof, {Tower.X, 0.0f, 680.0f * S.TowerScale}, {4.0f * S.TowerScale, 4.0f * S.TowerScale, 2.8f * S.TowerScale});
                if (S.bInteriors)
                {
                    EmitItem(ERole::Foundation, {Tower.X, 0.0f, 4.0f * S.TowerScale}, {2.7f * S.TowerScale, 2.7f * S.TowerScale, 0.12f * S.TowerScale});
                    EmitItem(ERole::InteriorFloor, {Tower.X, 0.0f, 300.0f * S.TowerScale}, {2.6f * S.TowerScale, 2.6f * S.TowerScale, 0.12f * S.TowerScale});
                    EmitItem(ERole::InteriorCeiling, {Tower.X, 0.0f, 590.0f * S.TowerScale}, {2.6f * S.TowerScale, 2.6f * S.TowerScale, 0.12f * S.TowerScale});
                    EmitItem(ERole::Stair, {Tower.X - 60.0f * S.TowerScale, -65.0f * S.TowerScale, 150.0f * S.TowerScale}, {1.1f * S.TowerScale, 0.9f * S.TowerScale, 3.0f * S.TowerScale});
                }
                if (S.bDetails)
                {
                    EmitItem(ERole::Door, {Tower.X - 138.0f * S.TowerScale, -43.0f * S.TowerScale, 95.0f * S.TowerScale}, {0.15f * S.TowerScale, 0.8f * S.TowerScale, 1.9f * S.TowerScale}, 0.0f, 100.0f);
                    EmitItem(ERole::Window, {Tower.X - 142.0f * S.TowerScale, 0.0f, 474.0f * S.TowerScale}, {0.10f * S.TowerScale, 0.5f * S.TowerScale, 0.8f * S.TowerScale}, 0.0f, 180.0f);
                }
            }
        }

        if (S.bTrees)
        {
            for (int Index = 0; Index < S.TreeCount; ++Index)
            {
                const float Angle = 12.0f + 360.0f * static_cast<float>(Index) / static_cast<float>(S.TreeCount);
                const float Radians = Angle * Pi / 180.0f;
                const float Jitter = (Unit(S.Seed, 3000 + Index) - 0.5f) * S.Radius * 0.05f;
                const float Radius = S.Radius * (RingCountTotal <= 2 ? 1.95f : 2.40f) + Jitter;
                const FVector3 Tree{std::cos(Radians) * Radius, std::sin(Radians) * Radius, 0.0f};
                const float Variation = 0.85f + Unit(S.Seed, 4000 + Index) * 0.35f;
                const float Scale = S.TreeScale * Variation;
                if (S.bTreeWhole)
                {
                    EmitItem(ERole::Tree, Tree, {Scale, Scale, Scale}, 0.0f, Unit(S.Seed, 5000 + Index) * 360.0f);
                }
                else
                {
                    EmitItem(ERole::Trunk, {Tree.X, Tree.Y, 140.0f * Scale}, {0.55f * Scale, 0.55f * Scale, 2.8f * Scale});
                    EmitItem(ERole::Canopy, {Tree.X, Tree.Y, 350.0f * Scale}, {2.8f * Scale, 2.8f * Scale, 4.4f * Scale});
                    EmitItem(ERole::Canopy, {Tree.X, Tree.Y, 460.0f * Scale}, {2.15f * Scale, 2.15f * Scale, 3.3f * Scale});
                }
            }
        }

        if (S.bFences)
        {
            const int Segments = ClampInt(static_cast<int>(S.Radius / 95.0f), 16, 48);
            for (int Index = 0; Index < Segments; ++Index)
            {
                const float Angle = 360.0f * static_cast<float>(Index) / static_cast<float>(Segments);
                if (S.bTower && (Angle < 8.0f || Angle > 352.0f))
                {
                    continue;
                }
                const float Radians = Angle * Pi / 180.0f;
                const FVector3 Center{std::cos(Radians) * S.Radius * (RingCountTotal <= 2 ? 2.01f : 2.46f), std::sin(Radians) * S.Radius * (RingCountTotal <= 2 ? 2.01f : 2.46f), 0.0f};
                if (S.bFenceWhole)
                {
                    EmitItem(ERole::Fence, Center, {S.FenceScale, S.FenceScale, S.FenceScale}, 0.0f, Angle + 90.0f);
                }
                else
                {
                    EmitItem(ERole::FenceRail, {Center.X, Center.Y, 65.0f * S.FenceScale}, {1.8f * S.FenceScale, 0.18f * S.FenceScale, 0.16f * S.FenceScale}, 0.0f, Angle + 90.0f);
                    EmitItem(ERole::FenceRail, {Center.X, Center.Y, 105.0f * S.FenceScale}, {1.8f * S.FenceScale, 0.18f * S.FenceScale, 0.16f * S.FenceScale}, 0.0f, Angle + 90.0f);
                    EmitLocal(ERole::FencePost, Center, Angle + 90.0f, {-85.0f * S.FenceScale, 0.0f, 75.0f * S.FenceScale}, {0.22f * S.FenceScale, 0.22f * S.FenceScale, 1.5f * S.FenceScale});
                    EmitLocal(ERole::FencePost, Center, Angle + 90.0f, {85.0f * S.FenceScale, 0.0f, 75.0f * S.FenceScale}, {0.22f * S.FenceScale, 0.22f * S.FenceScale, 1.5f * S.FenceScale});
                }
            }
        }

        if (S.bVeins)
        {
            const FVector3 Vein{-S.Radius * 0.72f, -S.Radius * 0.72f, 0.0f};
            EmitItem(ERole::Vein, {Vein.X, Vein.Y, 100.0f}, {1.25f, 1.25f, 2.0f});
            if (S.bFences)
            {
                for (int Index = 0; Index < 4; ++Index)
                {
                    const float Angle = static_cast<float>(Index) * 90.0f;
                    const FVector3 Offset{std::cos(Angle * Pi / 180.0f) * 115.0f, std::sin(Angle * Pi / 180.0f) * 115.0f, 75.0f};
                    EmitItem(ERole::FenceRail, Add(Vein, Offset), {1.8f, 0.18f, 0.16f}, 0.0f, Angle + 90.0f);
                }
            }
        }
    }

    inline float FitScale(float Scale, float Spacing, bool bRealistic = true)
    {
        // 2260 = the widest procedural frontage (2240) plus the solver gap. The lot also carries
        // its yard dressing ring (about 175 uu per scene unit of scale behind each flank) and the
        // neighbour gap, so 1050 uu of every spacing stays reserved for fences, sheds and side
        // props instead of being absorbed by the house itself.
        const float Minimum = bRealistic ? 1.0f : 0.25f;
        const float Usable = Spacing - 1050.0f;
        const float Maximum = Usable / 2260.0f < Minimum ? Minimum : Usable / 2260.0f;
        return ClampFloat(Scale, Minimum, Maximum);
    }

    inline float Degrees(float Radians)
    {
        return Radians * 180.0f / Pi;
    }

    inline FVector3 Polar(float Radius, float Angle, float Z = 0.0f)
    {
        const float Radians = Angle * Pi / 180.0f;
        return {std::cos(Radians) * Radius, std::sin(Radians) * Radius, Z};
    }

    inline int GridSide(int Count, bool bIndustrial = false)
    {
        int Side = static_cast<int>(std::ceil(std::sqrt(static_cast<float>(Count > 0 ? Count : 0))));
        if (Side < 3) Side = 3;
        if (Side % 2 == 0) ++Side;
        // The central streets are never house plots. Industrial grids also reserve their
        // southeast corner; the rounded side must still hold every requested house.
        const auto Capacity = [bIndustrial](int Value)
        {
            const int Excluded = bIndustrial ? Value / 2 - 1 : 0;
            return (Value - 1) * (Value - 1) - Excluded * Excluded;
        };
        while (Capacity(Side) < Count) Side += 2;
        return Side;
    }

    inline FVector3 GridAt(int Index, int Count, float Radius, bool bIndustrial = false)
    {
        if (Count <= 0 || Index < 0 || Index >= Count) return {};
        const int Side = GridSide(Count, bIndustrial);
        const int Mid = Side / 2;
        // A side that would squeeze the step under the 2600 uu street pitch
        // grows the span instead: the grid already reaches past the radius
        // on the diagonal, so the corners keep their room. The pitch keeps
        // half a step between a house row and the street that runs in the
        // gap, which a 2280 pitch no longer does with the wide frontages.
        const float Step = std::max(Radius * 1.68f / static_cast<float>(Side - 1), 2600.0f);
        int Current = 0;
        for (int Row = 0; Row < Side; ++Row)
        {
            for (int Column = 0; Column < Side; ++Column)
            {
                if (Row == Mid || Column == Mid || (bIndustrial && Row > Mid + 1 && Column > Mid + 1)) continue;
                if (Current++ == Index) return {static_cast<float>(Column - Mid) * Step, static_cast<float>(Row - Mid) * Step, 0.0f};
            }
        }
        return {};
    }

    inline FPlot RingPlot(const FSettings& S, int Index, int Count, int Rings, float Inner, float Outer, float Start = 25.0f, float Alternation = 15.0f)
    {
        if (Count <= 0) return {};
        Rings = ClampInt(Rings, 1, 8);
        if (Rings > Count) Rings = Count;
        const int Base = Count / Rings;
        const int Extra = Count % Rings;
        const int Larger = (Base + 1) * Extra;
        const int Ring = Index < Larger ? Index / (Base + 1) : Extra + (Index - Larger) / Base;
        const int InRing = Index < Larger ? Index % (Base + 1) : (Index - Larger) % Base;
        const int RingCount = Base + (Ring < Extra ? 1 : 0);
        const float Radius = S.Radius * (Rings == 1 ? Outer : Inner + (Outer - Inner) * static_cast<float>(Ring) / static_cast<float>(Rings - 1));
        const float Angle = Start + (Ring % 2 ? Alternation : 0.0f) + 360.0f * static_cast<float>(InRing) / static_cast<float>(RingCount);
        return {Polar(Radius, Angle), Angle + 180.0f, FitScale(S.HouseScale, 2.0f * Pi * Radius / static_cast<float>(RingCount), S.bRealisticHouseScale), Ring};
    }

    inline int MarshRings(int Count)
    {
        // Four rings past 32: the 640-wide footprints cap each band at
        // 8 + 14 + 21 + 27 slots around the 3600 uu marsh.
        return Count > 32 ? 4 : (Count > 24 ? 3 : (Count > 16 ? 2 : 1));
    }

    inline float MarshRingRadius(int Ring, int Rings)
    {
        if (Rings == 1) return 0.78f;
        if (Rings == 2) return Ring == 0 ? 0.53f : 0.78f;
        if (Rings == 4)
        {
            // Four bands inside the marsh ring with 712 uu radial gaps
            // (640 depth + solver clearance) at the 3600 uu radius.
            const float Radii4[] = {0.24f, 0.438f, 0.636f, 0.833f};
            return Radii4[ClampInt(Ring, 0, 3)];
        }
        const float Radii[] = {0.3233f, 0.55165f, 0.78f};
        return Radii[ClampInt(Ring, 0, 2)];
    }

        inline std::array<int, 4> MarshRingCounts(int Count)
    {
        std::array<int, 4> Counts{};
        if (Count <= 0) return Counts;
        const int Rings = MarshRings(Count);
        // Fill inside-out with the SAT caps of each band: 6 + 13 + 20 + 26
        // slots keep every 2240-wide footprint solver-gap apart on its ring.
        const int Caps[] = {6, 13, 20, 26};
        int Remaining = Count;
        for (int Ring = 0; Ring < Rings && Remaining > 0; ++Ring)
        {
            Counts[Ring] = std::min(Remaining, Caps[Ring]);
            Remaining -= Counts[Ring];
        }
        if (Remaining > 0) Counts[Rings - 1] += Remaining;
        return Counts;
    }

    inline FPlot RadialPlot(const FSettings& S, int Index, int Count, int Spokes, float Inner = 0.30f, float Outer = 0.82f)
    {
        if (Count <= 0) return {};
        Spokes = ClampInt(Spokes, 1, 8);
        if (Spokes > Count) Spokes = Count;
        const int Spoke = Index % Spokes;
        const int Position = Index / Spokes;
        const int Slots = (Count + Spokes - 1) / Spokes;
        const float Angle = 360.0f * static_cast<float>(Spoke) / static_cast<float>(Spokes);
        const float Radius = S.Radius * (Inner + (Outer - Inner) * (static_cast<float>(Position) + 0.5f) / static_cast<float>(Slots));
        const float Side = Position % 2 ? 1.0f : -1.0f;
        const FVector3 Center = Add(Polar(Radius, Angle), Polar(Radius * 0.17f, Angle + 90.0f * Side));
        return {Center, Angle - 90.0f * Side, FitScale(S.HouseScale, S.Radius * (Outer - Inner) / static_cast<float>(Slots), S.bRealisticHouseScale), Spoke};
    }

    // ---- CityRadial reference geometry (fractions of R) --------------------
    // Ring streets, the river/canal network, landmark zones and the zone
    // density table are shared by the road emitter (BuildSettlement), the
    // plot solver (PlotFor), the wall builder and the canonical feature pass
    // so every layer agrees on one set of constants.
    inline const std::array<float, 4>& CityRadialRingRadii()
    {
        // Four ring streets: the delta ring, the inner boulevard couple in
        // the first band gap and the outer boulevard in the second. The
        // reference's 0.19/0.24 pair squeezes the inner band's escape room,
        // 0.58 sits inside a plot band and the outer 0.955 ring would clip
        // the outer band - the wall at 1.02 R takes that role instead.
        static const std::array<float, 4> Radii = {0.130f, 0.425f, 0.450f, 0.765f};
        return Radii;
    }

    struct FRadialWay
    {
        std::vector<FVector3> Pts;
        float HalfWidth = 0.0f;
    };

    inline std::vector<FRadialWay> CityRadialWaterways(float R)
    {
        std::vector<FRadialWay> Ways;
        const auto Add = [&Ways, R](std::initializer_list<std::pair<float, float>> Norm, float WidthFrac)
        {
            FRadialWay Way;
            Way.HalfWidth = R * WidthFrac * 0.5f;
            Way.Pts.reserve(Norm.size());
            for (const auto& N : Norm) Way.Pts.push_back({N.first * R, N.second * R, 2.0f});
            Ways.push_back(std::move(Way));
        };
        Add({{-0.86f, 1.02f}, {-0.74f, 0.82f}, {-0.60f, 0.62f}, {-0.46f, 0.42f}, {-0.33f, 0.24f}, {-0.19f, 0.10f}, {-0.04f, 0.01f}, {0.02f, -0.20f}, {0.04f, -0.46f}, {0.05f, -0.74f}, {0.06f, -1.06f}}, 0.02125f);
        Add({{-0.02f, 0.01f}, {0.16f, 0.03f}, {0.36f, 0.04f}, {0.58f, 0.05f}, {0.80f, 0.07f}, {1.06f, 0.09f}}, 0.015625f);
        Add({{0.03f, -0.26f}, {0.20f, -0.40f}, {0.38f, -0.56f}, {0.56f, -0.76f}, {0.68f, -1.04f}}, 0.0125f);
        return Ways;
    }

    inline float DistanceToWay(const FVector3& P, const FRadialWay& Way)
    {
        float Best = std::numeric_limits<float>::max();
        for (size_t Index = 1; Index < Way.Pts.size(); ++Index)
        {
            const FVector3& A = Way.Pts[Index - 1];
            const FVector3& B = Way.Pts[Index];
            const float DX = B.X - A.X, DY = B.Y - A.Y;
            const float Len2 = DX * DX + DY * DY;
            float T = Len2 > 1.0f ? ((P.X - A.X) * DX + (P.Y - A.Y) * DY) / Len2 : 0.0f;
            T = T < 0.0f ? 0.0f : (T > 1.0f ? 1.0f : T);
            const float Ex = A.X + DX * T - P.X, Ey = A.Y + DY * T - P.Y;
            Best = std::min(Best, std::sqrt(Ex * Ex + Ey * Ey));
        }
        return Best;
    }

    inline bool NearCityRadialWater(const FVector3& P, const std::vector<FRadialWay>& Ways, float Margin)
    {
        for (const FRadialWay& Way : Ways)
            if (DistanceToWay(P, Way) < Way.HalfWidth + Margin) return true;
        return false;
    }

    struct FRadialZone
    {
        float X, Y, Radius;
    };

    inline const std::array<FRadialZone, 5>& CityRadialZones()
    {
        static const std::array<FRadialZone, 5> Zones = {{{-0.16f, 0.60f, 0.135f}, {0.38f, 0.46f, 0.150f}, {0.31f, -0.09f, 0.046f}, {0.12f, -0.42f, 0.034f}, {0.46f, -0.62f, 0.070f}}};
        return Zones;
    }

    inline bool InCityRadialZone(const FVector3& P, float R, float Pad)
    {
        for (const FRadialZone& Zone : CityRadialZones())
        {
            const float DX = P.X - Zone.X * R, DY = P.Y - Zone.Y * R;
            if (std::sqrt(DX * DX + DY * DY) < Zone.Radius * R + Pad) return true;
        }
        return false;
    }

    // Lot-size density character of the six reference districts, keyed by the
    // absolute angle of the avenue they hang off (reference lots 6200/5000/
    // 3900/5600/6800/5400 uu normalised against the 5483 mean).
    inline float CityRadialZoneFactor(float Angle)
    {
        float A = Angle;
        while (A < 0.0f) A += 360.0f;
        while (A >= 360.0f) A -= 360.0f;
        if (A >= 330.0f || A < 25.0f) return 0.99f;   // Новый град
        if (A < 80.0f) return 1.13f;                  // Парк-Двор
        if (A < 150.0f) return 0.91f;                 // Верхний
        if (A < 215.0f) return 0.71f;                 // Старый град
        if (A < 285.0f) return 1.02f;                 // Ремесленный
        return 1.24f;                                 // Гавань
    }

    struct FRadialRoadPath
    {
        std::vector<FVector3> Pts;
        float Width = 0.0f;
        bool bClosed = false;
    };

    inline std::vector<FRadialRoadPath> CityRadialRoads(float R, float W, int Spokes)
    {
        std::vector<FRadialRoadPath> Roads;
        const auto& Rings = CityRadialRingRadii();
        const float Outer = 0.955f;
        for (size_t Index = 0; Index < Rings.size(); ++Index)
        {
            FRadialRoadPath Ring_;
            Ring_.Width = W;
            Ring_.bClosed = true;
            for (int Step = 0; Step < 48; ++Step)
                Ring_.Pts.push_back(Polar(R * Rings[Index], 360.0f * static_cast<float>(Step) / 48.0f, 3.0f));
            Roads.push_back(std::move(Ring_));
        }
        for (int Index = 0; Index < Spokes; ++Index)
        {
            const float Angle = 360.0f * static_cast<float>(Index) / static_cast<float>(Spokes);
            FRadialRoadPath Spoke_;
            Spoke_.Width = W * 1.15f;
            Spoke_.Pts = {Polar(R * Rings[0] * 0.92f, Angle, 3.0f), Polar(R * Outer, Angle, 3.0f)};
            Roads.push_back(std::move(Spoke_));
            // No sector lanes: between eight avenue rows a lane would sit
            // inside the escape corridor the solver uses to unwrap a pinch,
            // and the second lateral row of the outer bands takes the room
            // instead.
        }
        return Roads;
    }

    struct FRadialSpan
    {
        FVector3 A, B;
        float Width = 0.0f;
        // The walked points of the span: a dry ring arc must be emitted as
        // its polyline, never as one straight chord across the bands.
        std::vector<FVector3> Pts;
    };

    // Walks every road path in short steps and splits it into dry spans and
    // water crossings: a crossing becomes a bridge of its own, exactly like
    // the reference generator's lay_road water-skip, and bridges closer than
    // 0.04 R to each other collapse into one crossing.
    inline void SplitCityRadialRoads(const std::vector<FRadialRoadPath>& Roads, const std::vector<FRadialWay>& Ways, float R,
        std::vector<FRadialSpan>& DryOut, std::vector<FRadialSpan>& BridgeOut)
    {
        const float Step = std::max(60.0f, R * 0.015f);
        const float Dedupe = R * 0.04f;
        for (const FRadialRoadPath& Path : Roads)
        {
            const size_t Count = Path.Pts.size();
            if (Count < 2) continue;
            const size_t Edges = Path.bClosed ? Count : Count - 1;
            bool bInDry = false;
            bool bInWet = false;
            FVector3 DryStart{}, DryEnd{};
            std::vector<FVector3> DryPts;
            for (size_t Edge = 0; Edge < Edges; ++Edge)
            {
                const FVector3& A = Path.Pts[Edge];
                const FVector3& B = Path.Pts[(Edge + 1) % Count];
                const float DX = B.X - A.X, DY = B.Y - A.Y;
                const float Len = std::sqrt(DX * DX + DY * DY);
                if (Len < 1.0f) continue;
                const int Sub = std::max(1, static_cast<int>(Len / Step));
                for (int S = 0; S < Sub; ++S)
                {
                    const float T1 = static_cast<float>(S + 1) / static_cast<float>(Sub);
                    const float T0 = static_cast<float>(S) / static_cast<float>(Sub);
                    const FVector3 P0{A.X + DX * T0, A.Y + DY * T0, A.Z};
                    const FVector3 P1{A.X + DX * T1, A.Y + DY * T1, A.Z};
                    const FVector3 Mid{(P0.X + P1.X) * 0.5f, (P0.Y + P1.Y) * 0.5f, A.Z};
                    bool bWet = false;
                    float WetHalf = 0.0f;
                    for (const FRadialWay& Way : Ways)
                    {
                        if (DistanceToWay(Mid, Way) < Way.HalfWidth + Path.Width * 0.25f)
                        {
                            bWet = true;
                            WetHalf = Way.HalfWidth;
                            break;
                        }
                    }
                    if (!bWet)
                    {
                        if (bInWet) bInWet = false;
                        if (!bInDry) { bInDry = true; DryStart = P0; DryPts.clear(); DryPts.push_back(P0); }
                        DryEnd = P1;
                        DryPts.push_back(P1);
                    }
                    else
                    {
                        if (bInDry)
                        {
                            bInDry = false;
                            const float DryLen = std::sqrt((DryEnd.X - DryStart.X) * (DryEnd.X - DryStart.X) + (DryEnd.Y - DryStart.Y) * (DryEnd.Y - DryStart.Y));
                            if (DryLen >= 1.0f)
                            {
                                DryOut.push_back({DryStart, DryEnd, Path.Width, DryPts});
                            }
                        }
                        if (!bInWet)
                        {
                            bInWet = true;
                            const float BridgeLen = std::min(std::max(WetHalf * 2.3f + R * 0.02f, R * 0.03f), R * 0.12f);
                            const FVector3 Dir{DX / Len, DY / Len, 0.0f};
                            const FVector3 Center = Mid;
                            bool bDuplicate = false;
                            for (const FRadialSpan& Existing : BridgeOut)
                            {
                                const float MX = (Existing.A.X + Existing.B.X) * 0.5f - Center.X;
                                const float MY = (Existing.A.Y + Existing.B.Y) * 0.5f - Center.Y;
                                if (std::sqrt(MX * MX + MY * MY) < Dedupe) { bDuplicate = true; break; }
                            }
                            if (!bDuplicate)
                            {
                                const FVector3 A2{Center.X - Dir.X * BridgeLen * 0.5f, Center.Y - Dir.Y * BridgeLen * 0.5f, 35.0f};
                                const FVector3 B2{Center.X + Dir.X * BridgeLen * 0.5f, Center.Y + Dir.Y * BridgeLen * 0.5f, 35.0f};
                                BridgeOut.push_back({A2, B2, Path.Width * 1.08f, {}});
                            }
                        }
                    }
                }
            }
            if (bInDry)
            {
                const float DryLen = std::sqrt((DryEnd.X - DryStart.X) * (DryEnd.X - DryStart.X) + (DryEnd.Y - DryStart.Y) * (DryEnd.Y - DryStart.Y));
                if (DryLen >= 1.0f)
                {
                    DryOut.push_back({DryStart, DryEnd, Path.Width, DryPts});
                }
            }
        }
    }

    // Points where the water network pierces the city wall, with the outward
    // normal of the waterway: the wall builder flanks each with gate towers.
    struct FRadialWallCrossing
    {
        FVector3 Point;
        FVector3 Normal;
        float HalfWidth;
    };

    inline std::vector<FRadialWallCrossing> CityRadialWallCrossings(float WallR, const std::vector<FRadialWay>& Ways)
    {
        std::vector<FRadialWallCrossing> Crossings;
        for (const FRadialWay& Way : Ways)
        {
            for (size_t Index = 1; Index < Way.Pts.size(); ++Index)
            {
                const FVector3& A = Way.Pts[Index - 1];
                const FVector3& B = Way.Pts[Index];
                const float DX = B.X - A.X, DY = B.Y - A.Y;
                const float FX = A.X, FY = A.Y;
                const float AA = DX * DX + DY * DY;
                if (AA < 1.0f) continue;
                const float BB = 2.0f * (FX * DX + FY * DY);
                const float CC = FX * FX + FY * FY - WallR * WallR;
                const float Disc = BB * BB - 4.0f * AA * CC;
                if (Disc < 0.0f) continue;
                const float SqrtD = std::sqrt(Disc);
                for (float T : {(-BB - SqrtD) / (2.0f * AA), (-BB + SqrtD) / (2.0f * AA)})
                {
                    if (T < 0.0f || T > 1.0f) continue;
                    const FVector3 P{FX + DX * T, FY + DY * T, 0.0f};
                    const float Len = std::sqrt(DX * DX + DY * DY);
                    FRadialWallCrossing Crossing;
                    Crossing.Point = P;
                    Crossing.Normal = {-DY / Len, DX / Len, 0.0f};
                    Crossing.HalfWidth = Way.HalfWidth;
                    Crossings.push_back(Crossing);
                }
            }
        }
        return Crossings;
    }

    inline int VillageLinearRows(EFormat Format, int Count)
    {
        if (Format == EFormat::VillageStation) return Count > 12 ? 4 : 2;
        // Past six houses the bank splits into two rows: a single row of
        // ten would squeeze the 640-wide slots under the solver pitch.
        if (Format == EFormat::VillageRiver) return Count > 48 ? 6 : (Count > 24 ? 4 : (Count > 16 ? 3 : (Count > 6 ? 2 : 1)));
        return 1;
    }

    inline float VillageLinearX(EFormat Format, int Index, int Count, float Radius)
    {
        const int Rows = VillageLinearRows(Format, Count);
        const int Slots = (Count + Rows - 1) / Rows;
        if (Count <= 12) return -0.78f * Radius + 1.56f * Radius * (static_cast<float>(Index / Rows) + 0.5f) / static_cast<float>(Slots);
        // Keep a real gap around the crossing instead of putting the middle house on it.
        const int Columns = Slots + Slots % 2, Half = Columns / 2;
        const int Column = Index / Rows;
        const int SideColumn = Column < Half ? Half - 1 - Column : Column - Half;
        // Dense river banks keep a solver-sized gap over the 640 x 460
        // footprint (yaw -90 puts the depth on X): 600 clears 520 + jitter,
        // Station keeps its original 0.85R span so its verified layouts stay
        // put, floored at 545 for the same reason.
        const float Floor = Format == EFormat::VillageRiver ? 2440.0f : 2380.0f;
        const float DenseStep = std::max(0.85f * Radius / static_cast<float>(Half), Floor);
        const float Step = DenseStep;
        return (Column < Half ? -1.0f : 1.0f) * (0.15f * Radius + (static_cast<float>(SideColumn) + 0.5f) * Step);
    }

    inline float VillageLinearSpacing(EFormat Format, int Count, float Radius)
    {
        const int Rows = VillageLinearRows(Format, Count);
        const int Slots = (Count + Rows - 1) / Rows;
        if (Count <= 12) return 1.56f * Radius / static_cast<float>(Slots);
        const int Columns = Slots + Slots % 2;
        const float Floor = Format == EFormat::VillageRiver ? 2440.0f : 2380.0f;
        const float DenseStep = std::max(0.85f * Radius / static_cast<float>(Columns / 2), Floor);
        return DenseStep;
    }

    FPlot LargeCityPlot(const FSettings& S, int Index);
    FPlot JitterLargeCityPlot(const FSettings& S, FPlot Plot, int Index);

    inline FPlot PlotFor(const FSettings& S, int Index)
    {
        const int Count = S.HouseCount;
        const float R = S.Radius;
        if (Count <= 0 || Index < 0 || Index >= Count) return {};
        if (IsLargeCity(S)) return LargeCityPlot(S, Index);
        switch (S.Format)
        {
            case EFormat::VillageStation: case EFormat::VillageRiver:
            {
                const bool bRiver = S.Format == EFormat::VillageRiver;
                const int Rows = VillageLinearRows(S.Format, Count);
                const int Row = Index % Rows;
                const float X = VillageLinearX(S.Format, Index, Count, R);
                const float StationY[] = {-0.78f, -0.27f, 0.27f, 0.78f};
                // The river bank rows sit 690 uu apart so the 640-wide
                // footprints keep their solver gap; Station keeps its wide tiers.
                const float Y = bRiver ? (0.10f + 0.383f * static_cast<float>(Row)) * R : (Rows == 2 ? (Row ? 0.27f : -0.27f) : StationY[Row]) * R;
                return {{X, Y, 0.0f}, Y > 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, VillageLinearSpacing(S.Format, Count, R), S.bRealisticHouseScale), Row};
            }
            case EFormat::VillageClearing:
                return RingPlot(S, Index, Count, Count > 12 ? 2 : 1, 0.62f, 0.95f);
            case EFormat::VillageHill: case EFormat::VillageSteppeMill:
            {
                // Four rings cap at 6 + 10 + 15 + 19 slots: SAT over the
                // yaw-rotated 640 x 460 footprints (with +-4 jitter) fails
                // beyond that, so the hill grows to a 2400 uu radius and the
                // rings stay inside the road ring and the fence.
                // Extreme counts keep the legacy even split.
                const float R2 = S.Radius;
                if (Count > 48) return RingPlot(S, Index, Count, Count > 16 ? 2 : 1, 0.38f, 0.62f);
                if (Count <= 10) return RingPlot(S, Index, Count, 1, 0.38f, 0.62f);
                // Ring radii sit 0.28 R apart so neighbouring bands keep the
                // 640-wide radial gap; caps hold the chord of each band above
                // the solver gap (5 + 12 + 18 + 25 slots at R 2400).
                static const float RingRadii[] = {0.26f, 0.497f, 0.733f, 0.97f};
                static const int RingCaps[] = {8, 16, 24, 32};
                int Slot = Index;
                for (int Ring = 0; Ring < 4; ++Ring)
                {
                    if (Slot >= RingCaps[Ring] && Ring < 3) { Slot -= RingCaps[Ring]; continue; }
                    const int Slots = RingCaps[Ring];
                    const float Radius = R2 * RingRadii[Ring];
                    const float Angle = 25.0f + 360.0f * static_cast<float>(Slot) / static_cast<float>(Slots);
                    return {Polar(Radius, Angle), Angle + 180.0f, FitScale(S.HouseScale, 2.0f * Pi * Radius / static_cast<float>(Slots), S.bRealisticHouseScale), Ring};
                }
                return RingPlot(S, Index, Count, 2, 0.38f, 0.62f);
            }
            case EFormat::VillageMarsh:
            {
                const int Rings = MarshRings(Count);
                FPlot Plot;
                if (Rings == 1) Plot = RingPlot(S, Index, Count, 1, 0.53f, 0.78f, 22.5f);
                else
                {
                    const std::array<int, 4> Counts = MarshRingCounts(Count);
                    int Ring = 0, Slot = Index;
                    while (Ring + 1 < Rings && Slot >= Counts[Ring]) { Slot -= Counts[Ring]; ++Ring; }
                    const float Radius = R * MarshRingRadius(Ring, Rings);
                    const float Angle = 180.0f / static_cast<float>(Counts[Ring]) + 360.0f * static_cast<float>(Slot) / static_cast<float>(Counts[Ring]);
                    Plot = {Polar(Radius, Angle), Angle + 180.0f, FitScale(S.HouseScale, 2.0f * Pi * Radius / static_cast<float>(Counts[Ring]), S.bRealisticHouseScale), Ring};
                }
                const float Angle = std::atan2(Plot.Center.Y, Plot.Center.X);
                const float Sector = 2.0f * Pi / 8.0f;
                const float Relative = std::fmod(Angle + Sector * 0.5f + 2.0f * Pi, Sector) - Sector * 0.5f;
                const float Polygon = std::cos(Sector * 0.5f) / std::cos(Relative);
                Plot.Center.X *= Polygon; Plot.Center.Y *= Polygon;
                Plot.Center.Z = 140.0f;
                return Plot;
            }
            case EFormat::TownDunes: case EFormat::TownMushroom:
                return RingPlot(S, Index, Count, S.Format == EFormat::TownDunes && Count > 16 ? 2 : 1, 0.52f, 0.78f);
            case EFormat::TownKapishcheRing:
            {
                FPlot Plot = RingPlot(S, Index, Count, 1, 0.82f, 0.90f, 115.0f);
                Plot.Center = Polar(R * 0.89f, 115.0f + 360.0f * (static_cast<float>(Index) + 0.5f) / static_cast<float>(Count));
                Plot.Yaw = Degrees(std::atan2(-Plot.Center.Y, -Plot.Center.X));
                Plot.Scale = FitScale(S.HouseScale, 2.0f * Pi * R * 0.89f / static_cast<float>(Count), S.bRealisticHouseScale);
                return Plot;
            }
            case EFormat::TownKapishcheCamps:
            {
                const int Camp = Index % 3;
                const int Slot = Index / 3;
                const int Per = (Count + 2) / 3;
                const int Side = static_cast<int>(std::ceil(std::sqrt(static_cast<float>(Per))));
                const float Step = R * 0.75f / static_cast<float>(Side > 1 ? Side : 1);
                const FVector3 Camps[] = {{-0.40f * R, 0.40f * R, 0.0f}, {0.44f * R, 0.0f, 0.0f}, {0.0f, -0.45f * R, 0.0f}};
                return {Add(Camps[Camp], {(static_cast<float>(Slot % Side) - static_cast<float>(Side - 1) * 0.5f) * Step, (static_cast<float>(Slot / Side) - static_cast<float>(Side - 1) * 0.5f) * Step, 0.0f}), Degrees(std::atan2(-Camps[Camp].Y, -Camps[Camp].X)), FitScale(S.HouseScale, Step, S.bRealisticHouseScale), Camp};
            }
            case EFormat::TownDunesCaravan:
            {
                const int Slot = Index % 4;
                const int Row = Index / 4;
                const int Per = (Count + 3) / 4;
                const float T = (static_cast<float>(Row) + 0.5f) / static_cast<float>(Per) * 1.25f - 0.625f;
                // The corner slots sit far enough out that the cross arms
                // stop short of them even at 2240 uu block widths.
                const float X = Slot == 0 ? -0.78f * R : (Slot == 1 ? 0.78f * R : T * R);
                const float Y = Slot == 2 ? 0.78f * R : (Slot == 3 ? -0.78f * R : T * R);
                return {{X, Y, 0.0f}, Slot == 0 ? 0.0f : (Slot == 1 ? 180.0f : (Slot == 2 ? -90.0f : 90.0f)), FitScale(S.HouseScale, R * 1.25f / static_cast<float>(Per), S.bRealisticHouseScale), 0};
            }
            case EFormat::TownLowlandsBoiling:
            {
                FVector3 P = GridAt(Index, Count, R, true);
                P.X *= 0.88f; P.Y *= 0.85f;
                return {P, P.Y >= 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, R * 1.68f / static_cast<float>(GridSide(Count, true) - 1), S.bRealisticHouseScale), 0};
            }
            case EFormat::TownBaronyCastle:
                return RingPlot(S, Index, Count, Count > 24 ? 2 : 1, 0.43f, 0.78f, 15.0f);
            case EFormat::TownBaronyCove:
            {
                const int Rows = Count > 16 ? 3 : 1;
                const int Row = Index % Rows;
                const int Slots = (Count + Rows - 1) / Rows;
                const float X = (-0.72f + 1.44f * (static_cast<float>(Index / Rows) + 0.5f) / static_cast<float>(Slots)) * R;
                const float Y = (0.12f + 0.28f * static_cast<float>(Row) + 0.18f * std::abs(X / R)) * R;
                return {{X, Y, 0.0f}, -90.0f, FitScale(S.HouseScale, R * 1.44f / static_cast<float>(Slots), S.bRealisticHouseScale), Row};
            }
            case EFormat::TownSteppeRing:
            {
                FPlot Plot = RingPlot(S, Index, Count, SteppeRings(Count), 0.30f, 0.97f, 11.25f, 0.0f);
                return Plot;
            }
            case EFormat::VillageSteppeFort:
            {
                // Landing rows: two inside the fort (chapel/station/industrial
                // pockets), one hugging the wall, then rows stepped outward.
                // The column step and the row pitch both have to clear the
                // 1890-2240 x 1935-2340 footprint (yaw -90 puts the depth on
                // X) with the capped jitter of this format, so every landing
                // number below is the verified 640 x 460 layout scaled by the
                // same 4.5 the settlement radius grew by.
                const float Step = 2475.0f;
                struct SteppeRow { float Y, X0, XMax; bool bCanalHole; };
                const SteppeRow SteppeRows[] = {
                    {3510.0f, -5130.0f, 2992.5f, false}, {-3510.0f, -2317.5f, 5269.5f, false},
                    {6525.0f, -5850.0f, 5850.0f, false}, {-6525.0f, -5850.0f, 5850.0f, false},
                    {9540.0f, -4743.0f, 4743.0f, true}, {-9540.0f, -4743.0f, 4743.0f, true},
                    {12555.0f, -7425.0f, 7425.0f, false}, {-12555.0f, -7425.0f, 7425.0f, false},
                    {15570.0f, -7425.0f, 7425.0f, false}, {-15570.0f, -7425.0f, 7425.0f, false},
                    {18585.0f, -7425.0f, 7425.0f, false}, {-18585.0f, -7425.0f, 7425.0f, false},
                    {21600.0f, -7425.0f, 7425.0f, false}, {-21600.0f, -7425.0f, 7425.0f, false},
                };
                auto RowCap = [Step](const SteppeRow& Row)
                {
                    int Cap = 0;
                    for (int Col = 0; Row.X0 + static_cast<float>(Col) * Step <= Row.XMax; ++Col)
                    {
                        const float X = Row.X0 + static_cast<float>(Col) * Step;
                        // The canal end and the dock occupy x in [-697, 3127]
                        // at the +/-9540 rows; those columns are left empty.
                        if (Row.bCanalHole && X > -697.5f && X < 3127.5f) continue;
                        ++Cap;
                    }
                    return Cap;
                };
                auto RowColX = [Step](const SteppeRow& Row, int Want)
                {
                    int Seen = 0;
                    for (int Col = 0; Row.X0 + static_cast<float>(Col) * Step <= Row.XMax; ++Col)
                    {
                        const float X = Row.X0 + static_cast<float>(Col) * Step;
                        if (Row.bCanalHole && X > -697.5f && X < 3127.5f) continue;
                        if (Seen++ == Want) return X;
                    }
                    return Row.X0;
                };
                int Remaining = Index;
                for (int Pair = 0; Pair < 7; ++Pair)
                {
                    const int CapA = RowCap(SteppeRows[Pair * 2]), CapB = RowCap(SteppeRows[Pair * 2 + 1]);
                    if (Remaining < CapA + CapB)
                    {
                        int RowIdx, Col;
                        if (Remaining % 2 == 0 && Remaining / 2 < CapA) { RowIdx = Pair * 2; Col = Remaining / 2; }
                        else if (Remaining % 2 == 1 && (Remaining - 1) / 2 < CapB) { RowIdx = Pair * 2 + 1; Col = (Remaining - 1) / 2; }
                        else if (Remaining % 2 == 0) { RowIdx = Pair * 2 + 1; Col = Remaining / 2; }
                        else { RowIdx = Pair * 2; Col = (Remaining - 1) / 2; }
                        const SteppeRow& Row = SteppeRows[RowIdx];
                        return {{RowColX(Row, Col), Row.Y, 0.0f}, Row.Y > 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, Step, S.bRealisticHouseScale), 0};
                    }
                    Remaining -= CapA + CapB;
                }
                // Extreme counts keep the legacy two-row layout.
                const int Side = Index % 2;
                const int Slots = (Count + 1) / 2;
                const float X = (-0.65f + 1.30f * (static_cast<float>(Index / 2) + 0.5f) / static_cast<float>(Slots)) * R;
                return {{X, (Side ? 0.42f : -0.42f) * R, 0.0f}, Side ? -90.0f : 90.0f, FitScale(S.HouseScale, R * 1.30f / static_cast<float>(Slots), S.bRealisticHouseScale), 0};
            }
            case EFormat::VillageMarshPump:
            {
                if (Count > 12 && Count <= 72)
                {
                    // The canal and three horizontal roads leave narrow working bands.
                    // Use explicit lanes and staggered rows instead of compressing a
                    // square grid; past 32 houses add east-bank lanes beyond the bridge.
                    const int Lanes = Count > 32 ? (Count + 7) / 8 : (Count > 24 ? 4 : 3);
                    const int Lane = Index % Lanes, Row = Index / Lanes;
                    // Lane pitch is 709 uu: the 640 width plus the capped jitter, clear of
                    // the centre cross. The west lanes stay west of the vertical street.
                    const float West[] = {-2.047f, -1.653f, -1.259f, -0.865f};
                    const float Wide[] = {-2.047f, -1.653f, -1.259f, -0.865f};
                    const float East[] = {-0.19f, 0.204f, 0.598f, 0.992f, 1.386f};
                    // Row pitch 709 uu clears the 460 depth; the south rows step over the
                    // canal at -0.92 R, and every row keeps 518 uu off the centre street.
                    const float Y[] = {-0.288f, 0.288f, -0.682f, 0.682f, -1.10f, 1.076f, 1.47f, 1.863f};
                    const float LaneR = Lanes <= 3 ? West[Lane] : (Lanes == 4 ? Wide[Lane] : (Lane < 4 ? Wide[Lane] : East[Lane - 4]));
                    return {{LaneR * R, Y[Row] * R, 0.0f}, 0.0f, FitScale(S.HouseScale, R * 0.22f, S.bRealisticHouseScale), 0};
                }
                // The pump block shifts west of the canal and keeps a 0.75 X
                // compression; yaw +/-90 puts the 460 depth on X and the full
                // 640 width on Y, which the raw row pitch still clears.
                FVector3 P = GridAt(Index, Count, R);
                P.X = -0.53f * R + P.X * 0.75f;
                return {P, P.Y >= 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, R * 0.75f / static_cast<float>(GridSide(Count) - 1), S.bRealisticHouseScale), 0};
            }
            case EFormat::CityOkoCathedral:
            {
                // The 140-degree shore arc spreads each band by chord, so a
                // band past twelve slots would squeeze the wide houses
                // together: extra rows keep the step above the solver gap.
                const int Rows = Count > 36 ? 4 : (Count > 24 ? 3 : (Count > 12 ? 2 : 1));
                const int Row = Index % Rows;
                const int Slots = (Count + Rows - 1) / Rows;
                const float Angle = 200.0f + 140.0f * (static_cast<float>(Index / Rows) + 0.5f) / static_cast<float>(Slots);
                static const float RowRadii[] = {0.93f, 1.06f, 1.19f, 1.32f};
                const float Radius = R * RowRadii[ClampInt(Row, 0, 3)];
                const int District = (Index / Rows) * 4 / Slots;
                return {Polar(Radius, Angle), Angle + 180.0f, FitScale(S.HouseScale, 2.0f * Pi * Radius * 140.0f / 360.0f / static_cast<float>(Slots), S.bRealisticHouseScale), District};
            }
            case EFormat::TownCrossingFerry:
            {
                // Water, bridges and island forts leave two buildable
                // zones: up to 20 houses stay on the central island,
                // denser settlements fill alternating shore bands beyond
                // the channel clearance with 400x430 spacing.
                const int IslandRows[] = {7, 3};
                const int ShoreRows[] = {15, 14, 13, 10, 9};
                const bool bIsland = Count <= 20;
                const int* BandRows = bIsland ? IslandRows : ShoreRows;
                const int RowCount = bIsland ? 2 : 5;
                const int BandSize = (Count + (Index % 2 == 0 ? 1 : 0)) / 2;
                int Slot = Index / 2;
                int Row = 0, Consumed = 0, Fill = BandRows[0];
                while (Row < RowCount - 1)
                {
                    Fill = std::min(BandRows[Row], BandSize - Consumed);
                    if (Slot < Consumed + Fill) break;
                    Consumed += Fill;
                    ++Row;
                }
                if (Row >= RowCount - 1)
                {
                    Row = RowCount - 1;
                    Fill = std::min(BandRows[Row], BandSize - Consumed);
                }
                const int Col = (Slot - Consumed) % Fill;
                // Columns sit 2520 apart (depth 2340 + jitter) and the bands
                // 2300 apart (width 2240 + gap) for the wide footprint.
                const float X = (static_cast<float>(Col) - (Fill - 1) * 0.5f) * 2520.0f;
                const float Y = (5535.0f + 2340.0f * static_cast<float>(Row)) * (Index % 2 ? -1.0f : 1.0f);
                return {{X, Y, 0.0f}, Index % 2 ? 90.0f : -90.0f, FitScale(S.HouseScale, 2520.0f, S.bRealisticHouseScale), 2};
            }
            case EFormat::CityCapitalVertical:
            {
                const int Tiers = CapitalTiers(S.DistrictCount);
                FPlot Plot = RingPlot(S, Index, Count, Tiers, 0.34f, 0.88f, 12.0f);
                Plot.Center.Z = 180.0f * static_cast<float>(Tiers - 1 - Plot.District);
                return Plot;
            }
            case EFormat::TownGovernorate:
            case EFormat::CityGovernorateFactory:
            {
                FVector3 P = GridAt(Index, Count, R, S.Format == EFormat::CityGovernorateFactory);
                // The factory block keeps a compact footprint of its own, but both axes
                // must leave the 640/520 uu footprint plus the +/-113 jitter spread
                // between neighbouring plots.
                if (S.Format == EFormat::CityGovernorateFactory) { P.X = 0.25f * R + P.X * 0.82f; P.Y = -0.35f * R + P.Y * 0.85f; }
                return {P, P.Y >= 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, std::max(R * 1.68f / static_cast<float>(GridSide(Count, S.Format == EFormat::CityGovernorateFactory) - 1), 2600.0f), S.bRealisticHouseScale), (P.X >= 0.0f ? 1 : 0) + (P.Y >= 0.0f ? 2 : 0)};
            }
            case EFormat::CityCrossingDyuker:
            {
                FVector3 P = GridAt(Index, Count, R);
                // The river band tops out at -0.345 R, so the squashed grid has to
                // start high enough that its southern row keeps the footprint (and
                // the capped jitter) north of the water line and inside the wall.
                // The street lattice shares the same offset (see OffsetY below).
                P.Y = 0.34f * R + P.Y * 0.65f;
                return {P, P.Y >= 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, R * 1.68f / static_cast<float>(GridSide(Count) - 1), S.bRealisticHouseScale), P.Y >= 0.0f ? 1 : 0};
            }
            case EFormat::CityConcentric:
            {
                // Five bands instead of the three outer ones: three fill
                // the core the cross axes and the innermost ring street
                // leave open, two take the slots between the wall-street
                // pairs outside. Centers keep the 2070-deep footprint's
                // solver gap off every ring road, wall and the plaza, the
                // arc pitch holds the 2240 front apart, and each ring
                // phases itself so the four cross axes land in a gap.
                static const float RingRadii[] = {0.185f, 0.30f, 0.415f, 0.68f, 0.878f};
                static const int RingCum[] = {8, 23, 45, 83, 131};
                const int Bands = S.DistrictCount > 0 ? S.DistrictCount : 3;
                int Ring = 0;
                while (Ring < 4 && Index >= (Count * RingCum[Ring]) / 131) ++Ring;
                const int RingStart = Ring > 0 ? (Count * RingCum[Ring - 1]) / 131 : 0;
                const int RingCount = (Count * RingCum[Ring]) / 131 - RingStart;
                const float Radius = S.Radius * RingRadii[Ring];
                const float Step = 360.0f / static_cast<float>(RingCount);
                float Phase = 0.0f;
                int BestWorst = -1;
                for (int Q = 0; Q < 8; ++Q)
                {
                    const float Candidate = Step * (static_cast<float>(Q) / 8.0f);
                    int Worst = 1 << 30;
                    for (int Axis = 0; Axis < 4; ++Axis)
                    {
                        const float Rel = std::fmod(static_cast<float>(Axis) * 90.0f - Candidate + 720.0f, Step);
                        const int Gap = static_cast<int>(std::min(Rel, Step - Rel) * 1000.0f);
                        if (Gap < Worst) Worst = Gap;
                    }
                    if (Worst > BestWorst) { BestWorst = Worst; Phase = Candidate; }
                }
                const float Angle = Phase + Step * static_cast<float>(Index - RingStart);
                const int District = ClampInt(static_cast<int>((RingRadii[Ring] - 0.30f) / 0.70f * static_cast<float>(Bands)), 0, Bands - 1);
                return {Polar(Radius, Angle), Angle + 180.0f, FitScale(S.HouseScale, 2.0f * Pi * Radius / static_cast<float>(RingCount), S.bRealisticHouseScale), District};
            }
            case EFormat::CityShrineRing:
                return RingPlot(S, Index, Count, Count > 40 ? 2 : 1, 0.76f, 0.92f);
            case EFormat::CityRadial:
            {
                // Zipper rows down the avenues inside the three street cells.
                // Each cell holds one radial row per side; the two outer
                // cells also get a second lateral row (the angular room only
                // opens up out there), which multiplies the slot pool without
                // touching the solver pitch. Slots are dealt round-robin
                // across the cells so all three fill evenly, rejected sites
                // (river, canals, landmark zones - tested with the real
                // footprint corners) simply do not consume a slot, and the
                // district comes off the final angle so DistrictFor agrees.
                static const float BandLo[] = {0.260f, 0.518f, 0.845f};
                static const float BandHi[] = {0.357f, 0.675f, 0.955f};
                // Solver-green spacing holds to the full pool (153 sites);
                // past it the dense T-grid keeps 153-160 in-city as best
                // effort, matching the old layout's high-count strain.
                static const int BandPosDefault[] = {3, 6, 4};
                static const int BandPosDense[] = {3, 8, 5};
                static const int BandRows[] = {1, 2, 2};
                const int* BandPos = Count > 152 ? BandPosDense : BandPosDefault;
                const int Spokes = S.DistrictCount > 0 ? ClampInt(S.DistrictCount, 1, 8) : 8;
                const auto Ways = CityRadialWaterways(S.Radius);
                const float HalfW = 1120.0f, HalfD = 1170.0f;
                // Positions are per (cell, spoke): each avenue carries its own
                // zipper sequence of rows and sides.
                std::vector<std::vector<int>> Filled(3, std::vector<int>(Spokes, 0));
                const int Capacity[3] = {BandPos[0] * BandRows[0], BandPos[1] * BandRows[1], BandPos[2] * BandRows[2]};
                const auto BuildCandidate = [&](int Band, int Spoke, FPlot& Out) -> bool
                {
                    const int Occ = Filled[Band][Spoke];
                    const int Row = Occ / BandPos[Band];
                    const int Pos = Occ % BandPos[Band];
                    if (Row >= BandRows[Band]) return false;
                    const float BandWidth = BandHi[Band] - BandLo[Band];
                    const float T = BandPos[Band] > 1 ? static_cast<float>(Pos) / static_cast<float>(BandPos[Band] - 1) : 0.5f;
                    const float Radius = S.Radius * (BandLo[Band] + BandWidth * T);
                    const float Angle = 360.0f * static_cast<float>(Spoke) / static_cast<float>(Spokes);
                    const float Lateral = std::max(Radius * 0.17f, 0.065f * S.Radius) + (Row > 0 ? 2490.0f : 0.0f);
                    const float Side = Occ % 2 ? 1.0f : -1.0f;
                    const FVector3 Center = Add(Polar(Radius, Angle), Polar(Lateral, Angle + 90.0f * Side));
                    float AngleDeg = Degrees(std::atan2(Center.Y, Center.X));
                    if (AngleDeg < 0.0f) AngleDeg += 360.0f;
                    const int District = ClampInt(static_cast<int>(AngleDeg / 360.0f * static_cast<float>(Spokes)), 0, Spokes - 1);
                    Out = {Center, Angle - 90.0f * Side, FitScale(S.HouseScale, BandWidth * S.Radius / static_cast<float>(BandPos[Band]), S.bRealisticHouseScale), District};
                    return true;
                };
                const auto SiteOk = [&](const FPlot& Plot) -> bool
                {
                    const float YawRad = Plot.Yaw * 3.14159265f / 180.0f;
                    const float FX = std::cos(YawRad), FY = std::sin(YawRad);
                    const float CX = -FY * HalfD, CY = FX * HalfD;
                    const FVector3 Corners[5] = {
                        Plot.Center,
                        Add(Plot.Center, {FX * HalfW + CX, FY * HalfW + CY, 0.0f}),
                        Add(Plot.Center, {FX * HalfW - CX, FY * HalfW - CY, 0.0f}),
                        Add(Plot.Center, {-FX * HalfW + CX, -FY * HalfW + CY, 0.0f}),
                        Add(Plot.Center, {-FX * HalfW - CX, -FY * HalfW - CY, 0.0f})};
                    for (const FVector3& Corner : Corners)
                    {
                        for (const FRadialWay& Way : Ways)
                            if (DistanceToWay(Corner, Way) < Way.HalfWidth + 120.0f) return false;
                        for (const FRadialZone& Zone : CityRadialZones())
                        {
                            const float DX = Corner.X - Zone.X * S.Radius, DY = Corner.Y - Zone.Y * S.Radius;
                            if (std::sqrt(DX * DX + DY * DY) < Zone.Radius * S.Radius + 120.0f) return false;
                        }
                    }
                    return true;
                };
                std::vector<FPlot> Pool;
                Pool.reserve(Count + 32);
                const int TotalSlots = Capacity[0] + Capacity[1] + Capacity[2];
                int SlotFill[3] = {0, 0, 0};
                for (int Slot = 0; Slot < TotalSlots && static_cast<int>(Pool.size()) < Count; ++Slot)
                {
                    // Weighted round-robin: pick the cell furthest behind its
                    // capacity so all three bands fill evenly.
                    int Band = 0;
                    for (int B = 1; B < 3; ++B)
                        if (SlotFill[B] * Capacity[Band] < SlotFill[Band] * Capacity[B]) Band = B;
                    ++SlotFill[Band];
                    for (int Spoke = 0; Spoke < Spokes && static_cast<int>(Pool.size()) < Count; ++Spoke)
                    {
                        FPlot Candidate;
                        if (!BuildCandidate(Band, Spoke, Candidate)) continue;
                        // A burned slot still advances the zipper: otherwise a
                        // permanently bad site (mid-river) would wedge that
                        // avenue's sequence forever and starve the pool.
                        if (!SiteOk(Candidate)) { ++Filled[Band][Spoke]; continue; }
                        ++Filled[Band][Spoke];
                        Pool.push_back(Candidate);
                    }
                }
                if (Index < static_cast<int>(Pool.size())) return Pool[Index];
                // The verified range keeps the pool ahead of the count; past
                // it, step a raw slot outward instead of duplicating a
                // neighbour and let the escape passes clean up the grazing.
                FPlot Raw;
                {
                    const int Band = (Index / Spokes) % 3;
                    const int Spoke = Index % Spokes;
                    Filled[Band][Spoke] = 0;
                    if (BuildCandidate(Band, Spoke, Raw))
                    {
                        const float Rad = std::sqrt(Raw.Center.X * Raw.Center.X + Raw.Center.Y * Raw.Center.Y);
                        if (Rad > 1.0f)
                        {
                            const float Push = 3500.0f * static_cast<float>(Index - static_cast<int>(Pool.size()) + 1);
                            Raw.Center.X += Raw.Center.X / Rad * Push;
                            Raw.Center.Y += Raw.Center.Y / Rad * Push;
                        }
                        return Raw;
                    }
                }
                return Pool.empty() ? FPlot{} : Pool.back();
            }
            case EFormat::CityCapital:
            {
                if (Index % 4 == 0) return RingPlot(S, Index / 4, (Count + 3) / 4, 2, 0.78f, 0.92f, 22.5f);
                const int RadialIndex = Index - Index / 4 - 1;
                const int RadialCount = Count - (Count + 3) / 4;
                return RadialPlot(S, RadialIndex, RadialCount > 0 ? RadialCount : 1, S.DistrictCount > 0 ? S.DistrictCount : 8, 0.15f, 0.68f);
            }
            case EFormat::CityTerraces: case EFormat::CityGlacier:
            {
                const int Tiers = S.DistrictCount > 0 ? ClampInt(S.DistrictCount, 2, 5) : 3;
                const int Tier = Index % Tiers;
                const int Slots = (Count + Tiers - 1) / Tiers;
                const float Spacing = 1.70f * R / static_cast<float>(Slots);
                float X = -0.73f * R + Spacing * (static_cast<float>(Index / Tiers) + 0.5f);
                const float Y = (-0.62f + 1.24f * static_cast<float>(Tier) / static_cast<float>(Tiers - 1)) * R;
                // An odd number of slots and tiers puts one house exactly on the origin;
                // stagger that plot instead of leaving it on the central crossing.
                if (std::abs(X) < 1.0f && std::abs(Y) < 1.0f) X = Spacing * 0.30f;
                const float Z = S.Format == EFormat::CityTerraces ? 180.0f * static_cast<float>(Tier) : 0.0f;
                return {{X, Y, Z}, Y >= 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, Spacing, S.bRealisticHouseScale), Tier};
            }
            case EFormat::CityTwoShores:
            {
                const int Side = Index % 2;
                const int Slots = (Count + 1) / 2;
                const float Y = -0.73f * R + 1.46f * R * (static_cast<float>(Index / 2) + 0.5f) / static_cast<float>(Slots);
                return {{(Side ? 0.55f : -0.55f) * R, Y, 0.0f}, Side ? 180.0f : 0.0f, FitScale(S.HouseScale, 1.46f * R / static_cast<float>(Slots), S.bRealisticHouseScale), Side};
            }
            case EFormat::CityIslands:
            {
                const int Island = Index % 4;
                const int PerIsland = (Count + 3) / 4;
                const int Side = static_cast<int>(std::ceil(std::sqrt(static_cast<float>(PerIsland))));
                const int Slot = Index / 4;
                const float Step = R * 0.42f / static_cast<float>(Side > 1 ? Side - 1 : 1);
                const float X = (Island % 2 ? 0.45f : -0.45f) * R + (static_cast<float>(Slot % Side) - static_cast<float>(Side - 1) * 0.5f) * Step;
                const float Y = (Island / 2 ? 0.45f : -0.45f) * R + (static_cast<float>(Slot / Side) - static_cast<float>(Side - 1) * 0.5f) * Step;
                return {{X, Y, 0.0f}, Degrees(std::atan2(-Y, -X)), FitScale(S.HouseScale, Step, S.bRealisticHouseScale), Island};
            }
            case EFormat::CityCanal:
            {
                FVector3 P = GridAt(Index, Count, R);
                P.X = 0.08f * R + (P.X + 0.84f * R) * (0.70f / 1.68f);
                P.Y *= 0.82f;
                const int Side = GridSide(Count);
                return {P, 180.0f, FitScale(S.HouseScale, R * 1.68f / static_cast<float>(Side - 1), S.bRealisticHouseScale), P.Y >= 0.0f ? 1 : 0};
            }
            case EFormat::CityHarbor:
            {
                // Four rows above 36 houses keep the column step above the 520 uu
                // deepest footprint plus the capped jitter of this format.
                const int Rows = Count > 36 ? 4 : 2;
                const int Row = Index % Rows;
                const int Slots = (Count + Rows - 1) / Rows;
                const float X = -0.75f * R + 1.50f * R * (static_cast<float>(Index / Rows) + 0.5f) / static_cast<float>(Slots);
                const float Y = (Rows == 2 ? 0.20f + 0.48f * static_cast<float>(Row) : 0.15f + 0.30f * static_cast<float>(Row)) * R;
                return {{X, Y, 240.0f}, -90.0f, FitScale(S.HouseScale, 1.50f * R / static_cast<float>(Slots), S.bRealisticHouseScale), Row};
            }
            default:
            {
                const bool bIndustrial = S.Format == EFormat::TownIndustrial;
                const FVector3 P = GridAt(Index, Count, R, bIndustrial);
                const int Side = GridSide(Count, bIndustrial);
                const int District = (P.X >= 0.0f ? 1 : 0) + (P.Y >= 0.0f ? 2 : 0);
                return {P, P.Y >= 0.0f ? -90.0f : 90.0f, FitScale(S.HouseScale, R * 1.68f / static_cast<float>(Side - 1), S.bRealisticHouseScale), District};
            }
        }
    }

    inline FPlot JitterPlot(const FSettings& S, FPlot Plot, int Index)
    {
        if (S.LayoutJitter <= 0.0f || S.HouseCount <= 1) return Plot;
        if (IsLargeCity(S)) return JitterLargeCityPlot(S, Plot, Index);
        const float R = S.Radius;
        const float X = (Unit(S.Seed, 11000 + Index) - 0.5f) * 2.0f;
        const float Y = (Unit(S.Seed, 13000 + Index) - 0.5f) * 2.0f;
        float Spacing = R * 0.20f;
        const EFormat F = S.Format;
        const bool bGrid = F == EFormat::TownGrid || F == EFormat::TownFort || F == EFormat::TownMarket || F == EFormat::TownIndustrial || F == EFormat::CityGrid || F == EFormat::TownGovernorate || F == EFormat::CityGovernorateFactory || F == EFormat::CityCrossingDyuker || F == EFormat::TownLowlandsBoiling || F == EFormat::VillageMarshPump || F == EFormat::CityCanal;
        if (bGrid)
        {
            const bool bIndustrial = F == EFormat::TownIndustrial || F == EFormat::TownLowlandsBoiling || F == EFormat::CityGovernorateFactory;
            // MarshPump and Canal only borrow this branch for their jitter
            // sizing; their plots are not GridAt rows, so the wider street
            // pitch (and its road budget) applies to the true grid towns.
            const bool bGridPositions = F != EFormat::VillageMarshPump && F != EFormat::CityCanal;
            Spacing = std::max(R * 1.68f / static_cast<float>(GridSide(S.HouseCount, bIndustrial) - 1), bGridPositions ? 2600.0f : 2280.0f);
            if (F == EFormat::VillageMarshPump) Spacing *= 0.33f;
            if (F == EFormat::CityGovernorateFactory) Spacing *= 0.52f;
            if (F == EFormat::CityCrossingDyuker) Spacing *= 0.65f;
            const bool bPumpBands = F == EFormat::VillageMarshPump && S.HouseCount > 12 && S.HouseCount <= 72;
            if (bPumpBands) Spacing = R * 0.22f;
            float Jitter = bPumpBands ? 0.005f : std::min(0.08f, std::max(0.002f, (Spacing - 2280.0f) / std::max(1.0f, 2.0f * Spacing)));
            if (bGridPositions)
            {
                // Half a step minus the widest footprint half plus the road
                // half and design gap is all the jitter a grid row can afford
                // before a frontage slides onto the street in the gap. The
                // factory and boiling blocks compress that step, so their
                // budget shrinks with it.
                const float K = F == EFormat::CityGovernorateFactory ? 0.82f : (F == EFormat::TownLowlandsBoiling ? 0.85f : 1.0f);
                Jitter = std::max(0.002f, std::min(Jitter, 0.5f * K - 1267.5f / std::max(1.0f, Spacing)));
            }
            Plot.Center.X += X * Spacing * Jitter * S.LayoutJitter;
            Plot.Center.Y += Y * Spacing * Jitter * S.LayoutJitter;
        }
        else if (F == EFormat::VillageStation || F == EFormat::VillageRiver || F == EFormat::VillageSteppeFort || F == EFormat::CityHarbor || F == EFormat::CityTerraces || F == EFormat::CityGlacier)
        {
            const int Rows = F == EFormat::VillageStation || F == EFormat::VillageRiver ? VillageLinearRows(F, S.HouseCount) : (F == EFormat::VillageSteppeFort ? 2 : (F == EFormat::CityHarbor ? (S.HouseCount > 36 ? 4 : 2) : ClampInt(S.DistrictCount, 2, 5)));
            Spacing = R * 1.46f / static_cast<float>((S.HouseCount + Rows - 1) / Rows);
            const bool bDenseVillage = (F == EFormat::VillageStation || F == EFormat::VillageRiver) && S.HouseCount > 12;
            if (bDenseVillage) Spacing = VillageLinearSpacing(F, S.HouseCount, R);
            // SteppeFort landing rows use a fixed 2475 column step, so the
            // X jitter has to stay under half of the solver margin.
            // Grid pitches that only just clear the wide footprint need their
            // jitter squeezed with them, or the two axes eat the gap.
            const float GridJitter = std::min(0.08f, std::max(0.002f, (Spacing - 2280.0f) / std::max(1.0f, 2.0f * Spacing)));
            const float VillageJitter = F == EFormat::VillageSteppeFort ? std::min(0.08f, 18.0f / std::max(1.0f, Spacing)) : (bDenseVillage ? 0.02f : GridJitter);
            Plot.Center.X += X * Spacing * VillageJitter * S.LayoutJitter;
        }
        else if (F == EFormat::CityTwoShores || F == EFormat::TownCrossingFerry)
        {
            if (F == EFormat::TownCrossingFerry)
            {
                // Ferry shore bands keep fixed 2520/2300 spacing, so the
                // jitter must stay far below the solver gap.
                Plot.Center.X += X * 9.0f * S.LayoutJitter;
                Plot.Center.Y += Y * 9.0f * S.LayoutJitter;
            }
            else
            {
                Spacing = R * 1.46f / static_cast<float>((S.HouseCount + 1) / 2);
                Plot.Center.Y += Y * Spacing * 0.08f * S.LayoutJitter;
            }
        }
        else if (F == EFormat::CityIslands || F == EFormat::TownKapishcheCamps || F == EFormat::TownBaronyCove)
        {
            if (F == EFormat::TownKapishcheCamps) Spacing = R * 0.75f / static_cast<float>(static_cast<int>(std::ceil(std::sqrt(static_cast<float>((S.HouseCount + 2) / 3)))));
            else if (F == EFormat::CityIslands) { const int Side = static_cast<int>(std::ceil(std::sqrt(static_cast<float>((S.HouseCount + 3) / 4)))); Spacing = R * 0.42f / static_cast<float>(Side > 1 ? Side - 1 : 1); }
            else Spacing = R * 1.44f / static_cast<float>((S.HouseCount + (S.HouseCount > 24 ? 2 : 1) - 1) / (S.HouseCount > 24 ? 2 : 1));
            const float XYJitter = std::min(0.08f, 18.0f / std::max(1.0f, Spacing));
            Plot.Center.X += X * Spacing * XYJitter * S.LayoutJitter;
            Plot.Center.Y += Y * Spacing * XYJitter * S.LayoutJitter;
        }
        else if (F == EFormat::TownDunesCaravan)
        {
            Spacing = R * 1.25f / static_cast<float>((S.HouseCount + 3) / 4);
            // The cross arms keep a fixed solver gap, so the row jitter has
            // to stay under half of it.
            const float Jitter = std::min(0.08f, 18.0f / std::max(1.0f, Spacing));
            const int Side = Index % 4;
            if (Side < 2) Plot.Center.Y += Y * Spacing * Jitter * S.LayoutJitter;
            else Plot.Center.X += X * Spacing * Jitter * S.LayoutJitter;
        }
        else
        {
            const float Radius = std::sqrt(Plot.Center.X * Plot.Center.X + Plot.Center.Y * Plot.Center.Y);
            if (Radius < 1.0f) return Plot;
            const int Rings = F == EFormat::TownSteppeRing ? SteppeRings(S.HouseCount) : (F == EFormat::CityCapitalVertical ? CapitalTiers(S.DistrictCount) : 1);
            Spacing = 2.0f * Pi * Radius / static_cast<float>((S.HouseCount + Rings - 1) / Rings);
            if (F == EFormat::VillageMarsh && S.HouseCount > 16)
            {
                const std::array<int, 4> Counts = MarshRingCounts(S.HouseCount);
                const int RingCount = Counts[ClampInt(Plot.District, 0, MarshRings(S.HouseCount) - 1)];
                if (RingCount > 0) Spacing = 2.0f * Pi * Radius / static_cast<float>(RingCount);
            }
            if (F == EFormat::TownKapishcheRing) Spacing *= 1.0f;
            if (F == EFormat::CityOkoCathedral) Spacing *= 140.0f / 360.0f;
            // Wide blocks keep only a hair of ring jitter: an uncapped
            // eight percent of the chord eats the solver gap outright.
            const float Jitter = F == EFormat::VillageMarsh && S.HouseCount > 16 ? std::min(0.04f, 36.0f / std::max(1.0f, Spacing)) : std::min(0.08f, 18.0f / std::max(1.0f, Spacing));
            const float Shift = X * Spacing * Jitter * S.LayoutJitter;
            const float PX = Plot.Center.X, PY = Plot.Center.Y;
            Plot.Center.X -= PY / Radius * Shift;
            Plot.Center.Y += PX / Radius * Shift;
        }
        return Plot;
    }

    inline FVector3 HarborCenter(float Radius)
    {
        return {-0.25f * Radius, 0.0f, 0.0f};
    }

    inline FVector3 HarborPoint(float Radius, float Distance, float Angle, float Z = 0.0f)
    {
        return Add(HarborCenter(Radius), Polar(Radius * Distance, Angle, Z));
    }

    inline FVector3 WaltPoint(float Radius, float Angle, float Z = 0.0f)
    {
        FVector3 P = Polar(Radius, Angle, Z);
        P.Y *= WaltAspect;
        return P;
    }

    inline bool InHarborGrid(float Radius, const FVector3& Position, float Margin = 0.0f)
    {
        if (Radius <= 0.0f) return false;
        return Position.X >= (0.30f - Margin) * Radius && Position.X <= (0.63f + Margin) * Radius &&
            Position.Y >= (0.04f - Margin) * Radius && Position.Y <= (0.38f + Margin) * Radius;
    }

    inline int LargeCityZone(const FSettings& S, const FVector3& Position)
    {
        if (!IsLargeCity(S) || S.Radius <= 0.0f) return -1;
        if (IsWaltLarge(S.Format))
        {
            const float X = Position.X / S.Radius;
            const float Y = Position.Y / (S.Radius * WaltAspect);
            if (std::abs(X) < 0.27f || std::sqrt(X * X + Y * Y) < 0.33f) return 1;
            return X < 0.0f ? 0 : 2;
        }
        return InHarborGrid(S.Radius, Position) ? 2 : -1;
    }

    inline int DistrictFor(const FSettings& S, const FVector3& Position)
    {
        if (S.DistrictCount <= 0 || IsVillage(S.Format)) return 0;
        const int Count = ClampInt(S.DistrictCount, 1, 8);
        if (IsLargeCity(S))
        {
            const FVector3 C = IsWaltLarge(S.Format) ? FVector3{} : HarborCenter(S.Radius);
            float Angle = Degrees(std::atan2(Position.Y - C.Y, Position.X - C.X));
            if (IsWaltLarge(S.Format))
            {
                if (Count == 3) return LargeCityZone(S, Position);
                if (Angle < -30.0f) Angle += 360.0f;
                return ClampInt(static_cast<int>((Angle + 30.0f) / 360.0f * static_cast<float>(Count)), 0, Count - 1);
            }
            if (Count >= 3 && InHarborGrid(S.Radius, Position)) return 2;
            if (Position.X < C.X - S.Radius * 0.10f) return Position.Y < 0.0f ? 0 : Count - 1;
            Angle = ClampFloat(Angle, -105.0f, 105.0f);
            return ClampInt(static_cast<int>((Angle + 105.0f) / 210.0f * static_cast<float>(Count)), 0, Count - 1);
        }
        if (S.Format == EFormat::CityRadial || S.Format == EFormat::CityCapital || S.Format == EFormat::TownSteppeRing)
        {
            const float Angle = std::fmod(Degrees(std::atan2(Position.Y, Position.X)) + 360.0f, 360.0f);
            return ClampInt(static_cast<int>(Angle / 360.0f * static_cast<float>(Count)), 0, Count - 1);
        }
        if (S.Format == EFormat::CityConcentric)
        {
            const float Radius = std::sqrt(Position.X * Position.X + Position.Y * Position.Y) / S.Radius;
            return ClampInt(static_cast<int>((Radius - 0.30f) / 0.70f * static_cast<float>(Count)), 0, Count - 1);
        }
        if (S.Format == EFormat::CityTerraces || S.Format == EFormat::CityGlacier)
        {
            const int Tiers = ClampInt(S.DistrictCount, 2, 5);
            return ClampInt(static_cast<int>((Position.Y / S.Radius + 0.75f) / 1.5f * static_cast<float>(Tiers)), 0, Tiers - 1);
        }
        if (S.Format == EFormat::CityHarbor) return ClampInt(static_cast<int>((Position.Y / S.Radius - 0.10f) / 0.70f * static_cast<float>(Count)), 0, Count - 1);
        if (S.Format == EFormat::TownKapishcheCamps)
        {
            if (Position.Y > S.Radius * 0.15f && Position.X < 0.0f) return 0;
            return ClampInt(Position.X > S.Radius * 0.20f ? 1 : 2, 0, Count - 1);
        }
        if (S.Format == EFormat::CityCapitalVertical)
        {
            const int Tiers = CapitalTiers(S.DistrictCount);
            const float Radius = std::sqrt(Position.X * Position.X + Position.Y * Position.Y) / S.Radius;
            return ClampInt(static_cast<int>((Radius - 0.20f) / 0.80f * static_cast<float>(Tiers)), 0, Tiers - 1);
        }
        if (S.Format == EFormat::TownCrossingFerry) return ClampInt(static_cast<int>((Position.X / S.Radius + 0.95f) / 1.90f * static_cast<float>(Count)), 0, Count - 1);
        if (S.Format == EFormat::CityTwoShores) return Position.X >= 0.0f && Count > 1 ? 1 : 0;
        if (S.Format == EFormat::CityOkoCathedral)
        {
            const float Radius = std::sqrt(Position.X * Position.X + Position.Y * Position.Y);
            if (Position.Y < -S.Radius * 0.75f && Radius > S.Radius * 0.80f)
            {
                float Angle = Degrees(std::atan2(Position.Y, Position.X));
                if (Angle < 0.0f) Angle += 360.0f;
                return ClampInt(static_cast<int>((Angle - 200.0f) / 140.0f * static_cast<float>(Count)), 0, Count - 1);
            }
            if (std::abs(Position.X) > std::abs(Position.Y)) return (Position.X > 0.0f ? 1 : 0) % Count;
            return (Position.Y > 0.0f ? 2 : 3) % Count;
        }
        if (S.Format == EFormat::CityIslands) return ((Position.X >= 0.0f ? 1 : 0) + (Position.Y >= 0.0f ? 2 : 0)) % Count;
        if (Count > 4 && (S.Format == EFormat::CityGrid || S.Format == EFormat::TownGrid || S.Format == EFormat::TownGovernorate || S.Format == EFormat::CityGovernorateFactory))
        {
            const float Angle = std::fmod(Degrees(std::atan2(Position.Y, Position.X)) + 360.0f, 360.0f);
            return ClampInt(static_cast<int>(Angle / 360.0f * static_cast<float>(Count)), 0, Count - 1);
        }
        return ((Position.X >= 0.0f ? 1 : 0) + (Position.Y >= 0.0f ? 2 : 0)) % Count;
    }

    inline EDistrictType DistrictTypeFor(const FSettings& S, int District)
    {
        if (District >= 0 && District < 8 && S.DistrictTypes[District] != EDistrictType::Auto) return S.DistrictTypes[District];
        if (IsVillage(S.Format)) return EDistrictType::Residential;
        if (S.Format == EFormat::TownIndustrial || S.Format == EFormat::CityGovernorateFactory) return District % 2 ? EDistrictType::Industrial : EDistrictType::Residential;
        if (S.Format == EFormat::TownMarket || S.Format == EFormat::TownDunesCaravan) return EDistrictType::Market;
        if (S.Format == EFormat::TownFort || S.Format == EFormat::TownGovernorate) return District == 0 ? EDistrictType::Military : EDistrictType::Residential;
        if (S.Format == EFormat::CityShrineRing || S.Format == EFormat::CityOkoCathedral) return EDistrictType::Religious;
        if (IsWaltLarge(S.Format) && IsLargeCity(S))
        {
            if (District == 0) return EDistrictType::Noble;
            if (District == 1) return EDistrictType::Market;
            if (District == 2) return EDistrictType::Poor;
        }
        if (IsPristanLarge(S.Format) && IsLargeCity(S))
        {
            if (District == 2) return EDistrictType::Market;
            if (District == 0) return EDistrictType::Harbor;
            return EDistrictType::Residential;
        }
        if (IsPristan(S.Format)) return District == 0 ? EDistrictType::Harbor : EDistrictType::Residential;
        if (S.DistrictCount >= 4)
        {
            const EDistrictType Types[] = {EDistrictType::Residential, EDistrictType::Market, EDistrictType::Religious, EDistrictType::Industrial};
            return Types[District >= 0 ? District % 4 : 0];
        }
        return EDistrictType::Residential;
    }

    inline const char* DistrictTypeName(EDistrictType Type)
    {
        switch (Type)
        {
            case EDistrictType::Auto: return "Auto";
            case EDistrictType::Residential: return "Residential";
            case EDistrictType::Market: return "Market";
            case EDistrictType::Industrial: return "Industrial";
            case EDistrictType::Noble: return "Noble";
            case EDistrictType::Poor: return "Poor";
            case EDistrictType::Religious: return "Religious";
            case EDistrictType::Harbor: return "Harbor";
            case EDistrictType::Military: return "Military";
            default: return "Residential";
        }
    }

    inline bool HasDistrictHouseMesh(const FSettings& S, int District)
    {
        return District >= 0 && District < 8 && S.DistrictHouseMeshes[District];
    }

    // UE units are centimeters (1 uu = 1 cm): the default character capsule is
    // ~192 cm tall and 84-96 cm wide, doorways must be ~110-140 x 210-230 and
    // walls 300+. Houses are wide urban blocks now: frontage 1890-2240,
    // depth 1935-2340, varied per house for silhouette rhythm.
    // The shape depends only on the house index so every consumer (plot, item,
    // separation) derives the same footprint.
    inline int HouseShapeFor(int Index)
    {
        return Index < 0 ? 0 : (Index * 3) % 7;
    }

    inline void HouseShapeDims(int Index, float& Width, float& Depth)
    {
        static const float Widths[7] = {2240.0f, 2240.0f, 2100.0f, 2240.0f, 1890.0f, 2240.0f, 2100.0f};
        static const float Depths[7] = {2070.0f, 2070.0f, 2340.0f, 2070.0f, 1935.0f, 1980.0f, 2070.0f};
        const int Shape = HouseShapeFor(Index) % 7;
        Width = Widths[Shape];
        Depth = Depths[Shape];
    }

    inline int HouseVariantFor(const FSettings& S, int Index, int District)
    {
        if (HasDistrictHouseMesh(S, District)) return -1;
        int Options[5] = {}, Count = 0;
        if (S.bHouseWhole) Options[Count++] = 0;
        for (int Variant = 0; Variant < 4; ++Variant) if (S.HouseVariants[Variant]) Options[Count++] = Variant + 1;
        return Count ? Options[static_cast<int>(Unit(S.Seed, 17000 + Index) * static_cast<float>(Count)) % Count] : 0;
    }

    inline bool HasWholeHouse(const FSettings& S, int Index, int District)
    {
        if (HasDistrictHouseMesh(S, District) || S.bHouseWhole) return true;
        for (bool bVariant : S.HouseVariants) if (bVariant) return true;
        (void)Index;
        return false;
    }

    inline const char* ArchitectureName(EArchitectureStyle Style)
    {
        switch (Style)
        {
            case EArchitectureStyle::Medieval: return "Medieval";
            case EArchitectureStyle::TimberFrame: return "TimberFrame";
            case EArchitectureStyle::Gothic: return "Gothic";
            case EArchitectureStyle::Steampunk: return "Steampunk";
            default: return "Auto";
        }
    }

    inline EArchitectureStyle ArchitectureFor(const FSettings& S, int Index, int District)
    {
        if (S.ArchitectureStyle != EArchitectureStyle::Auto) return S.ArchitectureStyle;
        const EDistrictType Type = DistrictTypeFor(S, District);
        const float Pick = Unit(S.Seed, 18000 + Index);
        if (Type == EDistrictType::Religious || Type == EDistrictType::Noble) return Pick < 0.78f ? EArchitectureStyle::Gothic : EArchitectureStyle::Steampunk;
        if (Type == EDistrictType::Industrial || Type == EDistrictType::Military) return Pick < 0.72f ? EArchitectureStyle::Steampunk : EArchitectureStyle::Gothic;
        if (IsVillage(S.Format)) return Pick < 0.58f ? EArchitectureStyle::TimberFrame : EArchitectureStyle::Medieval;
        if (Type == EDistrictType::Poor || Type == EDistrictType::Market) return Pick < 0.65f ? EArchitectureStyle::TimberFrame : EArchitectureStyle::Medieval;
        if (IsTown(S.Format)) return Pick < 0.48f ? EArchitectureStyle::TimberFrame : (Pick < 0.78f ? EArchitectureStyle::Medieval : (Pick < 0.92f ? EArchitectureStyle::Gothic : EArchitectureStyle::Steampunk));
        return Pick < 0.31f ? EArchitectureStyle::Medieval : (Pick < 0.59f ? EArchitectureStyle::TimberFrame : (Pick < 0.81f ? EArchitectureStyle::Gothic : EArchitectureStyle::Steampunk));
    }

    template <typename TEmit>
    inline void BuildHouse(const FSettings& S, const FPlot& Plot, int Index, TEmit&& EmitItem, int District)
    {
        const int HouseDistrict = District >= 0 ? District : Plot.District;
        const auto EmitHouse = [&](ERole Role, const FVector3& Location, const FVector3& Scale, float Pitch = 0.0f, float Yaw = 0.0f, float Roll = 0.0f) { EmitItem(Role, Location, Scale, Pitch, Yaw, Roll, HouseDistrict, Index, Plot.Center); };
        const auto EmitHouseLocal = [&](ERole Role, const FVector3& Local, const FVector3& Scale, float Pitch = 0.0f, float LocalYaw = 0.0f, float Roll = 0.0f)
        {
            EmitHouse(Role, Add(Plot.Center, RotateLocal(Local, Plot.Yaw)), Scale, Pitch, Plot.Yaw + LocalYaw, Roll);
        };
        const FVector3& Center = Plot.Center;
        const float Scale = Plot.Scale, Facing = Plot.Yaw;
        const int Floors = FloorsFor(S);
        // Unreal units are centimeters: 420-476 cm ground walls, 406 cm upper
        // floors, and a wide urban footprint (1890-2240 x 1935-2340) so the
        // ~192 cm character capsule fits through a real doorway.
        float ShapeWidth = 640.0f, ShapeDepth = 460.0f;
        HouseShapeDims(Index, ShapeWidth, ShapeDepth);
        const float FloorStep = 406.0f;
        const float GroundHeight = Floors > 1 ? 420.0f : 420.0f + Unit(S.Seed, 2000 + Index) * 56.0f;
        const float Height = (GroundHeight + static_cast<float>(Floors - 1) * FloorStep) * Scale;
        const float Width = ShapeWidth * Scale, Depth = ShapeDepth * Scale;
        const bool bDistrictWhole = HasDistrictHouseMesh(S, HouseDistrict);
        const bool bWhole = HasWholeHouse(S, Index, HouseDistrict);
        const bool bModular = S.bHouseFloorWhole && !bDistrictWhole && (Floors > 1 || !bWhole);
        const bool bFallback = !bWhole && !bModular;
        const EArchitectureStyle Style = ArchitectureFor(S, Index, HouseDistrict);
        const EDistrictType Type = DistrictTypeFor(S, HouseDistrict);
        const bool bBalcony = Style == EArchitectureStyle::Gothic || Style == EArchitectureStyle::Steampunk || (Style == EArchitectureStyle::TimberFrame && (Index % 3 != 1));
        if (bWhole && (!bModular || Floors == 1))
        {
            // The house mesh renders in scene units, so its scale carries the shape footprint
            // (Width/100 x Depth/100 x Height/100) instead of the bare lot factor: a default cube
            // then fills the 640 x 460 footprint, matching the fallback wall exactly.
            EmitHouse(ERole::House, Center, {Width / 100.0f, Depth / 100.0f, Height / 100.0f}, 0.0f, Facing);
        }
        else
        {
            if (bModular)
            {
                EmitHouse(ERole::House, Center, {Width / 100.0f, Depth / 100.0f, Height / 100.0f}, 0.0f, Facing);
                for (int Floor = 1; Floor < Floors; ++Floor) EmitHouseLocal(ERole::HouseFloor, {0.0f, 0.0f, static_cast<float>(Floor) * FloorStep * Scale}, {Scale, Scale, Scale});
            }
            else EmitHouseLocal(ERole::Wall, {0.0f, 0.0f, Height * 0.5f}, {Width / 100.0f, Depth / 100.0f, Height / 100.0f});

            if (bFallback && !S.bWallMeshCustom)
            {
                for (int Floor = 0; Floor < Floors; ++Floor)
                {
                    const float FloorHeight = (Floor == 0 ? GroundHeight : FloorStep) * Scale;
                    const float Z = (static_cast<float>(Floor) * FloorStep + (Floor == 0 ? GroundHeight * 0.5f : FloorStep * 0.5f)) * Scale;
                    const FVector3 FrontScale{ShapeWidth / 100.0f * Scale, ShapeDepth / 100.0f * Scale, FloorHeight / 100.0f};
                    EmitHouseLocal(Floor == 0 ? ERole::Facade : ERole::FacadeUpper, {0.0f, 0.0f, Z}, FrontScale);
                    EmitHouseLocal(ERole::SideWall, {0.0f, 0.0f, Z}, {ShapeDepth / 100.0f * Scale, ShapeWidth / 100.0f * Scale, FloorHeight / 100.0f}, 0.0f, -90.0f);
                    EmitHouseLocal(ERole::SideWall, {0.0f, 0.0f, Z}, {ShapeDepth / 100.0f * Scale, ShapeWidth / 100.0f * Scale, FloorHeight / 100.0f}, 0.0f, 90.0f);
                    EmitHouseLocal(ERole::SideWall, {0.0f, 0.0f, Z}, {ShapeWidth / 100.0f * Scale, ShapeDepth / 100.0f * Scale, FloorHeight / 100.0f}, 0.0f, 180.0f);
                }
            }

            if (S.bHouseRoofWhole) EmitHouseLocal(ERole::HouseRoof, {0.0f, 0.0f, Height}, {Scale, Scale, Scale});
            else if (IsLowlands(S.Format)) EmitHouseLocal(ERole::Roof, {0.0f, 0.0f, Height + ShapeDepth * 0.12f * Scale}, {(Width + 80.0f * Scale) / 100.0f, (Depth + 80.0f * Scale) / 100.0f, 1.35f * Scale});
            else
            {
                // Two pitched panels: the ridge runs along the frontage, so the
                // rise and overhang follow the depth of this house's shape.
                const float RoofY = ShapeDepth * 0.23429f * Scale;
                const float RoofZ = Height + ShapeDepth * 0.22286f * Scale;
                const float PanelX = ShapeWidth * 0.011125f * Scale;
                const float PanelY = ShapeDepth * 0.0064286f * Scale;
                EmitHouseLocal(ERole::Roof, {0.0f, -RoofY, RoofZ}, {PanelX, PanelY, 0.25f * Scale}, 0.0f, 0.0f, -40.0f);
                EmitHouseLocal(ERole::Roof, {0.0f, RoofY, RoofZ}, {PanelX, PanelY, 0.25f * Scale}, 0.0f, 0.0f, 40.0f);
                if (bFallback && !S.bWallMeshCustom)
                {
                    EmitHouseLocal(ERole::Gable, {ShapeWidth * 0.49f * Scale, 0.0f, Height + ShapeDepth * 0.21429f * Scale}, {0.08f * Scale, ShapeDepth / 100.0f * Scale, ShapeDepth * 0.0042857f * Scale});
                    EmitHouseLocal(ERole::Gable, {-ShapeWidth * 0.49f * Scale, 0.0f, Height + ShapeDepth * 0.21429f * Scale}, {0.08f * Scale, ShapeDepth / 100.0f * Scale, ShapeDepth * 0.0042857f * Scale}, 0.0f, 180.0f);
                }
            }
            EmitHouseLocal(ERole::Timber, {0.0f, 0.0f, Height + ShapeDepth * 0.42857f * Scale}, {ShapeWidth * 0.01125f * Scale, 0.17f * Scale, 0.17f * Scale});

            if (S.bDetails)
            {
                if (S.bRoofDetails && S.DetailDensity > 0.0f && !S.bRoofMeshCustom && !IsLowlands(S.Format) && !S.bHouseRoofWhole)
                {
                    if (Index % 3 != 1 || S.DetailDensity >= 1.5f) EmitHouseLocal(ERole::RoofDormer, {ShapeWidth * 0.1875f * Scale, (Index % 2 ? -ShapeDepth * 0.3f : ShapeDepth * 0.3f) * Scale, Height + ShapeDepth * 0.2857f * Scale}, {0.95f * Scale, 0.95f * Scale, 0.95f * Scale}, 0.0f, Index % 2 ? -90.0f : 90.0f);
                    if (S.DetailDensity >= 0.75f && (Index % 3 == 1 || Style == EArchitectureStyle::Steampunk || S.DetailDensity >= 1.5f)) EmitHouseLocal(ERole::RoofVent, {-ShapeWidth * 0.2875f * Scale, -ShapeDepth * 0.1286f * Scale, Height + ShapeDepth * 0.32f * Scale}, {0.55f * Scale, 0.55f * Scale, 0.65f * Scale});
                    if (S.DetailDensity >= 1.5f && Index % 2 == 0) EmitHouseLocal(ERole::RoofDormer, {-ShapeWidth * 0.2375f * Scale, -ShapeDepth * 0.3f * Scale, Height + ShapeDepth * 0.2857f * Scale}, {0.85f * Scale, 0.85f * Scale, 0.85f * Scale}, 0.0f, -90.0f);
                    if (S.DetailDensity >= 1.9f && Index % 2 == 0) EmitHouseLocal(ERole::RoofVent, {ShapeWidth * 0.3125f * Scale, 0.0f, Height + ShapeDepth * 0.32f * Scale}, {0.48f * Scale, 0.48f * Scale, 0.60f * Scale});
                }
                if (bFallback && !S.bWallMeshCustom && S.DetailDensity >= 0.75f)
                {
                    EmitHouseLocal(ERole::WallTorch, {Width * 0.5f + 8.0f * Scale, (Index % 2 ? -ShapeDepth * 0.363f : ShapeDepth * 0.363f) * Scale, 175.0f * Scale}, {0.48f * Scale, 0.48f * Scale, 0.65f * Scale});
                    if (S.DetailDensity >= 1.5f) EmitHouseLocal(ERole::WallTorch, {Width * 0.5f + 8.0f * Scale, (Index % 2 ? ShapeDepth * 0.363f : -ShapeDepth * 0.363f) * Scale, 175.0f * Scale}, {0.48f * Scale, 0.48f * Scale, 0.65f * Scale});
                }
                // The door leaf fills the facade arch: ~165 cm wide x 300 tall
                // against the 420 cm ground floor, so the capsule walks through.
                const float DoorWidth = std::min(0.26f * ShapeDepth - 4.0f, 165.0f) / 100.0f;
                EmitHouseLocal(ERole::Door, {ShapeWidth * 0.4f * Scale, -ShapeDepth * 0.137f * Scale, std::min(0.41f * GroundHeight, 150.0f) * Scale}, {0.10f * Scale, DoorWidth * Scale, std::min(0.82f * GroundHeight, 300.0f) / 100.0f * Scale}, 0.0f, 80.0f);
                for (int Floor = 0; Floor < Floors; ++Floor)
                {
                    const float FloorHeight = (Floor == 0 ? GroundHeight : FloorStep) * Scale;
                    const float Base = static_cast<float>(Floor) * FloorStep * Scale;
                    const float WindowZ = FloorHeight * 0.56f;
                    const float FrontLeaf = std::min(0.16f * ShapeDepth + 6.0f, 150.0f) / 100.0f;
                    const float SideLeaf = std::min(0.18f * ShapeWidth - 4.0f, 160.0f) / 100.0f;
                    const float LeafHeight = (FloorHeight / 100.0f) * 0.32f - 0.04f;
                    EmitHouseLocal(ERole::Window, {ShapeWidth * 0.495f * Scale, -ShapeDepth * 0.26f * Scale, Base + WindowZ}, {0.10f * Scale, FrontLeaf * Scale, LeafHeight * Scale});
                    EmitHouseLocal(ERole::Window, {ShapeWidth * 0.495f * Scale, ShapeDepth * 0.26f * Scale, Base + WindowZ}, {0.10f * Scale, FrontLeaf * Scale, LeafHeight * Scale});
                    if (bFallback && !S.bWallMeshCustom)
                    {
                        EmitHouseLocal(ERole::Window, {0.0f, -(ShapeDepth * 0.5f + 6.0f) * Scale, Base + WindowZ}, {0.10f * Scale, SideLeaf * Scale, LeafHeight * Scale}, 0.0f, -90.0f);
                        EmitHouseLocal(ERole::Window, {0.0f, (ShapeDepth * 0.5f + 6.0f) * Scale, Base + WindowZ}, {0.10f * Scale, SideLeaf * Scale, LeafHeight * Scale}, 0.0f, 90.0f);
                        EmitHouseLocal(ERole::Window, {-(Width * 0.5f + 7.0f * Scale), 0.0f, Base + WindowZ}, {0.10f * Scale, SideLeaf * Scale, LeafHeight * Scale}, 0.0f, 180.0f);
                        if (Floor > 0)
                        {
                            if (bBalcony && Floor % 2 == 1)
                            {
                                EmitHouseLocal(ERole::Door, {ShapeWidth * 0.4f * Scale, -ShapeDepth * 0.137f * Scale, Base + std::min(0.41f * FloorStep, 150.0f) * Scale}, {0.10f * Scale, DoorWidth * Scale, std::min(0.82f * FloorStep, 300.0f) / 100.0f * Scale}, 0.0f, 80.0f);
                                EmitHouseLocal(ERole::Balcony, {ShapeWidth * 0.575f * Scale, 0.0f, Base + 65.0f * Scale}, {0.75f * Scale, 1.70f * Scale, 1.0f * Scale});
                            }
                            else EmitHouseLocal(ERole::Window, {ShapeWidth * 0.49f * Scale, 0.0f, Base + std::min(0.41f * FloorStep, 150.0f) * Scale}, {0.10f * Scale, DoorWidth * Scale, std::min(0.82f * FloorStep, 300.0f) / 100.0f * Scale});
                        }
                    }
                }
                if (bFallback && !S.bWallMeshCustom && !IsLowlands(S.Format) && !S.bHouseRoofWhole) EmitHouseLocal(ERole::Window, {Width * 0.5f + 8.0f * Scale, 0.0f, Height + ShapeDepth * 0.21429f * Scale}, {0.10f * Scale, 0.45f * Scale, 0.55f * Scale});
                EmitHouseLocal(ERole::Chimney, {-ShapeWidth * 0.2f * Scale, ShapeDepth * 0.1f * Scale, Height + ShapeDepth * 0.2714f * Scale}, {0.60f * Scale, 0.60f * Scale, 2.0f * Scale});
            }
        }

        if (bFallback) EmitHouseLocal(ERole::Foundation, {0.0f, 0.0f, 4.0f * Scale}, {ShapeWidth / 100.0f * Scale, ShapeDepth / 100.0f * Scale, 0.18f * Scale});
        if (bFallback && S.bInteriors)
        {
            EmitHouseLocal(ERole::InteriorCeiling, {0.0f, 0.0f, Height - 6.0f * Scale}, {(ShapeWidth - 10.0f) / 100.0f * Scale, (ShapeDepth - 10.0f) / 100.0f * Scale, 0.12f * Scale});
            for (int Floor = 1; Floor < Floors; ++Floor) EmitHouseLocal(ERole::InteriorFloor, {0.0f, 0.0f, static_cast<float>(Floor) * FloorStep * Scale}, {(ShapeWidth - 10.0f) / 100.0f * Scale, (ShapeDepth - 10.0f) / 100.0f * Scale, 0.12f * Scale});
            for (int Floor = 0; Floor + 1 < Floors; ++Floor) EmitHouseLocal(ERole::Stair, {-ShapeWidth * 0.25f * Scale, -ShapeDepth * 0.25f * Scale, (FloorStep * 0.5f + static_cast<float>(Floor) * FloorStep) * Scale}, {1.60f * Scale, 1.20f * Scale, FloorStep / 100.0f * Scale});
            for (int Floor = 1; Floor < Floors; ++Floor) EmitHouseLocal(ERole::Partition, {ShapeWidth * 0.05f * Scale, 0.0f, (static_cast<float>(Floor) * FloorStep + FloorStep * 0.5f) * Scale}, {0.08f * Scale, (ShapeDepth - 60.0f) / 100.0f * Scale, FloorStep / 100.0f * Scale});
            if (S.bProps)
            {
                for (int Floor = 0; Floor < Floors; ++Floor)
                {
                    const float Base = static_cast<float>(Floor) * FloorStep * Scale;
                    const float FloorZ = Base + 10.0f * Scale;
                    // Real-world furniture sizes stay human-scaled; only the
                    // placement spreads out over the larger rooms.
                    if (Floor == 0)
                    {
                        EmitHouseLocal(ERole::Table, {40.0f * Scale, 85.0f * Scale, FloorZ + 42.0f * Scale}, {1.05f * Scale, 0.75f * Scale, 0.84f * Scale});
                        EmitHouseLocal(ERole::Chair, {131.0f * Scale, 85.0f * Scale, FloorZ + 35.0f * Scale}, {0.55f * Scale, 0.55f * Scale, 0.70f * Scale}, 0.0f, 180.0f);
                        EmitHouseLocal(ERole::Chair, {-56.0f * Scale, 85.0f * Scale, FloorZ + 35.0f * Scale}, {0.55f * Scale, 0.55f * Scale, 0.70f * Scale});
                    }
                    else
                    {
                        EmitHouseLocal(ERole::Bed, {-152.0f * Scale, 105.0f * Scale, FloorZ + 35.0f * Scale}, {1.45f * Scale, 0.85f * Scale, 0.70f * Scale});
                        EmitHouseLocal(ERole::Table, {136.0f * Scale, 98.0f * Scale, FloorZ + 42.0f * Scale}, {0.75f * Scale, 0.60f * Scale, 0.84f * Scale});
                        EmitHouseLocal(ERole::Chair, {208.0f * Scale, 98.0f * Scale, FloorZ + 35.0f * Scale}, {0.50f * Scale, 0.50f * Scale, 0.70f * Scale}, 0.0f, 180.0f);
                    }
                    if (Floor == 0) EmitHouseLocal(ERole::Hearth, {-216.0f * Scale, 138.0f * Scale, FloorZ + 55.0f * Scale}, {0.80f * Scale, 0.75f * Scale, 1.10f * Scale});
                    if (S.bInteriorClutter && S.DetailDensity > 0.0f)
                    {
                        EmitHouseLocal(ERole::Shelf, {-248.0f * Scale, -7.0f * Scale, FloorZ + 46.0f * Scale}, {0.65f * Scale, 0.90f * Scale, 0.92f * Scale});
                        if (S.DetailDensity >= 0.5f) EmitHouseLocal(ERole::Rug, {104.0f * Scale, -85.0f * Scale, FloorZ + 1.0f * Scale}, {1.10f * Scale, 0.70f * Scale, 0.10f * Scale});
                        if (S.DetailDensity >= 1.0f) EmitHouseLocal(ERole::Pottery, {-260.0f * Scale, -160.0f * Scale, FloorZ + 22.0f * Scale}, {0.45f * Scale, 0.45f * Scale, 0.44f * Scale});
                        if (S.DetailDensity >= 1.5f) EmitHouseLocal(ERole::Sack, {232.0f * Scale, 160.0f * Scale, FloorZ + 28.0f * Scale}, {0.52f * Scale, 0.52f * Scale, 0.56f * Scale});
                        if (S.DetailDensity >= 1.9f) EmitHouseLocal(ERole::Sack, {232.0f * Scale, -155.0f * Scale, FloorZ + 28.0f * Scale}, {0.48f * Scale, 0.48f * Scale, 0.56f * Scale});
                    }
                }
            }
        }

        if (S.bProps)
        {
            EmitHouseLocal(ERole::Crate, {Width * 0.5f + 70.0f * Scale, -100.0f * Scale, 35.0f * Scale}, {0.7f * Scale, 0.7f * Scale, 0.7f * Scale}, 0.0f, 12.0f);
            EmitHouseLocal(ERole::Barrel, {Width * 0.5f + 70.0f * Scale, 95.0f * Scale, 45.0f * Scale}, {0.65f * Scale, 0.65f * Scale, 0.9f * Scale});
        }
        if (S.bStreetDetails && bFallback)
        {
            EmitHouseLocal(ERole::Paving, {Width * 0.5f + 80.0f * Scale, 0.0f, 3.0f}, {1.5f * Scale, 1.4f * Scale, 0.10f});
            if (Index % 3 == 0) EmitHouseLocal(ERole::Lantern, {Width * 0.5f + 56.0f * Scale, -ShapeDepth * 0.44f * Scale, 140.0f * Scale}, {0.75f * Scale, 0.75f * Scale, 2.5f * Scale});
            if (Index % 4 == 1) EmitHouseLocal(ERole::Bench, {Width * 0.5f + 60.0f * Scale, (ShapeDepth * 0.5f + 10.0f) * Scale, 35.0f * Scale}, {0.95f * Scale, 0.65f * Scale, 0.70f * Scale});
            if (Index % 4 == 2 || Type == EDistrictType::Market || Type == EDistrictType::Harbor) EmitHouseLocal(ERole::Sign, {Width * 0.5f + 8.0f * Scale, -(ShapeDepth * 0.5f + 10.0f) * Scale, 230.0f * Scale}, {0.75f * Scale, 0.75f * Scale, 0.65f * Scale});
            if (Index % 5 == 3 || Type == EDistrictType::Market) EmitHouseLocal(ERole::Awning, {Width * 0.5f + 50.0f * Scale, 0.0f, 125.0f * Scale}, {1.0f * Scale, 1.9f * Scale, 2.4f * Scale});
            if (Type == EDistrictType::Noble || Type == EDistrictType::Religious || Type == EDistrictType::Military || (Style == EArchitectureStyle::Gothic && Index % 4 == 0)) EmitHouseLocal(ERole::Banner, {Width * 0.5f + 10.0f * Scale, ShapeDepth * 0.4f * Scale, 230.0f * Scale}, {0.50f * Scale, 0.65f * Scale, 1.20f * Scale});
        }
    }

    template <typename TEmit>
    inline void BuildSettlement(const FSettings& S, TEmit&& Emit)
    {
        int Serial = 0;
        const auto EmitItem = [&](ERole Role, const FVector3& Location, const FVector3& Scale, float Pitch = 0.0f, float Yaw = 0.0f, float Roll = 0.0f, int District = -1, int HouseIndex = -1, const FVector3& HouseAnchor = {})
        {
            Emit(FItem{Role, Location, Scale, Pitch, Yaw, Roll, PointSeed(S.Seed, Serial), District >= 0 ? District : DistrictFor(S, Location), HouseIndex, HouseAnchor});
            ++Serial;
        };
        const auto EmitLocal = [&](ERole Role, const FVector3& Center, float Yaw, const FVector3& Local, const FVector3& Scale, float Pitch = 0.0f, float LocalYaw = 0.0f, float Roll = 0.0f, int District = -1)
        {
            EmitItem(Role, Add(Center, RotateLocal(Local, Yaw)), Scale, Pitch, Yaw + LocalYaw, Roll, District);
        };
        const auto Segment = [&](ERole Role, const FVector3& A, const FVector3& B, float Width, float Height, float ZOffset = 0.0f)
        {
            const float DX = B.X - A.X;
            const float DY = B.Y - A.Y;
            const float DZ = B.Z - A.Z;
            const float Horizontal = std::sqrt(DX * DX + DY * DY);
            const float Length = std::sqrt(DX * DX + DY * DY + DZ * DZ);
            if (Length < 1.0f) return;
            EmitItem(Role, {(A.X + B.X) * 0.5f, (A.Y + B.Y) * 0.5f, (A.Z + B.Z) * 0.5f + ZOffset}, {Length / 100.0f, Width / 100.0f, Height / 100.0f}, Degrees(std::atan2(DZ, Horizontal)), Degrees(std::atan2(DY, DX)));
        };
        const auto Ring = [&](ERole Role, float Radius, int Segments, float Width, float Height, float Z, bool bGates = false)
        {
            for (int Index = 0; Index < Segments; ++Index)
            {
                const float A = 360.0f * static_cast<float>(Index) / static_cast<float>(Segments);
                const float B = 360.0f * static_cast<float>(Index + 1) / static_cast<float>(Segments);
                if (bGates)
                {
                    const float Mid = (A + B) * 0.5f;
                    const float Cardinal = std::abs(std::fmod(Mid + 45.0f, 90.0f) - 45.0f);
                    if (Cardinal < 12.0f) continue;
                }
                Segment(Role, Polar(Radius, A, Z), Polar(Radius, B, Z), Width, Height);
            }
        };
        const auto Fence = [&](const FVector3& Center, float Yaw, float Scale)
        {
            EmitItem(ERole::FenceRail, Add(Center, {0.0f, 0.0f, 65.0f * Scale}), {1.8f * Scale, 0.18f * Scale, 0.16f * Scale}, 0.0f, Yaw);
            EmitItem(ERole::FenceRail, Add(Center, {0.0f, 0.0f, 105.0f * Scale}), {1.8f * Scale, 0.18f * Scale, 0.16f * Scale}, 0.0f, Yaw);
            EmitLocal(ERole::FencePost, Center, Yaw, {-85.0f * Scale, 0.0f, 75.0f * Scale}, {0.22f * Scale, 0.22f * Scale, 1.5f * Scale});
            EmitLocal(ERole::FencePost, Center, Yaw, {85.0f * Scale, 0.0f, 75.0f * Scale}, {0.22f * Scale, 0.22f * Scale, 1.5f * Scale});
        };

        const float R = S.Radius;
        const float W = S.StreetWidth;
        const EFormat Format = S.Format;
        const bool bGrid = Format == EFormat::TownGrid || Format == EFormat::TownFort || Format == EFormat::TownMarket || Format == EFormat::TownIndustrial || Format == EFormat::CityGrid || Format == EFormat::TownGovernorate || Format == EFormat::CityGovernorateFactory || Format == EFormat::CityCrossingDyuker || Format == EFormat::TownLowlandsBoiling;
        const bool bLinear = Format == EFormat::VillageStation || Format == EFormat::VillageRiver;
        const bool bRadial = Format == EFormat::CityRadial || Format == EFormat::CityCapital;
        const bool bRing = Format == EFormat::VillageClearing || Format == EFormat::VillageHill || IsMillHamlet(Format) || Format == EFormat::VillageMarsh || Format == EFormat::TownDunes || Format == EFormat::TownMushroom || Format == EFormat::CityConcentric || Format == EFormat::CityShrineRing || Format == EFormat::TownKapishcheRing || Format == EFormat::TownSteppeRing;

        if (S.bGround)
        {
            EmitItem(ERole::Ground, {0.0f, 0.0f, -10.0f}, {R * 2.6f / 100.0f, R * 2.6f / 100.0f, 0.20f});
        }

        if (S.bRoads)
        {
            if (bGrid)
            {
                const bool bIndustrial = Format == EFormat::TownIndustrial || Format == EFormat::TownLowlandsBoiling || Format == EFormat::CityGovernorateFactory;
                const int Side = GridSide(S.HouseCount, bIndustrial);
                const int Mid = Side / 2;
                const float Step = std::max(R * 1.68f / static_cast<float>(Side - 1), 2600.0f);
                const bool bFactory = Format == EFormat::CityGovernorateFactory;
                const bool bBoiling = Format == EFormat::TownLowlandsBoiling;
                const bool bCrossing = Format == EFormat::CityCrossingDyuker;
                float OffsetX = bFactory ? 0.25f * R : 0.0f;
                const float OffsetY = bFactory ? -0.35f * R : (bCrossing ? 0.34f * R : 0.0f);
                const bool bPump = Format == EFormat::VillageMarshPump;
                const float FactorX = bFactory ? 0.82f : (bBoiling ? 0.88f : 1.0f);
                const float FactorY = bFactory ? 0.85f : (bBoiling ? 0.85f : (bCrossing ? 0.65f : 1.0f));
                const float X0 = bFactory ? -0.42f * R : -0.92f * R;
                const float X1 = bFactory ? 0.92f * R : 0.92f * R;
                const float Y0 = bFactory ? -1.10f * R : (bCrossing ? -0.40f * R : -0.92f * R);
                const float Y1 = bFactory ? 0.42f * R : (bCrossing ? 0.70f * R : 0.92f * R);
                if (bPump) OffsetX = -0.53f * R;
                if (!bFactory && !bBoiling)
                {
                    Segment(ERole::Road, {X0, OffsetY, 3.0f}, {X1, OffsetY, 3.0f}, W, 10.0f);
                    Segment(ERole::Road, {OffsetX, Y0, 3.0f}, {OffsetX, Y1, 3.0f}, W, 10.0f);
                }
                // The pump block keeps only its centre cross: a half-step street
                // every 756 uu would run through the 640-wide rows.
                for (int Index = 0; bPump ? false : Index < Side - 1; ++Index)
                {
                    const float Position = (static_cast<float>(Index) + 0.5f - static_cast<float>(Mid)) * Step;
                    Segment(ERole::Road, {X0, OffsetY + Position * FactorY, 3.0f}, {X1, OffsetY + Position * FactorY, 3.0f}, W * 0.78f, 10.0f);
                    Segment(ERole::Road, {OffsetX + Position * FactorX, Y0, 3.0f}, {OffsetX + Position * FactorX, Y1, 3.0f}, W * 0.78f, 10.0f);
                }
                if (!bBoiling && !bFactory) EmitItem(ERole::Plaza, {0.0f, OffsetY, 6.0f}, {R * 0.16f / 100.0f, R * 0.16f / 100.0f, 0.12f});
            }
            else if (bLinear)
            {
                Segment(ERole::Road, {-0.94f * R, 0.0f, 3.0f}, {0.94f * R, 0.0f, 3.0f}, W, 10.0f);
                Segment(ERole::Road, {0.0f, -0.48f * R, 3.0f}, {0.0f, 0.48f * R, 3.0f}, W * 0.75f, 10.0f);
                EmitItem(ERole::Plaza, {0.0f, 0.0f, 6.0f}, {4.8f, 4.8f, 0.12f});
            }
            else if (bRadial)
            {
                const int Spokes = S.DistrictCount > 0 ? ClampInt(S.DistrictCount, 1, 8) : 8;
                if (Format == EFormat::CityRadial)
                {
                    // Reference-style ring-radial lattice: six ring streets,
                    // gate-aligned avenues from the inner ring out to the
                    // wall ring and two sector lanes per cell. The centre
                    // stays an open river delta (no plaza), and every span
                    // that touches water is dropped here so the canonical
                    // pass can replace it with a bridge.
                    const std::vector<FRadialWay> Ways = S.bWater ? CityRadialWaterways(R) : std::vector<FRadialWay>{};
                    const auto Roads = CityRadialRoads(R, W, Spokes);
                    std::vector<FRadialSpan> Dry, Bridges;
                    SplitCityRadialRoads(Roads, Ways, R, Dry, Bridges);
                    for (const FRadialSpan& Span : Dry)
                    {
                        if (Span.Pts.size() >= 2)
                            for (size_t P = 1; P < Span.Pts.size(); ++P)
                                Segment(ERole::Road, Span.Pts[P - 1], Span.Pts[P], Span.Width, 10.0f);
                        else
                            Segment(ERole::Road, Span.A, Span.B, Span.Width, 10.0f);
                    }
                }
                else
                {
                    for (int Index = 0; Index < Spokes; ++Index) Segment(ERole::Road, {0.0f, 0.0f, 3.0f}, Polar(R * 0.96f, 360.0f * static_cast<float>(Index) / static_cast<float>(Spokes), 3.0f), W, 10.0f);
                    // CityCapital's radial slots run uniformly from 0.15 R with no
                    // band gap at 0.45 R, so only the outer ring street fits there.
                    if (Format != EFormat::CityCapital) Ring(ERole::Road, R * 0.45f, 32, W * 0.80f, 10.0f, 3.0f);
                    Ring(ERole::Road, R * 0.78f, 40, W * 0.80f, 10.0f, 3.0f);
                    EmitItem(ERole::Plaza, {0.0f, 0.0f, 6.0f}, {R * 0.15f / 100.0f, R * 0.15f / 100.0f, 0.12f});
                }
            }
            else if (bRing)
            {
                if (Format == EFormat::CityConcentric)
                {
                    Ring(ERole::Road, R * 0.53f, 24, W * 0.80f, 10.0f, 3.0f);
                    Ring(ERole::Road, R * 0.76f, 28, W * 0.80f, 10.0f, 3.0f);
                    Ring(ERole::Road, R * 0.96f, 32, W * 0.80f, 10.0f, 3.0f);
                }
                else if (Format == EFormat::TownDunes)
                {
                    Ring(ERole::Road, R * 0.64f, 28, W, 10.0f, 3.0f);
                    Ring(ERole::Road, R * 0.90f, 32, W * 0.80f, 10.0f, 3.0f);
                }
                else if (Format != EFormat::VillageMarsh && Format != EFormat::TownKapishcheRing && Format != EFormat::TownSteppeRing)
                {
                    const float RoadRadius = Format == EFormat::VillageClearing ? 0.46f : (Format == EFormat::TownMushroom ? 0.60f : 0.78f);
                    Ring(ERole::Road, R * RoadRadius, 32, W, 10.0f, 3.0f);
                }
                if (Format != EFormat::VillageMarsh && Format != EFormat::CityShrineRing && Format != EFormat::TownKapishcheRing && Format != EFormat::TownSteppeRing)
                {
                    if (Format == EFormat::CityConcentric || Format == EFormat::VillageClearing)
                    {
                        // The house rings cross both axes, so the cross street
                        // steps around each ring band (ring radius +/- radial
                        // half extent + road half) instead of running under
                        // the houses.
                        static const float ConcentricCrossRings[] = {0.185f, 0.30f, 0.415f, 0.68f, 0.878f};
                        static const float ClearingCrossRings[] = {0.62f, 0.95f};
                        const float* CrossRingRadii = Format == EFormat::CityConcentric ? ConcentricCrossRings : ClearingCrossRings;
                        const int CrossRingCount = Format == EFormat::CityConcentric ? 5 : 2;
                        const float Band = 1250.0f;
                        const float MaxD = 0.88f * R;
                        float CutLo[8], CutHi[8];
                        int CutCount = 0;
                        for (int CrossIndex = 0; CrossIndex < CrossRingCount; ++CrossIndex)
                        {
                            const float Frac = CrossRingRadii[CrossIndex];
                            const float Center = Frac * R;
                            const float Lo = std::max(0.0f, Center - Band);
                            const float Hi = std::min(MaxD, Center + Band);
                            if (CutCount > 0 && Lo <= CutHi[CutCount - 1] + 600.0f)
                                CutHi[CutCount - 1] = std::max(CutHi[CutCount - 1], Hi);
                            else { CutLo[CutCount] = Lo; CutHi[CutCount] = Hi; ++CutCount; }
                        }
                        for (int Line = 0; Line < 2; ++Line)
                        {
                            for (int Side = 0; Side < 2; ++Side)
                            {
                                const float Sign = Side == 0 ? -1.0f : 1.0f;
                                const auto DashStart = [&](float From) { return FVector3{Line == 0 ? Sign * From : 0.0f, Line == 0 ? 0.0f : Sign * From, 3.0f}; };
                                const auto DashEnd = [&](float To) { return FVector3{Line == 0 ? Sign * To : 0.0f, Line == 0 ? 0.0f : Sign * To, 3.0f}; };
                                float Prev = 0.0f;
                                for (int Index = 0; Index < CutCount; ++Index)
                                {
                                    if (CutLo[Index] - Prev > 500.0f) Segment(ERole::Road, DashStart(Prev), DashEnd(CutLo[Index]), W * 0.75f, 10.0f);
                                    Prev = CutHi[Index];
                                }
                                if (MaxD - Prev > 500.0f) Segment(ERole::Road, DashStart(Prev), DashEnd(MaxD), W * 0.75f, 10.0f);
                            }
                        }
                    }
                    else
                    {
                        Segment(ERole::Road, {-0.88f * R, 0.0f, 3.0f}, {0.88f * R, 0.0f, 3.0f}, W * 0.75f, 10.0f);
                        Segment(ERole::Road, {0.0f, -0.88f * R, 3.0f}, {0.0f, 0.88f * R, 3.0f}, W * 0.75f, 10.0f);
                    }
                    EmitItem(ERole::Plaza, {0.0f, 0.0f, 6.0f}, {R * 0.15f / 100.0f, R * 0.15f / 100.0f, 0.12f});
                }
            }
            else if (Format == EFormat::CityTerraces || Format == EFormat::CityGlacier)
            {
                const int Tiers = S.DistrictCount > 0 ? ClampInt(S.DistrictCount, 2, 5) : 3;
                for (int Tier = 0; Tier < Tiers; ++Tier)
                {
                    const float Y = (-0.62f + 1.24f * static_cast<float>(Tier) / static_cast<float>(Tiers - 1)) * R;
                    const float Z = Format == EFormat::CityTerraces ? 180.0f * static_cast<float>(Tier) : 0.0f;
                    const float Offset = Format == EFormat::CityTerraces ? R * 0.08f * 3.0f / static_cast<float>(Tiers) : R * 0.12f;
                    const float RoadY = Y + (Tier == Tiers - 1 ? -Offset : Offset);
                    Segment(ERole::Road, {-0.85f * R, RoadY, Z + 4.0f}, {0.85f * R, RoadY, Z + 4.0f}, W, 10.0f);
                }
                if (Format == EFormat::CityTerraces)
                {
                    for (int Tier = 0; Tier < Tiers - 1; ++Tier)
                    {
                        const float Y0 = (-0.62f + 1.24f * static_cast<float>(Tier) / static_cast<float>(Tiers - 1)) * R;
                        const float Y1 = (-0.62f + 1.24f * static_cast<float>(Tier + 1) / static_cast<float>(Tiers - 1)) * R;
                        for (int Step = 0; Step < 8; ++Step)
                        {
                            const float A = static_cast<float>(Step) / 8.0f;
                            const float B = static_cast<float>(Step + 1) / 8.0f;
                            Segment(ERole::Road, {0.86f * R, Y0 + (Y1 - Y0) * A, 180.0f * static_cast<float>(Tier) + 180.0f * A + 4.0f}, {0.86f * R, Y0 + (Y1 - Y0) * B, 180.0f * static_cast<float>(Tier) + 180.0f * B + 4.0f}, W, 10.0f);
                        }
                    }
                }
            }
            else if (Format == EFormat::CityCanal || Format == EFormat::CityHarbor)
            {
                Segment(ERole::Road, {-0.82f * R, 0.0f, 3.0f}, {0.88f * R, 0.0f, 3.0f}, W, 10.0f);
                if (Format == EFormat::CityCanal)
                {
                    Segment(ERole::Road, {0.0f, -0.78f * R, 3.0f}, {0.0f, 0.78f * R, 3.0f}, W, 10.0f);
                    Segment(ERole::Road, {0.43f * R, -0.78f * R, 3.0f}, {0.43f * R, 0.78f * R, 3.0f}, W, 10.0f);
                    Segment(ERole::Road, {0.85f * R, -0.78f * R, 3.0f}, {0.85f * R, 0.78f * R, 3.0f}, W, 10.0f);
                }
                else
                {
                    Segment(ERole::Road, {-0.88f * R, 0.45f * R, 243.0f}, {0.88f * R, 0.45f * R, 243.0f}, W, 10.0f);
                    Segment(ERole::Road, {-0.88f * R, 0.0f, 243.0f}, {-0.88f * R, 0.80f * R, 243.0f}, W, 10.0f);
                    Segment(ERole::Road, {0.88f * R, 0.0f, 243.0f}, {0.88f * R, 0.80f * R, 243.0f}, W, 10.0f);
                }
                EmitItem(ERole::Plaza, {0.28f * R, 0.0f, 6.0f}, {R * 0.13f / 100.0f, R * 0.13f / 100.0f, 0.12f});
            }
            else if (Format == EFormat::CityIslands)
            {
                Segment(ERole::Road, {-0.85f * R, 0.0f, 3.0f}, {0.85f * R, 0.0f, 3.0f}, W, 10.0f);
                Segment(ERole::Road, {0.0f, -0.85f * R, 3.0f}, {0.0f, 0.85f * R, 3.0f}, W, 10.0f);
                EmitItem(ERole::Plaza, {0.0f, 0.0f, 6.0f}, {R * 0.14f / 100.0f, R * 0.14f / 100.0f, 0.12f});
            }
            else if (Format == EFormat::CityTwoShores)
            {
                Segment(ERole::Road, {-0.72f * R, -0.85f * R, 3.0f}, {-0.72f * R, 0.85f * R, 3.0f}, W, 10.0f);
                Segment(ERole::Road, {0.72f * R, -0.85f * R, 3.0f}, {0.72f * R, 0.85f * R, 3.0f}, W, 10.0f);
                EmitItem(ERole::Plaza, {-0.55f * R, 0.0f, 6.0f}, {5.0f, 5.0f, 0.12f});
            }
        }

        if (S.bWater && UsesWater(Format))
        {
            if (Format == EFormat::CityCanal)
            {
                for (int Index = 0; Index < 5; ++Index)
                {
                    const float Y = (-0.62f + 0.31f * static_cast<float>(Index)) * R;
                    Segment(ERole::Water, {-0.88f * R, 0.0f, 2.0f}, {-0.04f * R, Y, 2.0f}, R * 0.13f, 8.0f);
                    Segment(ERole::CanalBank, {-0.88f * R, 0.0f, 4.0f}, {-0.04f * R, Y + R * 0.09f, 4.0f}, 45.0f, 15.0f);
                }
                Segment(ERole::Bridge, {-0.12f * R, 0.0f, 35.0f}, {0.18f * R, 0.0f, 35.0f}, W, 35.0f);
            }
            else if (Format == EFormat::CityIslands)
            {
                Segment(ERole::Water, {-0.95f * R, 0.0f, 2.0f}, {0.95f * R, 0.0f, 2.0f}, R * 0.22f, 8.0f);
                Segment(ERole::Water, {0.0f, -0.95f * R, 2.0f}, {0.0f, 0.95f * R, 2.0f}, R * 0.22f, 8.0f);
                Segment(ERole::Bridge, {-0.22f * R, 0.0f, 35.0f}, {0.22f * R, 0.0f, 35.0f}, W, 35.0f);
                Segment(ERole::Bridge, {0.0f, -0.22f * R, 35.0f}, {0.0f, 0.22f * R, 35.0f}, W, 35.0f);
            }
            else if (Format == EFormat::CityTwoShores)
            {
                Segment(ERole::Water, {0.0f, -0.95f * R, 2.0f}, {0.0f, 0.95f * R, 2.0f}, R * 0.28f, 8.0f);
                // The spans stop short of the shore housing: the bands only have
                // to read as crossings, and the outer slots sit past 0.42 R.
                for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Bridge, {-0.40f * R, static_cast<float>(Index) * R * 0.43f, 35.0f}, {0.40f * R, static_cast<float>(Index) * R * 0.43f, 35.0f}, W, 35.0f);
            }
            else if (Format == EFormat::CityGlacier)
            {
                for (int Index = -1; Index <= 1; Index += 2)
                {
                    Segment(ERole::Water, {-0.95f * R, static_cast<float>(Index) * R * 0.33f, 2.0f}, {0.95f * R, static_cast<float>(Index) * R * 0.33f, 2.0f}, R * 0.20f, 8.0f);
                    Segment(ERole::CanalBank, {-0.95f * R, static_cast<float>(Index) * R * 0.43f, 4.0f}, {0.95f * R, static_cast<float>(Index) * R * 0.43f, 4.0f}, 45.0f, 15.0f);
                }
                for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Bridge, {static_cast<float>(Index) * R * 0.55f, -0.72f * R, 35.0f}, {static_cast<float>(Index) * R * 0.55f, 0.72f * R, 35.0f}, W, 35.0f);
            }
            else if (Format == EFormat::CityHarbor)
            {
                Segment(ERole::Water, {-0.95f * R, -0.50f * R, 2.0f}, {0.95f * R, -0.50f * R, 2.0f}, R * 0.75f, 8.0f);
                Segment(ERole::CanalBank, {-0.95f * R, -0.08f * R, 4.0f}, {0.95f * R, -0.08f * R, 4.0f}, 70.0f, 18.0f);
                for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Dock, {static_cast<float>(Index) * R * 0.55f, -0.10f * R, 25.0f}, {static_cast<float>(Index) * R * 0.55f, -0.75f * R, 25.0f}, W * 0.85f, 30.0f);
            }
            else if (Format == EFormat::VillageRiver)
            {
                Segment(ERole::Water, {-0.95f * R, -0.60f * R, 2.0f}, {0.95f * R, -0.60f * R, 2.0f}, R * 0.32f, 8.0f);
                Segment(ERole::CanalBank, {-0.95f * R, -0.42f * R, 4.0f}, {0.95f * R, -0.42f * R, 4.0f}, 35.0f, 15.0f);
                for (int Index = -1; Index <= 1; Index += 2) Segment(ERole::Dock, {static_cast<float>(Index) * R * 0.45f, -0.40f * R, 25.0f}, {static_cast<float>(Index) * R * 0.45f, -0.75f * R, 25.0f}, W * 0.75f, 25.0f);
                Segment(ERole::Bridge, {0.0f, -0.75f * R, 35.0f}, {0.0f, -0.25f * R, 35.0f}, W, 30.0f);
            }
            else if (Format == EFormat::VillageMarsh)
            {
                Ring(ERole::Water, R * 1.02f, 8, R * 0.22f, 8.0f, 2.0f);
                EmitItem(ERole::Water, {0.0f, 0.0f, 2.0f}, {R * 0.42f / 100.0f, R * 0.42f / 100.0f, 0.08f});
                for (int Index = 0; Index < 4; ++Index) Segment(ERole::Bridge, {0.0f, 0.0f, 25.0f}, Polar(R * 0.72f, static_cast<float>(Index) * 90.0f, 25.0f), W * 0.75f, 25.0f);
            }
        }

        if (Format == EFormat::CityTerraces)
        {
            const int Tiers = S.DistrictCount > 0 ? ClampInt(S.DistrictCount, 2, 5) : 3;
            for (int Tier = 0; Tier < Tiers; ++Tier)
            {
                const float Y = (-0.62f + 1.24f * static_cast<float>(Tier) / static_cast<float>(Tiers - 1)) * R;
                EmitItem(ERole::Terrace, {0.0f, Y, 180.0f * static_cast<float>(Tier) - 8.0f}, {R * 1.78f / 100.0f, R * 0.70f / static_cast<float>(Tiers) / 100.0f, 0.16f});
            }
        }

        if (S.bRail && UsesRail(Format) && Format != EFormat::CityShrineRing && Format != EFormat::CityOkoCathedral && Format != EFormat::TownSteppeRing && Format != EFormat::CityGovernorateFactory && Format != EFormat::TownCrossingFerry && Format != EFormat::CityCapitalVertical && Format != EFormat::TownKapishcheCamps && Format != EFormat::TownDunes && Format != EFormat::CityCapital)
        {
            const float Y = Format == EFormat::CityHarbor ? 0.03f * R : (Format == EFormat::VillageStation ? -0.10f * R : (Format == EFormat::VillageRiver ? -0.28f * R : (Format == EFormat::VillageSteppeFort || Format == EFormat::CityCrossingDyuker ? 0.0f : (Format == EFormat::TownGovernorate || Format == EFormat::VillageMarshPump ? -0.92f * R : (Format == EFormat::TownKapishcheRing ? -0.65f * R : 0.92f * R)))));
            const float X0 = -0.95f * R;
            const float X1 = Format == EFormat::TownKapishcheRing || Format == EFormat::TownLowlandsBoiling ? -0.15f * R : 0.95f * R;
            const int Tracks = Format == EFormat::VillageSteppeFort || Format == EFormat::CityCrossingDyuker ? 2 : 1;
            for (int Track = 0; Track < Tracks; ++Track)
            {
                const float TrackY = Y + (Tracks == 1 ? 0.0f : (Track == 0 ? -100.0f : 100.0f));
                Segment(ERole::Rail, {X0, TrackY - 35.0f, 9.0f}, {X1, TrackY - 35.0f, 9.0f}, 12.0f, 14.0f);
                Segment(ERole::Rail, {X0, TrackY + 35.0f, 9.0f}, {X1, TrackY + 35.0f, 9.0f}, 12.0f, 14.0f);
                if (S.bDetails)
                {
                    const int Sleepers = ClampInt(static_cast<int>(R / 160.0f), 8, 80);
                    for (int Index = 0; Index < Sleepers; ++Index)
                    {
                        const float X = X0 + (X1 - X0) * (static_cast<float>(Index) + 0.5f) / static_cast<float>(Sleepers);
                        EmitItem(ERole::RailSleeper, {X, TrackY, 6.0f}, {0.22f, 1.25f, 0.12f});
                    }
                }
            }
        }

        for (int Index = 0; Index < S.HouseCount; ++Index)
        {
            const FPlot Plot = JitterPlot(S, PlotFor(S, Index), Index);
            const int District = IsVillage(Format) ? 0 : (Format == EFormat::TownCrossingFerry ? (S.DistrictCount > 0 ? ClampInt(2, 0, S.DistrictCount - 1) : 0) : (Format == EFormat::TownKapishcheCamps || Format == EFormat::CityOkoCathedral ? (S.DistrictCount > 0 ? Plot.District % S.DistrictCount : 0) : -1));
            BuildHouse(S, Plot, Index, EmitItem, District);
        }

        if (S.bWell && HasWell(Format))
        {
            const FVector3 Center = Format == EFormat::VillageHill || IsMillHamlet(Format) ? FVector3{R * 0.20f, 0.0f, 0.0f} : (Format == EFormat::VillageSteppeFort ? FVector3{-0.35f * R, 0.30f * R, 0.0f} : FVector3{0.0f, 0.0f, 0.0f});
            if (S.bWellWhole) EmitItem(ERole::Well, Center, {S.WellScale, S.WellScale, S.WellScale});
            else
            {
                EmitItem(ERole::WellBase, Add(Center, {0.0f, 0.0f, 45.0f * S.WellScale}), {1.8f * S.WellScale, 1.8f * S.WellScale, 0.9f * S.WellScale});
                EmitItem(ERole::WellWater, Add(Center, {0.0f, 0.0f, 92.0f * S.WellScale}), {1.2f * S.WellScale, 1.2f * S.WellScale, 0.08f * S.WellScale});
                EmitItem(ERole::WellPost, Add(Center, {-60.0f * S.WellScale, 0.0f, 135.0f * S.WellScale}), {0.2f * S.WellScale, 0.2f * S.WellScale, 2.7f * S.WellScale});
                EmitItem(ERole::WellPost, Add(Center, {60.0f * S.WellScale, 0.0f, 135.0f * S.WellScale}), {0.2f * S.WellScale, 0.2f * S.WellScale, 2.7f * S.WellScale});
                EmitItem(ERole::WellRoof, Add(Center, {0.0f, 0.0f, 270.0f * S.WellScale}), {2.4f * S.WellScale, 2.4f * S.WellScale, 1.1f * S.WellScale});
            }
        }

        if (S.bTower && (Format == EFormat::VillageRing || Format == EFormat::VillageHill))
        {
            const FVector3 Tower{R * 1.05f, 0.0f, 0.0f};
            if (S.bTowerWhole) EmitItem(ERole::Tower, Tower, {S.TowerScale, S.TowerScale, S.TowerScale}, 0.0f, 180.0f);
            else
            {
                EmitItem(ERole::TowerWall, Add(Tower, {0.0f, 0.0f, 300.0f * S.TowerScale}), {2.8f * S.TowerScale, 2.8f * S.TowerScale, 6.0f * S.TowerScale});
                EmitItem(ERole::TowerRoof, Add(Tower, {0.0f, 0.0f, 680.0f * S.TowerScale}), {4.0f * S.TowerScale, 4.0f * S.TowerScale, 2.8f * S.TowerScale});
            }
        }

        if (S.bCityWalls && HasGenericWalls(Format))
        {
            if (Format == EFormat::CityRadial)
            {
                // One wall ring at 1.02 R with a gate on every avenue angle:
                // openings flanked by towers, ring towers on the stretches
                // between, a gate plaza tucked inside each opening, and a
                // tower pair wherever the river or a canal pierces the wall.
                const int Spokes = ClampInt(S.DistrictCount > 0 ? S.DistrictCount : 6, 1, 8);
                const float WallR = R * 1.02f;
                const int Segments = 72;
                const float GapHalf = 4.0f;
                const auto NearGate = [&](float Angle)
                {
                    for (int Gate = 0; Gate < Spokes; ++Gate)
                    {
                        const float GateAngle = 360.0f * static_cast<float>(Gate) / static_cast<float>(Spokes);
                        if (std::abs(std::remainder(Angle - GateAngle, 360.0f)) < GapHalf + 1.2f) return true;
                    }
                    return false;
                };
                for (int Index = 0; Index < Segments; ++Index)
                {
                    const float A0 = 360.0f * static_cast<float>(Index) / static_cast<float>(Segments);
                    const float A1 = 360.0f * static_cast<float>(Index + 1) / static_cast<float>(Segments);
                    if (NearGate((A0 + A1) * 0.5f)) continue;
                    Segment(ERole::CityWall, Polar(WallR, A0, 200.0f), Polar(WallR, A1, 200.0f), 70.0f, 400.0f);
                }
                for (int Gate = 0; Gate < Spokes; ++Gate)
                {
                    const float Angle = 360.0f * static_cast<float>(Gate) / static_cast<float>(Spokes);
                    EmitItem(ERole::CityGate, Polar(WallR, Angle, 225.0f), {3.2f, 0.9f, 4.5f}, 0.0f, Angle + 90.0f);
                    if (S.bTower)
                    {
                        EmitItem(ERole::CityTower, Add(Polar(WallR, Angle - GapHalf - 1.0f), {0.0f, 0.0f, 275.0f}), {3.5f, 3.5f, 5.5f});
                        EmitItem(ERole::CityTower, Add(Polar(WallR, Angle + GapHalf + 1.0f), {0.0f, 0.0f, 275.0f}), {3.5f, 3.5f, 5.5f});
                    }
                    EmitItem(ERole::Plaza, Polar(WallR - R * 0.0375f, Angle, 4.0f), {R * 0.0325f / 100.0f, R * 0.0325f / 100.0f, 0.12f});
                }
                if (S.bTower)
                {
                    for (int Index = 0; Index < 18; ++Index)
                    {
                        const float Angle = 20.0f * static_cast<float>(Index) + 10.0f;
                        if (NearGate(Angle)) continue;
                        EmitItem(ERole::CityTower, Add(Polar(WallR, Angle), {0.0f, 0.0f, 275.0f}), {3.0f, 3.0f, 4.8f});
                    }
                    if (S.bWater)
                    {
                        for (const FRadialWallCrossing& Crossing : CityRadialWallCrossings(WallR, CityRadialWaterways(R)))
                        {
                            const float Offset = Crossing.HalfWidth + R * 0.0056f;
                            EmitItem(ERole::CityTower, Add(Crossing.Point, {Crossing.Normal.X * Offset, Crossing.Normal.Y * Offset, 275.0f}), {3.5f, 3.5f, 5.5f});
                            EmitItem(ERole::CityTower, Add(Crossing.Point, {-Crossing.Normal.X * Offset, -Crossing.Normal.Y * Offset, 275.0f}), {3.5f, 3.5f, 5.5f});
                        }
                    }
                }
            }
            else if (Format == EFormat::TownFort)
            {
                const float A = R * 0.95f;
                const FVector3 Corners[] = {{-A, -A, 0.0f}, {A, -A, 0.0f}, {A, A, 0.0f}, {-A, A, 0.0f}};
                for (int Index = 0; Index < 4; ++Index)
                {
                    const FVector3& P = Corners[Index]; const FVector3& Q = Corners[(Index + 1) % 4];
                    const FVector3 Mid{(P.X + Q.X) * 0.5f, (P.Y + Q.Y) * 0.5f, 0.0f};
                    const FVector3 D{(Q.X - P.X) * 0.05f, (Q.Y - P.Y) * 0.05f, 0.0f};
                    Segment(ERole::CityWall, P, Add(Mid, {-D.X, -D.Y, 0.0f}), 70.0f, 400.0f, 200.0f);
                    Segment(ERole::CityWall, Add(Mid, D), Q, 70.0f, 400.0f, 200.0f);
                    EmitItem(ERole::CityGate, Add(Mid, {0.0f, 0.0f, 225.0f}), {3.2f, 0.9f, 4.5f}, 0.0f, Index % 2 ? 90.0f : 0.0f);
                    if (S.bTower) EmitItem(ERole::CityTower, Add(P, {0.0f, 0.0f, 275.0f}), {3.5f, 3.5f, 5.5f});
                }
            }
            else
            {
                const int Walls = Format == EFormat::CityConcentric || IsCapital(Format) ? 3 : 1;
                for (int Wall = 0; Wall < Walls; ++Wall)
                {
                    const float Radius = R * (Walls == 1 ? 1.02f : (Format == EFormat::CityConcentric ? 0.58f + 0.44f * static_cast<float>(Wall) / static_cast<float>(Walls - 1) : (Format == EFormat::CityCapitalVertical ? 0.92f + 0.10f * static_cast<float>(Wall) / static_cast<float>(Walls - 1) : 0.68f + 0.34f * static_cast<float>(Wall) / static_cast<float>(Walls - 1))));
                    Ring(ERole::CityWall, Radius, 32, 70.0f, 400.0f, 200.0f, true);
                }
                for (int Gate = 0; Gate < 4; ++Gate)
                {
                    const float Angle = static_cast<float>(Gate) * 90.0f;
                    const FVector3 P = Polar(R * 1.02f, Angle, 225.0f);
                    EmitItem(ERole::CityGate, P, {3.2f, 0.9f, 4.5f}, 0.0f, Angle + 90.0f);
                    if (S.bTower) EmitItem(ERole::CityTower, Add(Polar(R * 1.02f, Angle + 45.0f), {0.0f, 0.0f, 275.0f}), {3.5f, 3.5f, 5.5f});
                }
            }
        }

        if (S.bFences && (Format == EFormat::VillageClearing || Format == EFormat::VillageHill || IsMillHamlet(Format) || Format == EFormat::VillageMarsh))
        {
            const int Segments = ClampInt(static_cast<int>(R / 95.0f), 16, 48);
            for (int Index = 0; Index < Segments; ++Index)
            {
                const float Angle = 360.0f * static_cast<float>(Index) / static_cast<float>(Segments);
                if (Format == EFormat::VillageClearing && (Angle < 10.0f || Angle > 350.0f || (Angle > 170.0f && Angle < 190.0f))) continue;
                const FVector3 Center = Polar(R * (Format == EFormat::VillageMarsh ? 0.95f : 1.12f), Angle);
                if (S.bFenceWhole) EmitItem(ERole::Fence, Center, {S.FenceScale, S.FenceScale, S.FenceScale}, 0.0f, Angle + 90.0f);
                else Fence(Center, Angle + 90.0f, S.FenceScale);
            }
        }

        if (S.bTrees && Format != EFormat::TownDunes && Format != EFormat::TownDunesCaravan && Format != EFormat::TownSteppeRing && Format != EFormat::VillageSteppeFort && Format != EFormat::VillageMarshPump && Format != EFormat::CityGlacier && Format != EFormat::CityShrineRing && Format != EFormat::CityOkoCathedral && Format != EFormat::TownCrossingFerry && Format != EFormat::VillageSteppeMill)
        {
            for (int Index = 0; Index < S.TreeCount; ++Index)
            {
                const float Angle = 12.0f + 360.0f * static_cast<float>(Index) / static_cast<float>(S.TreeCount);
                const float Jitter = (Unit(S.Seed, 3000 + Index) - 0.5f) * R * 0.05f;
                const FVector3 Tree = Polar(R * 1.12f + Jitter, Angle);
                const float Scale = S.TreeScale * (0.85f + Unit(S.Seed, 4000 + Index) * 0.35f);
                if (S.bTreeWhole) EmitItem(ERole::Tree, Tree, {Scale, Scale, Scale}, 0.0f, Unit(S.Seed, 5000 + Index) * 360.0f);
                else
                {
                    EmitItem(ERole::Trunk, Add(Tree, {0.0f, 0.0f, 140.0f * Scale}), {0.55f * Scale, 0.55f * Scale, 2.8f * Scale});
                    const ERole Canopy = IsLowlands(Format) ? ERole::Mushroom : ERole::Canopy;
                    EmitItem(Canopy, Add(Tree, {0.0f, 0.0f, 350.0f * Scale}), {2.8f * Scale, 2.8f * Scale, 4.4f * Scale});
                    EmitItem(Canopy, Add(Tree, {0.0f, 0.0f, 460.0f * Scale}), {2.15f * Scale, 2.15f * Scale, 3.3f * Scale});
                }
            }
        }

        if (S.bCityLandmarks && (IsCity(Format) || IsTown(Format) || Format == EFormat::VillageHill || IsMillHamlet(Format)) && !HasSpecialLandmark(Format))
        {
            const FVector3 Center = Format == EFormat::CityHarbor || Format == EFormat::CityCanal ? FVector3{0.38f * R, 0.0f, 0.0f} : FVector3{0.0f, 0.0f, 0.0f};
            if (!(S.bSpireWhole && (Format == EFormat::CityCapital || Format == EFormat::CityConcentric)))
            {
                if (S.bLandmarkWhole) EmitItem(ERole::Landmark, Center, {1.0f, 1.0f, 1.0f});
                else
                {
                    EmitItem(ERole::Landmark, Add(Center, {0.0f, 0.0f, 250.0f}), {4.0f, 4.0f, 5.0f});
                    if (S.bDetails)
                    {
                        EmitItem(ERole::TowerRoof, Add(Center, {0.0f, 0.0f, 560.0f}), {5.0f, 5.0f, 2.0f});
                        EmitItem(ERole::Timber, Add(Center, {0.0f, 0.0f, 680.0f}), {0.3f, 0.3f, 1.6f});
                    }
                }
            }
            if (Format == EFormat::TownMushroom && S.bDetails && !S.bLandmarkWhole)
            {
                EmitItem(ERole::Mushroom, Add(Center, {0.0f, 0.0f, 480.0f}), {8.0f, 8.0f, 2.8f});
            }
            if (Format == EFormat::TownIndustrial)
            {
                for (int Index = 0; Index < 3; ++Index)
                {
                    const FVector3 Industrial{R * 1.02f, (-0.50f + 0.30f * static_cast<float>(Index)) * R, 0.0f};
                    EmitItem(ERole::Industrial, Add(Industrial, {0.0f, 0.0f, 180.0f}), {3.8f, 3.0f, 3.6f});
                    if (S.bDetails) EmitItem(ERole::Timber, Add(Industrial, {120.0f, 0.0f, 410.0f}), {0.65f, 0.65f, 4.0f});
                }
            }
            if (Format == EFormat::CityGrid || Format == EFormat::TownGrid || Format == EFormat::CityCapital)
            {
                EmitItem(ERole::Civic, {0.0f, R * 0.29f, 180.0f}, {4.0f, 3.0f, 3.6f});
            }
        }

        if (S.bCityLandmarks && Format == EFormat::CityShrineRing)
        {
            for (int Index = 0; Index < 16; ++Index)
            {
                const float Angle = 360.0f * static_cast<float>(Index) / 16.0f;
                const FVector3 Chapel = Polar(R * 0.62f, Angle);
                EmitItem(ERole::Chapel, Add(Chapel, {0.0f, 0.0f, 140.0f}), {2.0f, 2.0f, 2.8f}, 0.0f, Angle + 180.0f);
                if (S.bDetails) EmitItem(ERole::TowerRoof, Add(Chapel, {0.0f, 0.0f, 320.0f}), {2.8f, 2.8f, 1.3f});
            }
        }

        if (S.bRoads && S.DistrictCount > 0 && (IsCity(Format) || IsTown(Format)))
        {
            const int Count = Format == EFormat::CityCapitalVertical ? CapitalTiers(S.DistrictCount) : (Format == EFormat::CityTerraces || Format == EFormat::CityGlacier ? ClampInt(S.DistrictCount, 2, 5) : ClampInt(S.DistrictCount, 1, 8));
            for (int Index = 0; Index < Count; ++Index)
            {
                FVector3 Plaza;
                if (Format == EFormat::CityCapitalVertical)
                {
                    const float Radius = R * (0.34f + 0.54f * static_cast<float>(Index) / static_cast<float>(Count - 1));
                    Plaza = Polar(Radius, 45.0f + 120.0f * static_cast<float>(Index), 180.0f * static_cast<float>(Count - 1 - Index) + 6.0f);
                }
                else if (Format == EFormat::CityTerraces || Format == EFormat::CityGlacier)
                {
                    const float Y = (-0.62f + 1.24f * static_cast<float>(Index) / static_cast<float>(Count - 1)) * R;
                    Plaza = {0.0f, Y, Format == EFormat::CityTerraces ? 180.0f * static_cast<float>(Index) + 6.0f : 6.0f};
                }
                else if (Format == EFormat::CityHarbor)
                {
                    Plaza = {0.0f, (0.20f + 0.55f * static_cast<float>(Index) / static_cast<float>(Count > 1 ? Count - 1 : 1)) * R, 246.0f};
                }
                else if (Format == EFormat::TownKapishcheCamps)
                {
                    const FVector3 Camps[] = {{-0.60f * R, 0.60f * R, 6.0f}, {0.72f * R, 0.0f, 6.0f}, {0.0f, -0.73f * R, 6.0f}};
                    Plaza = Camps[Index < 3 ? Index : Index % 3];
                }
                else if (Format == EFormat::TownCrossingFerry)
                {
                    Plaza = {(-0.76f + 1.52f * static_cast<float>(Index) / static_cast<float>(Count > 1 ? Count - 1 : 1)) * R, 0.0f, 6.0f};
                }
                else if (Format == EFormat::CityOkoCathedral)
                {
                    Plaza = Polar(R * 0.97f, 200.0f + 140.0f * (static_cast<float>(Index) + 0.5f) / static_cast<float>(Count), 6.0f);
                }
                else if (bGrid)
                {
                    if (Index == 0) Plaza = {0.0f, R * 0.52f, 6.0f};
                    else if (Index == 1) Plaza = {0.0f, -R * 0.52f, 6.0f};
                    else if (Index == 2) Plaza = {R * 0.52f, 0.0f, 6.0f};
                    else if (Index == 3) Plaza = {-R * 0.52f, 0.0f, 6.0f};
                    else Plaza = Polar(R * 0.65f, 45.0f + 90.0f * static_cast<float>(Index - 4), 6.0f);
                }
                else Plaza = Polar(R * 0.68f, 360.0f * static_cast<float>(Index) / static_cast<float>(Count), 6.0f);
                EmitItem(ERole::DistrictPlaza, Plaza, {R * 0.08f / 100.0f, R * 0.08f / 100.0f, 0.12f});
            }
        }

        if (S.bProps && UsesMarket(Format))
        {
            for (int Index = 0; Index < 8; ++Index)
            {
                const float Angle = 360.0f * static_cast<float>(Index) / 8.0f;
                FVector3 MarketCenter{};
                if (Format == EFormat::CityCanal || Format == EFormat::CityHarbor) MarketCenter = {0.28f * R, 0.0f, 0.0f};
                else if (Format == EFormat::TownBaronyCastle) MarketCenter = {0.0f, -0.78f * R, 0.0f};
                else if (Format == EFormat::TownBaronyCove) MarketCenter = {0.0f, -0.25f * R, 0.0f};
                else if (Format == EFormat::TownKapishcheRing) MarketCenter = {-0.78f * R, 0.0f, 0.0f};
                else if (Format == EFormat::TownKapishcheCamps) MarketCenter = {0.0f, -0.73f * R, 0.0f};
                else if (Format == EFormat::TownDunesCaravan) MarketCenter = {0.88f * R, 0.0f, 0.0f};
                else if (Format == EFormat::TownSteppeRing) MarketCenter = {0.82f * R, 0.0f, 0.0f};
                else if (Format == EFormat::CityOkoCathedral) MarketCenter = {0.35f * R, -0.95f * R, 0.0f};
                else if (Format == EFormat::CityCapitalVertical) MarketCenter = {0.55f * R, 0.20f * R, 180.0f};
                const FVector3 Stall = Add(MarketCenter, Polar(R * 0.16f, Angle, 65.0f));
                EmitItem(ERole::MarketStall, Stall, {1.6f, 1.1f, 1.3f}, 0.0f, Angle + 90.0f);
            }
        }

        if (S.bVeins)
        {
            FVector3 Vein{-R * 0.72f, -R * 0.72f, 0.0f};
            if (Format == EFormat::CityHarbor) Vein = {0.90f * R, 0.86f * R, 0.0f};
            else if (Format == EFormat::CityCanal) Vein = {0.90f * R, -0.82f * R, 0.0f};
            else if (Format == EFormat::VillageMarsh) Vein = {-0.72f * R, -0.72f * R, 0.0f};
            else if (Format == EFormat::CityTwoShores) Vein = {-0.82f * R, -0.82f * R, 0.0f};
            else if (Format == EFormat::VillageRiver) Vein = {0.70f * R, -0.92f * R, 0.0f};
            else if (Format == EFormat::TownDunes) Vein = {0.25f * R, -0.18f * R, 0.0f};
            else if (Format == EFormat::TownSteppeRing || IsMillHamlet(Format)) Vein = {-0.78f * R, 0.78f * R, 0.0f};
            else if (Format == EFormat::VillageMarshPump) Vein = {0.72f * R, -0.74f * R, 0.0f};
            else if (Format == EFormat::TownLowlandsBoiling) Vein = {0.80f * R, 0.80f * R, 0.0f};
            else if (Format == EFormat::TownKapishcheRing || Format == EFormat::TownKapishcheCamps) Vein = {0.16f * R, 0.0f, 0.0f};
            else if (Format == EFormat::CityShrineRing || Format == EFormat::CityOkoCathedral) Vein = {0.0f, 0.0f, -5.0f};
            else if (Format == EFormat::TownBaronyCove || Format == EFormat::CityGlacier || Format == EFormat::TownBaronyCastle) Vein = {0.80f * R, 0.80f * R, 0.0f};
            else if (Format == EFormat::CityGovernorateFactory) Vein = {-0.70f * R, 0.65f * R, 0.0f};
            EmitItem(ERole::Vein, Add(Vein, {0.0f, 0.0f, 100.0f}), {1.25f, 1.25f, 2.0f});
            if (S.bFences && Format != EFormat::CityShrineRing && Format != EFormat::CityOkoCathedral)
            {
                for (int Index = 0; Index < 4; ++Index)
                {
                    const float Angle = static_cast<float>(Index) * 90.0f;
                    const FVector3 Offset = Polar(115.0f, Angle);
                    Fence(Add(Vein, Offset), Angle + 90.0f, 1.0f);
                }
            }
        }
    }

    template <typename TEmit>
    void BuildCanonicalFeatures(const FSettings& S, TEmit&& Emit);

    template <typename TEmit>
    void BuildLargeCity(const FSettings& S, TEmit&& Emit);

    void ApplyEnvironment(const FSettings& S, std::vector<FItem>& Items);
    void BuildDressing(const FSettings& S, std::vector<FItem>& Items);

    template <typename TEmit>
    inline void Build(const FSettings& InSettings, TEmit&& EmitOutput)
    {
        const FSettings S = Sanitize(InSettings);
        std::vector<FItem> Items;
        const auto Emit = [&Items](const FItem& Item) { Items.push_back(Item); };
        if (S.Format == EFormat::VillageRing) BuildVillageRing(S, Emit);
        else if (IsLargeCity(S)) BuildLargeCity(S, Emit);
        else
        {
            BuildSettlement(S, Emit);
            BuildCanonicalFeatures(S, Emit);
        }
        ApplyEnvironment(S, Items);
        BuildDressing(S, Items);
        for (const FItem& Item : Items) EmitOutput(Item);
    }

    inline const char* RoleName(ERole Role)
    {
        switch (Role)
        {
            case ERole::Ground: return "Ground";
            case ERole::Road: return "Road";
            case ERole::Plaza: return "Plaza";
            case ERole::House: return "House";
            case ERole::Wall: return "Wall";
            case ERole::Roof: return "Roof";
            case ERole::Timber: return "Timber";
            case ERole::Door: return "Door";
            case ERole::Window: return "Window";
            case ERole::Tower: return "Tower";
            case ERole::TowerWall: return "TowerWall";
            case ERole::TowerRoof: return "TowerRoof";
            case ERole::Well: return "Well";
            case ERole::WellBase: return "WellBase";
            case ERole::WellPost: return "WellPost";
            case ERole::WellRoof: return "WellRoof";
            case ERole::WellWater: return "WellWater";
            case ERole::Tree: return "Tree";
            case ERole::Trunk: return "Trunk";
            case ERole::Canopy: return "Canopy";
            case ERole::Fence: return "Fence";
            case ERole::FenceRail: return "FenceRail";
            case ERole::FencePost: return "FencePost";
            case ERole::Prop: return "Prop";
            case ERole::Crate: return "Crate";
            case ERole::Barrel: return "Barrel";
            case ERole::CityWall: return "CityWall";
            case ERole::CityGate: return "CityGate";
            case ERole::CityTower: return "CityTower";
            case ERole::DistrictPlaza: return "DistrictPlaza";
            case ERole::Landmark: return "Landmark";
            case ERole::Rail: return "Rail";
            case ERole::RailSleeper: return "RailSleeper";
            case ERole::Water: return "Water";
            case ERole::Bridge: return "Bridge";
            case ERole::Dock: return "Dock";
            case ERole::MarketStall: return "MarketStall";
            case ERole::Chapel: return "Chapel";
            case ERole::Industrial: return "Industrial";
            case ERole::Civic: return "Civic";
            case ERole::Vein: return "Vein";
            case ERole::CanalBank: return "CanalBank";
            case ERole::Terrace: return "Terrace";
            case ERole::Station: return "Station";
            case ERole::Platform: return "Platform";
            case ERole::Crane: return "Crane";
            case ERole::Kiln: return "Kiln";
            case ERole::Field: return "Field";
            case ERole::Boardwalk: return "Boardwalk";
            case ERole::Mast: return "Mast";
            case ERole::Ferry: return "Ferry";
            case ERole::FireRedoubt: return "FireRedoubt";
            case ERole::Spire: return "Spire";
            case ERole::Mill: return "Mill";
            case ERole::Mine: return "Mine";
            case ERole::Hospital: return "Hospital";
            case ERole::VeinRoot: return "VeinRoot";
            case ERole::Ice: return "Ice";
            case ERole::Lake: return "Lake";
            case ERole::Island: return "Island";
            case ERole::Stilt: return "Stilt";
            case ERole::Mushroom: return "Mushroom";
            case ERole::MetalCore: return "MetalCore";
            case ERole::Cistern: return "Cistern";
            case ERole::Oko: return "Oko";
            case ERole::DistrictGround: return "DistrictGround";
            case ERole::HouseFloor: return "HouseFloor";
            case ERole::HouseRoof: return "HouseRoof";
            case ERole::Facade: return "Facade";
            case ERole::FacadeUpper: return "FacadeUpper";
            case ERole::SideWall: return "SideWall";
            case ERole::Gable: return "Gable";
            case ERole::Foundation: return "Foundation";
            case ERole::InteriorFloor: return "InteriorFloor";
            case ERole::InteriorCeiling: return "InteriorCeiling";
            case ERole::Stair: return "Stair";
            case ERole::Partition: return "Partition";
            case ERole::Table: return "Table";
            case ERole::Chair: return "Chair";
            case ERole::Bed: return "Bed";
            case ERole::Hearth: return "Hearth";
            case ERole::Chimney: return "Chimney";
            case ERole::Sign: return "Sign";
            case ERole::Awning: return "Awning";
            case ERole::Balcony: return "Balcony";
            case ERole::Lantern: return "Lantern";
            case ERole::Bench: return "Bench";
            case ERole::Banner: return "Banner";
            case ERole::Paving: return "Paving";
            case ERole::Shed: return "Shed";
            case ERole::YardFence: return "YardFence";
            case ERole::Planter: return "Planter";
            case ERole::Garden: return "Garden";
            case ERole::WoodPile: return "WoodPile";
            case ERole::Cart: return "Cart";
            case ERole::MarketGoods: return "MarketGoods";
            case ERole::Fountain: return "Fountain";
            case ERole::Bollard: return "Bollard";
            case ERole::NoticeBoard: return "NoticeBoard";
            case ERole::HayBale: return "HayBale";
            case ERole::Sack: return "Sack";
            case ERole::Shelf: return "Shelf";
            case ERole::Rug: return "Rug";
            case ERole::Pottery: return "Pottery";
            case ERole::RoofDormer: return "RoofDormer";
            case ERole::RoofVent: return "RoofVent";
            case ERole::WallTorch: return "WallTorch";
            case ERole::StreetCurb: return "StreetCurb";
            case ERole::StreetPaving: return "StreetPaving";
            case ERole::StreetLantern: return "StreetLantern";
            case ERole::StreetBench: return "StreetBench";
            case ERole::YardDeck: return "YardDeck";
            case ERole::YardSupport: return "YardSupport";
            default: return "Unknown";
        }
    }
}

// Format-specific infrastructure is separate from the shared kernel; it only uses the standard library.
#include "MedievalVillageCanonical.h"
#include "MedievalVillageLargeCity.h"
#include "MedievalVillageEnvironment.h"
#include "MedievalVillageDressing.h"
