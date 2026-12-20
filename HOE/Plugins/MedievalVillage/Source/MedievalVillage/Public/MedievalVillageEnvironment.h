#pragma once

#include <utility>
// Included by MedievalVillageLayout.h after the format generators. Engine independent.
#include <algorithm>
#include <limits>
#include <map>

namespace MedievalVillage::Layout
{
    inline float Distance2D(const FVector3& A, const FVector3& B)
    {
        return std::sqrt((A.X - B.X) * (A.X - B.X) + (A.Y - B.Y) * (A.Y - B.Y));
    }

    inline FVector3 Subtract(const FVector3& A, const FVector3& B)
    {
        return {A.X - B.X, A.Y - B.Y, A.Z - B.Z};
    }

    inline FVector3 Lerp(const FVector3& A, const FVector3& B, float T)
    {
        return {A.X + (B.X - A.X) * T, A.Y + (B.Y - A.Y) * T, A.Z + (B.Z - A.Z) * T};
    }

    inline float SmoothStep(float A, float B, float Value)
    {
        if (B <= A) return Value <= A ? 1.0f : 0.0f;
        const float T = ClampFloat((Value - A) / (B - A), 0.0f, 1.0f);
        return 1.0f - T * T * (3.0f - 2.0f * T);
    }

    struct FClosest
    {
        float Distance = std::numeric_limits<float>::max();
        FVector3 Point;
        FVector3 Direction{1.0f, 0.0f, 0.0f};
        float T = 0.0f;
        int Segment = -1;
    };

    inline FClosest ClosestSegment(const FVector3& P, const FVector3& A, const FVector3& B)
    {
        const float DX = B.X - A.X, DY = B.Y - A.Y;
        const float Length2 = DX * DX + DY * DY;
        const float T = Length2 > 0.0001f ? ClampFloat(((P.X - A.X) * DX + (P.Y - A.Y) * DY) / Length2, 0.0f, 1.0f) : 0.0f;
        const FVector3 Point = Lerp(A, B, T);
        const float Length = std::sqrt(Length2);
        return {Distance2D(P, Point), Point, Length > 0.001f ? FVector3{DX / Length, DY / Length, 0.0f} : FVector3{1.0f, 0.0f, 0.0f}, T, 0};
    }

    inline FClosest ClosestPath(const FVector3& P, const FPath& Path)
    {
        FClosest Result;
        if (Path.Points.size() < 2) return Result;
        const std::size_t Count = Path.bClosed ? Path.Points.size() : Path.Points.size() - 1;
        for (std::size_t Index = 0; Index < Count; ++Index)
        {
            FClosest Candidate = ClosestSegment(P, Path.Points[Index], Path.Points[(Index + 1) % Path.Points.size()]);
            if (Candidate.Distance < Result.Distance)
            {
                Candidate.Segment = static_cast<int>(Index);
                Result = Candidate;
            }
        }
        return Result;
    }

    inline bool ValidPath(const FPath& Path)
    {
        if (Path.Points.size() < 2) return false;
        for (const FVector3& P : Path.Points) if (!std::isfinite(P.X) || !std::isfinite(P.Y) || !std::isfinite(P.Z)) return false;
        return true;
    }

    inline bool HasStreets(const FSettings& S)
    {
        if ((!S.bUseStreetSplines && !S.bUseStreetSpline2 && !S.bUseStreetSpline3) || !S.bRoads) return false;
        for (const FPath& Path : S.Streets) if (ValidPath(Path)) return true;
        return false;
    }

    inline bool HasStream(const FSettings& S)
    {
        return S.bUseStreamSpline && S.bWater && ValidPath(S.Stream);
    }

    inline FClosest ClosestStreet(const FSettings& S, const FVector3& P)
    {
        FClosest Result;
        if (!HasStreets(S)) return Result;
        for (const FPath& Path : S.Streets)
        {
            const FClosest Candidate = ClosestPath(P, Path);
            if (Candidate.Distance < Result.Distance) Result = Candidate;
        }
        return Result;
    }

    inline bool IsPrimaryHouse(ERole Role)
    {
        return Role == ERole::House || Role == ERole::Wall;
    }

    inline bool IsTreeRoot(ERole Role)
    {
        return Role == ERole::Tree || Role == ERole::Trunk;
    }

    inline bool IsTreePart(ERole Role)
    {
        return Role == ERole::Tree || Role == ERole::Trunk || Role == ERole::Canopy || Role == ERole::Mushroom;
    }

    inline FVector3 RotateItemLocal(const FVector3& P, float Pitch, float Yaw, float Roll)
    {
        const float PR = Pitch * Pi / 360.0f, YR = Yaw * Pi / 360.0f, RR = Roll * Pi / 360.0f;
        const float SP = std::sin(PR), CP = std::cos(PR), SY = std::sin(YR), CY = std::cos(YR), SR = std::sin(RR), CR = std::cos(RR);
        // Unreal FRotator quaternion order: positive pitch raises +X, positive roll lowers +Y.
        const float QX = CR * SP * SY - SR * CP * CY, QY = -CR * SP * CY - SR * CP * SY, QZ = CR * CP * SY - SR * SP * CY, QW = CR * CP * CY + SR * SP * SY;
        const FVector3 Cross{QY * P.Z - QZ * P.Y, QZ * P.X - QX * P.Z, QX * P.Y - QY * P.X};
        const FVector3 Twice{QY * Cross.Z - QZ * Cross.Y, QZ * Cross.X - QX * Cross.Z, QX * Cross.Y - QY * Cross.X};
        return {P.X + 2.0f * (QW * Cross.X + Twice.X), P.Y + 2.0f * (QW * Cross.Y + Twice.Y), P.Z + 2.0f * (QW * Cross.Z + Twice.Z)};
    }

    inline bool ItemSegment(const FItem& Item, FVector3& A, FVector3& B)
    {
        if (Item.bHasSegment)
        {
            A = Item.SegmentA; B = Item.SegmentB;
            return Distance2D(A, B) >= 0.01f;
        }
        const bool bLinearRole = Item.Role == ERole::Road || Item.Role == ERole::Platform || Item.Role == ERole::Rail || Item.Role == ERole::CanalBank || Item.Role == ERole::Water || Item.Role == ERole::Bridge;
        const bool bY = Item.Role != ERole::CityWall && !Item.bSplineGenerated && Item.Scale.Y > Item.Scale.X * 1.25f;
        const float Length = (bY ? Item.Scale.Y : Item.Scale.X) * 100.0f;
        const float Width = (bY ? Item.Scale.X : Item.Scale.Y) * 100.0f;
        if (Length < 1.0f || (!bLinearRole && Item.Role != ERole::CityWall && Length < Width * 1.25f) || (Item.Role == ERole::Water && !Item.bSplineGenerated && Length < Width * 1.25f)) return false;
        const FVector3 D = Polar(std::cos(Item.Pitch * Pi / 180.0f) * Length * 0.5f, Item.Yaw + (bY ? 90.0f : 0.0f));
        const float Z = std::sin(Item.Pitch * Pi / 180.0f) * Length * 0.5f;
        A = {Item.Location.X - D.X, Item.Location.Y - D.Y, Item.Location.Z - Z};
        B = {Item.Location.X + D.X, Item.Location.Y + D.Y, Item.Location.Z + Z};
        return true;
    }

    inline float ItemWidth(const FItem& Item)
    {
        if (Item.bHasSegment) return Item.SegmentWidth;
        return (Item.Role != ERole::CityWall && !Item.bSplineGenerated && Item.Scale.Y > Item.Scale.X * 1.25f ? Item.Scale.X : Item.Scale.Y) * 100.0f;
    }

    inline float ItemHeight(const FItem& Item)
    {
        return Item.bHasSegment ? Item.SegmentHeight : Item.Scale.Z * 100.0f;
    }

    inline void SetSegment(FItem& Item, const FVector3& A, const FVector3& B, float Width, float Height)
    {
        Item.bHasSegment = true; Item.SegmentA = A; Item.SegmentB = B; Item.SegmentWidth = Width; Item.SegmentHeight = Height;
    }

    inline float DistanceToItem(const FVector3& P, const FItem& Item)
    {
        FVector3 A, B;
        if (ItemSegment(Item, A, B)) return std::max(0.0f, ClosestSegment(P, A, B).Distance - ItemWidth(Item) * 0.5f);
        const float DX = std::abs(P.X - Item.Location.X), DY = std::abs(P.Y - Item.Location.Y);
        if (Item.Role == ERole::Plaza || Item.Role == ERole::DistrictPlaza)
        {
            return std::max(0.0f, Distance2D(P, Item.Location) - std::max(Item.Scale.X, Item.Scale.Y) * 50.0f);
        }
        return std::sqrt(std::max(0.0f, DX - Item.Scale.X * 50.0f) * std::max(0.0f, DX - Item.Scale.X * 50.0f) +
            std::max(0.0f, DY - Item.Scale.Y * 50.0f) * std::max(0.0f, DY - Item.Scale.Y * 50.0f));
    }

    inline bool IsTreeObstacle(ERole Role)
    {
        return Role == ERole::Road || Role == ERole::Rail || Role == ERole::Water || Role == ERole::CanalBank ||
            Role == ERole::Plaza || Role == ERole::DistrictPlaza || Role == ERole::CityWall || Role == ERole::CityGate ||
            Role == ERole::CityTower || Role == ERole::Tower || Role == ERole::TowerWall || Role == ERole::Well || Role == ERole::WellBase ||
            Role == ERole::Landmark || Role == ERole::Chapel || Role == ERole::Industrial || Role == ERole::Civic ||
            Role == ERole::Station || Role == ERole::MarketStall || Role == ERole::Vein || Role == ERole::Crane || Role == ERole::FireRedoubt || Role == ERole::Spire;
    }

    inline bool PathBlocked(const FSettings& S, const FVector3& P, float Extra)
    {
        if (HasStreets(S) && ClosestStreet(S, P).Distance < S.StreetWidth * 0.5f + Extra) return true;
        return HasStream(S) && ClosestPath(P, S.Stream).Distance < S.StreamWidth * 0.5f + S.StreamBankWidth + Extra;
    }

    inline FClosest ClosestProceduralRoad(const std::vector<FItem>& Items, const FVector3& P)
    {
        FClosest Result;
        for (const FItem& Item : Items)
        {
            if (Item.Role != ERole::Road || Item.bSplineGenerated) continue;
            FVector3 A, B;
            if (!ItemSegment(Item, A, B)) continue;
            const FClosest Candidate = ClosestSegment(P, A, B);
            if (Candidate.Distance < Result.Distance) Result = Candidate;
        }
        return Result;
    }

    inline bool HistoricalBlocked(const FSettings& S, const std::vector<FItem>& Items, const FVector3& P, float Clearance)
    {
        if (!S.bHistoricalLayout) return false;
        for (const FItem& Item : Items)
        {
            if (Item.Role != ERole::Road && Item.Role != ERole::Plaza && Item.Role != ERole::DistrictPlaza && Item.Role != ERole::Landmark && Item.Role != ERole::Chapel && Item.Role != ERole::Civic && Item.Role != ERole::Station) continue;
            if (Item.bSplineGenerated) continue;
            if (DistanceToItem(P, Item) < Clearance) return true;
        }
        return false;
    }

    struct FRoadGeometry
    {
        FVector3 A, B;
        float Width = 0.0f;
        bool bSpline = false;
    };

    struct FRoadMatch
    {
        FClosest Closest;
        float Width = 0.0f;
        bool bSpline = false;
    };

    inline std::vector<FRoadGeometry> CollectRoads(const FSettings& S, const std::vector<FItem>& Items)
    {
        std::vector<FRoadGeometry> Roads;
        if (!S.bRoads) return Roads;
        for (const FItem& Item : Items)
        {
            if (Item.Role != ERole::Road || Item.bSplineGenerated) continue;
            FVector3 A, B;
            if (ItemSegment(Item, A, B)) Roads.push_back({A, B, ItemWidth(Item), false});
        }
        if (HasStreets(S)) for (const FPath& Path : S.Streets)
        {
            if (!ValidPath(Path)) continue;
            const std::size_t Count = Path.bClosed ? Path.Points.size() : Path.Points.size() - 1;
            for (std::size_t Index = 0; Index < Count; ++Index)
            {
                const FVector3& A = Path.Points[Index]; const FVector3& B = Path.Points[(Index + 1) % Path.Points.size()];
                if (Distance2D(A, B) > 1.0f) Roads.push_back({A, B, S.StreetWidth, true});
            }
        }
        return Roads;
    }

