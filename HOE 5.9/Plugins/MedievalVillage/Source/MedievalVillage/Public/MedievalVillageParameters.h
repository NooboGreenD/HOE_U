#pragma once

#include "CoreMinimal.h"
#include "MedievalVillageGeometry.h"

namespace MedievalVillage::Parameters
{
    inline const FName SettlementFormat = TEXT("SettlementFormat");
    inline const FName DistrictCount = TEXT("DistrictCount");
    inline const FName CityFloors = TEXT("CityFloors");
    inline const FName StreetWidth = TEXT("StreetWidth");
    inline const FName LayoutJitter = TEXT("LayoutJitter");
    inline const FName IncludeCityWalls = TEXT("IncludeCityWalls");
    inline const FName IncludeCityLandmarks = TEXT("IncludeCityLandmarks");
    inline const FName IncludeWater = TEXT("IncludeWater");
    inline const FName IncludeRail = TEXT("IncludeRail");
    inline const FName IncludeVeins = TEXT("IncludeVeins");
    inline const FName HouseCount = TEXT("HouseCount");
    inline const FName TreeCount = TEXT("TreeCount");
    inline const FName VillageRadius = TEXT("VillageRadius");
    inline const FName HouseScale = TEXT("HouseScale");
    inline const FName TreeScale = TEXT("TreeScale");
    inline const FName TowerScale = TEXT("TowerScale");
    inline const FName WellScale = TEXT("WellScale");
    inline const FName FenceScale = TEXT("FenceScale");
    inline const FName IncludeGround = TEXT("IncludeGround");
    inline const FName IncludeRoads = TEXT("IncludeRoads");
    inline const FName IncludeTower = TEXT("IncludeTower");
    inline const FName IncludeWell = TEXT("IncludeWell");
    inline const FName IncludeTrees = TEXT("IncludeTrees");
    inline const FName IncludeFences = TEXT("IncludeFences");
    inline const FName IncludeProps = TEXT("IncludeProps");
    inline const FName IncludeDetails = TEXT("IncludeDetails");
    inline const FName IncludeInteriors = TEXT("IncludeInteriors");
    inline const FName IncludeStreetDetails = TEXT("IncludeStreetDetails");
    inline const FName ArchitectureStyle = TEXT("ArchitectureStyle");
    inline const FName SettlementDensity = TEXT("SettlementDensity");
    inline const FName DetailDensity = TEXT("DetailDensity");
    inline const FName IncludeCourtyards = TEXT("IncludeCourtyards");
    inline const FName IncludeStreetFurniture = TEXT("IncludeStreetFurniture");
    inline const FName IncludeInteriorClutter = TEXT("IncludeInteriorClutter");
    inline const FName IncludeRoofDetails = TEXT("IncludeRoofDetails");
    inline const FName UseDefaultMaterials = TEXT("UseDefaultMaterials");
    inline const FName HouseMesh = TEXT("HouseMesh");
    inline const FName WallMesh = TEXT("WallMesh");
    inline const FName RoofMesh = TEXT("RoofMesh");
    inline const FName TowerMesh = TEXT("TowerMesh");
    inline const FName TowerRoofMesh = TEXT("TowerRoofMesh");
    inline const FName WellMesh = TEXT("WellMesh");
    inline const FName TreeMesh = TEXT("TreeMesh");
    inline const FName TrunkMesh = TEXT("TrunkMesh");
    inline const FName CanopyMesh = TEXT("CanopyMesh");
    inline const FName FenceMesh = TEXT("FenceMesh");
    inline const FName PropMesh = TEXT("PropMesh");
    inline const FName GroundMesh = TEXT("GroundMesh");
    inline const FName RoadMesh = TEXT("RoadMesh");
    inline const FName PlazaMesh = TEXT("PlazaMesh");

    inline const FName CityWallMesh = TEXT("CityWallMesh");
    inline const FName CityGateMesh = TEXT("CityGateMesh");
    inline const FName CityTowerMesh = TEXT("CityTowerMesh");
    inline const FName DistrictPlazaMesh = TEXT("DistrictPlazaMesh");
    inline const FName LandmarkMesh = TEXT("LandmarkMesh");
    inline const FName ChapelMesh = TEXT("ChapelMesh");
    inline const FName IndustrialMesh = TEXT("IndustrialMesh");
    inline const FName CivicMesh = TEXT("CivicMesh");
    inline const FName WaterMesh = TEXT("WaterMesh");
    inline const FName BridgeMesh = TEXT("BridgeMesh");
    inline const FName DockMesh = TEXT("DockMesh");
    inline const FName RailMesh = TEXT("RailMesh");
    inline const FName MarketStallMesh = TEXT("MarketStallMesh");
    inline const FName VeinMesh = TEXT("VeinMesh");
    inline const FName CanalBankMesh = TEXT("CanalBankMesh");
    inline const FName TerraceMesh = TEXT("TerraceMesh");
    inline const FName StationMesh = TEXT("StationMesh");
    inline const FName CraneMesh = TEXT("CraneMesh");
    inline const FName KilnMesh = TEXT("KilnMesh");
    inline const FName MastMesh = TEXT("MastMesh");
    inline const FName FireRedoubtMesh = TEXT("FireRedoubtMesh");
    inline const FName SpireMesh = TEXT("SpireMesh");
    inline const FName MillMesh = TEXT("MillMesh");
    inline const FName MineMesh = TEXT("MineMesh");
    inline const FName HospitalMesh = TEXT("HospitalMesh");

