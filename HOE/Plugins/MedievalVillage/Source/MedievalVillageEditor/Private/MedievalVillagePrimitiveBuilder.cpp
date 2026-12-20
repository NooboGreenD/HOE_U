#include "MedievalVillagePrimitiveBuilder.h"

#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshOperations.h"

namespace
{
    using FVertexList = TArray<FVertexID, TInlineAllocator<8>>;
    using FUVList = TArray<FVector2f, TInlineAllocator<8>>;

    FVertexID AddVertex(FMeshDescription& Description, const FVector3f& Position)
    {
        const FVertexID Vertex = Description.CreateVertex();
        Description.GetVertexPositions()[Vertex] = Position;
        return Vertex;
    }

    FPolygonID AddFace(FMeshDescription& Description, FStaticMeshAttributes& Attributes, FPolygonGroupID Group,
        const FVertexList& Vertices, const FUVList& UVs, bool bHardEdges)
    {
        TArray<FVertexInstanceID, TInlineAllocator<8>> Instances;
        for (int32 Index = 0; Index < Vertices.Num(); ++Index)
        {
            const FVertexInstanceID Instance = Description.CreateVertexInstance(Vertices[Index]);
            Instances.Add(Instance);
            Attributes.GetVertexInstanceUVs()[Instance] = UVs.IsValidIndex(Index) ? UVs[Index] : FVector2f::ZeroVector;
            Attributes.GetVertexInstanceColors()[Instance] = FVector4f(1.0f, 1.0f, 1.0f, 1.0f);
        }

        TArray<FEdgeID> Edges;
        const FPolygonID Polygon = Description.CreatePolygon(Group, Instances, &Edges);
        if (bHardEdges)
        {
            for (const FEdgeID Edge : Edges)
            {
                Attributes.GetEdgeHardnesses()[Edge] = true;
            }
        }
        return Polygon;
    }

    bool FinalizeMesh(UStaticMesh* Mesh, FMeshDescription& Description)
    {
        // The portable geometry is wound outward in conventional right-handed coordinates.
        Description.ReverseAllPolygonFacing();
        FStaticMeshOperations::ComputeTriangleTangentsAndNormals(Description);
        FStaticMeshOperations::ComputeTangentsAndNormals(Description, EComputeNTBsFlags::Normals | EComputeNTBsFlags::Tangents);
        Mesh->SetNumSourceModels(1);
        Mesh->GetSourceModel(0).BuildSettings.bGenerateLightmapUVs = false;
        Mesh->GetSourceModel(0).BuildSettings.bRecomputeNormals = false;
        Mesh->GetSourceModel(0).BuildSettings.bRecomputeTangents = false;
        TArray<const FMeshDescription*> Descriptions;
        Descriptions.Add(&Description);
        UStaticMesh::FBuildMeshDescriptionsParams Params;
        Params.bBuildSimpleCollision = false;
        if (!Mesh->BuildFromMeshDescriptions(Descriptions, Params)) return false;
        Mesh->CreateBodySetup();
        if (UBodySetup* Body = Mesh->GetBodySetup())
        {
            Body->CollisionTraceFlag = ECollisionTraceFlag::CTF_UseComplexAsSimple;
            Body->InvalidatePhysicsData();
        }
        return true;
    }

    FVector2f PlanarUV(const MedievalVillage::Geometry::FPoint& P, int Axis)
    {
        if (Axis == 0) return FVector2f((P.Y + 50.0f) / 100.0f, (P.Z + 50.0f) / 100.0f);
        if (Axis == 1) return FVector2f((P.X + 50.0f) / 100.0f, (P.Z + 50.0f) / 100.0f);
        return FVector2f((P.X + 50.0f) / 100.0f, (P.Y + 50.0f) / 100.0f);
    }

