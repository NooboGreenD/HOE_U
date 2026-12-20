#include "MedievalVillageTerrain.h"

#include "Components/SplineComponent.h"
#include "Data/PCGPolyLineData.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "LandscapeInfo.h"
#include "LandscapeProxy.h"

#if WITH_EDITOR
#include "LandscapeDataAccess.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeSubsystem.h"
#include "Misc/App.h"
#include "ScopedTransaction.h"
#endif

namespace MedievalVillage::Terrain
{
    namespace
    {
        Layout::FVector3 ToLayout(const FVector& P)
        {
            return {static_cast<float>(P.X), static_cast<float>(P.Y), static_cast<float>(P.Z)};
        }

        void AppendPoint(Layout::FPath& Path, const FVector& World, const FTransform& SourceTransform)
        {
            const FVector Local = SourceTransform.InverseTransformPosition(World);
            if (!Local.ContainsNaN())
            {
                const Layout::FVector3 P = ToLayout(Local);
                if (Path.Points.empty() || Layout::Distance2D(Path.Points.back(), P) > 0.1f || std::abs(Path.Points.back().Z - P.Z) > 0.1f)
                {
                    Path.Points.push_back(P);
                }
            }
        }

        bool IsFinite(const FVector& P)
        {
            return FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z);
        }

        float SafeSampleStep(float SampleStep)
        {
            return FMath::IsFinite(SampleStep) ? FMath::Clamp(SampleStep, 25.0f, 2000.0f) : 250.0f;
        }

#if WITH_EDITOR
        ULandscapeComponent* ComponentAtVertex(ULandscapeInfo* Info, int32 X, int32 Y)
        {
            if (!Info || Info->ComponentSizeQuads <= 0) return nullptr;
            const int32 Size = Info->ComponentSizeQuads;
            const int32 KX = FMath::FloorToInt(static_cast<float>(X) / Size), KY = FMath::FloorToInt(static_cast<float>(Y) / Size);
            if (ULandscapeComponent* Component = Info->XYtoComponentMap.FindRef(FIntPoint(KX, KY))) return Component;
            if (X % Size == 0) if (ULandscapeComponent* Component = Info->XYtoComponentMap.FindRef(FIntPoint(KX - 1, KY))) return Component;
            if (Y % Size == 0) if (ULandscapeComponent* Component = Info->XYtoComponentMap.FindRef(FIntPoint(KX, KY - 1))) return Component;
            if (X % Size == 0 && Y % Size == 0) return Info->XYtoComponentMap.FindRef(FIntPoint(KX - 1, KY - 1));
            return nullptr;
        }

        bool ReadVertex(ULandscapeInfo* Info, FLandscapeEditDataInterface& Edit, int32 X, int32 Y, const FGuid& Layer, uint16& Value)
        {
            ULandscapeComponent* Component = ComponentAtVertex(Info, X, Y);
            if (!Component || (Layer.IsValid() && !Component->GetLayerData(Layer)) || !Component->GetHeightmap(Layer)) return false;
            const FIntPoint Base = Component->GetSectionBase();
            const int32 Sub = Info->SubsectionSizeQuads;
            if (Sub <= 0 || Info->ComponentNumSubsections <= 0) return false;
            const int32 LX = X - Base.X, LY = Y - Base.Y;
            const int32 SX = FMath::Clamp(LX / Sub, 0, Info->ComponentNumSubsections - 1), SY = FMath::Clamp(LY / Sub, 0, Info->ComponentNumSubsections - 1);
            const int32 TX = SX * (Sub + 1) + LX - SX * Sub, TY = SY * (Sub + 1) + LY - SY * Sub;
            Value = Edit.GetHeightMapData(Component, TX, TY);
            return true;
        }

