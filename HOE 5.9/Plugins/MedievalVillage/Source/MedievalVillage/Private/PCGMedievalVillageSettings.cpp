#include "PCGMedievalVillageSettings.h"

#include "MedievalVillageParameters.h"
#include "MedievalVillageActor.h"
#include "MedievalVillageMesh.h"
#include "MedievalVillageTerrain.h"
#include "Data/PCGPolyLineData.h"
#include "Data/PCGSplineData.h"
#include "Data/PCGLandscapeData.h"
#include "Components/SplineComponent.h"
#include "PCGContext.h"
#include "PCGElement.h"
#include "PCGPin.h"
#include "Data/PCGBasePointData.h"
#include "Metadata/PCGMetadata.h"
#include "Metadata/PCGMetadataAttributeTpl.h"
#include "GameFramework/Actor.h"

namespace
{
    using MedievalVillage::Layout::ERole;
    using MedievalVillage::Layout::EFormat;
    using EMesh = MedievalVillage::Geometry::EMesh;
    using EArchitectureStyle = MedievalVillage::Layout::EArchitectureStyle;

    EMesh ArchitectureMeshFor(ERole Role, EArchitectureStyle Style)
    {
        const int Variant = Style == EArchitectureStyle::TimberFrame ? 1 : (Style == EArchitectureStyle::Gothic ? 2 : (Style == EArchitectureStyle::Steampunk ? 3 : 0));
        switch (Role)
        {
            case ERole::Wall: return static_cast<EMesh>(static_cast<int>(EMesh::ShellMedieval) + Variant);
            case ERole::Facade: return static_cast<EMesh>(static_cast<int>(EMesh::FacadeMedievalGround) + Variant * 2);
            case ERole::FacadeUpper: return static_cast<EMesh>(static_cast<int>(EMesh::FacadeMedievalUpper) + Variant * 2);
            case ERole::SideWall: return static_cast<EMesh>(static_cast<int>(EMesh::SideMedieval) + Variant);
            case ERole::Roof: return Variant >= 2 ? EMesh::RoofSlate : EMesh::RoofTile;
            case ERole::Gable: return EMesh::Gable;
            case ERole::Window: return EMesh::Window;
            case ERole::Door: return EMesh::Door;
            case ERole::Foundation: return EMesh::Foundation;
            case ERole::InteriorFloor: return EMesh::Floor;
            case ERole::InteriorCeiling: return EMesh::Ceiling;
            case ERole::Stair: return EMesh::Stair;
            case ERole::Partition: return EMesh::Partition;
            case ERole::Table: return EMesh::Table;
            case ERole::Chair: return EMesh::Chair;
            case ERole::Bed: return EMesh::Bed;
            case ERole::Hearth: return EMesh::Hearth;
            case ERole::Chimney: return EMesh::Chimney;
            case ERole::Sign: return EMesh::Sign;
            case ERole::Awning: return EMesh::Awning;
            case ERole::Balcony: return EMesh::Balcony;
            case ERole::Lantern: return EMesh::Lantern;
            case ERole::Bench: return EMesh::Bench;
            case ERole::Banner: return EMesh::Banner;
            case ERole::Paving: case ERole::StreetPaving: return EMesh::Paving;
            case ERole::Shed: return EMesh::Shed;
            case ERole::YardFence: return EMesh::FencePanel;
            case ERole::Planter: return EMesh::Planter;
            case ERole::Garden: return EMesh::Garden;
            case ERole::WoodPile: return EMesh::WoodPile;
            case ERole::Cart: return EMesh::Cart;
            case ERole::MarketGoods: return EMesh::MarketGoods;
            case ERole::Fountain: return EMesh::Fountain;
            case ERole::Bollard: return EMesh::Bollard;
            case ERole::NoticeBoard: return EMesh::NoticeBoard;
            case ERole::HayBale: return EMesh::HayBale;
            case ERole::Sack: return EMesh::Sack;
            case ERole::Shelf: return EMesh::Shelf;
            case ERole::Rug: return EMesh::Rug;
            case ERole::Pottery: return EMesh::Pottery;
            case ERole::RoofDormer: return EMesh::RoofDormer;
            case ERole::RoofVent: return EMesh::RoofVent;
            case ERole::WallTorch: return EMesh::WallTorch;
            case ERole::StreetCurb: return EMesh::Curb;
            case ERole::StreetLantern: return EMesh::Lantern;
            case ERole::StreetBench: return EMesh::Bench;
            case ERole::Plaza: case ERole::DistrictPlaza: return EMesh::Plaza;
            case ERole::Crate: return EMesh::Crate;
            case ERole::Barrel: return EMesh::Barrel;
            case ERole::MarketStall: return EMesh::Market;
            case ERole::CityGate: return EMesh::Gate;
            case ERole::TowerWall: return EMesh::TowerWall;
            case ERole::Tower: case ERole::CityTower: return EMesh::TowerWhole;
            case ERole::TowerRoof: case ERole::WellRoof: case ERole::Spire: return EMesh::TowerRoof;
            case ERole::Chapel: return EMesh::Chapel;
            case ERole::Civic: case ERole::Landmark: case ERole::Station: case ERole::Hospital: return EMesh::Civic;
            case ERole::Industrial: return EMesh::Industrial;
            default: return EMesh::Count;
        }
    }

    FSoftObjectPath ArchitecturePath(EMesh Mesh)
    {
        static const TArray<FSoftObjectPath> Paths = []
        {
            TArray<FSoftObjectPath> Result;
            Result.Reserve(static_cast<int32>(EMesh::Count));
            for (int32 Index = 0; Index < static_cast<int32>(EMesh::Count); ++Index)
                Result.Add(FSoftObjectPath(MedievalVillage::Parameters::ArchitectureMeshPath(static_cast<EMesh>(Index))));
            return Result;
        }();
        return Mesh < EMesh::Count ? Paths[static_cast<int32>(Mesh)] : FSoftObjectPath{};
    }

    FSoftObjectPath PickMesh(const TSoftObjectPtr<UStaticMesh>& Custom, const TSoftObjectPtr<UStaticMesh>& Default, bool& bCustom)
    {
        bCustom = !Custom.IsNull();
        return (bCustom ? Custom : Default).ToSoftObjectPath();
    }