    inline bool PreferRoad(const FSettings& S, const FRoadGeometry& Road, const FVector3& P, int HouseIndex)
    {
        if (IsLargeCity(S) && IsPristanLarge(S.Format) && HouseIndex >= 0 && HouseIndex < HarborGridCount(S.HouseCount) && InHarborGrid(S.Radius, P))
            return std::abs(Road.B.X - Road.A.X) <= Distance2D(Road.A, Road.B) * 0.01f;
        if (S.Format == EFormat::CityConcentric || (IsLargeCity(S) && (IsWaltLarge(S.Format) || (IsPristanLarge(S.Format) && HouseIndex >= HarborGridCount(S.HouseCount)))))
        {
            const FVector3 Center = IsPristanLarge(S.Format) ? HarborCenter(S.Radius) : FVector3{};
            const FVector3 Mid = Lerp(Road.A, Road.B, 0.5f);
            const float RX = Mid.X - Center.X, RY = Mid.Y - Center.Y, Radius = std::sqrt(RX * RX + RY * RY);
            const float Length = Distance2D(Road.A, Road.B);
            if (Radius > 1.0f && Length > 1.0f) return std::abs((RX * (Road.B.X - Road.A.X) + RY * (Road.B.Y - Road.A.Y)) / (Radius * Length)) < 0.45f;
        }
        return false;
    }

    inline FRoadMatch ClosestRoad(const FSettings& S, const std::vector<FRoadGeometry>& Roads, const FVector3& P, int HouseIndex)
    {
        FRoadMatch Result, Preferred;
        for (const FRoadGeometry& Road : Roads)
        {
            const FClosest Candidate = ClosestSegment(P, Road.A, Road.B);
            if (Candidate.Distance < Result.Closest.Distance) Result = {Candidate, Road.Width, Road.bSpline};
            if (PreferRoad(S, Road, P, HouseIndex) && Candidate.Distance < Preferred.Closest.Distance) Preferred = {Candidate, Road.Width, Road.bSpline};
        }
        const float Reach = std::max(900.0f, std::min(S.Radius * 0.20f, 10000.0f));
        if (Preferred.Closest.Segment >= 0 && Preferred.Closest.Distance <= Reach) return Preferred;
        return Result;
    }

    inline bool RoadsBlocked(const std::vector<FRoadGeometry>& Roads, const FVector3& P, float Clearance)
    {
        for (const FRoadGeometry& Road : Roads)
        {
            if (Road.bSpline) continue; // Spline clearance is handled by PathBlocked, including streams.
            if (ClosestSegment(P, Road.A, Road.B).Distance < Road.Width * 0.5f + Clearance) return true;
        }
        return false;
    }

    inline bool HouseObstacle(ERole Role)
    {
        return Role == ERole::Plaza || Role == ERole::DistrictPlaza || Role == ERole::Landmark || Role == ERole::Chapel || Role == ERole::Civic || Role == ERole::Station || Role == ERole::CityWall || Role == ERole::CityGate || Role == ERole::CityTower || Role == ERole::Water || Role == ERole::CanalBank;
    }

    inline bool LayoutBlocked(const std::vector<FItem>& Obstacles, const FVector3& P, float Clearance)
    {
        for (const FItem& Item : Obstacles) if (DistanceToItem(P, Item) < Clearance) return true;
        return false;
    }

    inline bool DistrictPlacement(const FSettings& S)
    {
        return S.bRoads && S.bAlignHousesToStreets && S.Format != EFormat::VillageRing && (S.DistrictCount > 0 || IsTown(S.Format) || IsCity(S.Format));
    }

    inline float HouseFront(const FItem& Primary)
    {
        // Every primary house item (whole mesh, modular plate or fallback wall) stores its
        // footprint in scene units: Scale.X == Width / 100 * lot factor.
        return Primary.Scale.X * 100.0f;
    }

    inline float HouseSide(const FItem& Primary)
    {
        return Primary.Scale.Y * 100.0f;
    }

    // Signed separation on the separating axes of two yaw-rotated house footprints.
    // A negative value is the shallowest penetration; a nonnegative value is a separating gap.
    inline float HouseSeparation(const FItem& A, const FItem& B, FVector3* AxisFromA = nullptr)
    {
        const FVector3 D = Subtract(B.HouseAnchor, A.HouseAnchor);
        const FVector3 AU = Polar(1.0f, A.Yaw), AV{-AU.Y, AU.X, 0.0f};
        const FVector3 BU = Polar(1.0f, B.Yaw), BV{-BU.Y, BU.X, 0.0f};
        const float AX = HouseFront(A) * 0.5f, AY = HouseSide(A) * 0.5f;
        const float BX = HouseFront(B) * 0.5f, BY = HouseSide(B) * 0.5f;
        const auto Dot = [](const FVector3& X, const FVector3& Y) { return X.X * Y.X + X.Y * Y.Y; };
        float Separation = -std::numeric_limits<float>::max();
        FVector3 BestAxis = AU;
        for (const FVector3& Axis : {AU, AV, BU, BV})
        {
            const float ExtentA = AX * std::abs(Dot(AU, Axis)) + AY * std::abs(Dot(AV, Axis));
            const float ExtentB = BX * std::abs(Dot(BU, Axis)) + BY * std::abs(Dot(BV, Axis));
            const float Gap = std::abs(Dot(D, Axis)) - ExtentA - ExtentB;
            if (Gap > Separation) { Separation = Gap; BestAxis = Axis; }
        }
        if (AxisFromA)
        {
            const float Projection = Dot(D, BestAxis);
            const bool bReverse = std::abs(Projection) < 0.001f ? A.HouseIndex > B.HouseIndex : Projection < 0.0f;
            *AxisFromA = bReverse ? FVector3{-BestAxis.X, -BestAxis.Y, 0.0f} : BestAxis;
        }
        return Separation;
    }

