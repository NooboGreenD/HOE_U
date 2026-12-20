#pragma once

#include "CoreMinimal.h"
#include "MedievalVillageGeometry.h"

class UMaterialInterface;
class UStaticMesh;

enum class EVillagePrimitive : uint8
{
    Cube,
    Cylinder,
    Cone
};

namespace MedievalVillageEditor
{
    bool BuildPrimitive(UStaticMesh* Mesh, EVillagePrimitive Primitive, UMaterialInterface* Material);
    bool BuildArchitecture(UStaticMesh* Mesh, MedievalVillage::Geometry::EMesh Type, const TArray<UMaterialInterface*>& Materials);
}