        bool SampleEditorHeight(const ALandscapeProxy* Proxy, const FVector& World, float& Height)
        {
            if (!Proxy) return false;
            ULandscapeInfo* Info = Proxy->GetLandscapeInfo();
            if (!Info || !Info->ComponentSizeQuads) return false;
            const FTransform LandscapeTransform = Proxy->LandscapeActorToWorld();
            const FVector Local = LandscapeTransform.InverseTransformPosition(World);
            if (!IsFinite(Local)) return false;
            int32 MinX, MinY, MaxX, MaxY;
            if (!Info->GetLandscapeExtent(MinX, MinY, MaxX, MaxY) || Local.X < MinX || Local.Y < MinY || Local.X > MaxX || Local.Y > MaxY) return false;
            const int32 X = FMath::FloorToInt(Local.X), Y = FMath::FloorToInt(Local.Y);
            const float FX = static_cast<float>(Local.X - X), FY = static_cast<float>(Local.Y - Y);
            FLandscapeEditDataInterface Edit(Info, FGuid());
            uint16 VA = 0, VB = 0, VC = 0, VD = 0;
            const bool BA = ReadVertex(Info, Edit, X, Y, FGuid(), VA), BB = ReadVertex(Info, Edit, X + 1, Y, FGuid(), VB), BC = ReadVertex(Info, Edit, X, Y + 1, FGuid(), VC), BD = ReadVertex(Info, Edit, X + 1, Y + 1, FGuid(), VD);
            const uint16* A = BA ? &VA : nullptr; const uint16* B = BB ? &VB : nullptr; const uint16* C = BC ? &VC : nullptr; const uint16* D = BD ? &VD : nullptr;
            if (!A && !B && !C && !D) return false;
            const float H0 = A ? LandscapeDataAccess::GetLocalHeight(*A) : (B ? LandscapeDataAccess::GetLocalHeight(*B) : (C ? LandscapeDataAccess::GetLocalHeight(*C) : LandscapeDataAccess::GetLocalHeight(*D)));
            const float H1 = B ? LandscapeDataAccess::GetLocalHeight(*B) : H0;
            const float H2 = C ? LandscapeDataAccess::GetLocalHeight(*C) : H0;
            const float H3 = D ? LandscapeDataAccess::GetLocalHeight(*D) : (B ? H1 : H2);
            const float Value = FMath::Lerp(FMath::Lerp(H0, H1, FX), FMath::Lerp(H2, H3, FX), FY);
            Height = static_cast<float>(LandscapeTransform.TransformPosition(FVector(Local.X, Local.Y, Value)).Z);
            return true;
        }
#endif
    }

    Layout::FPath ReadSpline(USplineComponent* Spline, const FTransform& SourceTransform, float SampleStep)
    {
        Layout::FPath Result;
        if (!Spline || Spline->GetNumberOfSplinePoints() < 2) return Result;
        const int32 Points = Spline->GetNumberOfSplinePoints();
        const int32 Segments = Spline->GetNumberOfSplineSegments();
        if (Spline->GetSplineLength() <= 0.0f) Spline->UpdateSpline();
        const float Step = SafeSampleStep(SampleStep);
        Result.bClosed = Spline->IsClosedLoop() && Segments == Points;
        for (int32 Segment = 0; Segment < Segments; ++Segment)
        {
            const float Start = Spline->GetDistanceAlongSplineAtSplinePoint(Segment);
            const float End = Spline->GetDistanceAlongSplineAtSplinePoint(Segment + 1);
            if (Segment == 0) AppendPoint(Result, Spline->GetLocationAtSplinePoint(0, ESplineCoordinateSpace::World), SourceTransform);
            if (!FMath::IsFinite(Start) || !FMath::IsFinite(End) || End < Start) continue;
            const int32 Parts = FMath::Clamp(FMath::CeilToInt((End - Start) / Step), 1, 2048);
            for (int32 Part = 1; Part <= Parts; ++Part)
            {
                const float Distance = FMath::Lerp(Start, End, static_cast<float>(Part) / static_cast<float>(Parts));
                if (Part == Parts && Segment + 1 < Points)
                {
                    AppendPoint(Result, Spline->GetLocationAtSplinePoint(Segment + 1, ESplineCoordinateSpace::World), SourceTransform);
                }
                else AppendPoint(Result, Spline->GetLocationAtDistanceAlongSpline(Distance, ESplineCoordinateSpace::World), SourceTransform);
            }
        }
        if (Result.bClosed && Result.Points.size() > 1 && Layout::Distance2D(Result.Points.front(), Result.Points.back()) < 0.1f) Result.Points.pop_back();
        return Result;
    }

    Layout::FPath ReadPolyline(const UPCGPolyLineData* Polyline, const FTransform& SourceTransform, float SampleStep)
    {
        Layout::FPath Result;
        if (!Polyline || Polyline->GetNumSegments() < 1) return Result;
        const float Step = SafeSampleStep(SampleStep);
        Result.bClosed = Polyline->IsClosed();
        for (int32 Segment = 0; Segment < Polyline->GetNumSegments(); ++Segment)
        {
            const double Length = Polyline->GetSegmentLength(Segment);
            if (!FMath::IsFinite(Length) || Length < 0.0) continue;
            const int32 Parts = FMath::Clamp(FMath::CeilToInt(Length / Step), 1, 2048);
            if (Segment == 0) AppendPoint(Result, Polyline->GetLocationAtDistance(Segment, 0.0, true), SourceTransform);
            for (int32 Part = 1; Part <= Parts; ++Part)
            {
                AppendPoint(Result, Polyline->GetLocationAtDistance(Segment, Length * static_cast<double>(Part) / static_cast<double>(Parts), true), SourceTransform);
            }
        }
        if (Result.bClosed && Result.Points.size() > 1 && Layout::Distance2D(Result.Points.front(), Result.Points.back()) < 0.1f) Result.Points.pop_back();
        return Result;
    }

    bool SampleLandscapeHeight(const TArray<TWeakObjectPtr<ALandscapeProxy>>& Landscapes, const FVector& World, float& Height)
    {
        if (!IsFinite(World)) return false;
        for (const TWeakObjectPtr<ALandscapeProxy>& Weak : Landscapes)
        {
            if (const ALandscapeProxy* Proxy = Weak.Get())
            {
#if WITH_EDITOR
                if (Proxy->GetWorld() && Proxy->GetWorld()->WorldType == EWorldType::Editor && SampleEditorHeight(Proxy, World, Height)) return true;
#endif
                const TOptional<float> Value = Proxy->GetHeightAtLocation(World);
                if (Value.IsSet()) { Height = Value.GetValue(); return true; }
            }
        }
        return false;
    }

    bool SampleLayoutHeight(const TArray<TWeakObjectPtr<ALandscapeProxy>>& Landscapes, const FTransform& SourceTransform, float X, float Y, float& Height)
    {
        const FVector World = SourceTransform.TransformPosition(FVector(X, Y, 0.0));
        float WorldZ = 0.0f;
        if (!SampleLandscapeHeight(Landscapes, World, WorldZ)) return false;
        Height = static_cast<float>(SourceTransform.InverseTransformPosition(FVector(World.X, World.Y, WorldZ)).Z);
        return FMath::IsFinite(Height);
    }

    void FindLandscapes(UWorld* World, TArray<TWeakObjectPtr<ALandscapeProxy>>& OutLandscapes)
    {
        if (!World) return;
        for (TActorIterator<ALandscapeProxy> It(World); It; ++It)
        {
            if (ALandscapeProxy* Proxy = *It) OutLandscapes.Add(Proxy);
        }
    }