    inline void RelocateHouses(const FSettings& S, std::vector<FItem>& Items)
    {
        const bool bDistricts = DistrictPlacement(S);
        if (!S.bAlignHousesToStreets && !HasStreets(S) && !HasStream(S) && !S.bHistoricalLayout) return;
        const std::vector<FRoadGeometry> Roads = CollectRoads(S, Items);
        // Bridge decks carry the carriageway over water and stay as off-limits to
        // houses as the street itself; water surfaces are a separate field so the
        // marsh carve-out (stilted houses standing in the swamp) can exempt them.
        std::vector<FRoadGeometry> Decks, Waters;
        for (const FItem& Item : Items)
        {
            FVector3 A, B;
            if (Item.Role == ERole::Bridge)
            {
                if (ItemSegment(Item, A, B)) Decks.push_back({A, B, ItemWidth(Item), false});
            }
            else if (Item.Role == ERole::Water)
            {
                if (ItemSegment(Item, A, B)) Waters.push_back({A, B, ItemWidth(Item), false});
                else Waters.push_back({Item.Location, Item.Location, std::max(Item.Scale.X, Item.Scale.Y) * 100.0f, false});
            }
            else if (Item.Role == ERole::Lake)
            {
                Waters.push_back({Item.Location, Item.Location, std::max(Item.Scale.X, Item.Scale.Y) * 100.0f, false});
            }
        }
        std::vector<FRoadGeometry> AllRoads = Roads;
        AllRoads.insert(AllRoads.end(), Decks.begin(), Decks.end());
        const auto SegmentPenetration = [&](const std::vector<FRoadGeometry>& Geoms, const FItem& House, FVector3* AwayFrom) -> float
        {
            float Worst = 0.0f;
            const auto Dot2 = [](const FVector3& X, const FVector3& Y) { return X.X * Y.X + X.Y * Y.Y; };
            for (const FRoadGeometry& Road : Geoms)
            {
                const FClosest Closest = ClosestSegment(House.HouseAnchor, Road.A, Road.B);
                const FVector3 ToRoad = Subtract(Closest.Point, House.HouseAnchor);
                const float Length = std::hypot(ToRoad.X, ToRoad.Y);
                if (Length < 0.001f)
                {
                    if (AwayFrom) *AwayFrom = FVector3{1.0f, 0.0f, 0.0f};
                    return Road.Width * 0.5f + std::max(HouseFront(House), HouseSide(House)) * 0.5f + 1.0f;
                }
                const FVector3 Unit{ToRoad.X / Length, ToRoad.Y / Length, 0.0f};
                const FVector3 U = Polar(1.0f, House.Yaw), V{-U.Y, U.X, 0.0f};
                const float Half = HouseFront(House) * 0.5f * std::abs(Dot2(Unit, U)) + HouseSide(House) * 0.5f * std::abs(Dot2(Unit, V));
                const float Penetration = Road.Width * 0.5f + Half - Closest.Distance;
                if (Penetration > Worst)
                {
                    Worst = Penetration;
                    if (AwayFrom) *AwayFrom = Unit;
                }
            }
            return Worst;
        };
        const auto WaterPenetration = [&](const FItem& House, FVector3* AwayFrom) -> float
        {
            return SegmentPenetration(Waters, House, AwayFrom);
        };
        // A candidate may not turn a dry house wet nor push a wet one deeper.
        const auto WaterWorse = [&](const FItem& From, const FVector3& To)
        {
            FItem Test = From;
            Test.HouseAnchor = To;
            const float New = WaterPenetration(Test, nullptr);
            if (New <= 0.01f) return false;
            return New + 0.01f >= WaterPenetration(From, nullptr);
        };
        std::vector<FItem> HistoricalItems, Obstacles;
        for (const FItem& Item : Items)
        {
            if (Item.Role == ERole::Road || Item.Role == ERole::Plaza || Item.Role == ERole::DistrictPlaza || Item.Role == ERole::Landmark || Item.Role == ERole::Chapel || Item.Role == ERole::Civic || Item.Role == ERole::Station) HistoricalItems.push_back(Item);
            // Marsh houses are on stilts: procedural water is traversable, while an
            // explicitly supplied stream is still protected by PathBlocked.
            if (HouseObstacle(Item.Role) && !(S.Format == EFormat::VillageMarsh && Item.Role == ERole::Water)) Obstacles.push_back(Item);
        }
        std::vector<std::size_t> Primaries, Stilts;
        std::map<int, std::vector<std::size_t>> Parts;
        for (std::size_t Index = 0; Index < Items.size(); ++Index)
        {
            const FItem& Item = Items[Index];
            if (IsPrimaryHouse(Item.Role) && Item.HouseIndex >= 0) Primaries.push_back(Index);
            if (Item.HouseIndex >= 0) Parts[Item.HouseIndex].push_back(Index);
            if (Item.Role == ERole::Stilt && Item.HouseIndex < 0 && S.Format == EFormat::VillageMarsh) Stilts.push_back(Index);
        }
        std::vector<FItem> Anchors;
        for (std::size_t Index : Primaries) Anchors.push_back(Items[Index]);
        const auto Blocked = [&](const FVector3& P, float Clearance)
        {
            if (PathBlocked(S, P, Clearance)) return true;
            if (S.bHistoricalLayout && HistoricalBlocked(S, HistoricalItems, P, Clearance)) return true;
            if (bDistricts && (RoadsBlocked(Roads, P, Clearance) || LayoutBlocked(Obstacles, P, Clearance))) return true;
            return false;
        };
        const auto Occupied = [&](std::size_t Current, const FItem& House, const FVector3& P, float Yaw)
        {
            FItem Candidate = House;
            Candidate.HouseAnchor = P; Candidate.Yaw = Yaw;
            const float Radius = std::hypot(HouseFront(House), HouseSide(House)) * 0.5f;
            // Future plots are already known. Snapping onto one would only push the
            // conflict forward through a grid, even if the current plot is clear.
            for (std::size_t Other = 0; Other < Anchors.size(); ++Other)
            {
                if (Other == Current) continue;
                const FItem& Neighbor = Anchors[Other];
                const float OtherRadius = std::hypot(HouseFront(Neighbor), HouseSide(Neighbor)) * 0.5f;
                const bool bGrid = IsLargeCity(S) && IsPristanLarge(S.Format) && House.HouseIndex < HarborGridCount(S.HouseCount) && Neighbor.HouseIndex < HarborGridCount(S.HouseCount);
                const float Gap = bGrid ? 100.0f : 25.0f;
                if (Distance2D(P, Neighbor.HouseAnchor) > Radius + OtherRadius + Gap) continue;
                if (HouseSeparation(Candidate, Neighbor) < Gap) return true;
            }
            return false;
        };
        const auto DistrictMatches = [&](const FItem& Primary, const FVector3& Pnt)
        {
            if (S.Format == EFormat::TownCrossingFerry && std::abs(Pnt.X) > S.Radius * 0.39f) return false;
            if (IsLargeCity(S) && IsPristanLarge(S.Format) && Primary.HouseIndex >= HarborGridCount(S.HouseCount))
            {
                const FVector3 C = HarborCenter(S.Radius);
                const float Radius = Distance2D(Pnt, C), Angle = Degrees(std::atan2(Pnt.Y - C.Y, Pnt.X - C.X));
                const float Margin = HarborMargin(S.Radius, Radius / S.Radius, 37.5f, S.StreetWidth);
                if (Angle < -105.0f + Margin || Angle > 105.0f - Margin) return false;
                for (int Boundary = 1; Boundary < HarborSectorCount; ++Boundary) if (std::abs(Angle - HarborEdges[Boundary]) < Margin) return false;
            }
            const int OriginalDistrict = DistrictFor(S, Primary.HouseAnchor);
            return !bDistricts || OriginalDistrict != Primary.District || DistrictFor(S, Pnt) == Primary.District;
        };
        const auto Move = [&](const FItem& Primary, const FVector3& Original, const FVector3& Target, float DeltaYaw)
        {
            const auto Found = Parts.find(Primary.HouseIndex);
            if (Found == Parts.end()) return;
            const int OriginalDistrict = DistrictFor(S, Original);
            for (std::size_t Index : Found->second)
            {
                FItem& Item = Items[Index];
                Item.Location = Add(Target, RotateLocal(Subtract(Item.Location, Original), DeltaYaw));
                Item.HouseAnchor = Target;
                Item.Yaw += DeltaYaw;
                if (Distance2D(Original, Target) > 0.01f && (OriginalDistrict == Primary.District || !bDistricts))
                {
                    Item.District = DistrictFor(S, Target);
                    Item.DistrictType = DistrictTypeFor(S, Item.District);
                }
            }
            if (Distance2D(Original, Target) > 0.01f || std::abs(DeltaYaw) > 0.01f) for (std::size_t Index : Stilts)
            {
                FItem& Item = Items[Index];
                if (Distance2D(Item.Location, Original) < std::max(HouseFront(Primary), HouseSide(Primary)) * 0.65f)
                {
                    Item.Location = Add(Target, RotateLocal(Subtract(Item.Location, Original), DeltaYaw));
                    Item.Yaw += DeltaYaw;
                }
            }
        };
        for (std::size_t P = 0; P < Primaries.size(); ++P)
        {
            const FItem Primary = Items[Primaries[P]];
            const FVector3 Original = Primary.HouseAnchor;
            const float Footprint = std::max(HouseFront(Primary), HouseSide(Primary));
            // The inscribed half keeps a wide block from reading the street
            // edge as an obstacle: only the narrow axis has to clear the path.
            const float Clearance = std::min(HouseFront(Primary), HouseSide(Primary)) * 0.5f + S.HousePathClearance;
            const bool bBlocked = Blocked(Original, Clearance);
            // Grid settlements already sit on their street lattice; re-snapping
            // a 2240 uu block to a frontage only twists it into its neighbours.
            // Ring and radial settlements lay their plots out around the
            // centre; re-snapping those to an avenue only drags a block off
            // its circle and into its neighbour.
            const bool bGridPlots = S.Format == EFormat::TownGrid || S.Format == EFormat::TownFort || S.Format == EFormat::TownMarket || S.Format == EFormat::TownIndustrial || S.Format == EFormat::TownGovernorate || S.Format == EFormat::CityGovernorateFactory || S.Format == EFormat::CityCrossingDyuker || S.Format == EFormat::TownLowlandsBoiling || S.Format == EFormat::TownSteppeRing || S.Format == EFormat::CityCapital || S.Format == EFormat::CityCapitalVertical || S.Format == EFormat::CityRadial || S.Format == EFormat::CityConcentric || S.Format == EFormat::TownBaronyCastle || S.Format == EFormat::TownKapishcheCamps || S.Format == EFormat::CityOkoCathedral || S.Format == EFormat::CityWaltConcentric || S.Format == EFormat::CityPristanFan || IsLargeCity(S);
            const FRoadMatch Road = ClosestRoad(S, Roads, Original, Primary.HouseIndex);
            const FClosest Stream = HasStream(S) ? ClosestPath(Original, S.Stream) : FClosest{};
            const float Reach = bDistricts ? std::max(900.0f, std::min(S.Radius * 0.20f, 10000.0f)) : S.StreetWidth * 0.5f + 1200.0f;
            const bool bUseRoad = !bGridPlots && S.bAlignHousesToStreets && (bDistricts || S.bHistoricalLayout || HasStreets(S)) && Road.Closest.Segment >= 0 && Road.Closest.Distance <= Reach;
            FVector3 Best = Original;
            float BestScore = std::numeric_limits<float>::max();
            float BestYaw = Primary.Yaw;
            if (bUseRoad)
            {
                const float Setback = Road.Width * 0.5f + HouseFront(Primary) * 0.5f + S.HousePathClearance + 5.0f;
                const FVector3 Normal{-Road.Closest.Direction.Y, Road.Closest.Direction.X, 0.0f};
                const float SideValue = (Original.X - Road.Closest.Point.X) * Normal.X + (Original.Y - Road.Closest.Point.Y) * Normal.Y;
                const FVector3 Facing = Polar(1.0f, Primary.Yaw);
                const float PreferredSide = std::abs(SideValue) > 1.0f ? (SideValue > 0.0f ? 1.0f : -1.0f) : (Facing.X * Normal.X + Facing.Y * Normal.Y > 0.0f ? -1.0f : 1.0f);
                const float Spacing = std::max(320.0f, HouseSide(Primary) + 70.0f);
                for (int Shift = 0; Shift <= 6; ++Shift)
                {
                    const float Along = static_cast<float>((Shift + 1) / 2) * Spacing * (Shift % 2 ? -1.0f : 1.0f);
                    for (int SideIndex = 0; SideIndex < 2; ++SideIndex)
                    {
                        const float Side = SideIndex == 0 ? PreferredSide : -PreferredSide;
                        FVector3 Candidate = Add(Road.Closest.Point, {Normal.X * Side * Setback + Road.Closest.Direction.X * Along, Normal.Y * Side * Setback + Road.Closest.Direction.Y * Along, 0.0f});
                        Candidate.Z = Original.Z;
                        const float Yaw = Degrees(std::atan2(-Normal.Y * Side, -Normal.X * Side));
                        if (Distance2D(Candidate, Original) > Reach + Spacing || !DistrictMatches(Primary, Candidate) || Blocked(Candidate, Clearance) || Occupied(P, Primary, Candidate, Yaw) || WaterWorse(Primary, Candidate)) continue;
                        const float Score = Distance2D(Candidate, Original) + static_cast<float>(SideIndex) * 20.0f + std::abs(Along) * 0.05f;
                        if (Score < BestScore)
                        {
                            Best = Candidate; BestScore = Score;
                            BestYaw = Yaw;
                        }
                    }
                    if (BestScore < std::numeric_limits<float>::max()) break;
                }
                const float RoadFacing = Degrees(std::atan2(Road.Closest.Point.Y - Original.Y, Road.Closest.Point.X - Original.X));
                if (BestScore < std::numeric_limits<float>::max() && !bBlocked && std::abs(Road.Closest.Distance - Setback) < 25.0f && !Occupied(P, Primary, Original, RoadFacing))
                {
                    Best = Original; BestYaw = RoadFacing;
                }
            }
            if (BestScore == std::numeric_limits<float>::max() && bBlocked && !bGridPlots)
            {
                const FClosest Closest = Stream.Distance < Road.Closest.Distance ? Stream : Road.Closest;
                {
                    const float BaseAngle = Degrees(std::atan2(Closest.Direction.Y, Closest.Direction.X));
                    for (int Ring = 1; Ring <= 12 && BestScore == std::numeric_limits<float>::max(); ++Ring)
                    {
                        const float Distance = Clearance + static_cast<float>(Ring) * std::max(120.0f, Footprint * 0.35f);
                        for (int AngleIndex = 0; AngleIndex < 16; ++AngleIndex)
                        {
                            const FVector3 Offset = Polar(Distance, BaseAngle + 90.0f + static_cast<float>(AngleIndex) * 22.5f);
                            const FVector3 Candidate{Original.X + Offset.X, Original.Y + Offset.Y, Original.Z};
                            if (!DistrictMatches(Primary, Candidate) || Blocked(Candidate, Clearance) || Occupied(P, Primary, Candidate, Primary.Yaw) || WaterWorse(Primary, Candidate)) continue;
                            const float Score = Distance2D(Candidate, Original);
                            if (Score < BestScore) { BestScore = Score; Best = Candidate; }
                        }
                    }
                    if (BestScore < std::numeric_limits<float>::max() && S.bAlignHousesToStreets)
                    {
                        const FRoadMatch NewRoad = ClosestRoad(S, Roads, Best, Primary.HouseIndex);
                        if (NewRoad.Closest.Segment >= 0 && NewRoad.Closest.Distance <= Reach) BestYaw = Degrees(std::atan2(NewRoad.Closest.Point.Y - Best.Y, NewRoad.Closest.Point.X - Best.X));
                    }
                }
            }
            if (BestScore < std::numeric_limits<float>::max())
            {
                Anchors[P].HouseAnchor = Best; Anchors[P].Yaw = BestYaw;
                Move(Primary, Original, Best, BestYaw - Primary.Yaw);
            }
            // Ferry shore plots already face their bank road; rotating them
            // toward a road endpoint would only twist footprints into neighbours.
            else if (bUseRoad && !bBlocked && S.Format != EFormat::TownCrossingFerry)
            {
                const float Facing = Degrees(std::atan2(Road.Closest.Point.Y - Original.Y, Road.Closest.Point.X - Original.X));
                if (Road.Closest.Distance > 1.0f)
                {
                    Anchors[P].Yaw = Facing;
                    Move(Primary, Original, Original, Facing - Primary.Yaw);
                }
            }
        }

        // Resolve physical overlaps after frontage placement. This also handles villages without
        // district roads and pairs created when later plots snap to an already occupied frontage.
        if (!S.bAlignHousesToStreets || Anchors.size() < 2) return;
        const float Gap = 15.0f;
        float MaxRadius = 0.0f;
        for (const FItem& House : Anchors) MaxRadius = std::max(MaxRadius, std::hypot(HouseFront(House), HouseSide(House)) * 0.5f);
        const float CellSize = std::max(600.0f, 2.0f * MaxRadius + Gap + 1.0f);
        const auto Cell = [CellSize](const FVector3& P) { return std::make_pair(static_cast<int>(std::floor(P.X / CellSize)), static_cast<int>(std::floor(P.Y / CellSize))); };
        std::map<std::pair<int, int>, std::vector<std::size_t>> Grid;
        const auto Insert = [&](std::size_t Index)
        {
            auto& Bucket = Grid[Cell(Anchors[Index].HouseAnchor)];
            Bucket.insert(std::lower_bound(Bucket.begin(), Bucket.end(), Index), Index);
        };
        for (std::size_t Index = 0; Index < Anchors.size(); ++Index) Insert(Index);
        const auto Nearby = [&](const FItem& House, std::size_t Current)
        {
            std::vector<std::size_t> Result;
            const auto Key = Cell(House.HouseAnchor);
            const float Radius = std::hypot(HouseFront(House), HouseSide(House)) * 0.5f;
            for (int X = -1; X <= 1; ++X) for (int Y = -1; Y <= 1; ++Y)
            {
                const auto Found = Grid.find({Key.first + X, Key.second + Y});
                if (Found == Grid.end()) continue;
                for (std::size_t Other : Found->second)
                {
                    if (Other == Current) continue;
                    const FItem& Neighbor = Anchors[Other];
                    const float DX = House.HouseAnchor.X - Neighbor.HouseAnchor.X, DY = House.HouseAnchor.Y - Neighbor.HouseAnchor.Y;
                    const float Reach = Radius + std::hypot(HouseFront(Neighbor), HouseSide(Neighbor)) * 0.5f + Gap;
                    if (DX * DX + DY * DY <= Reach * Reach) Result.push_back(Other);
                }
            }
            return Result;
        };
        const auto Conflict = [&](const FItem& House, std::size_t Current)
        {
            float Score = 0.0f;
            for (std::size_t Other : Nearby(House, Current))
            {
                const float Penetration = Gap - HouseSeparation(House, Anchors[Other]);
                if (Penetration > 0.0f) Score += Penetration * Penetration;
            }
            return Score;
        };
        const auto SeparationBlocked = [&](const FItem& House, const FVector3& P, bool bEscape = false)
        {
            const float Footprint = std::max(HouseFront(House), HouseSide(House));
            // A road-escape move only has to keep the footprint clear of the
            // street and obstacle edges: the standing placement keeps the full
            // path clearance, but a house already crossing a road must be able
            // to step into the residual gap of its own cell.
            const float Full = bEscape ? Footprint * 0.5f + std::min(25.0f, S.HousePathClearance) : Footprint * 0.5f + S.HousePathClearance;
            const float Physical = bEscape ? Footprint * 0.5f + 10.0f : Footprint * 0.5f + std::min(25.0f, S.HousePathClearance);
            if (PathBlocked(S, P, Full) || (S.bHistoricalLayout && HistoricalBlocked(S, HistoricalItems, P, Full))) return true;
            if (bDistricts && !Blocked(House.HouseAnchor, Full) && Blocked(P, Full)) return true;
            if (RoadsBlocked(Roads, P, Physical) || LayoutBlocked(Obstacles, P, Physical)) return true;
            if (S.Format == EFormat::VillageRiver && std::abs(P.X) > S.Radius * 0.94f) return true;
            if (S.Format == EFormat::TownCrossingFerry && Distance2D(P, {}) > S.Radius * 0.56f) return true;
            if (IsLargeCity(S) && IsPristanLarge(S.Format) && HarborGridCount(S.HouseCount) > 0)
            {
                const bool bGrid = House.HouseIndex < HarborGridCount(S.HouseCount);
                if (bGrid && !InHarborGrid(S.Radius, P)) return true;
                if (!bGrid && InHarborGrid(S.Radius, P, 0.018f)) return true;
            }
            return false;
        };
        const auto Place = [&](std::size_t Index, const FVector3& Target)
        {
            const FItem House = Anchors[Index];
            const auto OldKey = Cell(House.HouseAnchor), NewKey = Cell(Target);
            if (OldKey != NewKey)
            {
                auto& Old = Grid[OldKey];
                Old.erase(std::find(Old.begin(), Old.end(), Index));
            }
            Move(House, House.HouseAnchor, Target, 0.0f);
            Anchors[Index].HouseAnchor = Target;
            if (OldKey != NewKey) Insert(Index);
        };
        const auto ConflictWith = [&](const FItem& House, std::size_t Current, std::size_t OverrideIndex, const FItem& Override)
        {
            float Score = 0.0f;
            const float Radius = std::hypot(HouseFront(House), HouseSide(House)) * 0.5f;
            for (std::size_t Other = 0; Other < Anchors.size(); ++Other)
            {
                if (Other == Current) continue;
                const FItem& Neighbor = Other == OverrideIndex ? Override : Anchors[Other];
                const float DX = House.HouseAnchor.X - Neighbor.HouseAnchor.X, DY = House.HouseAnchor.Y - Neighbor.HouseAnchor.Y;
                const float Reach = Radius + std::hypot(HouseFront(Neighbor), HouseSide(Neighbor)) * 0.5f + Gap;
                if (DX * DX + DY * DY > Reach * Reach) continue;
                const float Penetration = Gap - HouseSeparation(House, Neighbor);
                if (Penetration > 0.0f) Score += Penetration * Penetration;
            }
            return Score;
        };
        const std::vector<FItem> Bases = Anchors;
        const float MaxMove = std::max(900.0f, std::min(S.Radius * 0.25f, 2500.0f));
        const bool bDense = Anchors.size() > 80 && S.Radius < 2500.0f;
        const int Passes = bDense ? 6 : 16;
        for (int Pass = 0; Pass < Passes; ++Pass)
        {
            bool bMoved = false;
            for (std::size_t Step = 0; Step < Anchors.size(); ++Step)
            {
                const std::size_t P = Pass % 2 ? Anchors.size() - 1 - Step : Step;
                const FItem House = Anchors[P];
                const float OriginalScore = Conflict(House, P);
                if (OriginalScore <= 0.0f) continue;
                std::vector<FVector3> Directions;
                const auto AddDirection = [&](const FVector3& D)
                {
                    const float Length = std::hypot(D.X, D.Y);
                    if (Length < 0.001f) return;
                    const FVector3 Unit{D.X / Length, D.Y / Length, 0.0f};
                    for (const FVector3& Existing : Directions) if (std::abs(Existing.X * Unit.X + Existing.Y * Unit.Y) > 0.9995f) return;
                    Directions.push_back(Unit); Directions.push_back({-Unit.X, -Unit.Y, 0.0f});
                };
                float MaxPenetration = 0.0f;
                std::vector<std::size_t> Contacts;
                for (std::size_t Other : Nearby(House, P))
                {
                    FVector3 Axis;
                    const float Penetration = Gap - HouseSeparation(House, Anchors[Other], &Axis);
                    if (Penetration > 0.0f) { MaxPenetration = std::max(MaxPenetration, Penetration); Contacts.push_back(Other); AddDirection(Axis); }
                }
                const FVector3 Front = Polar(1.0f, House.Yaw);
                AddDirection(Front); AddDirection({-Front.Y, Front.X, 0.0f});
                const int AngleStep = S.Format == EFormat::TownSteppeRing || S.Format == EFormat::VillageMarshPump ? 15 : 45;
                for (int Angle = 0; Angle < 180; Angle += AngleStep) AddDirection(Polar(1.0f, static_cast<float>(Angle)));
                if (S.Format == EFormat::TownSteppeRing)
                {
                    for (int Angle = 0; Angle < 180; Angle += 45) AddDirection(Polar(1.0f, static_cast<float>(Angle) + 22.5f));
                    for (int Angle = 0; Angle < 180; Angle += 15) AddDirection(Polar(1.0f, static_cast<float>(Angle) + 3.75f));
                    for (int Angle = 0; Angle < 180; Angle += 15) AddDirection(Polar(1.0f, static_cast<float>(Angle) - 3.75f));
                }
                const FRoadMatch Road = bDistricts ? ClosestRoad(S, Roads, House.HouseAnchor, House.HouseIndex) : FRoadMatch{};
                const float Setback = Road.Width * 0.5f + HouseFront(House) * 0.5f + S.HousePathClearance + 5.0f;
                if (Road.Closest.Segment >= 0)
                {
                    AddDirection(Road.Closest.Direction); AddDirection({-Road.Closest.Direction.Y, Road.Closest.Direction.X, 0.0f});
                    const FVector3 D = Road.Closest.Direction, N{-D.Y, D.X, 0.0f};
                    AddDirection({D.X + N.X, D.Y + N.Y, 0.0f}); AddDirection({D.X - N.X, D.Y - N.Y, 0.0f});
                }
                const float Half = std::max(20.0f, MaxPenetration * 0.5f);
                const float Full = std::max(30.0f, MaxPenetration + 1.0f);
                float BestScore = OriginalScore, BestCost = std::numeric_limits<float>::max();
                FVector3 Best = House.HouseAnchor;
                const int Attempts = bDense ? 2 : 3;
                for (int Attempt = 0; Attempt < Attempts; ++Attempt)
                {
                    // Small physical overlaps can fit between the regular distance tiers.
                    const float Local[] = {Half, Full, Full + 75.0f, Full + 150.0f, Full + 225.0f, 150.0f, 175.0f, 200.0f};
                    const float Medium[] = {225.0f, 250.0f, 275.0f, 325.0f, 350.0f};
                    const float Far[] = {375.0f, 400.0f, 450.0f, 500.0f, 600.0f, 750.0f, 900.0f};
                    const float* Distances = Attempt == 0 ? Local : (Attempt == 1 ? Medium : Far);
                    const int DistanceCount = Attempt == 0 ? (MaxPenetration > Gap ? 8 : 5) : (Attempt == 2 && MaxPenetration > Gap && Anchors.size() <= 80 && S.Radius < 5000.0f ? 7 : 5);
                    for (const FVector3& Direction : Directions) for (int DistanceIndex = 0; DistanceIndex < DistanceCount; ++DistanceIndex)
                    {
                        const float Distance = Distances[DistanceIndex];
                        FVector3 Candidate = Add(House.HouseAnchor, {Direction.X * Distance, Direction.Y * Distance, 0.0f});
                        if (Distance2D(Candidate, Bases[P].HouseAnchor) > MaxMove || !DistrictMatches(House, Candidate) || SeparationBlocked(House, Candidate)) continue;
                        FItem Test = House; Test.HouseAnchor = Candidate;
                        if (WaterWorse(House, Candidate)) continue;
                        const float Score = Conflict(Test, P);
                        if (Score > BestScore + 0.01f) continue;
                        float Cost = Distance2D(Candidate, Bases[P].HouseAnchor) + Distance * 0.01f;
                        if (Road.Closest.Segment >= 0)
                        {
                            const FRoadMatch NewRoad = ClosestRoad(S, Roads, Candidate, House.HouseIndex);
                            Cost += std::abs(NewRoad.Closest.Distance - Setback) * 0.10f;
                        }
                        if (Score < BestScore - 0.01f || Cost < BestCost) { Best = Candidate; BestScore = Score; BestCost = Cost; }
                    }
                    if (BestScore < OriginalScore - 0.01f) break;
                }
                if (BestScore < OriginalScore - 0.01f)
                {
                    Place(P, Best);
                    bMoved = true;
                    continue;
                }
                if (Contacts.size() > 2 || Anchors.size() > 160 || bDense) continue;
                // A non-conflicting neighbor can block the only escape route. Move it only if
                // it ends clear and the total conflict score improves.
                std::size_t BestBlocker = Anchors.size();
                FVector3 BestHelper, BestHouse = House.HouseAnchor;
                float BestPairCost = std::numeric_limits<float>::max();
                const float PushDistances[] = {Half, Full, 150.0f, 225.0f, 250.0f, 275.0f, 325.0f, 350.0f, 400.0f, 500.0f};
                for (const FVector3& Direction : Directions) for (float Distance : PushDistances)
                {
                    const FVector3 Candidate = Add(House.HouseAnchor, {Direction.X * Distance, Direction.Y * Distance, 0.0f});
                    if (Distance2D(Candidate, Bases[P].HouseAnchor) > MaxMove || !DistrictMatches(House, Candidate) || SeparationBlocked(House, Candidate)) continue;
                    FItem Test = House; Test.HouseAnchor = Candidate;
                    if (WaterWorse(House, Candidate)) continue;
                    for (std::size_t Q : Nearby(Test, P))
                    {
                        if (std::find(Contacts.begin(), Contacts.end(), Q) != Contacts.end() || Conflict(Anchors[Q], Q) > 0.0f) continue;
                        FVector3 Axis;
                        const float Penetration = Gap - HouseSeparation(Test, Anchors[Q], &Axis);
                        if (Penetration <= 0.0f) continue;
                        std::vector<FVector3> HelperDirections;
                        const auto AddHelper = [&](const FVector3& D)
                        {
                            const float Length = std::hypot(D.X, D.Y);
                            if (Length < 0.001f) return;
                            const FVector3 Unit{D.X / Length, D.Y / Length, 0.0f};
                            for (const FVector3& Existing : HelperDirections) if (std::abs(Existing.X * Unit.X + Existing.Y * Unit.Y) > 0.9995f) return;
                            HelperDirections.push_back(Unit); HelperDirections.push_back({-Unit.X, -Unit.Y, 0.0f});
                        };
                        AddHelper(Axis);
                        for (int Angle = 0; Angle < 180; Angle += AngleStep) AddHelper(Polar(1.0f, static_cast<float>(Angle)));
                        const float HelperDistances[] = {std::max(30.0f, Penetration + 1.0f), 150.0f, 300.0f, 450.0f, 600.0f, 750.0f, 900.0f};
                        for (const FVector3& HelperDirection : HelperDirections) for (float HelperDistance : HelperDistances)
                        {
                            if (HelperDistance > MaxMove) continue;
                            const FVector3 Helper = Add(Anchors[Q].HouseAnchor, {HelperDirection.X * HelperDistance, HelperDirection.Y * HelperDistance, 0.0f});
                            if (Distance2D(Helper, Bases[Q].HouseAnchor) > MaxMove || !DistrictMatches(Anchors[Q], Helper) || SeparationBlocked(Anchors[Q], Helper)) continue;
                            FItem HelperHouse = Anchors[Q]; HelperHouse.HouseAnchor = Helper;
                            if (WaterWorse(Anchors[Q], Helper)) continue;
                            if (HouseSeparation(Test, HelperHouse) < Gap || ConflictWith(HelperHouse, Q, P, Test) > 0.01f) continue;
                            const float NewScore = ConflictWith(Test, P, Q, HelperHouse);
                            if (NewScore >= OriginalScore - 0.01f) continue;
                            const float Cost = Distance2D(Candidate, Bases[P].HouseAnchor) + Distance2D(Helper, Bases[Q].HouseAnchor);
                            if (Cost < BestPairCost) { BestPairCost = Cost; BestBlocker = Q; BestHelper = Helper; BestHouse = Candidate; }
                        }
                    }
                }
                if (BestBlocker < Anchors.size())
                {
                    Place(BestBlocker, BestHelper);
                    Place(P, BestHouse);
                    bMoved = true;
                }
            }
            if (!bMoved) break;
        }

        // Ring and radial plots keep their circles: a footprint that still crosses
        // a street after frontage placement and separation is pushed straight off
        // the road rather than re-snapped onto a frontage.
        const auto RoadPenetration = [&](const FItem& House, FVector3* AwayFrom) -> float
        {
            return SegmentPenetration(AllRoads, House, AwayFrom);
        };
        for (int PushPass = 0; PushPass < 3; ++PushPass)
        {
            bool bPushed = false;
            for (std::size_t P = 0; P < Anchors.size(); ++P)
            {
                const FItem House = Anchors[P];
                FVector3 Away{0.0f, 0.0f, 0.0f};
                const float Penetration = RoadPenetration(House, &Away);
                if (Penetration <= 0.0f) continue;
                const float OriginalScore = Conflict(House, P);
                std::vector<FVector3> Directions;
                const auto AddDirection = [&](const FVector3& D)
                {
                    const float Length = std::hypot(D.X, D.Y);
                    if (Length < 0.001f) return;
                    const FVector3 Unit{D.X / Length, D.Y / Length, 0.0f};
                    for (const FVector3& Existing : Directions) if (std::abs(Existing.X * Unit.X + Existing.Y * Unit.Y) > 0.9995f) return;
                    Directions.push_back(Unit);
                    Directions.push_back({-Unit.X, -Unit.Y, 0.0f});
                };
                AddDirection(Away);
                AddDirection({-Away.Y, Away.X, 0.0f});
                AddDirection({Away.X - Away.Y, Away.Y + Away.X, 0.0f});
                for (int Angle = 0; Angle < 180; Angle += 45) AddDirection(Polar(1.0f, static_cast<float>(Angle)));
                const float Distances[] = {1.0f, 50.0f, 75.0f, 100.0f, 150.0f, 200.0f, 350.0f, 500.0f, 700.0f, 900.0f, 1200.0f, 1600.0f, 2100.0f, 2700.0f, 3400.0f};
                FVector3 Best = House.HouseAnchor;
                float BestCost = std::numeric_limits<float>::max();
                for (const FVector3& Direction : Directions)
                {
                    for (float Extra : Distances)
                    {
                        const float Distance = Penetration + Extra;
                        if (Distance > MaxMove) break;
                        const FVector3 Candidate = Add(House.HouseAnchor, {Direction.X * Distance, Direction.Y * Distance, 0.0f});
                        if (Distance2D(Candidate, Bases[P].HouseAnchor) > MaxMove || !DistrictMatches(House, Candidate) || SeparationBlocked(House, Candidate, true)) continue;
                        FItem Test = House;
                        Test.HouseAnchor = Candidate;
                        if (WaterWorse(House, Candidate)) continue;
                        if (RoadPenetration(Test, nullptr) > 0.0f) continue;
                        if (Conflict(Test, P) > OriginalScore + 0.01f) continue;
                        const float Cost = Distance2D(Candidate, Bases[P].HouseAnchor);
                        if (Cost < BestCost) { Best = Candidate; BestCost = Cost; }
                    }
                    if (BestCost < std::numeric_limits<float>::max()) break;
                }
                if (BestCost < std::numeric_limits<float>::max())
                {
                    Place(P, Best);
                    bPushed = true;
                }
            }
            if (!bPushed) break;
        }

        // A house that still touches a bridge deck, or (without stilt support) a
        // water surface, is stepped off it with the same gated push. Stilted marsh
        // houses keep their swamp carve-out: only the walkable deck must clear.
        std::vector<int> StiltHouses;
        for (const FItem& Item : Items)
            if (Item.Role == ERole::Stilt && Item.HouseIndex >= 0 && std::find(StiltHouses.begin(), StiltHouses.end(), Item.HouseIndex) == StiltHouses.end()) StiltHouses.push_back(Item.HouseIndex);
        for (int PushPass = 0; PushPass < 3; ++PushPass)
        {
            bool bPushed = false;
            for (std::size_t P = 0; P < Anchors.size(); ++P)
            {
                const FItem House = Anchors[P];
                const bool bSupported = std::find(StiltHouses.begin(), StiltHouses.end(), House.HouseIndex) != StiltHouses.end();
                FVector3 AwayDeck{0.0f, 0.0f, 0.0f}, AwayWater{0.0f, 0.0f, 0.0f};
                const float Deck = SegmentPenetration(Decks, House, &AwayDeck);
                const float Water = bSupported ? 0.0f : WaterPenetration(House, &AwayWater);
                const float Penetration = std::max(Deck, Water);
                if (Penetration <= 0.0f) continue;
                const FVector3& Away = Water > Deck ? AwayWater : AwayDeck;
                const float OriginalScore = Conflict(House, P);
                std::vector<FVector3> Directions;
                const auto AddDirection = [&](const FVector3& D)
                {
                    const float Length = std::hypot(D.X, D.Y);
                    if (Length < 0.001f) return;
                    const FVector3 Unit{D.X / Length, D.Y / Length, 0.0f};
                    for (const FVector3& Existing : Directions) if (std::abs(Existing.X * Unit.X + Existing.Y * Unit.Y) > 0.9995f) return;
                    Directions.push_back(Unit);
                    Directions.push_back({-Unit.X, -Unit.Y, 0.0f});
                };
                AddDirection(Away);
                AddDirection({-Away.Y, Away.X, 0.0f});
                AddDirection({Away.X - Away.Y, Away.Y + Away.X, 0.0f});
                for (int Angle = 0; Angle < 180; Angle += 45) AddDirection(Polar(1.0f, static_cast<float>(Angle)));
                const float Distances[] = {1.0f, 50.0f, 75.0f, 100.0f, 150.0f, 200.0f, 350.0f, 500.0f, 700.0f, 900.0f, 1200.0f, 1600.0f, 2100.0f, 2700.0f, 3400.0f};
                FVector3 Best = House.HouseAnchor;
                float BestCost = std::numeric_limits<float>::max();
                for (const FVector3& Direction : Directions)
                {
                    for (float Extra : Distances)
                    {
                        const float Distance = Penetration + Extra;
                        if (Distance > MaxMove) break;
                        const FVector3 Candidate = Add(House.HouseAnchor, {Direction.X * Distance, Direction.Y * Distance, 0.0f});
                        if (Distance2D(Candidate, Bases[P].HouseAnchor) > MaxMove || !DistrictMatches(House, Candidate) || SeparationBlocked(House, Candidate, true)) continue;
                        FItem Test = House;
                        Test.HouseAnchor = Candidate;
                        if (SegmentPenetration(AllRoads, Test, nullptr) > 0.0f) continue;
                        if (!bSupported && WaterPenetration(Test, nullptr) > 0.0f) continue;
                        if (Conflict(Test, P) > OriginalScore + 0.01f) continue;
                        const float Cost = Distance2D(Candidate, Bases[P].HouseAnchor);
                        if (Cost < BestCost) { Best = Candidate; BestCost = Cost; }
                    }
                    if (BestCost < std::numeric_limits<float>::max()) break;
                }
                if (BestCost < std::numeric_limits<float>::max())
                {
                    Place(P, Best);
                    bPushed = true;
                }
            }
            if (!bPushed) break;
        }
    }

