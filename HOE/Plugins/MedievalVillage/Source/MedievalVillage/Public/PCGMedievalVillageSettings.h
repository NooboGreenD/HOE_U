#pragma once

#include "PCGSettings.h"
#include "MedievalVillageLayout.h"
#include "MedievalVillageTypes.h"
#include "Engine/StaticMesh.h"
#include "Landscape.h"
#include "Materials/MaterialInterface.h"
#include "UObject/SoftObjectPtr.h"
#include "PCGMedievalVillageSettings.generated.h"

/** Creates deterministic, world-space points for a medieval village. */
UCLASS(BlueprintType, ClassGroup = (Procedural), meta = (DisplayName = "Medieval Village Layout"))
class MEDIEVALVILLAGE_API UPCGMedievalVillageSettings : public UPCGSettings
{
    GENERATED_BODY()

public:
    UPCGMedievalVillageSettings();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable))
    EVillageSettlementFormat SettlementFormat = EVillageSettlementFormat::VillageRing;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "-1", ClampMax = "2400", UIMin = "0", UIMax = "2400"))
    int32 HouseCount = -1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "100", UIMin = "0", UIMax = "100"))
    int32 TreeCount = 12;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "-1", ClampMax = "100000", UIMin = "1000", UIMax = "100000", Units = "cm"))
    float VillageRadius = -1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "8", UIMin = "0", UIMax = "8"))
    int32 DistrictCount = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "1", ClampMax = "8", UIMin = "1", UIMax = "8"))
    int32 CityFloors = 3;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "80", ClampMax = "600", UIMin = "80", UIMax = "600", Units = "cm"))
    float StreetWidth = 180.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "1", UIMin = "0", UIMax = "1"))
    float LayoutJitter = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (PCG_Overridable, ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float HouseScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (PCG_Overridable, ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float TreeScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (PCG_Overridable, ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float TowerScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (PCG_Overridable, ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float WellScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (PCG_Overridable, ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float FenceScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeGround = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeRoads = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeTower = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeWell = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeTrees = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeFences = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeProps = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeDetails = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Architecture", meta = (PCG_Overridable, Tooltip = "Automatic style by district and seed, or a fixed architectural style."))
    EVillageArchitectureStyle ArchitectureStyle = EVillageArchitectureStyle::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Architecture", meta = (PCG_Overridable, Tooltip = "Generate floors, ceilings, stairs, partitions and furniture in default houses."))
    bool IncludeInteriors = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Architecture", meta = (PCG_Overridable, Tooltip = "Generate lamps, benches, signs, awnings and banners around default houses."))
    bool IncludeStreetDetails = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "2", UIMin = "0", UIMax = "2", Tooltip = "Yards and public furniture density; 0 disables added filling, 2 is denser."))
    float SettlementDensity = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "2", UIMin = "0", UIMax = "2", Tooltip = "Extra interiors, roof details and facade torches; 0 disables only these additions."))
    float DetailDensity = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (PCG_Overridable, Tooltip = "Sheds, side/rear yards and storage in available space."))
    bool IncludeCourtyards = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (PCG_Overridable, Tooltip = "Roadside curbs, lamps, benches and plaza furnishings; requires IncludeRoads."))
    bool IncludeStreetFurniture = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (PCG_Overridable, Tooltip = "Shelves, rugs, pottery and sacks; requires IncludeInteriors and IncludeProps."))
    bool IncludeInteriorClutter = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (PCG_Overridable, Tooltip = "Dormers and vents on default pitched roofs; requires IncludeDetails."))
    bool IncludeRoofDetails = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeCityWalls = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeCityLandmarks = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeWater = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeRail = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool IncludeVeins = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (PCG_Overridable))
    bool UseDefaultMaterials = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> HouseMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> WallMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> RoofMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> TowerMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> TowerRoofMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> WellMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> TreeMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> TrunkMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> CanopyMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> FenceMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> PropMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> GroundMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable, Tooltip = "Road/platform tile along local +X; bounds determine repetition, width and thickness fit the layout."))
    TSoftObjectPtr<UStaticMesh> RoadMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> PlazaMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable, Tooltip = "Wall module along local +X; repeated using native bounds without stretching."))
    TSoftObjectPtr<UStaticMesh> CityWallMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> CityGateMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> CityTowerMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> DistrictPlazaMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> LandmarkMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> ChapelMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> IndustrialMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> CivicMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> WaterMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> BridgeMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> DockMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> RailMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> MarketStallMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> VeinMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> CanalBankMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> TerraceMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> StationMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> CraneMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> KilnMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> MastMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> FireRedoubtMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> SpireMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> MillMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> MineMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> HospitalMesh;

    UPROPERTY(EditAnywhere, Category = "Village|Defaults", meta = (DisplayName = "Cube (default)"))
    TSoftObjectPtr<UStaticMesh> DefaultCubeMesh;

    UPROPERTY(EditAnywhere, Category = "Village|Defaults", meta = (DisplayName = "Cylinder (default)"))
    TSoftObjectPtr<UStaticMesh> DefaultCylinderMesh;

    UPROPERTY(EditAnywhere, Category = "Village|Defaults", meta = (DisplayName = "Cone (default)"))
    TSoftObjectPtr<UStaticMesh> DefaultConeMesh;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> PlasterMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> RoofMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> WoodMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> StoneMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> GroundMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> RoadMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> LeavesMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> WaterMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> MetalMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> VeinMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> WindowMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> WarmGlassMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> FabricMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> BrassMaterial;

    UPROPERTY(EditAnywhere, Category = "Village|Default Materials")
    TSoftObjectPtr<UMaterialInterface> SlateMaterial;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable, Tooltip = "Enable attached street spline 1. Spline 2 and 3 have independent toggles."))
    bool UseStreetSplines = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool UseStreetSpline2 = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool UseStreetSpline3 = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool UseStreamSpline = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool ReplaceProceduralRoads = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool ReplaceProceduralWater = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool StreamBridges = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable))
    bool HistoricalLayout = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, Tooltip = "Place district houses along street frontage and face the road."))
    bool AlignHousesToStreets = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (PCG_Overridable, Tooltip = "Minimum house scale 1; 400 x 350 cm footprint. Disable for legacy miniature scaling."))
    bool RealisticHouseScale = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable))
    bool HideGroundOnLandscape = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, Tooltip = "Snap keeps houses upright; roads conform in Snap and Conform. Conform also aligns houses to terrain."))
    EVillageLandscapeMode LandscapeMode = EVillageLandscapeMode::None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "-10000", ClampMax = "10000", Units = "cm"))
    float LandscapeOffset = 0.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "25", ClampMax = "2000", Units = "cm"))
    float LandscapeSampleStep = 150.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "60"))
    float MaxSlopeDegrees = 18.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable, ClampMin = "25", ClampMax = "2000", Units = "cm"))
    float SplineSampleStep = 250.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable, ClampMin = "50", ClampMax = "1500", Units = "cm"))
    float StreamWidth = 220.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "1000", Units = "cm"))
    float StreamDepth = 100.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable, ClampMin = "20", ClampMax = "300", Units = "cm"))
    float StreamBankWidth = 60.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "1000", Units = "cm"))
    float HousePathClearance = 100.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable))
    EVillageDeformationMode DeformationMode = EVillageDeformationMode::None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "3000", Units = "cm"))
    float DeformationBlendWidth = 400.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "0", ClampMax = "1500", Units = "cm"))
    float BuildingPadRadius = 300.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, ClampMin = "-5000", ClampMax = "5000", Units = "cm"))
    float FlattenHeightOffset = 0.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (PCG_Overridable, Tooltip = "Optional explicit Landscape; when empty the Landscape input or a Landscape beneath the village is used."))
    TSoftObjectPtr<ALandscape> LandscapeActor;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 1 type"))
    EVillageDistrictType DistrictType1 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 2 type"))
    EVillageDistrictType DistrictType2 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 3 type"))
    EVillageDistrictType DistrictType3 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 4 type"))
    EVillageDistrictType DistrictType4 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 5 type"))
    EVillageDistrictType DistrictType5 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 6 type"))
    EVillageDistrictType DistrictType6 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 7 type"))
    EVillageDistrictType DistrictType7 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (PCG_Overridable, DisplayName = "District 8 type"))
    EVillageDistrictType DistrictType8 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 1 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 2 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh2;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 3 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh3;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 4 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh4;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 5 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh5;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 6 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh6;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 7 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh7;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "District 8 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh8;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "House variant 1 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "House variant 2 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh2;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "House variant 3 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh3;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable, DisplayName = "House variant 4 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh4;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> HouseFloorMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (PCG_Overridable))
    TSoftObjectPtr<UStaticMesh> HouseRoofMesh;

    virtual bool UseSeed() const override { return true; }
    virtual bool CanCullTaskIfUnwired() const override { return false; }

protected:
    virtual TArray<FPCGPinProperties> InputPinProperties() const override;
    virtual TArray<FPCGPinProperties> OutputPinProperties() const override;
    virtual FPCGElementPtr CreateElement() const override;

#if WITH_EDITOR
    virtual FName GetDefaultNodeName() const override { return TEXT("MedievalVillageLayout"); }
    virtual FText GetDefaultNodeTitle() const override { return NSLOCTEXT("MedievalVillage", "LayoutNode", "Medieval Village Layout"); }
    virtual FText GetNodeTooltipText() const override { return NSLOCTEXT("MedievalVillage", "LayoutNodeTooltip", "Creates deterministic medieval villages, towns and cities from primitive static meshes; mesh paths and material paths are written to point attributes."); }
    virtual FLinearColor GetNodeTitleColor() const override { return FLinearColor(0.60f, 0.26f, 0.12f); }
#endif
};