    FSoftObjectPath ResolveMesh(const UPCGMedievalVillageSettings& S, const MedievalVillage::Layout::FItem& Item, bool& bCustom)
    {
        bCustom = false;
        const ERole Role = Item.Role;
        const EMesh Generated = ArchitectureMeshFor(Role, Item.Architecture);
        const auto Default = [&](const TSoftObjectPtr<UStaticMesh>& Fallback) -> FSoftObjectPath
        {
            return Generated == EMesh::Count ? Fallback.ToSoftObjectPath() : ArchitecturePath(Generated);
        };
        switch (Role)
        {
            case ERole::Ground:
            {
                const EFormat Format = static_cast<EFormat>(static_cast<uint8>(S.SettlementFormat));
                const bool bCircular = Format == EFormat::CityWaltConcentric || (Format == EFormat::CityConcentric && (S.VillageRadius >= MedievalVillage::Layout::LargeCityThreshold || (S.VillageRadius < 0.0f && S.HouseCount > 160)));
                const TSoftObjectPtr<UStaticMesh>& GroundDefault = bCircular && !S.DefaultCylinderMesh.IsNull() ? S.DefaultCylinderMesh : S.DefaultCubeMesh;
                return PickMesh(S.GroundMesh, GroundDefault, bCustom);
            }
            case ERole::Road: return PickMesh(S.RoadMesh, S.DefaultCubeMesh, bCustom);
            case ERole::DistrictGround: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCubeMesh, bCustom);
            case ERole::Plaza: return S.PlazaMesh.IsNull() ? Default(S.DefaultCylinderMesh) : PickMesh(S.PlazaMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::House:
            {
                const TSoftObjectPtr<UStaticMesh>* DistrictMeshes[] = {&S.DistrictHouseMesh1, &S.DistrictHouseMesh2, &S.DistrictHouseMesh3, &S.DistrictHouseMesh4, &S.DistrictHouseMesh5, &S.DistrictHouseMesh6, &S.DistrictHouseMesh7, &S.DistrictHouseMesh8};
                const TSoftObjectPtr<UStaticMesh>* Variants[] = {&S.HouseVariantMesh1, &S.HouseVariantMesh2, &S.HouseVariantMesh3, &S.HouseVariantMesh4};
                if (Item.District >= 0 && Item.District < 8 && !DistrictMeshes[Item.District]->IsNull()) return PickMesh(*DistrictMeshes[Item.District], S.DefaultCubeMesh, bCustom);
                if (Item.HouseVariant > 0 && Item.HouseVariant <= 4 && !Variants[Item.HouseVariant - 1]->IsNull()) return PickMesh(*Variants[Item.HouseVariant - 1], S.DefaultCubeMesh, bCustom);
                if (!S.HouseMesh.IsNull()) return PickMesh(S.HouseMesh, S.DefaultCubeMesh, bCustom);
                if (!S.HouseFloorMesh.IsNull()) return PickMesh(S.HouseFloorMesh, S.DefaultCubeMesh, bCustom);
                return PickMesh(S.HouseMesh, S.DefaultCubeMesh, bCustom);
            }
            case ERole::HouseFloor: return PickMesh(S.HouseFloorMesh, S.DefaultCubeMesh, bCustom);
            case ERole::HouseRoof:
            {
                if (!S.HouseRoofMesh.IsNull()) return PickMesh(S.HouseRoofMesh, S.DefaultCubeMesh, bCustom);
                if (!S.RoofMesh.IsNull()) return PickMesh(S.RoofMesh, S.DefaultCubeMesh, bCustom);
                return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCubeMesh, bCustom);
            }
            case ERole::Wall: return S.WallMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.WallMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Roof: return S.RoofMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.RoofMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Timber:
            case ERole::WellPost:
            case ERole::FencePost: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCubeMesh, bCustom);
            case ERole::Door:
            case ERole::Window: return Default(S.DefaultCubeMesh);
            case ERole::Tower: return S.TowerMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.TowerMesh, S.DefaultCubeMesh, bCustom);
            case ERole::TowerWall: return S.WallMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.WallMesh, S.DefaultCubeMesh, bCustom);
            case ERole::TowerRoof: return S.TowerRoofMesh.IsNull() ? Default(S.DefaultConeMesh) : PickMesh(S.TowerRoofMesh, S.DefaultConeMesh, bCustom);
            case ERole::Well: return PickMesh(S.WellMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::WellBase:
            case ERole::WellWater: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCylinderMesh, bCustom);
            case ERole::WellRoof: return S.TowerRoofMesh.IsNull() ? Default(S.DefaultConeMesh) : PickMesh(S.TowerRoofMesh, S.DefaultConeMesh, bCustom);
            case ERole::Tree: return PickMesh(S.TreeMesh, S.DefaultConeMesh, bCustom);
            case ERole::Trunk: return PickMesh(S.TrunkMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Canopy: return PickMesh(S.CanopyMesh, S.DefaultConeMesh, bCustom);
            case ERole::Fence: return PickMesh(S.FenceMesh, S.DefaultCubeMesh, bCustom);
            case ERole::FenceRail: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCubeMesh, bCustom);
            case ERole::Prop: return PickMesh(S.PropMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Crate: return S.PropMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.PropMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Barrel: return S.PropMesh.IsNull() ? Default(S.DefaultCylinderMesh) : PickMesh(S.PropMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::CityWall: return PickMesh(S.CityWallMesh.IsNull() ? S.WallMesh : S.CityWallMesh, S.DefaultCubeMesh, bCustom);
            case ERole::CityGate: return S.CityGateMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.CityGateMesh, S.DefaultCubeMesh, bCustom);
            case ERole::CityTower: return S.CityTowerMesh.IsNull() && S.TowerMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.CityTowerMesh.IsNull() ? S.TowerMesh : S.CityTowerMesh, S.DefaultCubeMesh, bCustom);
            case ERole::DistrictPlaza: return S.DistrictPlazaMesh.IsNull() ? Default(S.DefaultCylinderMesh) : PickMesh(S.DistrictPlazaMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Landmark: return S.LandmarkMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.LandmarkMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Rail: return PickMesh(S.RailMesh, S.DefaultCubeMesh, bCustom);
            case ERole::RailSleeper: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCubeMesh, bCustom);
            case ERole::Water: return PickMesh(S.WaterMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Bridge: return PickMesh(S.BridgeMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Dock: return PickMesh(S.DockMesh, S.DefaultCubeMesh, bCustom);
            case ERole::MarketStall: return S.MarketStallMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.MarketStallMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Chapel: return S.ChapelMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.ChapelMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Industrial: return S.IndustrialMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.IndustrialMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Civic: return S.CivicMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.CivicMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Vein: return PickMesh(S.VeinMesh, S.DefaultConeMesh, bCustom);
            case ERole::CanalBank: return PickMesh(S.CanalBankMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Terrace: return PickMesh(S.TerraceMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Station: return S.StationMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.StationMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Platform: return PickMesh(S.RoadMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Crane: return PickMesh(S.CraneMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Kiln: return PickMesh(S.KilnMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Field: return PickMesh(S.GroundMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Boardwalk: return PickMesh(S.DockMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Mast: return PickMesh(S.MastMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::MetalCore: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCylinderMesh, bCustom);
            case ERole::Cistern:
            case ERole::Oko: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCylinderMesh, bCustom);
            case ERole::Ferry: return PickMesh(S.DockMesh, S.DefaultCubeMesh, bCustom);
            case ERole::FireRedoubt: return PickMesh(S.FireRedoubtMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Spire: return S.SpireMesh.IsNull() ? Default(S.DefaultConeMesh) : PickMesh(S.SpireMesh, S.DefaultConeMesh, bCustom);
            case ERole::Mill: return PickMesh(S.MillMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Mine: return PickMesh(S.MineMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Hospital: return S.HospitalMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.HospitalMesh, S.DefaultCubeMesh, bCustom);
            case ERole::VeinRoot: return PickMesh(TSoftObjectPtr<UStaticMesh>{}, S.DefaultCubeMesh, bCustom);
            case ERole::Ice: return PickMesh(S.WaterMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Lake: return PickMesh(S.WaterMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Island: return PickMesh(S.GroundMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Stilt: return PickMesh(S.TrunkMesh, S.DefaultCylinderMesh, bCustom);
            case ERole::Mushroom: return PickMesh(S.CanopyMesh, S.DefaultConeMesh, bCustom);
            case ERole::Facade: return Default(S.DefaultCubeMesh);
            case ERole::FacadeUpper: return Default(S.DefaultCubeMesh);
            case ERole::SideWall: return Default(S.DefaultCubeMesh);
            case ERole::Gable: return Default(S.DefaultCubeMesh);
            case ERole::Foundation: return Default(S.DefaultCubeMesh);
            case ERole::InteriorFloor: return Default(S.DefaultCubeMesh);
            case ERole::InteriorCeiling: return Default(S.DefaultCubeMesh);
            case ERole::Stair: return Default(S.DefaultCubeMesh);
            case ERole::Partition: return Default(S.DefaultCubeMesh);
            case ERole::Table: return Default(S.DefaultCubeMesh);
            case ERole::Chair: return Default(S.DefaultCubeMesh);
            case ERole::Bed: return Default(S.DefaultCubeMesh);
            case ERole::Hearth: return Default(S.DefaultCubeMesh);
            case ERole::Chimney: return Default(S.DefaultCubeMesh);
            case ERole::Sign: return Default(S.DefaultCubeMesh);
            case ERole::Awning: return Default(S.DefaultCubeMesh);
            case ERole::Balcony: return Default(S.DefaultCubeMesh);
            case ERole::Lantern: return Default(S.DefaultCubeMesh);
            case ERole::Bench: return Default(S.DefaultCubeMesh);
            case ERole::Banner: return Default(S.DefaultCubeMesh);
            case ERole::Paving: return Default(S.DefaultCubeMesh);
            case ERole::Shed: return Default(S.DefaultCubeMesh);
            case ERole::YardFence: return S.FenceMesh.IsNull() ? Default(S.DefaultCubeMesh) : PickMesh(S.FenceMesh, S.DefaultCubeMesh, bCustom);
            case ERole::Planter: return Default(S.DefaultCubeMesh);
            case ERole::Garden: return Default(S.DefaultCubeMesh);
            case ERole::WoodPile: return Default(S.DefaultCubeMesh);
            case ERole::Cart: return Default(S.DefaultCubeMesh);
            case ERole::MarketGoods: return Default(S.DefaultCubeMesh);
            case ERole::Fountain: return Default(S.DefaultCubeMesh);
            case ERole::Bollard: return Default(S.DefaultCubeMesh);
            case ERole::NoticeBoard: return Default(S.DefaultCubeMesh);
            case ERole::HayBale: return Default(S.DefaultCubeMesh);
            case ERole::Sack: return Default(S.DefaultCubeMesh);
            case ERole::Shelf: return Default(S.DefaultCubeMesh);
            case ERole::Rug: return Default(S.DefaultCubeMesh);
            case ERole::Pottery: return Default(S.DefaultCubeMesh);
            case ERole::RoofDormer: return Default(S.DefaultCubeMesh);
            case ERole::RoofVent: return Default(S.DefaultCubeMesh);
            case ERole::WallTorch: return Default(S.DefaultCubeMesh);
            case ERole::StreetCurb: return Default(S.DefaultCubeMesh);
            case ERole::StreetPaving: return Default(S.DefaultCubeMesh);
            case ERole::StreetLantern: return Default(S.DefaultCubeMesh);
            case ERole::StreetBench: return Default(S.DefaultCubeMesh);
            case ERole::YardDeck: return PickMesh(S.DockMesh, S.DefaultCubeMesh, bCustom);
            case ERole::YardSupport: return PickMesh(S.TrunkMesh, S.DefaultCylinderMesh, bCustom);
            default: return {};
        }
    }

    const TSoftObjectPtr<UMaterialInterface>& MaterialReference(const UPCGMedievalVillageSettings& S, MedievalVillage::Geometry::EMaterial Material)
    {
        using EMaterial = MedievalVillage::Geometry::EMaterial;
        switch (Material)
        {
            case EMaterial::Plaster: return S.PlasterMaterial; case EMaterial::Roof: return S.RoofMaterial; case EMaterial::Wood: return S.WoodMaterial;
            case EMaterial::Stone: return S.StoneMaterial; case EMaterial::Ground: return S.GroundMaterial; case EMaterial::Road: return S.RoadMaterial;
            case EMaterial::Leaves: return S.LeavesMaterial; case EMaterial::Water: return S.WaterMaterial; case EMaterial::Metal: return S.MetalMaterial;
            case EMaterial::Vein: return S.VeinMaterial; case EMaterial::Window: return S.WindowMaterial; case EMaterial::WarmGlass: return S.WarmGlassMaterial;
            case EMaterial::Fabric: return S.FabricMaterial; case EMaterial::Brass: return S.BrassMaterial; case EMaterial::Slate: return S.SlateMaterial;
            default: return S.StoneMaterial;
        }
    }

    FSoftObjectPath ExplicitMaterial(const TSoftObjectPtr<UMaterialInterface>& Material, MedievalVillage::Geometry::EMaterial Type)
    {
        const FSoftObjectPath Path = Material.ToSoftObjectPath();
        const TCHAR* Default = MedievalVillage::Parameters::ArchitectureMaterialPath(Type);
        return !Path.IsNull() && Default && Path != FSoftObjectPath(Default) ? Path : FSoftObjectPath{};
    }

    FSoftObjectPath ResolveMaterial(const UPCGMedievalVillageSettings& S, const MedievalVillage::Layout::FSettings& Layout, const MedievalVillage::Layout::FItem& Item, const FSoftObjectPath& Mesh, bool bCustomMesh)
    {
        if (!S.UseDefaultMaterials || bCustomMesh)
        {
            return {};
        }

        const ERole Role = Item.Role;
        const EMesh Generated = ArchitectureMeshFor(Role, Item.Architecture);
        // Generated meshes carry multiple material slots; only an explicit override for their primary
        // slot is applied. The remaining slots and the default material palette stay on the asset.
        if (Generated != EMesh::Count && Mesh == ArchitecturePath(Generated))
        {
            using EMaterial = MedievalVillage::Geometry::EMaterial;
            const EMaterial Primary = MedievalVillage::Geometry::PrimaryMaterial(Generated);
            const FSoftObjectPath Explicit = ExplicitMaterial(MaterialReference(S, Primary), Primary);
            if (!Explicit.IsNull()) return Explicit;
            // Preserve legacy node customization of roofs, windows and market fabric when the new
            // specialized material has not been changed from its generated default.
            if (Primary == EMaterial::Slate) return ExplicitMaterial(S.RoofMaterial, EMaterial::Roof);
            if (Primary == EMaterial::WarmGlass) return ExplicitMaterial(S.WindowMaterial, EMaterial::Window);
            if (Primary == EMaterial::Fabric && Role == ERole::MarketStall) return ExplicitMaterial(S.RoofMaterial, EMaterial::Roof);
            return {};
        }
        if (Role == ERole::Wall || Role == ERole::Roof || Role == ERole::DistrictGround)
        {
            const int Zone = MedievalVillage::Layout::LargeCityZone(Layout, Item.Location);
            if (Zone >= 0)
            {
                if (Role == ERole::Roof)
                {
                    if (Zone == 0) return S.StoneMaterial.ToSoftObjectPath();
                    if (Zone == 1) return S.PlasterMaterial.ToSoftObjectPath();
                    if (Zone == 2) return S.WoodMaterial.ToSoftObjectPath();
                }
                if (Zone == 0) return S.MetalMaterial.ToSoftObjectPath();
                if (Zone == 1) return S.PlasterMaterial.ToSoftObjectPath();
                if (Zone == 2) return S.RoofMaterial.ToSoftObjectPath();
            }
            if (Role == ERole::Roof && Zone < 0 && MedievalVillage::Layout::IsLargeCity(Layout) && MedievalVillage::Layout::IsPristanLarge(Layout.Format))
            {
                return S.WoodMaterial.ToSoftObjectPath();
            }
        }
        switch (Role)
        {
            case ERole::DistrictGround: return S.GroundMaterial.ToSoftObjectPath();
            case ERole::Ground: return S.GroundMaterial.ToSoftObjectPath();
            case ERole::Road:
            case ERole::Plaza:
            case ERole::DistrictPlaza:
            case ERole::Platform: return S.RoadMaterial.ToSoftObjectPath();
            case ERole::Wall:
            case ERole::HouseFloor:
            case ERole::Chapel:
            case ERole::Civic:
            case ERole::Station:
            case ERole::Hospital: return S.PlasterMaterial.ToSoftObjectPath();
            case ERole::Roof:
            case ERole::HouseRoof:
            case ERole::TowerRoof:
            case ERole::WellRoof: return S.RoofMaterial.ToSoftObjectPath();
            case ERole::Timber:
            case ERole::Door:
            case ERole::Trunk:
            case ERole::WellPost:
            case ERole::Fence:
            case ERole::FenceRail:
            case ERole::FencePost:
            case ERole::Prop:
            case ERole::Crate:
            case ERole::Barrel:
            case ERole::RailSleeper:
            case ERole::CityGate:
            case ERole::Bridge:
            case ERole::Dock:
            case ERole::Boardwalk:
            case ERole::Stilt:
            case ERole::YardDeck:
            case ERole::YardSupport:
            case ERole::Ferry: return S.WoodMaterial.ToSoftObjectPath();
            case ERole::Window: return S.WindowMaterial.ToSoftObjectPath();
            case ERole::Tower:
            case ERole::TowerWall:
            case ERole::WellBase:
            case ERole::CityWall:
            case ERole::CityTower:
            case ERole::Landmark:
            case ERole::CanalBank:
            case ERole::Terrace:
            case ERole::FireRedoubt:
            case ERole::Spire:
            case ERole::Mill:
            case ERole::Mine:
            case ERole::Cistern: return S.StoneMaterial.ToSoftObjectPath();
            case ERole::Canopy: return S.LeavesMaterial.ToSoftObjectPath();
            case ERole::WellWater:
            case ERole::Water:
            case ERole::Ice:
            case ERole::Lake: return S.WaterMaterial.ToSoftObjectPath();
            case ERole::Rail:
            case ERole::Industrial:
            case ERole::Crane:
            case ERole::Kiln:
            case ERole::Mast:
            case ERole::MetalCore:
            case ERole::Oko: return S.MetalMaterial.ToSoftObjectPath();
            case ERole::MarketStall:
            case ERole::Mushroom: return S.RoofMaterial.ToSoftObjectPath();
            case ERole::Vein:
            case ERole::VeinRoot: return S.VeinMaterial.ToSoftObjectPath();
            case ERole::Field:
            case ERole::Island: return S.GroundMaterial.ToSoftObjectPath();
            case ERole::Facade: return {};
            case ERole::FacadeUpper: return {};
            case ERole::SideWall: return {};
            case ERole::Gable: return {};
            case ERole::Foundation: return {};
            case ERole::InteriorFloor: return {};
            case ERole::InteriorCeiling: return {};
            case ERole::Stair: return {};
            case ERole::Partition: return {};
            case ERole::Table: return {};
            case ERole::Chair: return {};
            case ERole::Bed: return {};
            case ERole::Hearth: return {};
            case ERole::Chimney: return {};
            case ERole::Sign: return {};
            case ERole::Awning: return {};
            case ERole::Balcony: return {};
            case ERole::Lantern: return {};
            case ERole::Bench: return {};
            case ERole::Banner: return {};
            case ERole::Paving: return {};
            case ERole::Shed: return {};
            case ERole::YardFence: return {};
            case ERole::Planter: return {};
            case ERole::Garden: return {};
            case ERole::WoodPile: return {};
            case ERole::Cart: return {};
            case ERole::MarketGoods: return {};
            case ERole::Fountain: return {};
            case ERole::Bollard: return {};
            case ERole::NoticeBoard: return {};
            case ERole::HayBale: return {};
            case ERole::Sack: return {};
            case ERole::Shelf: return {};
            case ERole::Rug: return {};
            case ERole::Pottery: return {};
            case ERole::RoofDormer: return {};
            case ERole::RoofVent: return {};
            case ERole::WallTorch: return {};
            case ERole::StreetCurb: return {};
            case ERole::StreetPaving: return {};
            case ERole::StreetLantern: return {};
            case ERole::StreetBench: return {};
            default: return {};
        }
    }

    MedievalVillage::Layout::FSettings ToLayoutSettings(const UPCGMedievalVillageSettings& S, int32 Seed)
    {
        MedievalVillage::Layout::FSettings Out;
        Out.Format = static_cast<MedievalVillage::Layout::EFormat>(static_cast<uint8>(S.SettlementFormat));
        Out.HouseCount = S.HouseCount;
        Out.TreeCount = S.TreeCount;
        Out.Radius = S.VillageRadius;
        Out.HouseScale = S.HouseScale;
        Out.TreeScale = S.TreeScale;
        Out.TowerScale = S.TowerScale;
        Out.WellScale = S.WellScale;
        Out.FenceScale = S.FenceScale;
        Out.Seed = Seed;
        Out.bGround = S.IncludeGround;
        Out.bRoads = S.IncludeRoads;
        Out.bTower = S.IncludeTower;
        Out.bWell = S.IncludeWell;
        Out.bTrees = S.IncludeTrees;
        Out.bFences = S.IncludeFences;
        Out.bProps = S.IncludeProps;
        Out.bDetails = S.IncludeDetails;
        Out.bInteriors = S.IncludeInteriors;
        Out.bStreetDetails = S.IncludeStreetDetails;
        Out.SettlementDensity = S.SettlementDensity;
        Out.DetailDensity = S.DetailDensity;
        Out.bCourtyards = S.IncludeCourtyards;
        Out.bStreetFurniture = S.IncludeStreetFurniture;
        Out.bInteriorClutter = S.IncludeInteriorClutter;
        Out.bRoofDetails = S.IncludeRoofDetails;
        Out.bRoofMeshCustom = !S.RoofMesh.IsNull();
        Out.ArchitectureStyle = static_cast<EArchitectureStyle>(static_cast<uint8>(S.ArchitectureStyle));
        Out.bWallMeshCustom = !S.WallMesh.IsNull();
        Out.bHouseWhole = !S.HouseMesh.IsNull();
        Out.bTowerWhole = !S.TowerMesh.IsNull();
        Out.bWellWhole = !S.WellMesh.IsNull();
        Out.bTreeWhole = !S.TreeMesh.IsNull();
        Out.bFenceWhole = !S.FenceMesh.IsNull();
        Out.DistrictCount = S.DistrictCount;
        Out.CityFloors = S.CityFloors;
        Out.StreetWidth = S.StreetWidth;
        Out.LayoutJitter = S.LayoutJitter;
        Out.bCityWalls = S.IncludeCityWalls;
        Out.bCityLandmarks = S.IncludeCityLandmarks;
        Out.bWater = S.IncludeWater;
        Out.bRail = S.IncludeRail;
        Out.bVeins = S.IncludeVeins;
        Out.bLandmarkWhole = !S.LandmarkMesh.IsNull();
        Out.bStationWhole = !S.StationMesh.IsNull();
        Out.bCraneWhole = !S.CraneMesh.IsNull();
        Out.bKilnWhole = !S.KilnMesh.IsNull();
        Out.bMastWhole = !S.MastMesh.IsNull();
        Out.bFireRedoubtWhole = !S.FireRedoubtMesh.IsNull();
        Out.bSpireWhole = !S.SpireMesh.IsNull();
        Out.bMillWhole = !S.MillMesh.IsNull();
        Out.bMineWhole = !S.MineMesh.IsNull();
        Out.bHospitalWhole = !S.HospitalMesh.IsNull();
        Out.bUseStreetSplines = S.UseStreetSplines;
        Out.bUseStreetSpline2 = S.UseStreetSpline2;
        Out.bUseStreetSpline3 = S.UseStreetSpline3;
        Out.bUseStreamSpline = S.UseStreamSpline;
        Out.bReplaceProceduralRoads = S.ReplaceProceduralRoads;
        Out.bReplaceProceduralWater = S.ReplaceProceduralWater;
        Out.bStreamBridges = S.StreamBridges;
        Out.bHistoricalLayout = S.HistoricalLayout;
        Out.bAlignHousesToStreets = S.AlignHousesToStreets;
        Out.bRealisticHouseScale = S.RealisticHouseScale;
        Out.bHideGroundOnLandscape = S.HideGroundOnLandscape;
        Out.LandscapeMode = static_cast<MedievalVillage::Layout::ELandscapeMode>(static_cast<uint8>(S.LandscapeMode));
        Out.LandscapeOffset = S.LandscapeOffset;
        Out.LandscapeSampleStep = S.LandscapeSampleStep;
        Out.MaxSlopeDegrees = S.MaxSlopeDegrees;
        Out.SplineSampleStep = S.SplineSampleStep;
        Out.StreamWidth = S.StreamWidth;
        Out.StreamDepth = S.StreamDepth;
        Out.StreamBankWidth = S.StreamBankWidth;
        Out.HousePathClearance = S.HousePathClearance;
        Out.DeformationMode = static_cast<MedievalVillage::Layout::EDeformationMode>(static_cast<uint8>(S.DeformationMode));
        Out.DeformationBlendWidth = S.DeformationBlendWidth;
        Out.BuildingPadRadius = S.BuildingPadRadius;
        Out.FlattenHeightOffset = S.FlattenHeightOffset;
        Out.DistrictTypes[0] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType1));
        Out.DistrictTypes[1] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType2));
        Out.DistrictTypes[2] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType3));
        Out.DistrictTypes[3] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType4));
        Out.DistrictTypes[4] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType5));
        Out.DistrictTypes[5] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType6));
        Out.DistrictTypes[6] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType7));
        Out.DistrictTypes[7] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(S.DistrictType8));
        Out.DistrictHouseMeshes[0] = !S.DistrictHouseMesh1.IsNull();
        Out.DistrictHouseMeshes[1] = !S.DistrictHouseMesh2.IsNull();
        Out.DistrictHouseMeshes[2] = !S.DistrictHouseMesh3.IsNull();
        Out.DistrictHouseMeshes[3] = !S.DistrictHouseMesh4.IsNull();
        Out.DistrictHouseMeshes[4] = !S.DistrictHouseMesh5.IsNull();
        Out.DistrictHouseMeshes[5] = !S.DistrictHouseMesh6.IsNull();
        Out.DistrictHouseMeshes[6] = !S.DistrictHouseMesh7.IsNull();
        Out.DistrictHouseMeshes[7] = !S.DistrictHouseMesh8.IsNull();
        Out.HouseVariants[0] = !S.HouseVariantMesh1.IsNull();
        Out.HouseVariants[1] = !S.HouseVariantMesh2.IsNull();
        Out.HouseVariants[2] = !S.HouseVariantMesh3.IsNull();
        Out.HouseVariants[3] = !S.HouseVariantMesh4.IsNull();
        Out.bHouseFloorWhole = !S.HouseFloorMesh.IsNull();
        Out.bHouseRoofWhole = !S.HouseRoofMesh.IsNull();
        MedievalVillage::Mesh::ReadModules(S.CityWallMesh, S.WallMesh, S.RoadMesh, Out);

        return Out;
    }

    class FMedievalVillageElement : public IPCGElement
    {
    protected:
        virtual bool ExecuteInternal(FPCGContext* Context) const override
        {
            check(Context);
            const UPCGMedievalVillageSettings* Settings = Context->GetInputSettings<UPCGMedievalVillageSettings>();
            if (!Settings)
            {
                return true;
            }

            FTransform SourceTransform = FTransform::Identity;
            int32 Seed = Settings->Seed;
            if (const IPCGGraphExecutionSource* ExecutionSource = Context->ExecutionSource.Get())
            {
                SourceTransform = ExecutionSource->GetExecutionState().GetTransform();
                Seed = ExecutionSource->GetExecutionState().GetSeed();
            }

            MedievalVillage::Layout::FSettings Layout = MedievalVillage::Layout::Sanitize(ToLayoutSettings(*Settings, Seed));
            AActor* Target = Context->GetTypedExecutionTarget<AActor>();
            if (const AMedievalVillageActor* Village = (Layout.bUseStreetSplines || Layout.bUseStreetSpline2 || Layout.bUseStreetSpline3 || Layout.bUseStreamSpline) ? Cast<AMedievalVillageActor>(Target) : nullptr)
            {
                if (Layout.bUseStreetSplines) Layout.Streets.push_back(MedievalVillage::Terrain::ReadSpline(Village->StreetSpline, SourceTransform, Layout.SplineSampleStep));
                if (Layout.bUseStreetSpline2) Layout.Streets.push_back(MedievalVillage::Terrain::ReadSpline(Village->StreetSpline2, SourceTransform, Layout.SplineSampleStep));
                if (Layout.bUseStreetSpline3) Layout.Streets.push_back(MedievalVillage::Terrain::ReadSpline(Village->StreetSpline3, SourceTransform, Layout.SplineSampleStep));
                if (Layout.bUseStreamSpline) Layout.Stream = MedievalVillage::Terrain::ReadSpline(Village->StreamSpline, SourceTransform, Layout.SplineSampleStep);
            }
            for (const FPCGTaggedData& Tagged : Context->InputData.GetInputsByPin(MedievalVillage::Parameters::StreetSplinePin))
            {
                if (const UPCGPolyLineData* Polyline = Cast<UPCGPolyLineData>(Tagged.Data.Get()))
                {
                    MedievalVillage::Layout::FPath Path = MedievalVillage::Terrain::ReadPolyline(Polyline, SourceTransform, Layout.SplineSampleStep);
                    if (MedievalVillage::Layout::ValidPath(Path)) { Layout.Streets.push_back(Path); Layout.bUseStreetSplines = true; }
                }
            }
            for (const FPCGTaggedData& Tagged : Context->InputData.GetInputsByPin(MedievalVillage::Parameters::StreamSplinePin))
            {
                if (const UPCGPolyLineData* Polyline = Cast<UPCGPolyLineData>(Tagged.Data.Get()))
                {
                    MedievalVillage::Layout::FPath Path = MedievalVillage::Terrain::ReadPolyline(Polyline, SourceTransform, Layout.SplineSampleStep);
                    if (MedievalVillage::Layout::ValidPath(Path)) { Layout.Stream = Path; Layout.bUseStreamSpline = true; break; }
                }
            }
            TArray<TWeakObjectPtr<ALandscapeProxy>> Landscapes;
            if (Layout.LandscapeMode != MedievalVillage::Layout::ELandscapeMode::None)
            {
                if (ALandscape* Explicit = Settings->LandscapeActor.LoadSynchronous()) Landscapes.Add(Explicit);
            }
            if (Landscapes.IsEmpty() && Layout.LandscapeMode != MedievalVillage::Layout::ELandscapeMode::None)
            {
                for (const FPCGTaggedData& Tagged : Context->InputData.GetInputsByPin(MedievalVillage::Parameters::LandscapePin))
                {
                    if (const UPCGLandscapeData* Landscape = Cast<UPCGLandscapeData>(Tagged.Data.Get()))
                    {
                        for (const TSoftObjectPtr<ALandscapeProxy>& Proxy : Landscape->Landscapes) if (ALandscapeProxy* Loaded = Proxy.LoadSynchronous()) Landscapes.Add(Loaded);
                    }
                }
            }
            if (Landscapes.IsEmpty() && Layout.LandscapeMode != MedievalVillage::Layout::ELandscapeMode::None)
            {
                UWorld* World = Target ? Target->GetWorld() : (Context->ExecutionSource.Get() ? Context->ExecutionSource->GetExecutionState().GetWorld() : nullptr);
                MedievalVillage::Terrain::FindLandscapes(World, Landscapes);
            }
            if (Landscapes.IsEmpty() && Layout.LandscapeMode != MedievalVillage::Layout::ELandscapeMode::None) Layout.bHideGroundOnLandscape = false;
            std::vector<MedievalVillage::Layout::FItem> Built;
            MedievalVillage::Layout::Build(Layout, [&Built](const MedievalVillage::Layout::FItem& Item) { Built.push_back(Item); });
            if (Layout.LandscapeMode != MedievalVillage::Layout::ELandscapeMode::None && !Landscapes.IsEmpty())
            {
                MedievalVillage::Layout::ProjectTerrain(Layout, Built, [&](float X, float Y, float& Z) { return MedievalVillage::Terrain::SampleLayoutHeight(Landscapes, SourceTransform, X, Y, Z); });
            }
            TArray<MedievalVillage::Layout::FItem> Items;
            Items.Reserve(static_cast<int32>(Built.size()));
            for (const MedievalVillage::Layout::FItem& Item : Built) Items.Add(Item);

            UPCGBasePointData* PointData = FPCGContext::NewPointData_AnyThread(Context);
            check(PointData);
            PointData->TargetActor = Target;
            PointData->SetNumPoints(Items.Num(), false);
            PointData->AllocateProperties(EPCGPointNativeProperties::All);

            UPCGMetadata* Metadata = PointData->Metadata;
            check(Metadata);
            FPCGMetadataAttribute<FSoftObjectPath>* MeshAttribute = Metadata->CreateAttribute<FSoftObjectPath>(MedievalVillage::Parameters::MeshAttribute, FSoftObjectPath{}, false, true);
            FPCGMetadataAttribute<FSoftObjectPath>* MaterialAttribute = Metadata->CreateAttribute<FSoftObjectPath>(MedievalVillage::Parameters::MaterialAttribute, FSoftObjectPath{}, false, true);
            FPCGMetadataAttribute<FName>* RoleAttribute = Metadata->CreateAttribute<FName>(MedievalVillage::Parameters::RoleAttribute, NAME_None, false, true);
            FPCGMetadataAttribute<int32>* ItemSeedAttribute = Metadata->CreateAttribute<int32>(MedievalVillage::Parameters::ItemSeedAttribute, 0, false, true);
            FPCGMetadataAttribute<int32>* DistrictAttribute = Metadata->CreateAttribute<int32>(MedievalVillage::Parameters::DistrictAttribute, 0, false, true);
            FPCGMetadataAttribute<int32>* HouseIndexAttribute = Metadata->CreateAttribute<int32>(MedievalVillage::Parameters::HouseIndexAttribute, -1, false, true);
            FPCGMetadataAttribute<int32>* HouseVariantAttribute = Metadata->CreateAttribute<int32>(MedievalVillage::Parameters::HouseVariantAttribute, 0, false, true);
            FPCGMetadataAttribute<FName>* ArchitectureAttribute = Metadata->CreateAttribute<FName>(MedievalVillage::Parameters::ArchitectureAttribute, NAME_None, false, true);
            FPCGMetadataAttribute<FName>* DistrictTypeAttribute = Metadata->CreateAttribute<FName>(MedievalVillage::Parameters::DistrictTypeAttribute, NAME_None, false, true);
            FPCGMetadataAttribute<int32>* SplineGeneratedAttribute = Metadata->CreateAttribute<int32>(MedievalVillage::Parameters::SplineGeneratedAttribute, 0, false, true);
            check(MeshAttribute && MaterialAttribute && RoleAttribute && ItemSeedAttribute && DistrictAttribute && HouseIndexAttribute && HouseVariantAttribute && ArchitectureAttribute && DistrictTypeAttribute && SplineGeneratedAttribute);

            auto Transforms = PointData->GetTransformValueRange(false);
            auto Densities = PointData->GetDensityValueRange(false);
            auto BoundsMin = PointData->GetBoundsMinValueRange(false);
            auto BoundsMax = PointData->GetBoundsMaxValueRange(false);
            auto Steepness = PointData->GetSteepnessValueRange(false);
            auto Colors = PointData->GetColorValueRange(false);
            auto Seeds = PointData->GetSeedValueRange(false);
            auto Entries = PointData->GetMetadataEntryValueRange(false);

            for (int32 Index = 0; Index < Items.Num(); ++Index)
            {
                const MedievalVillage::Layout::FItem& Item = Items[Index];
                const FVector Location(Item.Location.X, Item.Location.Y, Item.Location.Z);
                const FVector Scale(Item.Scale.X, Item.Scale.Y, Item.Scale.Z);
                FTransform Local(FRotator(Item.Pitch, Item.Yaw, Item.Roll), Location, Scale);
                if (Item.TerrainNormal.Z < 0.99999f)
                {
                    const FVector Normal(Item.TerrainNormal.X, Item.TerrainNormal.Y, Item.TerrainNormal.Z);
                    Local.SetRotation(FQuat::FindBetweenNormals(FVector::UpVector, Normal) * Local.GetRotation());
                }
                Transforms[Index] = Local * SourceTransform;
                Densities[Index] = 1.0f;
                BoundsMin[Index] = FVector(-50.0f);
                BoundsMax[Index] = FVector(50.0f);
                bool bCustomMesh = false;
                const FSoftObjectPath Mesh = ResolveMesh(*Settings, Item, bCustomMesh);
                const EMesh Generated = ArchitectureMeshFor(Item.Role, Item.Architecture);
                if (!bCustomMesh && Generated != EMesh::Count)
                {
                    const MedievalVillage::Geometry::FBounds B = MedievalVillage::Geometry::Bounds(Generated);
                    BoundsMin[Index] = FVector(B.Min.X, B.Min.Y, B.Min.Z);
                    BoundsMax[Index] = FVector(B.Max.X, B.Max.Y, B.Max.Z);
                }
                const bool bWallBounds = Item.Role == ERole::CityWall && Layout.bCityWallMeshCustom;
                const bool bRoadBounds = (Item.Role == ERole::Road || Item.Role == ERole::Platform) && Layout.bRoadMeshCustom;
                if (bWallBounds || bRoadBounds)
                {
                    const MedievalVillage::Layout::FVector3& Size = bWallBounds ? Layout.CityWallMeshSize : Layout.RoadMeshSize;
                    const MedievalVillage::Layout::FVector3& Center = bWallBounds ? Layout.CityWallMeshCenter : Layout.RoadMeshCenter;
                    const FVector Extent(Size.X * 0.5f, Size.Y * 0.5f, Size.Z * 0.5f);
                    const FVector Origin(Center.X, Center.Y, Center.Z);
                    BoundsMin[Index] = Origin - Extent; BoundsMax[Index] = Origin + Extent;
                }
                Steepness[Index] = 1.0f;
                Colors[Index] = FVector4::One();
                Seeds[Index] = Item.Seed;

                PCGMetadataEntryKey Entry = PCGInvalidEntryKey;
                Metadata->InitializeOnSet(Entry);
                Entries[Index] = Entry;

                MeshAttribute->SetValue(Entry, Mesh);
                MaterialAttribute->SetValue(Entry, ResolveMaterial(*Settings, Layout, Item, Mesh, bCustomMesh));
                RoleAttribute->SetValue(Entry, FName(MedievalVillage::Layout::RoleName(Item.Role)));
                ItemSeedAttribute->SetValue(Entry, Item.Seed);
                DistrictAttribute->SetValue(Entry, Item.District);
                HouseIndexAttribute->SetValue(Entry, Item.HouseIndex);
                HouseVariantAttribute->SetValue(Entry, Item.HouseVariant);
                ArchitectureAttribute->SetValue(Entry, FName(MedievalVillage::Layout::ArchitectureName(Item.Architecture)));
                DistrictTypeAttribute->SetValue(Entry, FName(MedievalVillage::Layout::DistrictTypeName(Item.DistrictType)));
                SplineGeneratedAttribute->SetValue(Entry, Item.bSplineGenerated ? 1 : 0);
            }

            FPCGTaggedData& Output = Context->OutputData.TaggedData.Emplace_GetRef();
            Output.Data = PointData;
            Output.Pin = PCGPinConstants::DefaultOutputLabel;
            return true;
        }

        // Spline components, Landscape data and synchronous module bounds are read on the game thread.
        virtual bool CanExecuteOnlyOnMainThread(FPCGContext* Context) const override
        {
            const UPCGMedievalVillageSettings* Settings = Context ? Context->GetInputSettings<UPCGMedievalVillageSettings>() : nullptr;
            return Settings && (Settings->UseStreetSplines || Settings->UseStreetSpline2 || Settings->UseStreetSpline3 || Settings->UseStreamSpline || Settings->LandscapeMode != EVillageLandscapeMode::None || !Settings->CityWallMesh.IsNull() || !Settings->WallMesh.IsNull() || !Settings->RoadMesh.IsNull());
        }

        // The execution source transform and target actor are dependencies of this node.
        virtual bool IsCacheable(const UPCGSettings* InSettings) const override { return false; }
    };
}

