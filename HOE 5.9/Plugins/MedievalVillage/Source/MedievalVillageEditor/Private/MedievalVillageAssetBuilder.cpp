#include "MedievalVillageAssetBuilder.h"

#include "MedievalVillageActor.h"
#include "MedievalVillageParameters.h"
#include "MedievalVillagePrimitiveBuilder.h"
#include "MedievalVillageTypes.h"
#include "PCGMedievalVillageSettings.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "Containers/Map.h"
#include "Elements/PCGStaticMeshSpawner.h"
#include "Elements/PCGUserParameterGet.h"
#include "Engine/Blueprint.h"
#include "Engine/BlueprintGeneratedClass.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "HAL/FileManager.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Materials/Material.h"
#include "MeshSelectors/PCGMeshSelectorByAttribute.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "PCGEdge.h"
#include "PCGInputOutputSettings.h"
#include "Landscape.h"
#include "PCGGraph.h"
#include "PCGNode.h"
#include "PCGPin.h"
#include "UObject/UObjectGlobals.h"
#include "StructUtils/PropertyBag.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"
#include "UObject/SoftObjectPath.h"
#include "UObject/WeakObjectPtr.h"

DEFINE_LOG_CATEGORY_STATIC(LogMedievalVillageAssets, Log, All);

namespace
{
    namespace P = MedievalVillage::Parameters;

    struct FMaterialSpec
    {
        const TCHAR* Path;
        MedievalVillage::Geometry::EMaterial GeometryMaterial;
        FLinearColor Color;
        float Roughness;
        float Metallic = 0.0f;
        FLinearColor Emission = FLinearColor(0.0f, 0.0f, 0.0f);
    };

    const FMaterialSpec Materials[] = {
        {P::MaterialPlaster, MedievalVillage::Geometry::EMaterial::Plaster, FLinearColor(0.66f, 0.55f, 0.37f), 0.88f},
        {P::MaterialRoof, MedievalVillage::Geometry::EMaterial::Roof, FLinearColor(0.36f, 0.10f, 0.055f), 0.82f},
        {P::MaterialWood, MedievalVillage::Geometry::EMaterial::Wood, FLinearColor(0.25f, 0.12f, 0.055f), 0.88f},
        {P::MaterialStone, MedievalVillage::Geometry::EMaterial::Stone, FLinearColor(0.34f, 0.36f, 0.34f), 0.92f},
        {P::MaterialGround, MedievalVillage::Geometry::EMaterial::Ground, FLinearColor(0.23f, 0.29f, 0.13f), 0.98f},
        {P::MaterialRoad, MedievalVillage::Geometry::EMaterial::Road, FLinearColor(0.35f, 0.28f, 0.18f), 0.95f},
        {P::MaterialLeaves, MedievalVillage::Geometry::EMaterial::Leaves, FLinearColor(0.055f, 0.26f, 0.095f), 0.94f},
        {P::MaterialWater, MedievalVillage::Geometry::EMaterial::Water, FLinearColor(0.035f, 0.24f, 0.35f), 0.24f, 0.05f},
        {P::MaterialMetal, MedievalVillage::Geometry::EMaterial::Metal, FLinearColor(0.25f, 0.29f, 0.32f), 0.48f, 0.65f},
        {P::MaterialVein, MedievalVillage::Geometry::EMaterial::Vein, FLinearColor(0.025f, 0.52f, 0.57f), 0.45f, 0.0f, FLinearColor(0.035f, 0.28f, 0.32f)},
        {P::MaterialWindow, MedievalVillage::Geometry::EMaterial::Window, FLinearColor(0.045f, 0.065f, 0.085f), 0.30f, 0.0f, FLinearColor(0.03f, 0.065f, 0.10f)},
        {P::MaterialWarmGlass, MedievalVillage::Geometry::EMaterial::WarmGlass, FLinearColor(0.45f, 0.22f, 0.075f), 0.28f, 0.0f, FLinearColor(0.34f, 0.13f, 0.025f)},
        {P::MaterialFabric, MedievalVillage::Geometry::EMaterial::Fabric, FLinearColor(0.35f, 0.075f, 0.09f), 0.95f},
        {P::MaterialBrass, MedievalVillage::Geometry::EMaterial::Brass, FLinearColor(0.56f, 0.34f, 0.10f), 0.35f, 0.70f},
        {P::MaterialSlate, MedievalVillage::Geometry::EMaterial::Slate, FLinearColor(0.095f, 0.13f, 0.17f), 0.72f, 0.10f}
    };

    struct FPrimitiveSpec
    {
        const TCHAR* Path;
        EVillagePrimitive Primitive;
    };

    const FPrimitiveSpec Primitives[] = {
        {P::FallbackCube, EVillagePrimitive::Cube},
        {P::FallbackCylinder, EVillagePrimitive::Cylinder},
        {P::FallbackCone, EVillagePrimitive::Cone}
    };

    struct FGraphParameter
    {
        FName Name;
        EPropertyBagPropertyType Type;
        const UObject* TypeObject = nullptr;
    };