    void BuildCube(FMeshDescription& Description, FStaticMeshAttributes& Attributes, FPolygonGroupID Group)
    {
        FVertexList Vertices;
        const FVector3f Positions[] = {
            {-50, -50, -50}, {50, -50, -50}, {50, 50, -50}, {-50, 50, -50},
            {-50, -50, 50}, {50, -50, 50}, {50, 50, 50}, {-50, 50, 50}
        };
        for (const FVector3f& Position : Positions)
        {
            Vertices.Add(AddVertex(Description, Position));
        }

        const int32 Faces[6][4] = {{0, 3, 2, 1}, {4, 5, 6, 7}, {0, 1, 5, 4}, {3, 7, 6, 2}, {0, 4, 7, 3}, {1, 2, 6, 5}};
        const FUVList UVs = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
        for (const auto& Face : Faces)
        {
            AddFace(Description, Attributes, Group, {Vertices[Face[0]], Vertices[Face[1]], Vertices[Face[2]], Vertices[Face[3]]}, UVs, true);
        }
    }

    void BuildRound(FMeshDescription& Description, FStaticMeshAttributes& Attributes, FPolygonGroupID Group, bool bCone)
    {
        constexpr int32 Sides = 32;
        FVertexList Bottom;
        FVertexList Top;
        FVertexList CenterBottom;
        FVertexList CenterTop;
        const FVertexID BottomCenter = AddVertex(Description, {0, 0, -50});
        const FVertexID TopCenter = AddVertex(Description, {0, 0, 50});
        CenterBottom.Add(BottomCenter);
        CenterTop.Add(TopCenter);

        for (int32 Index = 0; Index < Sides; ++Index)
        {
            const float Angle = 2.0f * PI * static_cast<float>(Index) / static_cast<float>(Sides);
            const float X = FMath::Cos(Angle) * 50.0f;
            const float Y = FMath::Sin(Angle) * 50.0f;
            Bottom.Add(AddVertex(Description, {X, Y, -50}));
            if (!bCone)
            {
                Top.Add(AddVertex(Description, {X, Y, 50}));
            }
        }

        for (int32 Index = 0; Index < Sides; ++Index)
        {
            const int32 Next = (Index + 1) % Sides;
            const float U0 = static_cast<float>(Index) / static_cast<float>(Sides);
            const float U1 = static_cast<float>(Index + 1) / static_cast<float>(Sides);
            const FVector3f P0 = Description.GetVertexPosition(Bottom[Index]);
            const FVector3f P1 = Description.GetVertexPosition(Bottom[Next]);
            const FVector2f UV0(0.5f + P0.X / 100.0f, 0.5f + P0.Y / 100.0f);
            const FVector2f UV1(0.5f + P1.X / 100.0f, 0.5f + P1.Y / 100.0f);

            if (bCone)
            {
                AddFace(Description, Attributes, Group, {Bottom[Index], Bottom[Next], TopCenter}, {{U0, 0}, {U1, 0}, {(U0 + U1) * 0.5f, 1}}, false);
            }
            else
            {
                AddFace(Description, Attributes, Group, {Bottom[Index], Bottom[Next], Top[Next], Top[Index]}, {{U0, 0}, {U1, 0}, {U1, 1}, {U0, 1}}, false);
                AddFace(Description, Attributes, Group, {TopCenter, Top[Index], Top[Next]}, {{0.5f, 0.5f}, UV0, UV1}, true);
            }

            AddFace(Description, Attributes, Group, {BottomCenter, Bottom[Next], Bottom[Index]}, {{0.5f, 0.5f}, UV1, UV0}, true);
        }
    }
}

bool MedievalVillageEditor::BuildPrimitive(UStaticMesh* Mesh, EVillagePrimitive Primitive, UMaterialInterface* Material)
{
    if (!Mesh)
    {
        return false;
    }

    const FName Slot = TEXT("VillagePrimitive");
    FStaticMaterial StaticMaterial(Material, Slot);
    StaticMaterial.ImportedMaterialSlotName = Slot;
    TArray<FStaticMaterial> Materials;
    Materials.Add(StaticMaterial);
    Mesh->SetStaticMaterials(Materials);

    FMeshDescription Description;
    Description.SetNumUVChannels(1);
    FStaticMeshAttributes Attributes(Description);
    Attributes.Register(true);
    const FPolygonGroupID Group = Description.CreatePolygonGroup();
    Attributes.GetPolygonGroupMaterialSlotNames()[Group] = Slot;

    switch (Primitive)
    {
        case EVillagePrimitive::Cube: BuildCube(Description, Attributes, Group); break;
        case EVillagePrimitive::Cylinder: BuildRound(Description, Attributes, Group, false); break;
        case EVillagePrimitive::Cone: BuildRound(Description, Attributes, Group, true); break;
    }

    return FinalizeMesh(Mesh, Description);
}