    inline void NormalizeHouseMeshes(const FSettings& S, std::vector<FItem>& Items)
    {
        std::vector<FItem> Primaries;
        std::vector<bool> Modular(static_cast<std::size_t>(std::max(0, S.HouseCount)), false);
        for (const FItem& Item : Items) if (Item.HouseIndex >= 0 && Item.HouseIndex < static_cast<int>(Modular.size()) && (Item.Role == ERole::HouseFloor || Item.Role == ERole::HouseRoof)) Modular[Item.HouseIndex] = true;
        for (const FItem& Item : Items)
        {
            if (!IsPrimaryHouse(Item.Role) || Item.HouseIndex < 0) continue;
            const bool bWhole = HasWholeHouse(S, Item.HouseIndex, Item.District) || S.bHouseFloorWhole;
            const bool bHasModular = Item.HouseIndex < static_cast<int>(Modular.size()) && Modular[Item.HouseIndex];
            const bool bDistrictWhole = HasDistrictHouseMesh(S, Item.District);
            const bool bDistrictParts = Item.Role == ERole::House && bDistrictWhole && bHasModular;
            const bool bMissingFloors = Item.Role == ERole::House && !bDistrictWhole && S.bHouseFloorWhole && FloorsFor(S) > 1 && !bHasModular;
            if ((Item.Role == ERole::House && (!bWhole || bDistrictParts || bMissingFloors)) || (Item.Role == ERole::Wall && bDistrictWhole)) Primaries.push_back(Item);
        }
        for (const FItem& Primary : Primaries)
        {
            const int Index = Primary.HouseIndex;
            Items.erase(std::remove_if(Items.begin(), Items.end(), [Index](const FItem& Item) { return Item.HouseIndex == Index && Item.Role != ERole::Stilt; }), Items.end());
            float ShapeWidth = 640.0f, ShapeDepth = 460.0f;
            HouseShapeDims(Primary.HouseIndex, ShapeWidth, ShapeDepth);
            // Primary houses carry the footprint in scene units (Scale.X == Width/100 * lot
            // factor), so the bare lot factor is what BuildHouse needs to rebuild the parts.
            const float Scale = Primary.Scale.X / (ShapeWidth * 0.01f);
            const FPlot Plot{Primary.HouseAnchor, Primary.Yaw, Scale, Primary.District};
            int Serial = 0;
            BuildHouse(S, Plot, Index, [&](ERole Role, const FVector3& Location, const FVector3& ItemScale, float Pitch, float Yaw, float Roll, int District, int HouseIndex, const FVector3& Anchor)
            {
                FItem Item{Role, Location, ItemScale, Pitch, Yaw, Roll, PointSeed(S.Seed, 100000 + Index * 64 + Serial++), District, HouseIndex, Anchor};
                Item.DistrictType = DistrictTypeFor(S, District);
                Item.HouseVariant = HouseVariantFor(S, Index, District);
                Items.push_back(Item);
            }, Primary.District);
        }
    }