    const TArray<FGraphParameter>& GetGraphParameters()
    {
        static const TArray<FGraphParameter> GraphParameters = {
            {P::SettlementFormat, EPropertyBagPropertyType::Enum, StaticEnum<EVillageSettlementFormat>()},
            {P::HouseCount, EPropertyBagPropertyType::Int32},
            {P::TreeCount, EPropertyBagPropertyType::Int32},
            {P::VillageRadius, EPropertyBagPropertyType::Float},
            {P::DistrictCount, EPropertyBagPropertyType::Int32},
            {P::CityFloors, EPropertyBagPropertyType::Int32},
            {P::StreetWidth, EPropertyBagPropertyType::Float},
            {P::LayoutJitter, EPropertyBagPropertyType::Float},
            {P::HouseScale, EPropertyBagPropertyType::Float},
            {P::TreeScale, EPropertyBagPropertyType::Float},
            {P::TowerScale, EPropertyBagPropertyType::Float},
            {P::WellScale, EPropertyBagPropertyType::Float},
            {P::FenceScale, EPropertyBagPropertyType::Float},
            {P::IncludeGround, EPropertyBagPropertyType::Bool},
            {P::IncludeRoads, EPropertyBagPropertyType::Bool},
            {P::IncludeTower, EPropertyBagPropertyType::Bool},
            {P::IncludeWell, EPropertyBagPropertyType::Bool},
            {P::IncludeTrees, EPropertyBagPropertyType::Bool},
            {P::IncludeFences, EPropertyBagPropertyType::Bool},
            {P::IncludeProps, EPropertyBagPropertyType::Bool},
            {P::IncludeDetails, EPropertyBagPropertyType::Bool},
            {P::IncludeInteriors, EPropertyBagPropertyType::Bool},
            {P::IncludeStreetDetails, EPropertyBagPropertyType::Bool},
            {P::ArchitectureStyle, EPropertyBagPropertyType::Enum, StaticEnum<EVillageArchitectureStyle>()},
            {P::SettlementDensity, EPropertyBagPropertyType::Float},
            {P::DetailDensity, EPropertyBagPropertyType::Float},
            {P::IncludeCourtyards, EPropertyBagPropertyType::Bool},
            {P::IncludeStreetFurniture, EPropertyBagPropertyType::Bool},
            {P::IncludeInteriorClutter, EPropertyBagPropertyType::Bool},
            {P::IncludeRoofDetails, EPropertyBagPropertyType::Bool},
            {P::IncludeCityWalls, EPropertyBagPropertyType::Bool},
            {P::IncludeCityLandmarks, EPropertyBagPropertyType::Bool},
            {P::IncludeWater, EPropertyBagPropertyType::Bool},
            {P::IncludeRail, EPropertyBagPropertyType::Bool},
            {P::IncludeVeins, EPropertyBagPropertyType::Bool},
            {P::UseDefaultMaterials, EPropertyBagPropertyType::Bool},
            {P::HouseMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::WallMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::RoofMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::TowerMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::TowerRoofMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::WellMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::TreeMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::TrunkMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CanopyMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::FenceMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::PropMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::GroundMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::RoadMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::PlazaMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CityWallMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CityGateMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CityTowerMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictPlazaMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::LandmarkMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::ChapelMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::IndustrialMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CivicMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::WaterMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::BridgeMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DockMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::RailMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::MarketStallMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::VeinMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CanalBankMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::TerraceMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::StationMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::CraneMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::KilnMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::MastMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::FireRedoubtMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::SpireMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::MillMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::MineMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HospitalMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::UseStreetSplines, EPropertyBagPropertyType::Bool},
            {P::UseStreetSpline2, EPropertyBagPropertyType::Bool},
            {P::UseStreetSpline3, EPropertyBagPropertyType::Bool},
            {P::UseStreamSpline, EPropertyBagPropertyType::Bool},
            {P::ReplaceProceduralRoads, EPropertyBagPropertyType::Bool},
            {P::ReplaceProceduralWater, EPropertyBagPropertyType::Bool},
            {P::StreamBridges, EPropertyBagPropertyType::Bool},
            {P::HistoricalLayout, EPropertyBagPropertyType::Bool},
            {P::AlignHousesToStreets, EPropertyBagPropertyType::Bool},
            {P::RealisticHouseScale, EPropertyBagPropertyType::Bool},
            {P::HideGroundOnLandscape, EPropertyBagPropertyType::Bool},
            {P::LandscapeMode, EPropertyBagPropertyType::Enum, StaticEnum<EVillageLandscapeMode>()},
            {P::LandscapeOffset, EPropertyBagPropertyType::Float},
            {P::LandscapeSampleStep, EPropertyBagPropertyType::Float},
            {P::MaxSlopeDegrees, EPropertyBagPropertyType::Float},
            {P::SplineSampleStep, EPropertyBagPropertyType::Float},
            {P::StreamWidth, EPropertyBagPropertyType::Float},
            {P::StreamDepth, EPropertyBagPropertyType::Float},
            {P::StreamBankWidth, EPropertyBagPropertyType::Float},
            {P::HousePathClearance, EPropertyBagPropertyType::Float},
            {P::DeformationMode, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDeformationMode>()},
            {P::DeformationBlendWidth, EPropertyBagPropertyType::Float},
            {P::BuildingPadRadius, EPropertyBagPropertyType::Float},
            {P::FlattenHeightOffset, EPropertyBagPropertyType::Float},
            {P::LandscapeActor, EPropertyBagPropertyType::SoftObject, ALandscape::StaticClass()},
            {P::DistrictType1, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType2, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType3, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType4, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType5, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType6, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType7, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictType8, EPropertyBagPropertyType::Enum, StaticEnum<EVillageDistrictType>()},
            {P::DistrictHouseMesh1, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh2, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh3, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh4, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh5, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh6, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh7, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::DistrictHouseMesh8, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HouseVariantMesh1, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HouseVariantMesh2, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HouseVariantMesh3, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HouseVariantMesh4, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HouseFloorMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()},
            {P::HouseRoofMesh, EPropertyBagPropertyType::SoftObject, UStaticMesh::StaticClass()}
        };
        return GraphParameters;
    }

