#pragma once

#include "CoreMinimal.h"
#include "Engine/StaticMesh.h"
#include "MedievalVillageLayout.h"
#include "UObject/SoftObjectPtr.h"

namespace MedievalVillage::Mesh
{
    // Bounds are local to the mesh pivot (including off-center and ground pivots).
    inline bool ReadGeometry(const TSoftObjectPtr<UStaticMesh>& Reference, Layout::FVector3& Size, Layout::FVector3& Center)
    {
        if (Reference.IsNull()) return false;
        UStaticMesh* StaticMesh = Reference.LoadSynchronous();
        if (!StaticMesh) return false;
        const FBoxSphereBounds Bounds = StaticMesh->GetBounds();
        const FVector Extent = Bounds.BoxExtent * 2.0f;
        if (!FMath::IsFinite(Extent.X) || !FMath::IsFinite(Extent.Y) || !FMath::IsFinite(Extent.Z) ||
            !FMath::IsFinite(Bounds.Origin.X) || !FMath::IsFinite(Bounds.Origin.Y) || !FMath::IsFinite(Bounds.Origin.Z) || Extent.X <= KINDA_SMALL_NUMBER)
        {
            return false;
        }
        // Planar meshes are valid: a 1 cm divisor keeps their transform finite without adding geometry.
        Size = {static_cast<float>(Extent.X), FMath::Max(1.0f, static_cast<float>(Extent.Y)), FMath::Max(1.0f, static_cast<float>(Extent.Z))};
        Center = {static_cast<float>(Bounds.Origin.X), static_cast<float>(Bounds.Origin.Y), static_cast<float>(Bounds.Origin.Z)};
        return true;
    }

    inline void ReadModules(const TSoftObjectPtr<UStaticMesh>& CityWall, const TSoftObjectPtr<UStaticMesh>& Wall, const TSoftObjectPtr<UStaticMesh>& Road, Layout::FSettings& Settings)
    {
        if (!CityWall.IsNull()) Settings.bCityWallMeshCustom = ReadGeometry(CityWall, Settings.CityWallMeshSize, Settings.CityWallMeshCenter);
        else if (ReadGeometry(Wall, Settings.CityWallMeshSize, Settings.CityWallMeshCenter))
        {
            // WallMesh is also a house primitive. A centered 100 cm cube keeps the procedural wall cross section.
            const bool bCube = FMath::IsNearlyEqual(Settings.CityWallMeshSize.X, 100.0f, 0.1f) && FMath::IsNearlyEqual(Settings.CityWallMeshSize.Y, 100.0f, 0.1f) && FMath::IsNearlyEqual(Settings.CityWallMeshSize.Z, 100.0f, 0.1f) &&
                FMath::IsNearlyZero(Settings.CityWallMeshCenter.X, 0.1f) && FMath::IsNearlyZero(Settings.CityWallMeshCenter.Y, 0.1f) && FMath::IsNearlyZero(Settings.CityWallMeshCenter.Z, 0.1f);
            Settings.bCityWallMeshCustom = !bCube;
            if (bCube) { Settings.CityWallMeshSize = {100.0f, 100.0f, 100.0f}; Settings.CityWallMeshCenter = {}; }
        }
        Settings.bRoadMeshCustom = ReadGeometry(Road, Settings.RoadMeshSize, Settings.RoadMeshCenter);
    }
}