    inline bool TreeBlocked(const FSettings& S, const std::vector<FItem>& Items, const FVector3& P, float Clearance)
    {
        if (PathBlocked(S, P, Clearance)) return true;
        for (const FItem& Item : Items)
        {
            if (IsPrimaryHouse(Item.Role))
            {
                if (Distance2D(P, Item.HouseAnchor) < Clearance + std::max(Item.Scale.X, Item.Scale.Y) * 50.0f) return true;
            }
            else if (IsTreeObstacle(Item.Role) && DistanceToItem(P, Item) < Clearance) return true;
        }
        return false;
    }

    inline void RelocateTrees(const FSettings& S, std::vector<FItem>& Items)
    {
        const bool bHistorical = S.bHistoricalLayout || IsLargeCity(S);
        if (!bHistorical && !HasStreets(S) && !HasStream(S)) return;
        std::vector<std::size_t> Roots;
        for (std::size_t Index = 0; Index < Items.size(); ++Index) if (IsTreeRoot(Items[Index].Role)) Roots.push_back(Index);
        std::vector<FVector3> Placed;
        std::vector<FVector3> Remove;
        for (std::size_t Tree = 0; Tree < Roots.size(); ++Tree)
        {
            const std::size_t RootIndex = Roots[Tree];
            const FItem Root = Items[RootIndex];
            const FVector3 Original = Root.Location;
            const float Clearance = 160.0f * S.TreeScale;
            const bool bInterior = bHistorical && (Tree % (IsLargeCity(S) ? 4 : 3) == 0) && !IsPristanLarge(S.Format);
            const float ClusterAngles[] = {35.0f, 155.0f, 275.0f};
            const float Cluster = ClusterAngles[(Tree / (bInterior ? 3 : 1)) % 3];
            const float Jitter = (Unit(S.Seed, 18000 + static_cast<int>(Tree)) - 0.5f) * S.Radius * 0.06f;
            FVector3 Candidate = Original;
            if (bHistorical)
            {
                if (bInterior) Candidate = Polar(S.Radius * 0.86f + Jitter, Cluster + (Unit(S.Seed, 19000 + static_cast<int>(Tree)) - 0.5f) * 30.0f);
                else if (IsWaltLarge(S.Format) && IsLargeCity(S)) Candidate = WaltPoint(S.Radius * 1.12f + Jitter, Cluster + (Unit(S.Seed, 19000 + static_cast<int>(Tree)) - 0.5f) * 18.0f);
                else if (IsPristanLarge(S.Format) && IsLargeCity(S)) Candidate = HarborPoint(S.Radius, 1.10f, -85.0f + 170.0f * (static_cast<float>(Tree) + 0.5f) / static_cast<float>(Roots.size()));
                else Candidate = Polar(S.Radius * 1.10f + Jitter, Cluster + (Unit(S.Seed, 19000 + static_cast<int>(Tree)) - 0.5f) * 22.0f);
            }
            bool bFound = false;
            for (int Attempt = 0; Attempt < 36; ++Attempt)
            {
                FVector3 Test = Candidate;
                if (Attempt > 0)
                {
                    const float Radius = S.Radius * (0.02f + 0.04f * static_cast<float>(Attempt / 8));
                    const FVector3 Offset = Polar(Radius, 45.0f * static_cast<float>(Attempt % 8));
                    Test = Add(Candidate, Offset);
                }
                if (TreeBlocked(S, Items, Test, Clearance)) continue;
                bool bOverlap = false;
                for (const FVector3& Other : Placed) if (Distance2D(Test, Other) < 280.0f * S.TreeScale) { bOverlap = true; break; }
                if (bOverlap) continue;
                Candidate = Test; bFound = true; break;
            }
            if (!bFound)
            {
                if (PathBlocked(S, Original, Clearance) || (bHistorical && TreeBlocked(S, Items, Original, Clearance))) Remove.push_back(Original);
                Candidate = Original;
            }
            Placed.push_back(Candidate);
            const FVector3 Delta{Candidate.X - Original.X, Candidate.Y - Original.Y, 0.0f};
            for (FItem& Item : Items)
            {
                if (IsTreePart(Item.Role) && Distance2D(Item.Location, Original) < 1.0f) Item.Location = Add(Item.Location, Delta);
            }
        }
        if (!Remove.empty()) Items.erase(std::remove_if(Items.begin(), Items.end(), [&](const FItem& Item)
        {
            if (!IsTreePart(Item.Role)) return false;
            for (const FVector3& P : Remove) if (Distance2D(Item.Location, P) < 1.0f) return true;
            return false;
        }), Items.end());
    }