    TMap<FString, TWeakObjectPtr<UObject>>& OwnedPackages()
    {
        static TMap<FString, TWeakObjectPtr<UObject>> Packages;
        return Packages;
    }

    bool Owns(const FString& PackageName, const UObject* Asset)
    {
        const TWeakObjectPtr<UObject>* Owner = OwnedPackages().Find(PackageName);
        return Owner && Owner->Get() == Asset;
    }

    bool Exists(const TCHAR* ObjectPath)
    {
        const FSoftObjectPath Path(ObjectPath);
        return FPackageName::DoesPackageExist(Path.GetLongPackageName());
    }

    bool SaveAsset(UObject* Asset)
    {
        if (!Asset)
        {
            return false;
        }

        UPackage* Package = Asset->GetOutermost();
        FString Filename;
        if (!FPackageName::TryConvertLongPackageNameToFilename(Package->GetName(), Filename, FPackageName::GetAssetPackageExtension()))
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Cannot resolve project asset path %s"), *Package->GetName());
            return false;
        }

        const FString Directory = FPaths::GetPath(Filename);
        if (!IFileManager::Get().DirectoryExists(*Directory) && !IFileManager::Get().MakeDirectory(*Directory, true))
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Cannot create asset directory %s"), *Directory);
            return false;
        }

        Asset->MarkPackageDirty();
        FSavePackageArgs Args;
        Args.TopLevelFlags = RF_Public | RF_Standalone;
        const FSavePackageResultStruct Result = UPackage::Save(Package, Asset, *Filename, Args);
        if (!Result.IsSuccessful())
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Could not save %s"), *Filename);
            return false;
        }
        FAssetRegistryModule::AssetCreated(Asset);
        OwnedPackages().Remove(Package->GetName());
        return true;
    }

    template <typename T, typename TInitialize>
    T* EnsureAsset(const TCHAR* ObjectPath, TInitialize Initialize)
    {
        const FSoftObjectPath Path(ObjectPath);
        const FString PackageName = Path.GetLongPackageName();
        const bool bOnDisk = FPackageName::DoesPackageExist(PackageName);
        UObject* Existing = FindObject<UObject>(nullptr, *Path.ToString());
        if (!Existing && bOnDisk)
        {
            Existing = LoadObject<UObject>(nullptr, *Path.ToString());
        }
        if (Existing)
        {
            T* Typed = Cast<T>(Existing);
            if (!Typed)
            {
                UE_LOG(LogMedievalVillageAssets, Error, TEXT("Asset %s exists but is not a %s; it was not overwritten."), ObjectPath, *T::StaticClass()->GetName());
                return nullptr;
            }
            // Only retry assets that this plugin itself created in memory; never modify a user-created unsaved asset.
            if (bOnDisk)
            {
                return Typed;
            }
            if (Owns(PackageName, Typed))
            {
                return Initialize(Typed) && SaveAsset(Typed) ? Typed : nullptr;
            }
            UE_LOG(LogMedievalVillageAssets, Warning, TEXT("Asset %s already exists in memory but is not saved; it was not modified. Save it manually or choose another asset path."), ObjectPath);
            return nullptr;
        }
        if (bOnDisk)
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Asset package %s exists but could not be loaded; it was not overwritten."), ObjectPath);
            return nullptr;
        }

        UPackage* Package = CreatePackage(*PackageName);
        if (!Package)
        {
            return nullptr;
        }
        T* Asset = NewObject<T>(Package, *Path.GetAssetName(), RF_Public | RF_Standalone);
        if (Asset)
        {
            OwnedPackages().Add(PackageName, TWeakObjectPtr<UObject>(Asset));
        }
        if (!Asset || !Initialize(Asset) || !SaveAsset(Asset))
        {
            return nullptr;
        }
        return Asset;
    }

    bool ConfigureMaterial(UMaterial* Material, const FMaterialSpec& Spec)
    {
        UMaterialEditorOnlyData* Data = Material ? Material->GetEditorOnlyData() : nullptr;
        if (!Data)
        {
            return false;
        }

        Material->PreEditChange(nullptr);
        Data->BaseColor.UseConstant = true;
        Data->BaseColor.Constant = Spec.Color;
        Data->Roughness.UseConstant = true;
        Data->Roughness.Constant = Spec.Roughness;
        Data->Metallic.UseConstant = true;
        Data->Metallic.Constant = Spec.Metallic;
        Data->EmissiveColor.UseConstant = true;
        Data->EmissiveColor.Constant = Spec.Emission;
        Material->SetUsageByFlag(MATUSAGE_StaticMesh, true);
        Material->SetUsageByFlag(MATUSAGE_InstancedStaticMeshes, true);
        Material->PostEditChange();
        return true;
    }

    template <typename T>
    bool SetDefault(UPCGGraph* Graph, const FName Name, const T& Value)
    {
        return Graph->SetGraphParameter(Name, Value) == EPropertyBagResult::Success;
    }

    bool SetDefault(UPCGGraph* Graph, const FName Name, uint64 Value, const UEnum* Enum)
    {
        return Graph->SetGraphParameter(Name, Value, Enum) == EPropertyBagResult::Success;
    }

    bool SetGraphDefaults(UPCGGraph* Graph)
    {
        bool bOk = Graph->SetGraphParameter(P::SettlementFormat, static_cast<uint64>(EVillageSettlementFormat::VillageRing), StaticEnum<EVillageSettlementFormat>()) == EPropertyBagResult::Success;
        bOk &= SetDefault(Graph, P::HouseCount, int32(-1));
        bOk &= SetDefault(Graph, P::TreeCount, int32(12));
        bOk &= SetDefault(Graph, P::VillageRadius, -1.0f);
        bOk &= SetDefault(Graph, P::DistrictCount, int32(0));
        bOk &= SetDefault(Graph, P::CityFloors, int32(3));
        bOk &= SetDefault(Graph, P::StreetWidth, 180.0f);
        bOk &= SetDefault(Graph, P::LayoutJitter, 1.0f);
        bOk &= SetDefault(Graph, P::SettlementDensity, 1.0f);
        bOk &= SetDefault(Graph, P::DetailDensity, 1.0f);
        bOk &= SetDefault(Graph, P::ArchitectureStyle, static_cast<uint64>(EVillageArchitectureStyle::Auto), StaticEnum<EVillageArchitectureStyle>());
        bOk &= SetDefault(Graph, P::HouseScale, 1.0f);
        bOk &= SetDefault(Graph, P::TreeScale, 1.0f);
        bOk &= SetDefault(Graph, P::TowerScale, 1.0f);
        bOk &= SetDefault(Graph, P::WellScale, 1.0f);
        bOk &= SetDefault(Graph, P::FenceScale, 1.0f);
        bOk &= SetDefault(Graph, P::LandscapeMode, static_cast<uint64>(EVillageLandscapeMode::None), StaticEnum<EVillageLandscapeMode>());
        bOk &= SetDefault(Graph, P::LandscapeOffset, 0.0f);
        bOk &= SetDefault(Graph, P::LandscapeSampleStep, 150.0f);
        bOk &= SetDefault(Graph, P::MaxSlopeDegrees, 18.0f);
        bOk &= SetDefault(Graph, P::SplineSampleStep, 250.0f);
        bOk &= SetDefault(Graph, P::StreamWidth, 220.0f);
        bOk &= SetDefault(Graph, P::StreamDepth, 100.0f);
        bOk &= SetDefault(Graph, P::StreamBankWidth, 60.0f);
        bOk &= SetDefault(Graph, P::HousePathClearance, 100.0f);
        bOk &= SetDefault(Graph, P::DeformationMode, static_cast<uint64>(EVillageDeformationMode::None), StaticEnum<EVillageDeformationMode>());
        bOk &= SetDefault(Graph, P::DeformationBlendWidth, 400.0f);
        bOk &= SetDefault(Graph, P::BuildingPadRadius, 300.0f);
        bOk &= SetDefault(Graph, P::FlattenHeightOffset, 0.0f);
        bOk &= SetDefault(Graph, P::DistrictType1, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType2, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType3, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType4, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType5, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType6, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType7, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        bOk &= SetDefault(Graph, P::DistrictType8, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>());
        for (const FGraphParameter& Param : GetGraphParameters())
        {
            if (Param.Type == EPropertyBagPropertyType::Bool)
            {
                const bool bDefault = Param.Name != P::UseStreetSplines && Param.Name != P::UseStreetSpline2 && Param.Name != P::UseStreetSpline3 && Param.Name != P::UseStreamSpline && Param.Name != P::ReplaceProceduralRoads && Param.Name != P::ReplaceProceduralWater && Param.Name != P::HistoricalLayout;
                bOk &= SetDefault(Graph, Param.Name, bDefault);
            }
            else if (Param.Type == EPropertyBagPropertyType::SoftObject)
            {
                bOk &= SetDefault(Graph, Param.Name, FSoftObjectPath{});
            }
        }
        return bOk;
    }

    bool HasConnection(UPCGNode* From, FName FromLabel, UPCGNode* To, FName ToLabel)
    {
        if (!From || !To) return false;
        UPCGPin* FromPin = From->GetOutputPin(FromLabel);
        UPCGPin* ToPin = To->GetInputPin(ToLabel);
        if (!FromPin || !ToPin) return false;
        for (const UPCGEdge* Edge : FromPin->Edges)
        {
            if (Edge && Edge->GetOtherPin(FromPin) == ToPin) return true;
        }
        return false;
    }

    bool Connect(UPCGGraph* Graph, UPCGNode* From, FName FromLabel, UPCGNode* To, FName ToLabel)
    {
        if (!Graph || !From || !To) return false;
        if (HasConnection(From, FromLabel, To, ToLabel)) return true;
        if (!From->GetOutputPin(FromLabel) || !To->GetInputPin(ToLabel)) return false;
        Graph->AddLabeledEdge(From, FromLabel, To, ToLabel);
        return HasConnection(From, FromLabel, To, ToLabel);
    }

    UPCGNode* FindNodeBySettings(UPCGGraph* Graph, UClass* SettingsClass)
    {
        for (UPCGNode* Node : Graph->GetNodes())
        {
            if (Node && Node->GetSettings() && Node->GetSettings()->IsA(SettingsClass))
            {
                return Node;
            }
        }
        return nullptr;
    }

    UPCGNode* FindGetter(UPCGGraph* Graph, FName Name)
    {
        for (UPCGNode* Node : Graph->GetNodes())
        {
            if (Node)
            {
                if (const UPCGUserParameterGetSettings* Getter = Cast<UPCGUserParameterGetSettings>(Node->GetSettings()))
                {
                    if (Getter->PropertyName == Name)
                    {
                        return Node;
                    }
                }
            }
        }
        return nullptr;
    }

    bool ConfigureInputPins(UPCGGraph* Graph, UPCGNode* LayoutNode)
    {
        if (!Graph || !Graph->GetInputNode() || !LayoutNode) return false;
        UPCGGraphInputOutputSettings* Input = Cast<UPCGGraphInputOutputSettings>(Graph->GetInputNode()->GetSettings());
        if (!Input) return false;
        const FPCGPinProperties Pins[] = {
            FPCGPinProperties(P::StreetSplinePin, EPCGDataType::PolyLine, true, true),
            FPCGPinProperties(P::StreamSplinePin, EPCGDataType::PolyLine, false, false),
            FPCGPinProperties(P::LandscapePin, EPCGDataType::Landscape, false, true)
        };
        bool bChanged = false;
        for (const FPCGPinProperties& Pin : Pins)
        {
            if (!Graph->GetInputNode()->GetOutputPin(Pin.Label))
            {
                const FPCGPinProperties& AddedPin = Input->AddPin(Pin);
                if (AddedPin.Label != Pin.Label) return false;
                bChanged = true;
            }
        }
        if (bChanged) Graph->GetInputNode()->SetSettingsInterface(Input, true);
        for (const FPCGPinProperties& Pin : Pins) if (!Connect(Graph, Graph->GetInputNode(), Pin.Label, LayoutNode, Pin.Label)) return false;
        return true;
    }

    bool IsUpgradeParameter(const FName Name)
    {
        return Name == P::SettlementDensity || Name == P::DetailDensity || Name == P::IncludeCourtyards || Name == P::IncludeStreetFurniture || Name == P::IncludeInteriorClutter || Name == P::IncludeRoofDetails || Name == P::IncludeInteriors || Name == P::IncludeStreetDetails || Name == P::ArchitectureStyle || Name == P::LayoutJitter || Name == P::StationMesh || Name == P::CraneMesh || Name == P::KilnMesh ||
            Name == P::MastMesh || Name == P::FireRedoubtMesh || Name == P::SpireMesh || Name == P::MillMesh ||
            Name == P::MineMesh || Name == P::HospitalMesh || Name == P::UseStreetSplines || Name == P::UseStreetSpline2 || Name == P::UseStreetSpline3 || Name == P::UseStreamSpline || Name == P::ReplaceProceduralRoads || Name == P::ReplaceProceduralWater || Name == P::StreamBridges || Name == P::HistoricalLayout || Name == P::AlignHousesToStreets || Name == P::RealisticHouseScale || Name == P::HideGroundOnLandscape || Name == P::LandscapeMode || Name == P::LandscapeOffset || Name == P::LandscapeSampleStep || Name == P::MaxSlopeDegrees || Name == P::SplineSampleStep || Name == P::StreamWidth || Name == P::StreamDepth || Name == P::StreamBankWidth || Name == P::HousePathClearance || Name == P::DeformationMode || Name == P::DeformationBlendWidth || Name == P::BuildingPadRadius || Name == P::FlattenHeightOffset || Name == P::LandscapeActor || Name == P::DistrictType1 || Name == P::DistrictType2 || Name == P::DistrictType3 || Name == P::DistrictType4 || Name == P::DistrictType5 || Name == P::DistrictType6 || Name == P::DistrictType7 || Name == P::DistrictType8 || Name == P::DistrictHouseMesh1 || Name == P::DistrictHouseMesh2 || Name == P::DistrictHouseMesh3 || Name == P::DistrictHouseMesh4 || Name == P::DistrictHouseMesh5 || Name == P::DistrictHouseMesh6 || Name == P::DistrictHouseMesh7 || Name == P::DistrictHouseMesh8 || Name == P::HouseVariantMesh1 || Name == P::HouseVariantMesh2 || Name == P::HouseVariantMesh3 || Name == P::HouseVariantMesh4 || Name == P::HouseFloorMesh || Name == P::HouseRoofMesh;
    }

    bool GraphHasRequiredParameters(UPCGGraph* Graph)
    {
        if (!Graph) return false;
        if (!Graph->GetUserParametersStruct()) return true; // Do not change an unrelated graph at the project path.
        UPCGNode* LayoutNode = FindNodeBySettings(Graph, UPCGMedievalVillageSettings::StaticClass());
        if (!LayoutNode) return true;
        for (const FName Pin : {P::StreetSplinePin, P::StreamSplinePin, P::LandscapePin})
        {
            if (!HasConnection(Graph->GetInputNode(), Pin, LayoutNode, Pin)) return false;
        }
        for (const FGraphParameter& Param : GetGraphParameters())
        {
            if (!IsUpgradeParameter(Param.Name)) continue;
            if (!Graph->GetUserParametersStruct()->FindPropertyDescByName(Param.Name)) return false;
            UPCGNode* Getter = FindGetter(Graph, Param.Name);
            if (!Getter || !HasConnection(Getter, Param.Name, LayoutNode, Param.Name)) return false;
        }
        return true;
    }

    bool UpgradeGraph(UPCGGraph* Graph)
    {
        if (!Graph || GraphHasRequiredParameters(Graph)) return Graph != nullptr;
        UPCGNode* LayoutNode = FindNodeBySettings(Graph, UPCGMedievalVillageSettings::StaticClass());
        if (!LayoutNode) return true; // Do not mutate a user graph that does not contain this plugin's layout.
        if (Graph->GetOutermost()->IsDirty())
        {
            UE_LOG(LogMedievalVillageAssets, Warning, TEXT("The standard village graph has unsaved changes; save it before adding new parameters."));
            return false;
        }

        TArray<FPropertyBagPropertyDesc> Missing;
        for (const FGraphParameter& Param : GetGraphParameters())
        {
            if (IsUpgradeParameter(Param.Name) && !Graph->GetUserParametersStruct()->FindPropertyDescByName(Param.Name))
            {
                FPropertyBagPropertyDesc& Desc = Missing.Emplace_GetRef(Param.Name, Param.Type, Param.TypeObject);
                Desc.ID = FGuid::NewGuid();
            }
        }
        Graph->Modify();
        if (!Missing.IsEmpty() && Graph->AddUserParameters(Missing) != EPropertyBagAlterationResult::Success) return false;

        bool bOk = ConfigureInputPins(Graph, LayoutNode);
        for (int32 Index = 0; Index < GetGraphParameters().Num(); ++Index)
        {
            const FGraphParameter& Param = GetGraphParameters()[Index];
            if (!IsUpgradeParameter(Param.Name)) continue;
            const FPropertyBagPropertyDesc* Desc = Graph->GetUserParametersStruct()->FindPropertyDescByName(Param.Name);
            if (!Desc || !Desc->ID.IsValid()) { bOk = false; continue; }
            if (Missing.ContainsByPredicate([&Param](const FPropertyBagPropertyDesc& Entry) { return Entry.Name == Param.Name; }))
            {
                if (Param.Name == P::LayoutJitter || Param.Name == P::SettlementDensity || Param.Name == P::DetailDensity) bOk &= SetDefault(Graph, Param.Name, 1.0f);
                else if (Param.Type == EPropertyBagPropertyType::Bool) bOk &= SetDefault(Graph, Param.Name, Param.Name != P::UseStreetSplines && Param.Name != P::UseStreetSpline2 && Param.Name != P::UseStreetSpline3 && Param.Name != P::UseStreamSpline && Param.Name != P::ReplaceProceduralRoads && Param.Name != P::ReplaceProceduralWater && Param.Name != P::HistoricalLayout);
                else if (Param.Type == EPropertyBagPropertyType::Float)
                {
                    const float Default = Param.Name == P::LandscapeOffset ? 0.0f : Param.Name == P::LandscapeSampleStep ? 150.0f : Param.Name == P::MaxSlopeDegrees ? 18.0f : Param.Name == P::SplineSampleStep ? 250.0f : Param.Name == P::StreamWidth ? 220.0f : Param.Name == P::StreamDepth ? 100.0f : Param.Name == P::StreamBankWidth ? 60.0f : Param.Name == P::HousePathClearance ? 100.0f : Param.Name == P::DeformationBlendWidth ? 400.0f : Param.Name == P::BuildingPadRadius ? 300.0f : Param.Name == P::FlattenHeightOffset ? 0.0f : 0.0f;
                    bOk &= SetDefault(Graph, Param.Name, Default);
                }
                else if (Param.Type == EPropertyBagPropertyType::Enum)
                {
                    if (Param.Name == P::LandscapeMode) bOk &= Graph->SetGraphParameter(Param.Name, static_cast<uint64>(EVillageLandscapeMode::None), StaticEnum<EVillageLandscapeMode>()) == EPropertyBagResult::Success;
                    else if (Param.Name == P::DeformationMode) bOk &= Graph->SetGraphParameter(Param.Name, static_cast<uint64>(EVillageDeformationMode::None), StaticEnum<EVillageDeformationMode>()) == EPropertyBagResult::Success;
                    else if (Param.Name == P::ArchitectureStyle) bOk &= Graph->SetGraphParameter(Param.Name, static_cast<uint64>(EVillageArchitectureStyle::Auto), StaticEnum<EVillageArchitectureStyle>()) == EPropertyBagResult::Success;
                    else bOk &= Graph->SetGraphParameter(Param.Name, static_cast<uint64>(EVillageDistrictType::Auto), StaticEnum<EVillageDistrictType>()) == EPropertyBagResult::Success;
                }
                else bOk &= SetDefault(Graph, Param.Name, FSoftObjectPath{});
            }

            UPCGNode* GetterNode = FindGetter(Graph, Param.Name);
            UPCGUserParameterGetSettings* Getter = nullptr;
            const bool bNewGetter = !GetterNode;
            if (bNewGetter) GetterNode = Graph->AddNodeOfType(Getter);
            if (!GetterNode || !(Getter = Cast<UPCGUserParameterGetSettings>(GetterNode->GetSettings()))) { bOk = false; continue; }
            Getter->PropertyName = Param.Name;
            Getter->PropertyGuid = Desc->ID;
            Getter->bSanitizeOutputAttributeName = true;
            if (bNewGetter)
            {
                if (Param.Name == P::LayoutJitter) GetterNode->SetNodePosition(320, -500);
                else GetterNode->SetNodePosition(-560 + (Index / 16) * 220, -500 + (Index % 16) * 75);
            }
            GetterNode->SetSettingsInterface(Getter, true);
            bOk &= Connect(Graph, GetterNode, Param.Name, LayoutNode, Param.Name);
        }
        return bOk && SaveAsset(Graph);
    }

    bool ConfigureGraph(UPCGGraph* Graph)
    {
        if (!Graph || !Graph->GetInputNode() || !Graph->GetOutputNode())
        {
            return false;
        }

        Graph->Modify();
        TArray<FPropertyBagPropertyDesc> Descs;
        for (const FGraphParameter& Param : GetGraphParameters())
        {
            if (Graph->GetUserParametersStruct() && Graph->GetUserParametersStruct()->FindPropertyDescByName(Param.Name))
            {
                continue;
            }
            FPropertyBagPropertyDesc& Desc = Descs.Emplace_GetRef(Param.Name, Param.Type, Param.TypeObject);
            Desc.ID = FGuid::NewGuid();
        }
        if (!Descs.IsEmpty() && Graph->AddUserParameters(Descs) != EPropertyBagAlterationResult::Success)
        {
            return false;
        }
        if (!SetGraphDefaults(Graph))
        {
            return false;
        }

        UPCGNode* LayoutNode = FindNodeBySettings(Graph, UPCGMedievalVillageSettings::StaticClass());
        UPCGMedievalVillageSettings* Layout = nullptr;
        if (!LayoutNode)
        {
            LayoutNode = Graph->AddNodeOfType(Layout);
        }
        if (!LayoutNode || !(Layout = Cast<UPCGMedievalVillageSettings>(LayoutNode->GetSettings())))
        {
            return false;
        }
        Layout->Seed = 1337;
        Layout->DefaultCubeMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(P::FallbackCube));
        Layout->DefaultCylinderMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(P::FallbackCylinder));
        Layout->DefaultConeMesh = TSoftObjectPtr<UStaticMesh>(FSoftObjectPath(P::FallbackCone));
        LayoutNode->SetNodePosition(120, 0);
        LayoutNode->SetNodeTitle(FName(TEXT("Village Layout")));
        LayoutNode->SetSettingsInterface(Layout, true);

        UPCGNode* SpawnerNode = FindNodeBySettings(Graph, UPCGStaticMeshSpawnerSettings::StaticClass());
        UPCGStaticMeshSpawnerSettings* Spawner = nullptr;
        if (!SpawnerNode)
        {
            SpawnerNode = Graph->AddNodeOfType(Spawner);
        }
        if (!SpawnerNode || !(Spawner = Cast<UPCGStaticMeshSpawnerSettings>(SpawnerNode->GetSettings())))
        {
            return false;
        }
        Spawner->SetMeshSelectorType(UPCGMeshSelectorByAttribute::StaticClass());
        UPCGMeshSelectorByAttribute* Selector = Cast<UPCGMeshSelectorByAttribute>(Spawner->MeshSelectorParameters);
        if (!Selector)
        {
            return false;
        }
        Selector->AttributeName = P::MeshAttribute;
        Selector->bUseAttributeMaterialOverrides = true;
        Selector->MaterialOverrideAttributes = {P::MaterialAttribute};
        Selector->TemplateDescriptor.bUseDefaultCollision = false;
        Selector->TemplateDescriptor.BodyInstance.SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
        Selector->TemplateDescriptor.bGenerateOverlapEvents = false;
        Spawner->bApplyMeshBoundsToPoints = true;
        Spawner->OutAttributeName = TEXT("VillageSpawnedMesh");
        SpawnerNode->SetNodePosition(680, 0);
        SpawnerNode->SetNodeTitle(FName(TEXT("Village Mesh Spawner")));
        SpawnerNode->SetSettingsInterface(Spawner, true);

        Graph->GetInputNode()->SetNodePosition(-900, 0);
        Graph->GetOutputNode()->SetNodePosition(1050, 0);
        if (!ConfigureInputPins(Graph, LayoutNode) ||
            !Connect(Graph, LayoutNode, PCGPinConstants::DefaultOutputLabel, SpawnerNode, PCGPinConstants::DefaultInputLabel) ||
            !Connect(Graph, SpawnerNode, PCGPinConstants::DefaultOutputLabel, Graph->GetOutputNode(), PCGPinConstants::DefaultOutputLabel))
        {
            return false;
        }

        for (int32 Index = 0; Index < GetGraphParameters().Num(); ++Index)
        {
            const FGraphParameter& Param = GetGraphParameters()[Index];
            const FPropertyBagPropertyDesc* Desc = Graph->GetUserParametersStruct()->FindPropertyDescByName(Param.Name);
            if (!Desc || !Desc->ID.IsValid())
            {
                return false;
            }

            UPCGNode* GetterNode = FindGetter(Graph, Param.Name);
            UPCGUserParameterGetSettings* Getter = nullptr;
            if (!GetterNode)
            {
                GetterNode = Graph->AddNodeOfType(Getter);
            }
            if (!GetterNode || !(Getter = Cast<UPCGUserParameterGetSettings>(GetterNode->GetSettings())))
            {
                return false;
            }
            Getter->PropertyName = Param.Name;
            Getter->PropertyGuid = Desc->ID;
            Getter->bSanitizeOutputAttributeName = true;
            GetterNode->SetNodePosition(-560 + (Index / 16) * 220, -500 + (Index % 16) * 75);
            GetterNode->SetSettingsInterface(Getter, true);
            if (!Connect(Graph, GetterNode, Param.Name, LayoutNode, Param.Name))
            {
                UE_LOG(LogMedievalVillageAssets, Error, TEXT("PCG override pin %s could not be wired."), *Param.Name.ToString());
                return false;
            }
        }
        return true;
    }

    UBlueprint* EnsureBlueprint()
    {
        const FSoftObjectPath Path(P::BlueprintObject);
        const FString PackageName = Path.GetLongPackageName();
        const bool bOnDisk = FPackageName::DoesPackageExist(PackageName);
        UObject* Existing = FindObject<UObject>(nullptr, *Path.ToString());
        if (!Existing && bOnDisk)
        {
            Existing = LoadObject<UObject>(nullptr, *Path.ToString());
        }
        UBlueprint* Blueprint = Cast<UBlueprint>(Existing);
        if (Existing && !Blueprint)
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Asset %s exists but is not a Blueprint; it was not overwritten."), P::BlueprintObject);
            return nullptr;
        }
        if (Blueprint && bOnDisk)
        {
            return Blueprint;
        }
        if (Blueprint && !Owns(PackageName, Blueprint))
        {
            UE_LOG(LogMedievalVillageAssets, Warning, TEXT("Blueprint %s already exists in memory but is not saved; it was not modified. Save it manually or choose another asset path."), P::BlueprintObject);
            return nullptr;
        }
        if (!Blueprint && bOnDisk)
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Asset package %s exists but could not be loaded; it was not overwritten."), P::BlueprintObject);
            return nullptr;
        }
        if (!Blueprint)
        {
            UPackage* Package = CreatePackage(*PackageName);
            if (!Package)
            {
                return nullptr;
            }
            Blueprint = FKismetEditorUtilities::CreateBlueprint(AMedievalVillageActor::StaticClass(), Package, *Path.GetAssetName(), BPTYPE_Normal, UBlueprint::StaticClass(), UBlueprintGeneratedClass::StaticClass(), FName(TEXT("MedievalVillage")));
            if (Blueprint)
            {
                OwnedPackages().Add(PackageName, TWeakObjectPtr<UObject>(Blueprint));
            }
        }
        if (!Blueprint)
        {
            return nullptr;
        }
        Blueprint->BlueprintCategory = TEXT("Procedural|Medieval Village");
        Blueprint->BlueprintDescription = TEXT("Deterministic medieval villages, towns and cities. Change the settlement format, seed and replaceable meshes on the actor.");
        FKismetEditorUtilities::CompileBlueprint(Blueprint);
        if (Blueprint->Status == BS_Error || !Blueprint->GeneratedClass)
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Blueprint %s did not compile."), P::BlueprintObject);
            return nullptr;
        }
        return SaveAsset(Blueprint) ? Blueprint : nullptr;
    }
}