bool MedievalVillageEditor::BuildArchitecture(UStaticMesh* Mesh, MedievalVillage::Geometry::EMesh Type, const TArray<UMaterialInterface*>& Materials)
{
    using namespace MedievalVillage::Geometry;
    if (!Mesh || Type >= EMesh::Count || Materials.Num() != static_cast<int32>(EMaterial::Count)) return false;
    const FMesh Geometry = Build(Type);
    if (Geometry.Vertices.empty() || Geometry.Faces.empty()) return false;

    bool Used[static_cast<int>(EMaterial::Count)] = {};
    for (const FFace& Face : Geometry.Faces) Used[static_cast<int>(Face.Material)] = true;
    const int Primary = static_cast<int>(PrimaryMaterial(Type));
    TArray<int> Order;
    Order.Add(Primary);
    for (int Index = 0; Index < static_cast<int>(EMaterial::Count); ++Index) if (Index != Primary) Order.Add(Index);
    TArray<FStaticMaterial> StaticMaterials;
    TArray<FName> SlotNames;
    SlotNames.SetNum(static_cast<int>(EMaterial::Count));
    for (int Index : Order)
    {
        if (!Used[Index]) continue;
        if (!Materials[Index]) return false;
        const FName Slot(ANSI_TO_TCHAR(MaterialName(static_cast<EMaterial>(Index))));
        SlotNames[Index] = Slot;
        FStaticMaterial Material(Materials[Index], Slot);
        Material.ImportedMaterialSlotName = Slot;
        StaticMaterials.Add(Material);
    }
    Mesh->SetStaticMaterials(StaticMaterials);

    FMeshDescription Description;
    Description.SetNumUVChannels(1);
    FStaticMeshAttributes Attributes(Description);
    Attributes.Register(true);
    FPolygonGroupID Groups[static_cast<int>(EMaterial::Count)] = {};
    for (int Index : Order) if (Used[Index])
    {
        Groups[Index] = Description.CreatePolygonGroup();
        Attributes.GetPolygonGroupMaterialSlotNames()[Groups[Index]] = SlotNames[Index];
    }

    TArray<FVertexID> Vertices;
    Vertices.Reserve(static_cast<int32>(Geometry.Vertices.size()));
    for (const FPoint& P : Geometry.Vertices) Vertices.Add(AddVertex(Description, FVector3f(P.X,P.Y,P.Z)));
    for (const FFace& Face : Geometry.Faces)
    {
        FVertexList FaceVertices;
        FUVList UVs;
        const FPoint& A = Geometry.Vertices[Face.Vertices[0]];
        const FPoint& B = Geometry.Vertices[Face.Vertices[1]];
        const FPoint& C = Geometry.Vertices[Face.Vertices[2]];
        const FVector3f U(B.X-A.X,B.Y-A.Y,B.Z-A.Z), V(C.X-A.X,C.Y-A.Y,C.Z-A.Z);
        const FVector3f Normal(U.Y*V.Z-U.Z*V.Y,U.Z*V.X-U.X*V.Z,U.X*V.Y-U.Y*V.X);
        const int Axis = FMath::Abs(Normal.X) >= FMath::Abs(Normal.Y) && FMath::Abs(Normal.X) >= FMath::Abs(Normal.Z) ? 0 : (FMath::Abs(Normal.Y) >= FMath::Abs(Normal.Z) ? 1 : 2);
        for (int Index = 0; Index < Face.Count; ++Index)
        {
            FaceVertices.Add(Vertices[Face.Vertices[Index]]);
            UVs.Add(PlanarUV(Geometry.Vertices[Face.Vertices[Index]], Axis));
        }
        AddFace(Description, Attributes, Groups[static_cast<int>(Face.Material)], FaceVertices, UVs, !Face.bSmooth);
    }
    return FinalizeMesh(Mesh, Description);
}