    inline FItem PathItem(const FSettings& S, ERole Role, const FVector3& A, const FVector3& B, float Width, float Height, int Serial, float ZOffset = 0.0f)
    {
        const float DX = B.X - A.X, DY = B.Y - A.Y, DZ = B.Z - A.Z;
        const float Horizontal = std::sqrt(DX * DX + DY * DY);
        const float Length = std::sqrt(DX * DX + DY * DY + DZ * DZ);
        const FVector3 Center = Lerp(A, B, 0.5f);
        FItem Item{Role, {Center.X, Center.Y, Center.Z + ZOffset}, {Length / 100.0f, Width / 100.0f, Height / 100.0f}, Degrees(std::atan2(DZ, Horizontal)), Degrees(std::atan2(DY, DX)), 0.0f, PointSeed(S.Seed, Serial), DistrictFor(S, Center), -1, {}, 0, EDistrictType::Residential, false};
        Item.bSplineGenerated = true;
        Item.SplineOffset = ZOffset;
        SetSegment(Item, A, B, Width, Height);
        return Item;
    }

    inline bool Intersection(const FVector3& A, const FVector3& B, const FVector3& C, const FVector3& D, FVector3& Out)
    {
        const float RX = B.X - A.X, RY = B.Y - A.Y, SX = D.X - C.X, SY = D.Y - C.Y;
        const float Den = RX * SY - RY * SX;
        if (std::abs(Den) < 0.0001f) return false;
        const float QX = C.X - A.X, QY = C.Y - A.Y;
        const float T = (QX * SY - QY * SX) / Den;
        const float U = (QX * RY - QY * RX) / Den;
        if (T < 0.0f || T > 1.0f || U < 0.0f || U > 1.0f) return false;
        Out = Lerp(A, B, T);
        Out.Z = std::max(Out.Z, Lerp(C, D, U).Z);
        return true;
    }

    inline void AppendSplines(const FSettings& S, std::vector<FItem>& Items)
    {
        std::vector<std::pair<FVector3, FVector3>> Roads;
        if (HasStreets(S))
        {
            int PathIndex = 0;
            for (const FPath& Path : S.Streets)
            {
                if (!ValidPath(Path)) { ++PathIndex; continue; }
                const std::size_t Count = Path.bClosed ? Path.Points.size() : Path.Points.size() - 1;
                for (std::size_t Index = 0; Index < Count; ++Index)
                {
                    const FVector3& A = Path.Points[Index]; const FVector3& B = Path.Points[(Index + 1) % Path.Points.size()];
                    if (Distance2D(A, B) < 1.0f) continue;
                    Items.push_back(PathItem(S, ERole::Road, A, B, S.StreetWidth, 10.0f, 200000 + PathIndex * 4096 + static_cast<int>(Index), 3.0f));
                    Roads.push_back({A, B});
                }
                ++PathIndex;
            }
        }
        if (HasStream(S))
        {
            const std::size_t Count = S.Stream.bClosed ? S.Stream.Points.size() : S.Stream.Points.size() - 1;
            for (std::size_t Index = 0; Index < Count; ++Index)
            {
                const FVector3& A = S.Stream.Points[Index]; const FVector3& B = S.Stream.Points[(Index + 1) % S.Stream.Points.size()];
                if (Distance2D(A, B) < 1.0f) continue;
                Items.push_back(PathItem(S, ERole::Water, A, B, S.StreamWidth, 8.0f, 220000 + static_cast<int>(Index), 2.0f));
                const float Angle = Degrees(std::atan2(B.Y - A.Y, B.X - A.X));
                for (int Side = -1; Side <= 1; Side += 2)
                {
                    const FVector3 Offset = Polar(S.StreamWidth * 0.5f + S.StreamBankWidth * 0.5f, Angle + 90.0f * static_cast<float>(Side));
                    Items.push_back(PathItem(S, ERole::CanalBank, Add(A, Offset), Add(B, Offset), S.StreamBankWidth, 18.0f, 230000 + static_cast<int>(Index) * 2 + (Side + 1) / 2, 4.0f));
                }
            }
            if (S.bStreamBridges && S.bRoads)
            {
                for (const FItem& Item : Items)
                {
                    if (Item.Role == ERole::Road && !Item.bSplineGenerated)
                    {
                        FVector3 A, B;
                        if (ItemSegment(Item, A, B)) Roads.push_back({A, B});
                    }
                }
                std::vector<FVector3> Crossings;
                for (std::size_t Index = 0; Index < Count; ++Index)
                {
                    const FVector3& A = S.Stream.Points[Index]; const FVector3& B = S.Stream.Points[(Index + 1) % S.Stream.Points.size()];
                    for (const auto& Road : Roads)
                    {
                        FVector3 P;
                        if (!Intersection(A, B, Road.first, Road.second, P)) continue;
                        bool bDuplicate = false;
                        for (const FVector3& Other : Crossings) if (Distance2D(P, Other) < 250.0f) { bDuplicate = true; break; }
                        if (bDuplicate) continue;
                        Crossings.push_back(P);
                        const FVector3 D = Polar(S.StreamWidth * 0.5f + 150.0f, Degrees(std::atan2(B.Y - A.Y, B.X - A.X)) + 90.0f);
                        const FVector3 Start{P.X - D.X, P.Y - D.Y, P.Z};
                        const FVector3 End{P.X + D.X, P.Y + D.Y, P.Z};
                        Items.push_back(PathItem(S, ERole::Bridge, Start, End, S.StreetWidth * 1.1f, 30.0f, 240000 + static_cast<int>(Crossings.size()), 35.0f));
                    }
                }
            }
        }
    }

    inline FVector3 MeshOffset(const FSettings& S, const FItem& Item)
    {
        if ((Item.Role == ERole::Road || Item.Role == ERole::Platform) && S.bRoadMeshCustom)
            return {S.RoadMeshCenter.X * Item.Scale.X, S.RoadMeshCenter.Y * Item.Scale.Y, S.RoadMeshCenter.Z * Item.Scale.Z};
        if (Item.Role == ERole::CityWall && S.bCityWallMeshCustom)
            return {S.CityWallMeshCenter.X * Item.Scale.X, S.CityWallMeshCenter.Y * Item.Scale.Y, S.CityWallMeshCenter.Z * Item.Scale.Z};
        return {};
    }

    inline void PlaceSegmentPivot(const FSettings& S, FItem& Item, const FVector3& Center)
    {
        const FVector3 Offset = RotateItemLocal(MeshOffset(S, Item), Item.Pitch, Item.Yaw, Item.Roll);
        Item.Location = Subtract(Center, Offset);
    }

    inline FItem SegmentItem(const FSettings& S, const FItem& Base, const FVector3& A, const FVector3& B, float Width, float Height, int Part)
    {
        FItem Item = Base;
        const float DX = B.X - A.X, DY = B.Y - A.Y, DZ = B.Z - A.Z;
        const float Horizontal = Distance2D(A, B);
        const float Length = std::sqrt(DX * DX + DY * DY + DZ * DZ);
        Item.Pitch = Degrees(std::atan2(DZ, Horizontal));
        Item.Yaw = Degrees(std::atan2(DY, DX));
        const bool bRoadMesh = (Item.Role == ERole::Road || Item.Role == ERole::Platform) && S.bRoadMeshCustom;
        Item.Scale = bRoadMesh ? FVector3{Length / S.RoadMeshSize.X, Width / S.RoadMeshSize.Y, Height / S.RoadMeshSize.Z} : FVector3{Length / 100.0f, Width / 100.0f, Height / 100.0f};
        if (Part > 0) Item.Seed = PointSeed(Base.Seed, Part);
        SetSegment(Item, A, B, Width, Height);
        FVector3 Center = Lerp(A, B, 0.5f);
        if (Item.bSplineGenerated) Center.Z += Item.SplineOffset;
        PlaceSegmentPivot(S, Item, Center);
        return Item;
    }

    inline float TerrainSegmentStep(const FSettings& S)
    {
        return std::min(150.0f, std::min(S.SplineSampleStep, S.LandscapeSampleStep));
    }

    inline void SplitTerrainSegments(const FSettings& S, std::vector<FItem>& Items)
    {
        const bool bTerrain = S.LandscapeMode != ELandscapeMode::None;
        if (!bTerrain && !S.bRoadMeshCustom) return;
        std::vector<FItem> Out;
        Out.reserve(Items.size());
        for (const FItem& Item : Items)
        {
            const bool bRoad = Item.Role == ERole::Road || Item.Role == ERole::Platform;
            const bool bRoadMesh = bRoad && S.bRoadMeshCustom;
            if ((!bRoadMesh && !bTerrain) || (Item.Role != ERole::Road && Item.Role != ERole::Platform && Item.Role != ERole::Rail && Item.Role != ERole::CanalBank)) { Out.push_back(Item); continue; }
            FVector3 A, B;
            if (!ItemSegment(Item, A, B)) { Out.push_back(Item); continue; }
            const float Length = Distance2D(A, B), Width = ItemWidth(Item), Height = ItemHeight(Item);
            if (Length < 1.0f || Width <= 0.0f || Height <= 0.0f) { Out.push_back(Item); continue; }
            const float Step = bRoadMesh ? S.RoadMeshSize.X : TerrainSegmentStep(S);
            if (!bRoadMesh && !bTerrain) { Out.push_back(Item); continue; }
            if (Length <= Step + 0.01f && !bRoadMesh && Item.bHasSegment) { Out.push_back(Item); continue; }
            if (Length <= Step + 0.01f && !bRoadMesh && !Item.bHasSegment && Item.Role != ERole::Road && Item.Role != ERole::Platform) { Out.push_back(Item); continue; }
            const int Parts = ClampInt(static_cast<int>(std::ceil(Length / Step)), 1, bRoadMesh ? 200000 : 16384);
            if (Parts == 1 && !bRoadMesh && Item.bHasSegment) { Out.push_back(Item); continue; }
            for (int Part = 0; Part < Parts; ++Part)
            {
                const float Start = bRoadMesh ? std::min(static_cast<float>(Part) * Step, Length) : Length * static_cast<float>(Part) / static_cast<float>(Parts);
                const float End = bRoadMesh ? std::min(static_cast<float>(Part + 1) * Step, Length) : Length * static_cast<float>(Part + 1) / static_cast<float>(Parts);
                if (End - Start < 0.01f) continue;
                Out.push_back(SegmentItem(S, Item, Lerp(A, B, Start / Length), Lerp(A, B, End / Length), Width, Height, Part));
            }
        }
        Items.swap(Out);
    }