bool FMedievalVillageAssetBuilder::HasProjectAssets()
{
    for (const FMaterialSpec& Spec : Materials)
    {
        if (!Exists(Spec.Path)) return false;
    }
    for (const FPrimitiveSpec& Spec : Primitives)
    {
        if (!Exists(Spec.Path)) return false;
    }
    for (int Index = 0; Index < static_cast<int>(MedievalVillage::Geometry::EMesh::Count); ++Index)
    {
        const FString Path = P::ArchitectureMeshPath(static_cast<MedievalVillage::Geometry::EMesh>(Index));
        if (!Exists(*Path)) return false;
    }
    if (!Exists(P::GraphObject) || !Exists(P::BlueprintObject)) return false;
    const FSoftObjectPath Path(P::GraphObject);
    UPCGGraph* Graph = FindObject<UPCGGraph>(nullptr, *Path.ToString());
    if (!Graph) Graph = LoadObject<UPCGGraph>(nullptr, *Path.ToString());
    if (!Graph) return false;
    return GraphHasRequiredParameters(Graph) || !FindNodeBySettings(Graph, UPCGMedievalVillageSettings::StaticClass());
}

bool FMedievalVillageAssetBuilder::CreateAssets(bool bVerbose)
{
    if (!IsInGameThread())
    {
        UE_LOG(LogMedievalVillageAssets, Error, TEXT("Village asset creation must run on the editor game thread."));
        return false;
    }

    bool bOk = true;
    UMaterial* Stone = nullptr;
    TArray<UMaterialInterface*> GeometryMaterials;
    GeometryMaterials.Init(nullptr, static_cast<int>(MedievalVillage::Geometry::EMaterial::Count));
    for (const FMaterialSpec& Spec : Materials)
    {
        UMaterial* Material = EnsureAsset<UMaterial>(Spec.Path, [&Spec](UMaterial* Asset) { return ConfigureMaterial(Asset, Spec); });
        bOk &= Material != nullptr;
        GeometryMaterials[static_cast<int>(Spec.GeometryMaterial)] = Material;
        if (FCString::Strcmp(Spec.Path, P::MaterialStone) == 0)
        {
            Stone = Material;
        }
    }

    for (const FPrimitiveSpec& Spec : Primitives)
    {
        UStaticMesh* Mesh = EnsureAsset<UStaticMesh>(Spec.Path, [&Spec, Stone](UStaticMesh* Asset)
        {
            return Stone && MedievalVillageEditor::BuildPrimitive(Asset, Spec.Primitive, Stone);
        });
        bOk &= Mesh != nullptr;
    }

    for (int Index = 0; Index < static_cast<int>(MedievalVillage::Geometry::EMesh::Count); ++Index)
    {
        const MedievalVillage::Geometry::EMesh MeshType = static_cast<MedievalVillage::Geometry::EMesh>(Index);
        const FString Path = P::ArchitectureMeshPath(MeshType);
        UStaticMesh* Mesh = EnsureAsset<UStaticMesh>(*Path, [MeshType, &GeometryMaterials](UStaticMesh* Asset)
        {
            return MedievalVillageEditor::BuildArchitecture(Asset, MeshType, GeometryMaterials);
        });
        bOk &= Mesh != nullptr;
    }

    // Do not create a graph that points to failed fallback assets.
    if (bOk)
    {
        UPCGGraph* Graph = EnsureAsset<UPCGGraph>(P::GraphObject, &ConfigureGraph);
        bOk &= Graph != nullptr;
        if (Graph) bOk &= UpgradeGraph(Graph);
        if (Graph)
        {
            bOk &= EnsureBlueprint() != nullptr;
        }
    }

    if (bVerbose)
    {
        if (bOk)
        {
            UE_LOG(LogMedievalVillageAssets, Log, TEXT("Medieval Village assets are ready: %s and %s"), P::GraphObject, P::BlueprintObject);
        }
        else
        {
            UE_LOG(LogMedievalVillageAssets, Error, TEXT("Medieval Village asset creation failed. Check preceding errors and run Village.CreateAssets again."));
        }
    }
    return bOk;
}
