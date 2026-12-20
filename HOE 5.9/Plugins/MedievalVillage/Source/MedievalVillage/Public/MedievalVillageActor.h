#pragma once

#include "GameFramework/Actor.h"
#include "MedievalVillageTypes.h"
#include "Engine/StaticMesh.h"
#include "Landscape.h"
#include "PCGComponent.h"
#include "PCGGraph.h"
#include "UObject/SoftObjectPtr.h"
#if WITH_EDITOR
#include "Containers/Ticker.h"
#include "UObject/UnrealType.h"
#endif
#include "MedievalVillageActor.generated.h"

class UBoxComponent;
class USplineComponent;
class UStaticMesh;
class UPCGGraphInterface;

/** Blueprintable editor actor that drives the Medieval Village PCG graph. */
UCLASS(BlueprintType, Blueprintable, ClassGroup = (Procedural), meta = (DisplayName = "Medieval Village Actor"))
class MEDIEVALVILLAGE_API AMedievalVillageActor : public AActor
{
    GENERATED_BODY()

public:
    AMedievalVillageActor();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Village|Components")
    TObjectPtr<UBoxComponent> VillageBounds;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Village|Components")
    TObjectPtr<UPCGComponent> PCG;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Generation", meta = (DisplayName = "Auto Generate", Tooltip = "Generate on placement and when settings change. Clear suspends generation until Generate is called."))
    bool bAutoGenerate = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Generation", meta = (DisplayName = "Seed", Tooltip = "Same seed and settings produce the same layout. Change it to get another village."))
    int32 Seed = 1337;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Graph", meta = (DisplayName = "PCG Graph", Tooltip = "Defaults to /Game/MedievalVillage/PCG_MedievalVillage. Custom graphs must expose the same parameter names."))
    TSoftObjectPtr<UPCGGraphInterface> GraphAsset;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (DisplayName = "Settlement format", Tooltip = "Select a village, town or city preset. The original Village Ring remains available."))
    EVillageSettlementFormat SettlementFormat = EVillageSettlementFormat::VillageRing;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "-1", ClampMax = "2400", UIMin = "0", UIMax = "2400", Tooltip = "-1 uses the preset default; 0 removes houses. Large city presets support up to 2400; other formats cap at 160."))
    int32 HouseCount = -1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "0", ClampMax = "100", UIMin = "0", UIMax = "100"))
    int32 TreeCount = 12;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "-1", ClampMax = "100000", UIMin = "1000", UIMax = "100000", Units = "cm", Tooltip = "-1 uses the format default. Large cities default to 75000 cm (1.5 km diameter); 50000–100000 gives 1–2 km diameter."))
    float VillageRadius = -1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "0", ClampMax = "8", UIMin = "0", UIMax = "8", Tooltip = "0 uses the format default. Controls rings, spokes or terraces where applicable."))
    int32 DistrictCount = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "1", ClampMax = "8", UIMin = "1", UIMax = "8", Tooltip = "City buildings only; villages are one floor and towns are two."))
    int32 CityFloors = 3;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "80", ClampMax = "600", UIMin = "80", UIMax = "600", Units = "cm"))
    float StreetWidth = 180.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (ClampMin = "0", ClampMax = "1", UIMin = "0", UIMax = "1", Tooltip = "0 gives exact plot positions; 1 adds bounded deterministic variation without moving infrastructure."))
    float LayoutJitter = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2", Tooltip = "Scales houses; large houses are automatically reduced if the ring would overlap."))
    float HouseScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float TreeScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float TowerScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float WellScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Scale", meta = (ClampMin = "0.5", ClampMax = "2", UIMin = "0.5", UIMax = "2"))
    float FenceScale = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeGround = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeRoads = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeTower = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeWell = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeTrees = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeFences = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features")
    bool bIncludeProps = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "Doors, windows, balconies, timber beams and chimney details."))
    bool bIncludeDetails = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Architecture", meta = (DisplayName = "Architecture style", Tooltip = "Auto varies medieval, timber-frame, gothic and steampunk by district and seed."))
    EVillageArchitectureStyle ArchitectureStyle = EVillageArchitectureStyle::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Architecture", meta = (DisplayName = "Interiors", Tooltip = "Floors, ceilings, stairs, partitions and furniture in default houses. Props controls furniture."))
    bool bIncludeInteriors = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Architecture", meta = (DisplayName = "Street details", Tooltip = "Lamps, benches, signs, awnings and banners around default houses."))
    bool bIncludeStreetDetails = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (DisplayName = "Settlement density", ClampMin = "0", ClampMax = "2", UIMin = "0", UIMax = "2", Tooltip = "0 disables added yards and public furnishings; 1 is balanced; 2 fills available space more densely without blocking roads."))
    float SettlementDensity = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (DisplayName = "Detail density", ClampMin = "0", ClampMax = "2", UIMin = "0", UIMax = "2", Tooltip = "Controls extra interior clutter, roof details and facade torches; 0 disables only these additions."))
    float DetailDensity = 1.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (DisplayName = "Courtyards and infill", Tooltip = "Sheds, side/rear yards, gardens and storage in available space. Props controls movable items; Fences controls yard fences."))
    bool bIncludeCourtyards = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (DisplayName = "Public street furniture", Tooltip = "Roadside curbs, lamps, benches, planters and plaza furnishings. Requires Roads; Props controls movable items."))
    bool bIncludeStreetFurniture = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (DisplayName = "Interior clutter", Tooltip = "Shelves, rugs, pottery and sacks in procedural houses. Requires Interiors and Props."))
    bool bIncludeInteriorClutter = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Detail", meta = (DisplayName = "Roof details", Tooltip = "Dormers and vents on default pitched roofs. Requires Details; custom whole roofs and roof panels are not decorated."))
    bool bIncludeRoofDetails = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "Fortifications for city presets and fortress towns."))
    bool bIncludeCityWalls = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "Central landmark, civic structures and format-specific landmarks."))
    bool bIncludeCityLandmarks = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "Water, bridges and docks in formats that support them."))
    bool bIncludeWater = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "Rail spine in station, industrial, capital and harbor formats."))
    bool bIncludeRail = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "A fenced Vein / Oskolok marker; cyan by default."))
    bool bIncludeVeins = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Features", meta = (Tooltip = "Apply flat village materials to fallback primitives only. Generated architecture and custom meshes retain their own material slots."))
    bool bUseDefaultMaterials = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "House (whole)", Tooltip = "Optional complete house. Replaces walls, roofs and details. Ground pivot, forward +X, about 400 x 350 x 400 cm."))
    TSoftObjectPtr<UStaticMesh> HouseMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Wall module", Tooltip = "Optional replacement for house/tower walls; suppresses generated house facades and side panels. Also used for city walls when CityWallMesh is empty."))
    TSoftObjectPtr<UStaticMesh> WallMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Roof panels", Tooltip = "Optional replacement for the two sloped house roof panels. Defaults are generated tile/slate panels."))
    TSoftObjectPtr<UStaticMesh> RoofMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Tower (whole)", Tooltip = "Optional complete tower. Ground pivot, about 300 x 300 x 850 cm."))
    TSoftObjectPtr<UStaticMesh> TowerMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Tower / well roof", Tooltip = "Optional conical roof replacement. Default: generated slate cone."))
    TSoftObjectPtr<UStaticMesh> TowerRoofMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Well (whole)", Tooltip = "Optional complete well. Ground pivot, about 200 x 200 x 320 cm."))
    TSoftObjectPtr<UStaticMesh> WellMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Tree (whole)", Tooltip = "Optional complete tree. Ground pivot, about 300 x 300 x 650 cm."))
    TSoftObjectPtr<UStaticMesh> TreeMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Tree trunk", Tooltip = "Optional replacement for trunk cylinders. Default: 100 cm cylinder."))
    TSoftObjectPtr<UStaticMesh> TrunkMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Tree canopy", Tooltip = "Optional replacement for canopy cones. Default: cone, 100 cm height."))
    TSoftObjectPtr<UStaticMesh> CanopyMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Fence segment (whole)", Tooltip = "Optional fence segment. Replaces rails and posts. Forward +X, about 200 x 30 x 150 cm."))
    TSoftObjectPtr<UStaticMesh> FenceMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Props", Tooltip = "Optional replacement for crates and barrels. Use a centered pivot."))
    TSoftObjectPtr<UStaticMesh> PropMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Ground primitive", Tooltip = "Optional ground replacement. Default: 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> GroundMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Road primitive", Tooltip = "Optional road/platform tile; local +X is repeated using mesh bounds. Width and thickness fit the layout; Landscape conforms each segment."))
    TSoftObjectPtr<UStaticMesh> RoadMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Meshes", meta = (DisplayName = "Plaza", Tooltip = "Optional plaza replacement. Default: generated circular stone paving."))
    TSoftObjectPtr<UStaticMesh> PlazaMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "City wall segment", Tooltip = "Repeatable wall module along local +X. Uses native bounds and pivot without stretching; fallback is a 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> CityWallMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "City gate", Tooltip = "City gate; default: generated arched passage."))
    TSoftObjectPtr<UStaticMesh> CityGateMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "City tower", Tooltip = "City tower; default: generated stone tower and slate spire."))
    TSoftObjectPtr<UStaticMesh> CityTowerMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "District plaza", Tooltip = "District plaza; default: generated circular stone paving."))
    TSoftObjectPtr<UStaticMesh> DistrictPlazaMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Landmark (whole)", Tooltip = "Ground pivot; replaces the landmark base and details."))
    TSoftObjectPtr<UStaticMesh> LandmarkMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Chapel", Tooltip = "Chapel body; default: generated arched stone shell."))
    TSoftObjectPtr<UStaticMesh> ChapelMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Industrial building", Tooltip = "Industrial building; default: generated metal/stone workshop."))
    TSoftObjectPtr<UStaticMesh> IndustrialMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Civic building", Tooltip = "Civic building; default: generated arched stone hall."))
    TSoftObjectPtr<UStaticMesh> CivicMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Water", Tooltip = "Water surface; default 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> WaterMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Bridge", Tooltip = "Bridge segment; default 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> BridgeMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Dock", Tooltip = "Dock segment; default 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> DockMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Rail", Tooltip = "Rail segment; default 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> RailMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Market stall", Tooltip = "Market stall; default: generated timber stall with fabric canopy."))
    TSoftObjectPtr<UStaticMesh> MarketStallMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Vein / Oskolok", Tooltip = "Vein marker; default cone, 100 cm height."))
    TSoftObjectPtr<UStaticMesh> VeinMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Canal bank", Tooltip = "Canal bank segment; default 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> CanalBankMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Terrace platform", Tooltip = "Terrace platform; default 100 cm cube."))
    TSoftObjectPtr<UStaticMesh> TerraceMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Station (whole)", Tooltip = "Ground pivot; replaces the station body and canopy; 420 x 280 x 360 cm."))
    TSoftObjectPtr<UStaticMesh> StationMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Crane / lift (whole)", Tooltip = "Ground pivot; replaces the crane body and boom; variable height."))
    TSoftObjectPtr<UStaticMesh> CraneMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Kiln / pump (whole)", Tooltip = "Ground pivot; replaces the kiln body and chimney; 260 x 220 x 400 cm."))
    TSoftObjectPtr<UStaticMesh> KilnMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Signal mast (whole)", Tooltip = "Ground pivot; replaces the mast primitive; variable height."))
    TSoftObjectPtr<UStaticMesh> MastMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Fire redoubt (whole)", Tooltip = "Ground pivot; replaces the fire redoubt; 420 x 420 x 400 cm."))
    TSoftObjectPtr<UStaticMesh> FireRedoubtMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Spire / cathedral (whole)", Tooltip = "Ground pivot; replaces the spire and details; variable height."))
    TSoftObjectPtr<UStaticMesh> SpireMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Mill tower (whole)", Tooltip = "Ground pivot; replaces the mill and blades; 340 x 340 x 6000 cm for a steppe mill."))
    TSoftObjectPtr<UStaticMesh> MillMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Mine / quarry (whole)", Tooltip = "Ground pivot; replaces the mine structure; variable dimensions."))
    TSoftObjectPtr<UStaticMesh> MineMesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|City Meshes", meta = (DisplayName = "Hospital (whole)", Tooltip = "Ground pivot; replaces the hospital hall; 650 x 260 x 450 cm."))
    TSoftObjectPtr<UStaticMesh> HospitalMesh;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Village|Components", meta = (DisplayName = "Street spline 1"))
    TObjectPtr<USplineComponent> StreetSpline;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Village|Components", meta = (DisplayName = "Street spline 2"))
    TObjectPtr<USplineComponent> StreetSpline2;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Village|Components", meta = (DisplayName = "Street spline 3"))
    TObjectPtr<USplineComponent> StreetSpline3;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Village|Components", meta = (DisplayName = "Stream spline"))
    TObjectPtr<USplineComponent> StreamSpline;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (Tooltip = "Enable attached street spline 1. Spline 2 and 3 have independent toggles."))
    bool bUseStreetSplines = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bUseStreetSpline2 = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bUseStreetSpline3 = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bUseStreamSpline = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bReplaceProceduralRoads = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bReplaceProceduralWater = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bStreamBridges = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout")
    bool bHistoricalLayout = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (Tooltip = "Place district houses along street frontage and face the road; disable to keep procedural plot positions."))
    bool bAlignHousesToStreets = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Layout", meta = (Tooltip = "Minimum house scale 1; 400 x 350 cm footprint. Disable for legacy miniature scaling."))
    bool bRealisticHouseScale = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment")
    bool bHideGroundOnLandscape = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (Tooltip = "Editor only; apply deformation before automatic generation. Off by default; use the explicit Apply button for manual control."))
    bool bAutoDeformLandscape = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (Tooltip = "Snap projects height and keeps houses upright; roads conform in both Snap and Conform. Conform also aligns houses to the terrain normal."))
    EVillageLandscapeMode LandscapeMode = EVillageLandscapeMode::None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "-10000", ClampMax = "10000", Units = "cm"))
    float LandscapeOffset = 0.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "25", ClampMax = "2000", Units = "cm"))
    float LandscapeSampleStep = 150.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "0", ClampMax = "60"))
    float MaxSlopeDegrees = 18.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (ClampMin = "25", ClampMax = "2000", Units = "cm"))
    float SplineSampleStep = 250.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (ClampMin = "50", ClampMax = "1500", Units = "cm"))
    float StreamWidth = 220.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "0", ClampMax = "1000", Units = "cm"))
    float StreamDepth = 100.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (ClampMin = "20", ClampMax = "300", Units = "cm"))
    float StreamBankWidth = 60.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Environment", meta = (ClampMin = "0", ClampMax = "1000", Units = "cm"))
    float HousePathClearance = 100.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape")
    EVillageDeformationMode DeformationMode = EVillageDeformationMode::None;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "0", ClampMax = "3000", Units = "cm"))
    float DeformationBlendWidth = 400.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "0", ClampMax = "1500", Units = "cm"))
    float BuildingPadRadius = 300.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (ClampMin = "-5000", ClampMax = "5000", Units = "cm"))
    float FlattenHeightOffset = 0.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (DisplayName = "Create Own Landscape", Tooltip = "Editor only. When no Landscape is found for the village, spawn a flat Landscape sized to the city (2.6 x radius, centred on the actor) and use it as the base for projection and deformation. Created on Generate Village or Apply Landscape Deformation; removed by Clear Village or when this actor is deleted."))
    bool bCreateOwnLandscape = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Landscape", meta = (Tooltip = "Optional explicit Landscape; when empty the Landscape input or a Landscape beneath the village is used."))
    TSoftObjectPtr<ALandscape> LandscapeActor;

    UPROPERTY(VisibleAnywhere, Category = "Village|Landscape", meta = (Tooltip = "Landscape spawned by Create Own Landscape; kept for reuse and destroyed with Clear Village or actor deletion."))
    TSoftObjectPtr<ALandscape> GeneratedLandscape;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 1 type"))
    EVillageDistrictType DistrictType1 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 2 type"))
    EVillageDistrictType DistrictType2 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 3 type"))
    EVillageDistrictType DistrictType3 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 4 type"))
    EVillageDistrictType DistrictType4 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 5 type"))
    EVillageDistrictType DistrictType5 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 6 type"))
    EVillageDistrictType DistrictType6 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 7 type"))
    EVillageDistrictType DistrictType7 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|Districts", meta = (DisplayName = "District 8 type"))
    EVillageDistrictType DistrictType8 = EVillageDistrictType::Auto;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 1 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 2 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh2;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 3 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh3;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 4 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh4;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 5 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh5;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 6 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh6;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 7 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh7;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "District 8 house (whole)"))
    TSoftObjectPtr<UStaticMesh> DistrictHouseMesh8;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "House variant 1 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "House variant 2 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh2;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "House variant 3 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh3;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes", meta = (DisplayName = "House variant 4 (whole)"))
    TSoftObjectPtr<UStaticMesh> HouseVariantMesh4;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes")
    TSoftObjectPtr<UStaticMesh> HouseFloorMesh;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Village|District Meshes")
    TSoftObjectPtr<UStaticMesh> HouseRoofMesh;

    UFUNCTION(BlueprintCallable, CallInEditor, Category = "Village|Landscape", meta = (DisplayName = "Apply Landscape Deformation", Tooltip = "Editor only; writes to a dedicated Landscape edit layer and can be undone."))
    void ApplyLandscapeDeformation();

    UFUNCTION(BlueprintCallable, CallInEditor, Category = "Village|Generation", meta = (DisplayName = "Generate Village", Tooltip = "Generate or regenerate the village. Re-enables automatic generation after Clear."))
    void GenerateVillage();

    UFUNCTION(BlueprintCallable, CallInEditor, Category = "Village|Generation", meta = (DisplayName = "Clear Village", Tooltip = "Remove generated PCG components and suspend auto-generation until Generate is called."))
    void ClearVillage();

    UFUNCTION(BlueprintCallable, CallInEditor, Category = "Village|Generation", meta = (DisplayName = "Regenerate With Seed"))
    void RegenerateVillage(int32 NewSeed);

    UFUNCTION(BlueprintPure, Category = "Village|Generation", meta = (DisplayName = "Is Village Generating"))
    bool IsVillageGenerating() const;

protected:
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void BeginDestroy() override;
    virtual void Destroyed() override;

#if WITH_EDITOR
    virtual void PostEditChangeChainProperty(FPropertyChangedChainEvent& PropertyChangedEvent) override;
    virtual void PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent) override;
    virtual void PostEditMove(bool bFinished) override;
#endif

private:
    bool ConfigurePCG();
    void DestroyGeneratedLandscape();
    void UpdateBounds();
    void RequestGeneration(bool bManual = false);
    void RunGeneration();
    void BindSplineDelegates();
    void UnbindSplineDelegates();
    void OnSplineChanged();

    UPROPERTY()
    bool bGenerationEnabled = true;

    UPROPERTY()
    FGuid LandscapeLayerGuid;

#if WITH_EDITOR
    TArray<FDelegateHandle> SplineDelegateHandles;
    TArray<TWeakObjectPtr<USplineComponent>> BoundSplines;
#endif

#if WITH_EDITOR
    FTSTicker::FDelegateHandle GenerationTicker;
    int32 GenerationAttempts = 0;
    bool bTickerScheduled = false;
    bool bManualGenerationPending = false;
    bool bDeformationInGeneration = false;
#endif
};