    inline void RepeatCityWalls(const FSettings& S, std::vector<FItem>& Items)
    {
        std::vector<FItem> Out;
        Out.reserve(Items.size());
        for (const FItem& Item : Items)
        {
            if (Item.Role != ERole::CityWall) { Out.push_back(Item); continue; }
            FVector3 A, B;
            if (!ItemSegment(Item, A, B) || Item.bWallModule) { Out.push_back(Item); continue; }
            const float Horizontal = Distance2D(A, B), Length = std::sqrt(Horizontal * Horizontal + (B.Z - A.Z) * (B.Z - A.Z)), Module = S.CityWallMeshSize.X;
            if (Length < 1.0f) continue;
            int Parts = ClampInt(static_cast<int>(std::ceil(Length / Module)), 1, 200000);
            if (Length < Module) Parts = 1;
            const float Used = static_cast<float>(Parts) * Module;
            const float Spacing = Parts > 1 && Used > Length ? (Length - Module) / static_cast<float>(Parts - 1) : Module;
            const float Start = Parts == 1 ? (Length - Module) * 0.5f : (Used > Length ? 0.0f : (Length - Used) * 0.5f);
            const FVector3 Direction{(B.X - A.X) / Horizontal, (B.Y - A.Y) / Horizontal, 0.0f};
            const float Base = Item.Location.Z - Item.Scale.Z * 50.0f;
            const float Width = ItemWidth(Item), Height = ItemHeight(Item);
            for (int Part = 0; Part < Parts; ++Part)
            {
                FItem ModuleItem = Item;
                ModuleItem.bWallModule = true;
                const float Center = Start + Module * 0.5f + static_cast<float>(Part) * Spacing;
                const FVector3 P = Lerp(A, B, (Center - Module * 0.5f) / Length), Q = Lerp(A, B, (Center + Module * 0.5f) / Length);
                const FVector3 Mid = Lerp(P, Q, 0.5f);
                ModuleItem.Scale = S.bCityWallMeshCustom ? FVector3{1.0f, 1.0f, 1.0f} : FVector3{1.0f, Width / 100.0f, Height / 100.0f};
                ModuleItem.Yaw = Degrees(std::atan2(Direction.Y, Direction.X));
                ModuleItem.Pitch = Degrees(std::atan2(B.Z - A.Z, Horizontal));
                if (Part > 0) ModuleItem.Seed = PointSeed(Item.Seed, Part);
                const float VisualHeight = S.bCityWallMeshCustom ? S.CityWallMeshSize.Z : Height;
                const FVector3 VisualCenter{Mid.X, Mid.Y, Base + VisualHeight * 0.5f + (Mid.Z - (A.Z + B.Z) * 0.5f)};
                SetSegment(ModuleItem, {P.X, P.Y, VisualCenter.Z - (Q.Z - P.Z) * 0.5f}, {Q.X, Q.Y, VisualCenter.Z + (Q.Z - P.Z) * 0.5f}, S.bCityWallMeshCustom ? S.CityWallMeshSize.Y : Width, VisualHeight);
                PlaceSegmentPivot(S, ModuleItem, VisualCenter);
                Out.push_back(ModuleItem);
            }
        }
        Items.swap(Out);
    }

    inline void ApplyEnvironment(const FSettings& S, std::vector<FItem>& Items)
    {
        if (S.bReplaceProceduralRoads && HasStreets(S)) Items.erase(std::remove_if(Items.begin(), Items.end(), [](const FItem& Item) { return Item.Role == ERole::Road; }), Items.end());
        if (S.bReplaceProceduralWater && HasStream(S)) Items.erase(std::remove_if(Items.begin(), Items.end(), [](const FItem& Item) { return Item.Role == ERole::Water || Item.Role == ERole::CanalBank || Item.Role == ERole::Bridge; }), Items.end());
        if (S.LandscapeMode != ELandscapeMode::None && S.bHideGroundOnLandscape) Items.erase(std::remove_if(Items.begin(), Items.end(), [](const FItem& Item) { return Item.Role == ERole::Ground || Item.Role == ERole::DistrictGround; }), Items.end());
        for (FItem& Item : Items)
        {
            Item.DistrictType = DistrictTypeFor(S, Item.District);
            if (Item.HouseIndex >= 0) Item.HouseVariant = HouseVariantFor(S, Item.HouseIndex, Item.District);
        }
        RelocateHouses(S, Items);
        NormalizeHouseMeshes(S, Items);
        for (FItem& Item : Items) if (Item.HouseIndex >= 0) { Item.HouseVariant = HouseVariantFor(S, Item.HouseIndex, Item.District); Item.Architecture = ArchitectureFor(S, Item.HouseIndex, Item.District); }
        RelocateTrees(S, Items);
        AppendSplines(S, Items);
        SplitTerrainSegments(S, Items);
        RepeatCityWalls(S, Items);
        for (FItem& Item : Items) if (Item.bSplineGenerated) Item.DistrictType = DistrictTypeFor(S, Item.District);
    }

    inline bool IsTerrainSegment(ERole Role)
    {
        return Role == ERole::Road || Role == ERole::Platform || Role == ERole::Rail || Role == ERole::CanalBank || Role == ERole::Water || Role == ERole::Bridge;
    }

    inline void NormalizeSegment(FItem& Item)
    {
        if (Item.bHasSegment || Item.bSplineGenerated || Item.Role == ERole::CityWall) return;
        if (Item.Scale.Y > Item.Scale.X * 1.25f)
        {
            const float X = Item.Scale.X;
            Item.Scale.X = Item.Scale.Y;
            Item.Scale.Y = X;
            Item.Yaw += 90.0f;
        }
    }

    inline bool RoadSurface(ERole Role)
    {
        return Role == ERole::Road || Role == ERole::Platform || Role == ERole::Rail || Role == ERole::CanalBank;
    }

    // Samples are in layout-local coordinates; they return terrain height relative to the layout origin.
    template <typename TSample>
    inline void ProjectTerrain(const FSettings& S, std::vector<FItem>& Items, TSample&& Sample)
    {
        if (S.LandscapeMode == ELandscapeMode::None) return;
        std::map<std::pair<float, float>, std::pair<bool, float>> Heights;
        const auto SampleCached = [&](float X, float Y, float& Z)
        {
            if (!std::isfinite(X) || !std::isfinite(Y)) return false;
            // Adjacent segment endpoints can differ by a few float ULPs after rotation.
            const float QX = std::round(X * 20.0f) / 20.0f, QY = std::round(Y * 20.0f) / 20.0f;
            const auto Key = std::make_pair(QX, QY);
            const auto Found = Heights.find(Key);
            if (Found != Heights.end()) { Z = Found->second.second; return Found->second.first; }
            const bool bFound = Sample(QX, QY, Z);
            Heights.emplace(Key, std::make_pair(bFound, Z));
            return bFound;
        };
        const auto Height = [&](const FVector3& P, float& Z) { return SampleCached(P.X, P.Y, Z); };
        const auto CrossSlope = [&](const FVector3& P, const FVector3& Normal, float HalfWidth, float& Slope)
        {
            if (HalfWidth < 1.0f) return false;
            float Left = 0.0f, Right = 0.0f;
            const FVector3 A{P.X - Normal.X * HalfWidth, P.Y - Normal.Y * HalfWidth, 0.0f}, B{P.X + Normal.X * HalfWidth, P.Y + Normal.Y * HalfWidth, 0.0f};
            if (!Height(A, Left) || !Height(B, Right)) return false;
            Slope = (Right - Left) / (2.0f * HalfWidth);
            return true;
        };
        std::vector<FItem> Expanded;
        Expanded.reserve(Items.size());
        const auto Subdivide = [&](const auto& Self, const FItem& Base, const FVector3& A, const FVector3& B, int Depth, int& Serial) -> void
        {
            const float Horizontal = Distance2D(A, B), Width = ItemWidth(Base), HeightValue = ItemHeight(Base);
            const FVector3 Mid = Lerp(A, B, 0.5f);
            const float Minimum = std::max(25.0f, std::min(50.0f, S.LandscapeSampleStep));
            bool bSplit = false;
            if (Depth < 10 && Horizontal > Minimum * 2.0f)
            {
                float HA = 0.0f, HB = 0.0f, HM = 0.0f;
                if (Height(A, HA) && Height(B, HB) && Height(Mid, HM) && std::abs(HM - (HA + HB) * 0.5f) > 5.0f) bSplit = true;
                if (!bSplit && Width > 2.0f && Horizontal > 1.0f)
                {
                    const FVector3 Normal{-(B.Y - A.Y) / Horizontal, (B.X - A.X) / Horizontal, 0.0f};
                    const float Half = Width * 0.5f;
                    for (int Side = -1; Side <= 1; Side += 2)
                    {
                        const FVector3 EA{A.X + Normal.X * Half * static_cast<float>(Side), A.Y + Normal.Y * Half * static_cast<float>(Side), 0.0f};
                        const FVector3 EB{B.X + Normal.X * Half * static_cast<float>(Side), B.Y + Normal.Y * Half * static_cast<float>(Side), 0.0f};
                        const FVector3 EM{Mid.X + Normal.X * Half * static_cast<float>(Side), Mid.Y + Normal.Y * Half * static_cast<float>(Side), 0.0f};
                        float ZA = 0.0f, ZB = 0.0f, ZM = 0.0f;
                        if (Height(EA, ZA) && Height(EB, ZB) && Height(EM, ZM) && std::abs(ZM - (ZA + ZB) * 0.5f) > 5.0f) { bSplit = true; break; }
                    }
                }
            }
            if (bSplit)
            {
                Self(Self, Base, A, Mid, Depth + 1, Serial);
                Self(Self, Base, Mid, B, Depth + 1, Serial);
            }
            else if (Depth == 0) Expanded.push_back(Base);
            else Expanded.push_back(SegmentItem(S, Base, A, B, Width, HeightValue, Serial++));
        };
        for (const FItem& Item : Items)
        {
            FVector3 A, B;
            if (!Item.bTerrainProjected && RoadSurface(Item.Role) && ItemSegment(Item, A, B))
            {
                int Serial = 0;
                Subdivide(Subdivide, Item, A, B, 0, Serial);
            }
            else Expanded.push_back(Item);
        }
        for (FItem& Item : Expanded)
        {
            if (Item.bTerrainProjected) continue;
            if (IsTerrainSegment(Item.Role))
            {
                FVector3 A, B;
                if (ItemSegment(Item, A, B))
                {
                    const float Width = ItemWidth(Item), HeightValue = ItemHeight(Item);
                    NormalizeSegment(Item);
                    SetSegment(Item, A, B, Width, HeightValue);
                    float HA = 0.0f, HB = 0.0f;
                    const FVector3 Center = Lerp(A, B, 0.5f);
                    const float Horizontal = Distance2D(A, B);
                    if (Height(A, HA) && Height(B, HB))
                    {
                        const float BaseZ = Item.bSplineGenerated ? Item.SplineOffset : (A.Z + B.Z) * 0.5f;
                        const float CenterZ = (HA + HB) * 0.5f + S.LandscapeOffset + BaseZ;
                        const bool bConform = RoadSurface(Item.Role) || S.LandscapeMode == ELandscapeMode::Conform;
                        if (bConform && Horizontal > 0.01f)
                        {
                            const float Rise = HB - HA + (Item.bSplineGenerated ? 0.0f : B.Z - A.Z);
                            Item.Pitch = Degrees(std::atan2(Rise, Horizontal));
                            const float Length = std::sqrt(Horizontal * Horizontal + Rise * Rise);
                            Item.Scale.X = Length / ((Item.Role == ERole::Road || Item.Role == ERole::Platform) && S.bRoadMeshCustom ? S.RoadMeshSize.X : 100.0f);
                        }
                        else if (Item.bSplineGenerated && S.LandscapeMode == ELandscapeMode::Snap) Item.Pitch = 0.0f;
                        if (RoadSurface(Item.Role) && Horizontal > 0.01f)
                        {
                            const FVector3 Normal{-(B.Y - A.Y) / Horizontal, (B.X - A.X) / Horizontal, 0.0f};
                            float CA = 0.0f, CB = 0.0f, CM = 0.0f, Sum = 0.0f, Weight = 0.0f;
                            if (CrossSlope(A, Normal, Width * 0.5f, CA)) { Sum += CA; Weight += 1.0f; }
                            if (CrossSlope(B, Normal, Width * 0.5f, CB)) { Sum += CB; Weight += 1.0f; }
                            if (CrossSlope(Center, Normal, Width * 0.5f, CM)) { Sum += CM * 2.0f; Weight += 2.0f; }
                            if (Weight > 0.0f) Item.Roll = Degrees(std::atan(-Sum / Weight / std::max(0.05f, std::cos(Item.Pitch * Pi / 180.0f))));
                        }
                        if ((Item.Role == ERole::Road || Item.Role == ERole::Platform) && S.bRoadMeshCustom)
                        {
                            Item.Scale.Y = Width / S.RoadMeshSize.Y; Item.Scale.Z = HeightValue / S.RoadMeshSize.Z;
                        }
                        Item.SegmentA.Z = HA + S.LandscapeOffset + (Item.bSplineGenerated ? Item.SplineOffset : A.Z);
                        Item.SegmentB.Z = HB + S.LandscapeOffset + (Item.bSplineGenerated ? Item.SplineOffset : B.Z);
                        PlaceSegmentPivot(S, Item, {Center.X, Center.Y, CenterZ});
                        Item.bTerrainProjected = true;
                    }
                    else
                    {
                        float Z = 0.0f;
                        if (Height(Center, Z))
                        {
                            const float BaseZ = Item.bSplineGenerated ? Item.SplineOffset : Center.Z;
                            PlaceSegmentPivot(S, Item, {Center.X, Center.Y, Z + S.LandscapeOffset + BaseZ});
                            Item.bTerrainProjected = true;
                        }
                    }
                }
                else
                {
                    float Z = 0.0f;
                    if (Height(Item.Location, Z))
                    {
                        Item.Location.Z = Item.bSplineGenerated ? Z + S.LandscapeOffset + Item.SplineOffset : Item.Location.Z + Z + S.LandscapeOffset;
                        Item.bTerrainProjected = true;
                    }
                }
                continue;
            }
            const bool bHouse = Item.HouseIndex >= 0;
            const bool bGroundYard = Item.bYardDressing && S.Format != EFormat::VillageMarsh;
            FVector3 Anchor = bHouse ? Item.HouseAnchor : (Item.bDressingFromPlaza ? Item.DressingAnchor : Item.Location);
            if (Item.Role == ERole::CityWall && Item.bHasSegment) Anchor = Lerp(Item.SegmentA, Item.SegmentB, 0.5f);
            float Z = 0.0f;
            if (!Height(Anchor, Z)) continue;
            if (Item.bDressingFromSpline) Item.Location.Z = Z + S.LandscapeOffset + Item.SplineOffset;
            else if (bGroundYard)
            {
                float YardZ = 0.0f;
                if (Height(Item.Location, YardZ)) Item.Location.Z += YardZ + S.LandscapeOffset;
                else Item.Location.Z += Z + S.LandscapeOffset;
            }
            else Item.Location.Z += Z + S.LandscapeOffset;
            if (bHouse) Item.HouseAnchor.Z += Z + S.LandscapeOffset;
            if (Item.bDressingFromPlaza) Item.DressingAnchor.Z += Z + S.LandscapeOffset;
            if (Item.Role == ERole::CityWall && Item.bHasSegment) { Item.SegmentA.Z += Z + S.LandscapeOffset; Item.SegmentB.Z += Z + S.LandscapeOffset; }
            if (S.LandscapeMode == ELandscapeMode::Conform && bHouse && !bGroundYard)
            {
                const float Step = S.LandscapeSampleStep;
                float XM = 0.0f, XP = 0.0f, YM = 0.0f, YP = 0.0f;
                if (SampleCached(Anchor.X - Step, Anchor.Y, XM) && SampleCached(Anchor.X + Step, Anchor.Y, XP) && SampleCached(Anchor.X, Anchor.Y - Step, YM) && SampleCached(Anchor.X, Anchor.Y + Step, YP))
                {
                    const float DX = (XP - XM) / (2.0f * Step), DY = (YP - YM) / (2.0f * Step);
                    const float Magnitude = std::sqrt(DX * DX + DY * DY);
                    if (Degrees(std::atan(Magnitude)) <= S.MaxSlopeDegrees)
                    {
                        Item.TerrainNormal = {-DX, -DY, 1.0f};
                        const float Length = std::sqrt(1.0f + Magnitude * Magnitude);
                        Item.TerrainNormal.X /= Length; Item.TerrainNormal.Y /= Length; Item.TerrainNormal.Z /= Length;
                        Item.Location.Z += DX * (Item.Location.X - Anchor.X) + DY * (Item.Location.Y - Anchor.Y);
                    }
                }
            }
            Item.bTerrainProjected = true;
        }
        Items.swap(Expanded);
    }