#if WITH_EDITOR
    namespace
    {
        struct FDeformationBounds
        {
            float MinX = FLT_MAX, MinY = FLT_MAX, MaxX = -FLT_MAX, MaxY = -FLT_MAX;
            bool bValid = false;
            void Add(const Layout::FVector3& P, float Padding)
            {
                if (!FMath::IsFinite(P.X) || !FMath::IsFinite(P.Y)) return;
                MinX = FMath::Min(MinX, P.X - Padding); MinY = FMath::Min(MinY, P.Y - Padding);
                MaxX = FMath::Max(MaxX, P.X + Padding); MaxY = FMath::Max(MaxY, P.Y + Padding);
                bValid = true;
            }
        };

        bool HasComponent(ULandscapeInfo* Info, int32 X, int32 Y)
        {
            return ComponentAtVertex(Info, X, Y) != nullptr;
        }

        FDeformationBounds GetBounds(const Layout::FSettings& S, const std::vector<Layout::FItem>& Items)
        {
            FDeformationBounds Result;
            const bool bFlatten = S.DeformationMode == Layout::EDeformationMode::FlattenSettlement;
            const bool bRoads = S.DeformationMode == Layout::EDeformationMode::Roads || S.DeformationMode == Layout::EDeformationMode::RoadsAndStream || S.DeformationMode == Layout::EDeformationMode::RoadsPadsAndStream;
            const bool bPads = S.DeformationMode == Layout::EDeformationMode::BuildingPads || S.DeformationMode == Layout::EDeformationMode::RoadsPadsAndStream;
            const bool bStream = S.DeformationMode == Layout::EDeformationMode::StreamOnly || S.DeformationMode == Layout::EDeformationMode::RoadsAndStream || S.DeformationMode == Layout::EDeformationMode::RoadsPadsAndStream;
            if (bFlatten)
            {
                const float Y = Layout::IsWaltLarge(S.Format) ? S.Radius * Layout::WaltAspect : S.Radius;
                Result.Add({-S.Radius, -Y, 0.0f}, S.DeformationBlendWidth); Result.Add({S.Radius, Y, 0.0f}, S.DeformationBlendWidth);
            }
            if (bStream && Layout::HasStream(S)) for (const Layout::FVector3& P : S.Stream.Points) Result.Add(P, S.StreamWidth * 0.5f + S.DeformationBlendWidth);
            for (const Layout::FItem& Item : Items)
            {
                if (bRoads && Item.Role == Layout::ERole::Road)
                {
                    Layout::FVector3 A, B;
                    if (Layout::ItemSegment(Item, A, B))
                    {
                        const float Padding = (Item.Scale.Y > Item.Scale.X * 1.25f ? Item.Scale.X : Item.Scale.Y) * 50.0f + S.DeformationBlendWidth;
                        Result.Add(A, Padding); Result.Add(B, Padding);
                    }
                }
                if (bPads && Layout::IsPrimaryHouse(Item.Role) && Item.HouseIndex >= 0)
                {
                    const float Padding = std::max(Item.Scale.X, Item.Scale.Y) * (Item.Role == Layout::ERole::House ? 200.0f : 50.0f) + S.BuildingPadRadius + S.DeformationBlendWidth;
                    Result.Add(Item.HouseAnchor, Padding);
                }
            }
            return Result;
        }
    }

    bool ApplyDeformation(ALandscape* Landscape, FGuid& LayerGuid, const FName& LayerName, const Layout::FSettings& Settings, const std::vector<Layout::FItem>& Items, const FTransform& SourceTransform, UObject* Owner, FString& Error)
    {
        if (!Landscape || !Landscape->GetWorld() || Landscape->GetWorld()->WorldType != EWorldType::Editor) { Error = TEXT("Landscape deformation is editor-only; assign a Landscape in the editor world."); return false; }
        ULandscapeInfo* Info = Landscape->GetLandscapeInfo();
        if (!Info || Info->ComponentSizeQuads <= 0) { Error = TEXT("Landscape components are not loaded or registered."); return false; }
        ULandscapeEditLayerBase* Layer = LayerGuid.IsValid() ? Landscape->GetEditLayer(LayerGuid) : nullptr;
        if (Layer && Layer->GetName() != LayerName) Layer = nullptr; // A duplicated actor must not reuse another actor's edit layer.
        if (!Layer) Layer = Landscape->GetEditLayer(LayerName);
        if (Layer && Layer->IsLocked()) { Error = TEXT("The village Landscape edit layer is locked; unlock it before applying or clearing deformation."); return false; }
        if (Settings.DeformationMode == Layout::EDeformationMode::None)
        {
            if (!Layer) return true;
            FScopedTransaction Transaction(NSLOCTEXT("MedievalVillage", "ClearLandscape", "Clear Medieval Village Landscape deformation"));
            Landscape->Modify();
            if (Owner) Owner->Modify();
            LayerGuid = Layer->GetGuid();
            Landscape->ClearEditLayer(Layer->GetGuid(), nullptr, ELandscapeToolTargetTypeFlags::Heightmap);
            Landscape->RequestLayersContentUpdateForceAll(ELandscapeLayerUpdateMode::Update_Heightmap_All, true);
            if (FApp::CanEverRender()) Landscape->ForceUpdateLayersContent();
            return true;
        }
        if (Layer && !Layer->IsA<ULandscapeEditLayer>()) { Error = TEXT("The village edit layer exists but is not a standard persistent Landscape layer."); return false; }
        const FDeformationBounds LocalBounds = GetBounds(Settings, Items);
        if (!LocalBounds.bValid) { Error = TEXT("No roads, stream or building pads are available for the selected deformation mode."); return false; }
        const FTransform LandscapeTransform = Landscape->LandscapeActorToWorld();
        const FTransform ToLandscape = SourceTransform * LandscapeTransform.Inverse();
        float MinX = FLT_MAX, MinY = FLT_MAX, MaxX = -FLT_MAX, MaxY = -FLT_MAX;
        for (int X = 0; X < 2; ++X) for (int Y = 0; Y < 2; ++Y)
        {
            const FVector P = ToLandscape.TransformPosition(FVector(X ? LocalBounds.MaxX : LocalBounds.MinX, Y ? LocalBounds.MaxY : LocalBounds.MinY, 0.0));
            MinX = FMath::Min(MinX, static_cast<float>(P.X)); MinY = FMath::Min(MinY, static_cast<float>(P.Y));
            MaxX = FMath::Max(MaxX, static_cast<float>(P.X)); MaxY = FMath::Max(MaxY, static_cast<float>(P.Y));
        }
        int32 ExtentMinX, ExtentMinY, ExtentMaxX, ExtentMaxY;
        if (!Info->GetLandscapeExtent(ExtentMinX, ExtentMinY, ExtentMaxX, ExtentMaxY)) { Error = TEXT("No loaded Landscape extent is available."); return false; }
        const int32 X0 = FMath::Clamp(FMath::FloorToInt(MinX), ExtentMinX, ExtentMaxX);
        const int32 Y0 = FMath::Clamp(FMath::FloorToInt(MinY), ExtentMinY, ExtentMaxY);
        const int32 X1 = FMath::Clamp(FMath::CeilToInt(MaxX), ExtentMinX, ExtentMaxX);
        const int32 Y1 = FMath::Clamp(FMath::CeilToInt(MaxY), ExtentMinY, ExtentMaxY);
        if (X1 < X0 || Y1 < Y0 || MaxX < ExtentMinX || MaxY < ExtentMinY || MinX > ExtentMaxX || MinY > ExtentMaxY) { Error = TEXT("The deformation region does not intersect loaded Landscape components."); return false; }
        const int64 Width = static_cast<int64>(X1) - X0 + 1, Height = static_cast<int64>(Y1) - Y0 + 1;
        if (Width * Height > 4000000) { Error = TEXT("Deformation region is too large (4 million vertices); reduce the radius or spline extent."); return false; }
        TSet<ULandscapeComponent*> Components;
        if (!FLandscapeEditDataInterface(Info, FGuid()).GetComponentsInRegion(X0, Y0, X1, Y1, &Components) || Components.Num() == 0) { Error = TEXT("The deformation region contains no editable Landscape components; unlock and load them first."); return false; }
        const bool bExisting = Layer != nullptr;
        FScopedTransaction Transaction(NSLOCTEXT("MedievalVillage", "ApplyLandscape", "Apply Medieval Village Landscape deformation"));
        Landscape->Modify();
        if (Owner) Owner->Modify();
        if (!Layer)
        {
            const int32 Index = Landscape->CreateLayer(LayerName);
            if (Index == INDEX_NONE) { Transaction.Cancel(); Error = TEXT("Could not create a dedicated Landscape edit layer (layer limit may be reached)."); return false; }
            Layer = Landscape->GetEditLayer(Index);
        }
        if (!Layer || !Layer->GetGuid().IsValid()) { Transaction.Cancel(); Error = TEXT("Could not resolve the dedicated Landscape edit layer."); return false; }
        const FGuid Guid = Layer->GetGuid();
        const int32 LayerIndex = Landscape->GetLayerIndex(Guid);
        const int32 LayerCount = Landscape->GetEditLayersConst().Num();
        TBitArray<> Active;
        Active.SetNum(LayerCount, false);
        for (int32 Index = 0; Index < LayerCount; ++Index)
        {
            const ULandscapeEditLayerBase* Other = Landscape->GetEditLayerConst(Index);
            Active[Index] = Other && Index != LayerIndex && Other->IsVisible();
        }
        TArray<uint16> Baseline;
        Baseline.Init(static_cast<uint16>(LandscapeDataAccess::MidValue), static_cast<int32>(Width * Height));
        FLandscapeEditLayerRenderHeightParams Render;
        Render.Bounds = FIntRect(X0, Y0, X1 + 1, Y1 + 1);
        Render.ActiveEditLayers = Active;
        Render.CpuResult = Baseline;
        Render.bRenderBrushes = true;
        ULandscapeSubsystem* Subsystem = Landscape->GetWorld()->GetSubsystem<ULandscapeSubsystem>();
        bool bRendered = false;
        if (bExisting && FApp::CanEverRender() && Info->AreAllComponentsRegistered() && Info->SupportsLandscapeEditing() && Subsystem && Subsystem->GetTextureStreamingManager())
        {
            Landscape->ForceUpdateLayersContent(); // Initializes layer rendering before the selective-render API asserts it is ready.
            bRendered = Landscape->SelectiveRenderEditLayersHeightmaps(Render);
        }
        TMap<FIntPoint, uint16> FinalValues, OwnValues;
        FLandscapeEditDataInterface Final(Info, FGuid()), Own(Info, Guid);
        if (!bRendered)
        {
            for (ULandscapeComponent* Component : Components)
            {
                if (!Component) continue;
                int32 CX0, CY0, CX1, CY1;
                Component->GetComponentExtent(CX0, CY0, CX1, CY1);
                CX0 = FMath::Max(CX0, X0); CY0 = FMath::Max(CY0, Y0); CX1 = FMath::Min(CX1, X1); CY1 = FMath::Min(CY1, Y1);
                if (CX1 < CX0 || CY1 < CY0) continue;
                if (Component->GetHeightmap()) Final.GetHeightDataFast(CX0, CY0, CX1, CY1, FinalValues);
                if (bExisting && Component->GetLayerData(Guid) && Component->GetHeightmap(Guid)) Own.GetHeightDataFast(CX0, CY0, CX1, CY1, OwnValues);
            }
        }
        const auto BaselineAt = [&](int32 X, int32 Y, uint16& Value) -> bool
        {
            if (X < X0 || Y < Y0 || X > X1 || Y > Y1 || !HasComponent(Info, X, Y)) return false;
            if (bRendered) { Value = Baseline[static_cast<int32>((Y - Y0) * Width + X - X0)]; return true; }
            const uint16* FinalValue = FinalValues.Find(FIntPoint(X, Y));
            uint16 DirectFinal = 0;
            if (!FinalValue) { if (!ReadVertex(Info, Final, X, Y, FGuid(), DirectFinal)) return false; FinalValue = &DirectFinal; }
            const uint16* OwnValue = OwnValues.Find(FIntPoint(X, Y));
            uint16 DirectOwn = 0;
            if (!OwnValue && bExisting && ReadVertex(Info, Own, X, Y, Guid, DirectOwn)) OwnValue = &DirectOwn;
            const int32 OwnDelta = OwnValue ? static_cast<int32>(*OwnValue) - static_cast<int32>(LandscapeDataAccess::MidValue) : 0;
            Value = static_cast<uint16>(FMath::Clamp(static_cast<int32>(*FinalValue) - OwnDelta, 0, static_cast<int32>(LandscapeDataAccess::MaxValue)));
            return true;
        };
        const auto SampleGrid = [&](float X, float Y) -> float
        {
            const FVector LandscapeP = ToLandscape.TransformPosition(FVector(X, Y, 0.0));
            const int32 IX = FMath::FloorToInt(LandscapeP.X), IY = FMath::FloorToInt(LandscapeP.Y);
            const float FX = static_cast<float>(LandscapeP.X - IX), FY = static_cast<float>(LandscapeP.Y - IY);
            uint16 A = 0, B = 0, C = 0, D = 0;
            const bool BA = BaselineAt(IX, IY, A), BB = BaselineAt(IX + 1, IY, B), BC = BaselineAt(IX, IY + 1, C), BD = BaselineAt(IX + 1, IY + 1, D);
            if (!BA && !BB && !BC && !BD) return 0.0f;
            const float H0 = BA ? LandscapeDataAccess::GetLocalHeight(A) : (BB ? LandscapeDataAccess::GetLocalHeight(B) : (BC ? LandscapeDataAccess::GetLocalHeight(C) : LandscapeDataAccess::GetLocalHeight(D)));
            const float H1 = BB ? LandscapeDataAccess::GetLocalHeight(B) : H0;
            const float H2 = BC ? LandscapeDataAccess::GetLocalHeight(C) : H0;
            const float H3 = BD ? LandscapeDataAccess::GetLocalHeight(D) : (BB ? H1 : H2);
            const float H = FMath::Lerp(FMath::Lerp(H0, H1, FX), FMath::Lerp(H2, H3, FX), FY);
            return static_cast<float>(SourceTransform.InverseTransformPosition(LandscapeTransform.TransformPosition(FVector(LandscapeP.X, LandscapeP.Y, H))).Z);
        };
        if (Settings.DeformationMode == Layout::EDeformationMode::FlattenSettlement)
        {
            const FVector Origin = ToLandscape.TransformPosition(FVector::ZeroVector);
            const int32 OX = FMath::FloorToInt(Origin.X), OY = FMath::FloorToInt(Origin.Y);
            uint16 A = 0, B = 0, C = 0, D = 0;
            if (!BaselineAt(OX, OY, A) && !BaselineAt(OX + 1, OY, B) && !BaselineAt(OX, OY + 1, C) && !BaselineAt(OX + 1, OY + 1, D))
            {
                Transaction.Cancel(); Error = TEXT("Flatten settlement requires Landscape data beneath the actor origin; move the actor or assign a Landscape."); return false;
            }
        }
        const float OriginHeight = SampleGrid(0.0f, 0.0f);
        const Layout::FTerrainIndex Index(Settings, Items);
        TArray<uint16> Deltas;
        Deltas.Init(static_cast<uint16>(LandscapeDataAccess::MidValue), static_cast<int32>(Width * Height));
        int32 Changed = 0;
        for (int32 Y = Y0; Y <= Y1; ++Y) for (int32 X = X0; X <= X1; ++X)
        {
            uint16 Base = 0;
            if (!BaselineAt(X, Y, Base)) continue;
            const FVector World = LandscapeTransform.TransformPosition(FVector(X, Y, LandscapeDataAccess::GetLocalHeight(Base)));
            const FVector Local = SourceTransform.InverseTransformPosition(World);
            const Layout::FVector3 P = ToLayout(Local);
            const Layout::FTerrainInfluence Influence = Layout::EvaluateTerrain(Settings, Items, P, SampleGrid, OriginHeight, &Index);
            if (Influence.Weight <= 0.0001f) continue;
            const float Delta = (Influence.Target - static_cast<float>(Local.Z)) * Influence.Weight;
            const float LandscapeDelta = static_cast<float>(LandscapeTransform.InverseTransformVector(SourceTransform.TransformVector(FVector(0.0, 0.0, Delta))).Z);
            const uint16 Encoded = LandscapeDataAccess::GetTexHeight(LandscapeDelta);
            const int32 Offset = static_cast<int32>((Y - Y0) * Width + X - X0);
            Deltas[Offset] = Encoded;
            if (Encoded != static_cast<uint16>(LandscapeDataAccess::MidValue)) ++Changed;
        }
        if (Changed == 0 && !bExisting) { Transaction.Cancel(); Error = TEXT("No Landscape vertices were affected; no changes were applied."); return false; }
        if (bExisting) Landscape->ClearEditLayer(Guid, nullptr, ELandscapeToolTargetTypeFlags::Heightmap);
        FLandscapeEditDataInterface Edit(Info, Guid);
        Edit.SetHeightData(X0, Y0, X1, Y1, Deltas.GetData(), 0, false);
        Edit.Flush();
        LayerGuid = Guid;
        Landscape->RequestLayersContentUpdateForceAll(ELandscapeLayerUpdateMode::Update_Heightmap_All, true);
        if (FApp::CanEverRender()) Landscape->ForceUpdateLayersContent();
        return true;
    }
#endif
}