UPCGMedievalVillageSettings::UPCGMedievalVillageSettings()
{
    DefaultCubeMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(MedievalVillage::Parameters::EngineCube));
    DefaultCylinderMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(MedievalVillage::Parameters::EngineCylinder));
    DefaultConeMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(MedievalVillage::Parameters::EngineCone));
    PlasterMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialPlaster));
    RoofMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialRoof));
    WoodMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialWood));
    StoneMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialStone));
    GroundMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialGround));
    RoadMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialRoad));
    LeavesMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialLeaves));
    WaterMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialWater));
    MetalMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialMetal));
    VeinMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialVein));
    WindowMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialWindow));
    WarmGlassMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialWarmGlass));
    FabricMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialFabric));
    BrassMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialBrass));
    SlateMaterial = TSoftObjectPtr<UMaterialInterface>(FSoftObjectPath(MedievalVillage::Parameters::MaterialSlate));
}

TArray<FPCGPinProperties> UPCGMedievalVillageSettings::InputPinProperties() const
{
    return {
        FPCGPinProperties(MedievalVillage::Parameters::StreetSplinePin, EPCGDataType::PolyLine, true, true, NSLOCTEXT("MedievalVillage", "StreetsPin", "Optional street splines; multiple inputs are supported.")),
        FPCGPinProperties(MedievalVillage::Parameters::StreamSplinePin, EPCGDataType::PolyLine, false, false, NSLOCTEXT("MedievalVillage", "StreamPin", "Optional stream spline; overrides the attached stream if present.")),
        FPCGPinProperties(MedievalVillage::Parameters::LandscapePin, EPCGDataType::Landscape, false, true, NSLOCTEXT("MedievalVillage", "LandscapePin", "Optional Landscape; an explicit LandscapeActor takes precedence."))
    };
}

TArray<FPCGPinProperties> UPCGMedievalVillageSettings::OutputPinProperties() const
{
    return { FPCGPinProperties(PCGPinConstants::DefaultOutputLabel, EPCGDataType::Point) };
}

FPCGElementPtr UPCGMedievalVillageSettings::CreateElement() const
{
    return MakeShared<FMedievalVillageElement>();
}