    inline const FName UseStreetSplines = TEXT("UseStreetSplines");
    inline const FName UseStreetSpline2 = TEXT("UseStreetSpline2");
    inline const FName UseStreetSpline3 = TEXT("UseStreetSpline3");
    inline const FName UseStreamSpline = TEXT("UseStreamSpline");
    inline const FName ReplaceProceduralRoads = TEXT("ReplaceProceduralRoads");
    inline const FName ReplaceProceduralWater = TEXT("ReplaceProceduralWater");
    inline const FName StreamBridges = TEXT("StreamBridges");
    inline const FName HistoricalLayout = TEXT("HistoricalLayout");
    inline const FName AlignHousesToStreets = TEXT("AlignHousesToStreets");
    inline const FName RealisticHouseScale = TEXT("RealisticHouseScale");
    inline const FName HideGroundOnLandscape = TEXT("HideGroundOnLandscape");
    inline const FName LandscapeMode = TEXT("LandscapeMode");
    inline const FName LandscapeOffset = TEXT("LandscapeOffset");
    inline const FName LandscapeSampleStep = TEXT("LandscapeSampleStep");
    inline const FName MaxSlopeDegrees = TEXT("MaxSlopeDegrees");
    inline const FName SplineSampleStep = TEXT("SplineSampleStep");
    inline const FName StreamWidth = TEXT("StreamWidth");
    inline const FName StreamDepth = TEXT("StreamDepth");
    inline const FName StreamBankWidth = TEXT("StreamBankWidth");
    inline const FName HousePathClearance = TEXT("HousePathClearance");
    inline const FName DeformationMode = TEXT("DeformationMode");
    inline const FName DeformationBlendWidth = TEXT("DeformationBlendWidth");
    inline const FName BuildingPadRadius = TEXT("BuildingPadRadius");
    inline const FName FlattenHeightOffset = TEXT("FlattenHeightOffset");
    inline const FName LandscapeActor = TEXT("LandscapeActor");
    inline const FName DistrictType1 = TEXT("DistrictType1");
    inline const FName DistrictType2 = TEXT("DistrictType2");
    inline const FName DistrictType3 = TEXT("DistrictType3");
    inline const FName DistrictType4 = TEXT("DistrictType4");
    inline const FName DistrictType5 = TEXT("DistrictType5");
    inline const FName DistrictType6 = TEXT("DistrictType6");
    inline const FName DistrictType7 = TEXT("DistrictType7");
    inline const FName DistrictType8 = TEXT("DistrictType8");
    inline const FName DistrictHouseMesh1 = TEXT("DistrictHouseMesh1");
    inline const FName DistrictHouseMesh2 = TEXT("DistrictHouseMesh2");
    inline const FName DistrictHouseMesh3 = TEXT("DistrictHouseMesh3");
    inline const FName DistrictHouseMesh4 = TEXT("DistrictHouseMesh4");
    inline const FName DistrictHouseMesh5 = TEXT("DistrictHouseMesh5");
    inline const FName DistrictHouseMesh6 = TEXT("DistrictHouseMesh6");
    inline const FName DistrictHouseMesh7 = TEXT("DistrictHouseMesh7");
    inline const FName DistrictHouseMesh8 = TEXT("DistrictHouseMesh8");
    inline const FName HouseVariantMesh1 = TEXT("HouseVariantMesh1");
    inline const FName HouseVariantMesh2 = TEXT("HouseVariantMesh2");
    inline const FName HouseVariantMesh3 = TEXT("HouseVariantMesh3");
    inline const FName HouseVariantMesh4 = TEXT("HouseVariantMesh4");
    inline const FName HouseFloorMesh = TEXT("HouseFloorMesh");
    inline const FName HouseRoofMesh = TEXT("HouseRoofMesh");

    inline const FName StreetSplinePin = TEXT("Streets");
    inline const FName StreamSplinePin = TEXT("Stream");
    inline const FName LandscapePin = TEXT("Landscape");
    inline const FName HouseIndexAttribute = TEXT("VillageHouseIndex");
    inline const FName HouseVariantAttribute = TEXT("VillageHouseVariant");
    inline const FName ArchitectureAttribute = TEXT("VillageArchitecture");
    inline const FName DistrictTypeAttribute = TEXT("VillageDistrictType");
    inline const FName SplineGeneratedAttribute = TEXT("VillageSplineGenerated");
    inline const FName MeshAttribute = TEXT("Mesh");
    inline const FName MaterialAttribute = TEXT("Material");
    inline const FName RoleAttribute = TEXT("VillageRole");
    inline const FName ItemSeedAttribute = TEXT("VillageItemSeed");
    inline const FName DistrictAttribute = TEXT("VillageDistrict");