    struct FTerrainIndex
    {
        float CellSize = 1000.0f;
        std::map<std::pair<int, int>, std::vector<std::size_t>> Items;
        std::map<std::pair<int, int>, std::vector<std::size_t>> StreamSegments;
        std::vector<std::pair<FVector3, FVector3>> Stream;

        FTerrainIndex(const FSettings& S, const std::vector<FItem>& InItems)
        {
            CellSize = std::max(400.0f, S.DeformationBlendWidth + std::max(S.BuildingPadRadius + 400.0f, S.StreamWidth * 0.5f + S.StreamBankWidth));
            const auto Add = [&](std::map<std::pair<int, int>, std::vector<std::size_t>>& Map, std::size_t Index, const FVector3& A, const FVector3& B, float Padding)
            {
                const int X0 = static_cast<int>(std::floor((std::min(A.X, B.X) - Padding) / CellSize));
                const int X1 = static_cast<int>(std::floor((std::max(A.X, B.X) + Padding) / CellSize));
                const int Y0 = static_cast<int>(std::floor((std::min(A.Y, B.Y) - Padding) / CellSize));
                const int Y1 = static_cast<int>(std::floor((std::max(A.Y, B.Y) + Padding) / CellSize));
                if (static_cast<long long>(X1 - X0 + 1) * static_cast<long long>(Y1 - Y0 + 1) > 100000) return;
                for (int X = X0; X <= X1; ++X) for (int Y = Y0; Y <= Y1; ++Y) Map[{X, Y}].push_back(Index);
            };
            for (std::size_t Index = 0; Index < InItems.size(); ++Index)
            {
                const FItem& Item = InItems[Index];
                if (Item.Role == ERole::Road)
                {
                    FVector3 A, B;
                    if (ItemSegment(Item, A, B)) Add(Items, Index, A, B, ItemWidth(Item) * 0.5f + S.DeformationBlendWidth);
                }
                else if (IsPrimaryHouse(Item.Role) && Item.HouseIndex >= 0)
                {
                    const float Radius = std::max(Item.Scale.X, Item.Scale.Y) * 50.0f + S.BuildingPadRadius + S.DeformationBlendWidth;
                    Add(Items, Index, Item.HouseAnchor, Item.HouseAnchor, Radius);
                }
            }
            if (HasStream(S))
            {
                const std::size_t Count = S.Stream.bClosed ? S.Stream.Points.size() : S.Stream.Points.size() - 1;
                for (std::size_t Index = 0; Index < Count; ++Index)
                {
                    const FVector3& A = S.Stream.Points[Index]; const FVector3& B = S.Stream.Points[(Index + 1) % S.Stream.Points.size()];
                    Stream.push_back({A, B});
                    Add(StreamSegments, Stream.size() - 1, A, B, S.StreamWidth * 0.5f + S.DeformationBlendWidth);
                }
            }
        }

        std::pair<int, int> Key(const FVector3& P) const { return {static_cast<int>(std::floor(P.X / CellSize)), static_cast<int>(std::floor(P.Y / CellSize))}; }
        const std::vector<std::size_t>* At(const FVector3& P) const { const auto Found = Items.find(Key(P)); return Found == Items.end() ? nullptr : &Found->second; }
        FClosest ClosestStream(const FVector3& P) const
        {
            FClosest Result;
            const auto Found = StreamSegments.find(Key(P));
            if (Found == StreamSegments.end()) return Result;
            for (std::size_t Index : Found->second)
            {
                FClosest Candidate = ClosestSegment(P, Stream[Index].first, Stream[Index].second);
                if (Candidate.Distance < Result.Distance) { Candidate.Segment = static_cast<int>(Index); Result = Candidate; }
            }
            return Result;
        }
    };

    struct FTerrainInfluence
    {
        float Weight = 0.0f;
        float Target = 0.0f;
        int Priority = 0;
    };

    template <typename TSample>
    inline FTerrainInfluence EvaluateTerrain(const FSettings& S, const std::vector<FItem>& Items, const FVector3& P, TSample&& Sample, float OriginHeight, const FTerrainIndex* Index = nullptr)
    {
        FTerrainInfluence Result;
        float Total = 0.0f, WeightedTarget = 0.0f;
        const auto Apply = [&](float Weight, float Target, int Priority)
        {
            if (Weight <= 0.0f) return;
            const float Contribution = Weight * (Priority >= 4 ? 2.0f : 1.0f);
            WeightedTarget += Contribution * Target;
            Total += Contribution;
            Result.Weight = std::max(Result.Weight, Weight);
            Result.Priority = std::max(Result.Priority, Priority);
            Result.Target = WeightedTarget / Total;
        };
        if (S.DeformationMode == EDeformationMode::FlattenSettlement)
        {
            const float Radius = std::sqrt(P.X * P.X + (IsWaltLarge(S.Format) ? P.Y * P.Y / (WaltAspect * WaltAspect) : P.Y * P.Y));
            Apply(SmoothStep(S.Radius, S.Radius + S.DeformationBlendWidth, Radius), OriginHeight + S.FlattenHeightOffset, 1);
            return Result;
        }
        const bool bRoads = S.DeformationMode == EDeformationMode::Roads || S.DeformationMode == EDeformationMode::RoadsAndStream || S.DeformationMode == EDeformationMode::RoadsPadsAndStream;
        const bool bPads = S.DeformationMode == EDeformationMode::BuildingPads || S.DeformationMode == EDeformationMode::RoadsPadsAndStream;
        const bool bStream = S.DeformationMode == EDeformationMode::RoadsAndStream || S.DeformationMode == EDeformationMode::RoadsPadsAndStream || S.DeformationMode == EDeformationMode::StreamOnly;
        if (bStream && HasStream(S))
        {
            const FClosest Closest = Index ? Index->ClosestStream(P) : ClosestPath(P, S.Stream);
            if (Closest.Segment >= 0)
            {
                const float Weight = SmoothStep(S.StreamWidth * 0.5f, S.StreamWidth * 0.5f + S.DeformationBlendWidth, Closest.Distance);
                Apply(Weight, Sample(P.X, P.Y) - S.StreamDepth, 2);
            }
        }
        const std::vector<std::size_t>* Candidates = Index ? Index->At(P) : nullptr;
        if (Index && !Candidates) return Result;
        const std::size_t Count = Index ? Candidates->size() : Items.size();
        for (std::size_t Position = 0; Position < Count; ++Position)
        {
            const FItem& Item = Items[Index ? (*Candidates)[Position] : Position];
            if (bRoads && Item.Role == ERole::Road)
            {
                FVector3 A, B;
                if (!ItemSegment(Item, A, B)) continue;
                const FClosest Closest = ClosestSegment(P, A, B);
                const float Width = ItemWidth(Item) * 0.5f;
                const float Weight = SmoothStep(Width, Width + S.DeformationBlendWidth, Closest.Distance);
                if (Weight <= 0.0f) continue;
                const float HA = Sample(A.X, A.Y), HB = Sample(B.X, B.Y);
                Apply(Weight, HA + (HB - HA) * Closest.T + S.LandscapeOffset, 3);
            }
            else if (bPads && IsPrimaryHouse(Item.Role) && Item.HouseIndex >= 0)
            {
                const FVector3 Local = RotateLocal(Subtract(P, Item.HouseAnchor), -Item.Yaw);
                float ShapeWidth = 640.0f, ShapeDepth = 460.0f;
                HouseShapeDims(Item.HouseIndex, ShapeWidth, ShapeDepth);
                const float Width = Item.Scale.X * 100.0f;
                const float Depth = Item.Scale.Y * 100.0f;
                const float DX = std::max(0.0f, std::abs(Local.X) - Width * 0.5f);
                const float DY = std::max(0.0f, std::abs(Local.Y) - Depth * 0.5f);
                const float Distance = std::sqrt(DX * DX + DY * DY);
                const float Weight = SmoothStep(S.BuildingPadRadius, S.BuildingPadRadius + S.DeformationBlendWidth, Distance);
                if (Weight <= 0.0f) continue;
                Apply(Weight, Sample(Item.HouseAnchor.X, Item.HouseAnchor.Y) + S.LandscapeOffset, 4);
            }
        }
        return Result;
    }
}