    inline const TCHAR* AssetRoot = TEXT("/Game/MedievalVillage");
    inline const TCHAR* GraphPackage = TEXT("/Game/MedievalVillage/PCG_MedievalVillage");
    inline const TCHAR* GraphObject = TEXT("/Game/MedievalVillage/PCG_MedievalVillage.PCG_MedievalVillage");
    inline const TCHAR* BlueprintPackage = TEXT("/Game/MedievalVillage/BP_MedievalVillage");
    inline const TCHAR* BlueprintObject = TEXT("/Game/MedievalVillage/BP_MedievalVillage.BP_MedievalVillage");

    inline const TCHAR* EngineCube = TEXT("/Engine/BasicShapes/Cube.Cube");
    inline const TCHAR* EngineCylinder = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
    inline const TCHAR* EngineCone = TEXT("/Engine/BasicShapes/Cone.Cone");
    inline const TCHAR* FallbackCube = TEXT("/Game/MedievalVillage/Meshes/SM_VillageCube.SM_VillageCube");
    inline const TCHAR* FallbackCylinder = TEXT("/Game/MedievalVillage/Meshes/SM_VillageCylinder.SM_VillageCylinder");
    inline const TCHAR* FallbackCone = TEXT("/Game/MedievalVillage/Meshes/SM_VillageCone.SM_VillageCone");

    inline const TCHAR* MaterialPlaster = TEXT("/Game/MedievalVillage/Materials/M_VillagePlaster.M_VillagePlaster");
    inline const TCHAR* MaterialRoof = TEXT("/Game/MedievalVillage/Materials/M_VillageRoof.M_VillageRoof");
    inline const TCHAR* MaterialWood = TEXT("/Game/MedievalVillage/Materials/M_VillageWood.M_VillageWood");
    inline const TCHAR* MaterialStone = TEXT("/Game/MedievalVillage/Materials/M_VillageStone.M_VillageStone");
    inline const TCHAR* MaterialGround = TEXT("/Game/MedievalVillage/Materials/M_VillageGround.M_VillageGround");
    inline const TCHAR* MaterialRoad = TEXT("/Game/MedievalVillage/Materials/M_VillageRoad.M_VillageRoad");
    inline const TCHAR* MaterialLeaves = TEXT("/Game/MedievalVillage/Materials/M_VillageLeaves.M_VillageLeaves");
    inline const TCHAR* MaterialWater = TEXT("/Game/MedievalVillage/Materials/M_VillageWater.M_VillageWater");
    inline const TCHAR* MaterialMetal = TEXT("/Game/MedievalVillage/Materials/M_VillageMetal.M_VillageMetal");
    inline const TCHAR* MaterialVein = TEXT("/Game/MedievalVillage/Materials/M_VillageVein.M_VillageVein");
    inline const TCHAR* MaterialWindow = TEXT("/Game/MedievalVillage/Materials/M_VillageWindow.M_VillageWindow");
    inline const TCHAR* MaterialWarmGlass = TEXT("/Game/MedievalVillage/Materials/M_VillageWarmGlass.M_VillageWarmGlass");
    inline const TCHAR* MaterialFabric = TEXT("/Game/MedievalVillage/Materials/M_VillageFabric.M_VillageFabric");
    inline const TCHAR* MaterialBrass = TEXT("/Game/MedievalVillage/Materials/M_VillageBrass.M_VillageBrass");
    inline const TCHAR* MaterialSlate = TEXT("/Game/MedievalVillage/Materials/M_VillageSlate.M_VillageSlate");

    inline const TCHAR* ArchitectureMaterialPath(MedievalVillage::Geometry::EMaterial Material)
    {
        using EMaterial = MedievalVillage::Geometry::EMaterial;
        switch (Material)
        {
            case EMaterial::Plaster: return MaterialPlaster; case EMaterial::Roof: return MaterialRoof; case EMaterial::Wood: return MaterialWood;
            case EMaterial::Stone: return MaterialStone; case EMaterial::Ground: return MaterialGround; case EMaterial::Road: return MaterialRoad;
            case EMaterial::Leaves: return MaterialLeaves; case EMaterial::Water: return MaterialWater; case EMaterial::Metal: return MaterialMetal;
            case EMaterial::Vein: return MaterialVein; case EMaterial::Window: return MaterialWindow; case EMaterial::WarmGlass: return MaterialWarmGlass;
            case EMaterial::Fabric: return MaterialFabric; case EMaterial::Brass: return MaterialBrass; case EMaterial::Slate: return MaterialSlate;
            default: return nullptr;
        }
    }

    inline FString ArchitectureMeshPath(MedievalVillage::Geometry::EMesh Mesh)
    {
        const TCHAR* Name = ANSI_TO_TCHAR(MedievalVillage::Geometry::MeshName(Mesh));
        return FString::Printf(TEXT("/Game/MedievalVillage/Meshes/SM_Village%s.SM_Village%s"), Name, Name);
    }
}
