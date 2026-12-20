#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>
#include <utility>
#include <vector>

// Included after MedievalVillageEnvironment.h. The dressing pass uses the final house
// anchors, procedural roads and splines, and never changes the base layout or mesh choices.
namespace MedievalVillage::Layout
{
    struct FDressingGrid
    {
        static constexpr float Cell = 1000.0f;
        std::map<std::pair<int, int>, std::vector<std::size_t>> Entries;

        static std::pair<int, int> Key(const FVector3& P)
        {
            return {static_cast<int>(std::floor(P.X / Cell)), static_cast<int>(std::floor(P.Y / Cell))};
        }

        void Add(std::size_t Index, const FVector3& A, const FVector3& B, float Padding)
        {
            const int X0 = static_cast<int>(std::floor((std::min(A.X, B.X) - Padding) / Cell));
            const int X1 = static_cast<int>(std::floor((std::max(A.X, B.X) + Padding) / Cell));
            const int Y0 = static_cast<int>(std::floor((std::min(A.Y, B.Y) - Padding) / Cell));
            const int Y1 = static_cast<int>(std::floor((std::max(A.Y, B.Y) + Padding) / Cell));
            for (int X = X0; X <= X1; ++X) for (int Y = Y0; Y <= Y1; ++Y) Entries[{X, Y}].push_back(Index);
        }

        template <typename TVisit>
        bool Any(const FVector3& P, TVisit&& Visit) const
        {
            const auto K = Key(P);
            for (int X = K.first - 1; X <= K.first + 1; ++X) for (int Y = K.second - 1; Y <= K.second + 1; ++Y)
            {
                const auto Found = Entries.find({X, Y});
                if (Found == Entries.end()) continue;
                for (std::size_t Index : Found->second) if (Visit(Index)) return true;
            }
            return false;
        }
    };

    struct FDressingObstacle
    {
        FItem Item;
        FVector3 A, B;
        float Radius = 0.0f;
        bool bSegment = false;
        bool bCircle = false;
    };

    inline bool DressingObstacle(ERole Role)
    {
        switch (Role)
        {
            case ERole::CityWall: case ERole::CityGate: case ERole::CityTower: case ERole::Tower: case ERole::TowerWall:
            case ERole::Well: case ERole::WellBase: case ERole::WellPost:
            case ERole::Landmark: case ERole::Chapel: case ERole::Civic: case ERole::Station: case ERole::Industrial:
            case ERole::MarketStall: case ERole::Vein: case ERole::Crane: case ERole::Kiln: case ERole::FireRedoubt:
            case ERole::Spire: case ERole::Mill: case ERole::Mine: case ERole::Hospital: case ERole::Oko: case ERole::Cistern:
            case ERole::MetalCore: case ERole::Tree: case ERole::Trunk: case ERole::Fence: case ERole::FenceRail:
            case ERole::FencePost: case ERole::Crate: case ERole::Barrel: case ERole::Bench: case ERole::Lantern:
            case ERole::Sign: case ERole::Awning: case ERole::Water: case ERole::CanalBank: case ERole::Rail:
            case ERole::Bridge: case ERole::Dock: case ERole::Lake: case ERole::Ferry: case ERole::Boardwalk: case ERole::Platform:
            case ERole::Shed: case ERole::YardFence: case ERole::Planter: case ERole::Garden: case ERole::WoodPile:
            case ERole::Cart: case ERole::MarketGoods: case ERole::Fountain: case ERole::Bollard: case ERole::NoticeBoard:
            case ERole::HayBale: case ERole::Sack: case ERole::StreetLantern: case ERole::StreetBench:
            case ERole::StreetCurb: case ERole::StreetPaving: case ERole::YardDeck: return true;
            default: return IsPrimaryHouse(Role);
        }
    }

    inline FDressingObstacle DressingShape(const FItem& Item)
    {
        FDressingObstacle Shape; Shape.Item = Item;
        if (IsPrimaryHouse(Item.Role))
        {
            Shape.A = Shape.B = Item.HouseAnchor;
            Shape.Radius = std::sqrt(HouseFront(Item) * HouseFront(Item) + HouseSide(Item) * HouseSide(Item)) * 0.5f;
        }
        else if (Item.Role == ERole::Cart || Item.Role == ERole::Shed)
        {
            Shape.A = Shape.B = Item.Location;
            const float X = Item.Scale.X * (Item.Role == ERole::Cart ? 95.0f : 55.0f), Y = Item.Scale.Y * 55.0f;
            Shape.Radius = std::sqrt(X * X + Y * Y);
        }
        else if (Item.Role == ERole::YardFence && Item.Scale.X == Item.Scale.Y && Item.Scale.Y == Item.Scale.Z)
        {
            const FVector3 D = Polar(Item.Scale.X * 100.0f, Item.Yaw);
            Shape.A = Subtract(Item.Location, D); Shape.B = Add(Item.Location, D);
            Shape.bSegment = true; Shape.Radius = Item.Scale.Y * 15.0f;
        }
        else if (Item.Role == ERole::Lake || Item.Role == ERole::Well || Item.Role == ERole::WellBase || Item.Role == ERole::Fountain || Item.Role == ERole::Bollard || Item.Role == ERole::Tree || Item.Role == ERole::Trunk || Item.Role == ERole::Barrel || Item.Role == ERole::Planter || Item.Role == ERole::Sack)
        {
            Shape.A = Shape.B = Item.Location;
            Shape.bCircle = true;
            Shape.Radius = std::max(Item.Scale.X, Item.Scale.Y) * 50.0f;
            if (Item.Role == ERole::Well || Item.Role == ERole::Tree || Item.Role == ERole::Trunk) Shape.Radius = std::max(Shape.Radius, 90.0f);
        }
        else if (ItemSegment(Item, Shape.A, Shape.B))
        {
            Shape.bSegment = true; Shape.Radius = ItemWidth(Item) * 0.5f;
        }
        else
        {
            Shape.A = Shape.B = Item.Location;
            Shape.Radius = 50.0f * std::sqrt(Item.Scale.X * Item.Scale.X + Item.Scale.Y * Item.Scale.Y);
            if (Item.Role == ERole::Tower || Item.Role == ERole::CityTower) Shape.Radius = std::max(Shape.Radius, 150.0f);
        }
        return Shape;
    }

    struct FDressingRoad
    {
        std::size_t Index = 0;
        std::uint32_t Priority = 0;
        bool bSpline = false;
        bool bMajor = false;
        std::vector<float> Samples;
    };

    inline std::vector<float> DressingRoadSamples(float Length, float Density)
    {
        if (!std::isfinite(Length) || Length <= 0.0f) return {};
        const int Requested = static_cast<int>(std::ceil(std::min(Length, 1400.0f * 14.0f) / 1400.0f));
        const int BaseParts = ClampInt(Requested, 1, 8), FineParts = Density >= 1.5f ? ClampInt(Requested, 1, 14) : BaseParts;
        // Preserve coarse positions even when a long road gains a finer partition at higher density.
        std::vector<float> Samples;
        for (int Part = 0; Part < BaseParts; ++Part) Samples.push_back((static_cast<float>(Part) + 0.5f) / static_cast<float>(BaseParts));
        if (Density >= 0.75f) for (int Part = 1; Part < BaseParts; ++Part) Samples.push_back(static_cast<float>(Part) / static_cast<float>(BaseParts));
        if (Density >= 1.5f)
        {
            if (FineParts != BaseParts) for (int Part = 0; Part < FineParts; ++Part) Samples.push_back((static_cast<float>(Part) + 0.5f) / static_cast<float>(FineParts));
            for (int Part = 0; Part < FineParts; ++Part) { Samples.push_back((static_cast<float>(Part) + 0.25f) / static_cast<float>(FineParts)); Samples.push_back((static_cast<float>(Part) + 0.75f) / static_cast<float>(FineParts)); }
        }
        if (Density >= 1.9f) for (int Part = 0; Part < FineParts; ++Part) { Samples.push_back((static_cast<float>(Part) + 0.125f) / static_cast<float>(FineParts)); Samples.push_back((static_cast<float>(Part) + 0.375f) / static_cast<float>(FineParts)); Samples.push_back((static_cast<float>(Part) + 0.625f) / static_cast<float>(FineParts)); Samples.push_back((static_cast<float>(Part) + 0.875f) / static_cast<float>(FineParts)); }
        std::vector<float> Spaced;
        for (float Sample : Samples)
        {
            bool bNear = false;
            for (float Other : Spaced) if (std::abs(Sample - Other) * Length < 155.0f) { bNear = true; break; }
            if (!bNear) Spaced.push_back(Sample);
        }
        return Spaced;
    }

    inline bool DressingHits(const FDressingObstacle& Shape, const FVector3& P, float Radius)
    {
        const FItem& Item = Shape.Item;
        if (IsPrimaryHouse(Item.Role))
        {
            const FVector3 Local = RotateLocal(Subtract(P, Item.HouseAnchor), -Item.Yaw);
            return std::abs(Local.X) < HouseFront(Item) * 0.5f + Radius + 18.0f && std::abs(Local.Y) < HouseSide(Item) * 0.5f + Radius + 18.0f;
        }
        if (Item.Role == ERole::Cart || Item.Role == ERole::Shed)
        {
            const FVector3 Local = RotateLocal(Subtract(P, Item.Location), -Item.Yaw);
            return std::abs(Local.X) < Item.Scale.X * (Item.Role == ERole::Cart ? 95.0f : 55.0f) + Radius && std::abs(Local.Y) < Item.Scale.Y * 55.0f + Radius;
        }
        if (Shape.bSegment) return ClosestSegment(P, Shape.A, Shape.B).Distance < Shape.Radius + Radius;
        if (Shape.bCircle) return Distance2D(P, Shape.A) < Shape.Radius + Radius;
        const FVector3 Local = RotateLocal(Subtract(P, Item.Location), -Item.Yaw);
        return std::abs(Local.X) < Item.Scale.X * 50.0f + Radius && std::abs(Local.Y) < Item.Scale.Y * 50.0f + Radius;
    }

    inline void BuildDressing(const FSettings& S, std::vector<FItem>& Items)
    {
        if (S.SettlementDensity <= 0.0f || (!S.bCourtyards && (!S.bStreetFurniture || !S.bRoads))) return;
        const std::vector<FRoadGeometry> Roads = CollectRoads(S, Items);
        FDressingGrid RoadGrid, ObstacleGrid;
        std::vector<FDressingObstacle> Obstacles;
        std::vector<FItem> Houses, Plazas;
        for (std::size_t I = 0; I < Roads.size(); ++I) RoadGrid.Add(I, Roads[I].A, Roads[I].B, Roads[I].Width * 0.5f + 350.0f);
        const auto AddObstacle = [&](const FItem& Item)
        {
            if (!DressingObstacle(Item.Role)) return;
            const std::size_t Index = Obstacles.size();
            Obstacles.push_back(DressingShape(Item));
            const FDressingObstacle& Shape = Obstacles.back();
            ObstacleGrid.Add(Index, Shape.A, Shape.B, Shape.Radius + 180.0f);
        };
        for (const FItem& Item : Items)
        {
            if (IsPrimaryHouse(Item.Role) && Item.HouseIndex >= 0) Houses.push_back(Item);
            if (Item.Role == ERole::Plaza || Item.Role == ERole::DistrictPlaza) Plazas.push_back(Item);
            AddObstacle(Item);
        }
        const auto RoadBlockedAt = [&](const FVector3& P, float Radius, int Ignore = -1)
        {
            return RoadGrid.Any(P, [&](std::size_t Index)
            {
                if (static_cast<int>(Index) == Ignore) return false;
                const FRoadGeometry& Road = Roads[Index];
                return ClosestSegment(P, Road.A, Road.B).Distance < Road.Width * 0.5f + Radius;
            });
        };
        const auto Hit = [&](const FVector3& P, float Radius)
        {
            return ObstacleGrid.Any(P, [&](std::size_t Index) { return DressingHits(Obstacles[Index], P, Radius); });
        };
        const auto PlazaBlocked = [&](const FVector3& P, float Radius)
        {
            for (const FItem& Plaza : Plazas)
            {
                const float R = std::max(Plaza.Scale.X, Plaza.Scale.Y) * 50.0f;
                if (Distance2D(P, Plaza.Location) < R + Radius) return true;
            }
            return false;
        };
        int Serial = 0;
        const auto Emit = [&](ERole Role, const FVector3& P, const FVector3& Scale, float Yaw = 0.0f, const FItem* House = nullptr, bool bSplineRoad = false, float SplineBaseZ = 0.0f, const FItem* Plaza = nullptr)
        {
            FItem Item{Role, P, Scale, 0.0f, Yaw, 0.0f, PointSeed(S.Seed, 700000 + Serial++), House ? House->District : DistrictFor(S, P), House ? House->HouseIndex : -1, House ? House->HouseAnchor : FVector3{}};
            Item.DistrictType = DistrictTypeFor(S, Item.District);
            if (House) { Item.HouseVariant = House->HouseVariant; Item.Architecture = House->Architecture; Item.bYardDressing = true; }
            if (bSplineRoad) { Item.bDressingFromSpline = true; Item.SplineOffset = P.Z - SplineBaseZ; }
            if (Plaza) { Item.bDressingFromPlaza = true; Item.DressingAnchor = Plaza->Location; }
            Items.push_back(Item);
            if (Role != ERole::YardSupport) AddObstacle(Item);
        };
        const auto Clear = [&](const FVector3& P, float Radius, bool bYard)
        {
            if (PathBlocked(S, P, Radius + (bYard ? 35.0f : 15.0f)) || RoadBlockedAt(P, Radius + (bYard ? 45.0f : 15.0f)) || Hit(P, Radius)) return false;
            return !bYard || !PlazaBlocked(P, Radius + 35.0f);
        };

        if (S.bCourtyards)
        {
            for (const FItem& House : Houses)
            {
                if (HasWholeHouse(S, House.HouseIndex, House.District) || S.bHouseFloorWhole) continue;
                const float Front = HouseFront(House) * 0.5f, Side = HouseSide(House) * 0.5f;
                const float Scale = House.Scale.X / 4.0f; // scene units -> legacy lot factor (400 uu base)
                const bool bMarsh = S.Format == EFormat::VillageMarsh;
                const int Pick = House.HouseIndex % 6;
                const EDistrictType Type = House.DistrictType;
                const auto Variation = [&](int Slot) { return Unit(S.Seed, 710000 + House.HouseIndex * 8 + Slot); };
                const auto SideProp = [&](int Slot, ERole Preferred)
                {
                    if (Variation(Slot) >= 0.35f) return Preferred;
                    return Preferred == ERole::Planter ? ERole::HayBale : ERole::Planter;
                };
                const auto At = [&](float X, float Y) { return Add(House.HouseAnchor, RotateLocal({X, Y, 0.0f}, House.Yaw)); };
                const float Back = Front + 140.0f * Scale;
                const float SideOffset = Side + 120.0f * Scale;
                const float YardX = -Front - 315.0f * Scale;
                struct FCandidate { float X, Y, Radius; ERole Role; FVector3 Scale; float Yaw; bool bProp; float Tier; };
                const FCandidate Candidates[] = {
                    {-Back, 0.0f, 70.0f * Scale, Pick == 0 ? ERole::Shed : (Type == EDistrictType::Market || Type == EDistrictType::Harbor ? ERole::MarketGoods : (Pick % 2 ? ERole::WoodPile : ERole::Garden)), {1.25f * Scale, 1.10f * Scale, 1.05f * Scale}, 0.0f, Pick != 0, 0.0f},
                    {-Back + 35.0f * Scale, 140.0f * Scale, 48.0f * Scale, Pick % 2 ? ERole::Planter : ERole::WoodPile, {0.85f * Scale, 0.85f * Scale, 0.65f * Scale}, 0.0f, true, 0.5f},
                    {-65.0f * Scale, -SideOffset, 50.0f * Scale, Pick % 3 == 0 ? ERole::Garden : SideProp(2, ERole::Planter), {0.95f * Scale, 0.95f * Scale, 0.70f * Scale}, 0.0f, true, 0.75f},
                    {-Back + 35.0f * Scale, -140.0f * Scale, 45.0f * Scale, Type == EDistrictType::Industrial || Type == EDistrictType::Military ? ERole::Sack : ERole::HayBale, {0.80f * Scale, 0.75f * Scale, 0.65f * Scale}, 0.0f, true, 1.0f},
                    {YardX, 90.0f * Scale, 65.0f * Scale, Pick % 2 ? ERole::Cart : ERole::Shed, {1.20f * Scale, 1.05f * Scale, 1.0f * Scale}, 180.0f, Pick % 2 != 0, 1.25f},
                    {-65.0f * Scale, SideOffset, 45.0f * Scale, SideProp(5, Pick % 2 ? ERole::HayBale : ERole::Planter), {0.85f * Scale, 0.85f * Scale, 0.65f * Scale}, 0.0f, true, 1.5f},
                    {-Front - 90.0f * Scale, Side + 125.0f * Scale, 42.0f * Scale, ERole::Sack, {0.75f * Scale, 0.75f * Scale, 0.75f * Scale}, 0.0f, true, 1.75f}
                };
                bool bYard = false;
                int CandidateIndex = 0;
                for (const FCandidate& C : Candidates)
                {
                    const int Current = CandidateIndex++;
                    if (S.SettlementDensity < C.Tier || (C.bProp && !S.bProps) || (bMarsh && (!S.bRoads || Current > 3))) continue;
                    float X = C.X, Y = C.Y;
                    if (bMarsh)
                    {
                        X = Current < 2 ? 20.0f * Scale : 100.0f * Scale;
                        Y = (Current % 2 ? -1.0f : 1.0f) * (SideOffset + (Current < 2 ? 0.0f : 175.0f * Scale));
                    }
                    FVector3 ItemScale = C.Scale;
                    if (C.Role == ERole::Shed) ItemScale = {1.65f * Scale, 1.45f * Scale, 1.65f * Scale};
                    if (C.Role == ERole::Garden) ItemScale = {1.45f * Scale, 1.25f * Scale, 0.65f * Scale};
                    if (C.Role == ERole::Cart) ItemScale = {1.35f * Scale, 1.05f * Scale, 0.85f * Scale};
                    if (C.Role == ERole::MarketGoods) ItemScale = {1.30f * Scale, 1.0f * Scale, 0.70f * Scale};
                    if (C.Role == ERole::WoodPile) ItemScale = {1.05f * Scale, 1.10f * Scale, 0.85f * Scale};
                    float Radius = std::max(C.Radius, std::max(ItemScale.X, ItemScale.Y) * 50.0f);
                    if (C.Role == ERole::Shed) Radius = std::max(Radius, 91.0f * Scale);
                    if (C.Role == ERole::Cart) Radius = std::max(Radius, 130.0f * Scale);
                    if (bMarsh) Radius = std::max(Radius, std::max(1.8f, std::max(ItemScale.X, ItemScale.Y) + 0.55f) * 50.0f);
                    FVector3 P = At(X, Y);
                    if (!Clear(P, Radius, true))
                    {
                        if (bMarsh) continue; // Decks use fixed side positions above the boardwalk network.
                        const auto Try = [&](float NewY)
                        {
                            const FVector3 Candidate = At(C.X, NewY);
                            if (!Clear(Candidate, Radius, true)) return false;
                            X = C.X; Y = NewY; P = Candidate; return true;
                        };
                        if (C.Y == 0.0f)
                        {
                            const float SideSign = Variation(7) < 0.5f ? -1.0f : 1.0f;
                            if (!Try(SideSign * 140.0f * Scale) && !Try(-SideSign * 140.0f * Scale)) continue;
                        }
                        else if (!Try(-C.Y)) continue;
                    }
                    P.Z += ItemScale.Z * 50.0f;
                    float Yaw = C.Yaw;
                    if (C.Role == ERole::Shed && !bMarsh) Yaw = 180.0f; // Keep the doorway away from the house.
                    if ((C.Role == ERole::Planter || C.Role == ERole::HayBale || C.Role == ERole::Sack) && ItemScale.X == ItemScale.Y)
                        Yaw += 90.0f * static_cast<float>(static_cast<int>(Variation(Current) * 4.0f) % 4);
                    Emit(C.Role, P, ItemScale, House.Yaw + Yaw, &House); bYard = true;
                    if (bMarsh)
                    {
                        const float DeckX = std::max(1.8f, ItemScale.X + 0.55f), DeckY = std::max(1.8f, ItemScale.Y + 0.55f);
                        Emit(ERole::YardDeck, {P.X, P.Y, House.HouseAnchor.Z - 10.0f}, {DeckX, DeckY, 0.20f}, House.Yaw, &House);
                        for (int LegX = -1; LegX <= 1; LegX += 2) for (int LegY = -1; LegY <= 1; LegY += 2)
                        {
                            const FVector3 Leg = At(X + static_cast<float>(LegX) * (DeckX * 50.0f - 20.0f), Y + static_cast<float>(LegY) * (DeckY * 50.0f - 20.0f));
                            Emit(ERole::YardSupport, {Leg.X, Leg.Y, Leg.Z * 0.5f - 10.0f}, {0.22f * Scale, 0.22f * Scale, (Leg.Z - 20.0f) / 100.0f}, House.Yaw, &House);
                        }
                    }
                }
                if (!bYard || !S.bFences || bMarsh) continue;
                const int SideIndex = Pick % 2 ? -1 : 1;
                for (int Part = 0; Part < (S.SettlementDensity >= 1.9f ? 3 : (S.SettlementDensity >= 1.5f ? 2 : 1)); ++Part)
                {
                    const float X = -65.0f * Scale - static_cast<float>(Part) * (S.bFenceWhole ? 210.0f * S.FenceScale : 125.0f * Scale);
                    const float Y = static_cast<float>(SideIndex) * (Side + 175.0f * Scale);
                    FVector3 P = At(X, Y);
                    const float FenceRadius = S.bFenceWhole ? 100.0f * S.FenceScale : 62.5f * Scale;
                    // The flank can run into the street corridor or the neighbour lot on wide rings,
                    // so the run steps deeper behind the house before giving up on the yard.
                    bool bFencePlaced = Clear(P, FenceRadius, true);
                    for (int Attempt = 1; Attempt < 4 && !bFencePlaced; ++Attempt)
                    {
                        const float TryX = X - static_cast<float>(Attempt / 2) * 140.0f * Scale;
                        const float TryY = (Attempt % 2 ? -Y : Y);
                        const FVector3 Candidate = At(TryX, TryY);
                        if (!Clear(Candidate, FenceRadius, true)) continue;
                        P = Candidate;
                        bFencePlaced = true;
                    }
                    if (!bFencePlaced) continue;
                    if (!S.bFenceWhole) P.Z += 50.0f * S.FenceScale;
                    Emit(ERole::YardFence, P, S.bFenceWhole ? FVector3{S.FenceScale, S.FenceScale, S.FenceScale} : FVector3{1.25f * Scale, 0.35f * S.FenceScale, 0.9f * S.FenceScale}, House.Yaw, &House);
                }
            }
        }

        if (!S.bStreetFurniture || !S.bRoads) return;
        for (std::size_t PlazaIndex = 0; PlazaIndex < Plazas.size(); ++PlazaIndex)
        {
            const FItem& Plaza = Plazas[PlazaIndex];
            const float Radius = std::max(Plaza.Scale.X, Plaza.Scale.Y) * 50.0f;
            const float Base = Plaza.Location.Z + Plaza.Scale.Z * 50.0f;
            const int Count = Radius < 500.0f ? 4 : (Radius < 2000.0f ? 6 : 8);
            const int PublicCount = S.SettlementDensity < 0.5f ? 2 : Count;
            // The top tier earns a denser plaza ring so public dressing keeps growing past 1.5.
            const int Extra = S.SettlementDensity >= 1.9f ? 8 : (S.SettlementDensity >= 1.5f ? 4 : 0);
            const auto Public = [&](ERole Role, float Angle, float R, const FVector3& Scale, float RadiusClear, float Yaw = 0.0f)
            {
                FVector3 P = Add(Plaza.Location, Polar(R, Angle)); P.Z = Base + Scale.Z * 50.0f;
                if (!Clear(P, RadiusClear, false)) return false;
                Emit(Role, P, Scale, Yaw, nullptr, false, 0.0f, &Plaza);
                return true;
            };
            bool bFountain = false;
            if (S.bProps && S.bWater && S.SettlementDensity >= 0.75f && Radius > 280.0f && PlazaIndex % 2 == 0)
                bFountain = Public(ERole::Fountain, 45.0f, Radius * 0.72f, {1.25f, 1.25f, 1.10f}, 70.0f);
            for (int Index = 0; Index < PublicCount + Extra; ++Index)
            {
                const bool bExtra = Index >= PublicCount;
                const int Slot = bExtra ? Index - PublicCount : Index;
                // The fountain owns the 45-degree slot; the extra ring fills the gap it leaves.
                if (bFountain && !bExtra && Slot == 0) continue;
                const float Angle = 45.0f + 360.0f * (static_cast<float>(Slot) + (bExtra ? 0.5f : 0.0f)) / static_cast<float>(Count);
                const float R = Radius * (bExtra ? 0.65f : 0.78f);
                const int Kind = (Slot + static_cast<int>(PlazaIndex)) % 4;
                if (S.bDetails && (Kind == 0 || Kind == 3))
                {
                    if (Kind == 0) Public(ERole::StreetLantern, Angle, R, {0.65f, 0.65f, 2.25f}, 32.0f, Angle + 90.0f);
                    else Public(ERole::Bollard, Angle, R, {0.65f, 0.65f, 0.90f}, 28.0f);
                }
                if (S.bProps && (Kind == 1 || Kind == 2))
                {
                    if (Kind == 1) Public(ERole::StreetBench, Angle, R, {1.10f, 0.75f, 0.75f}, 48.0f, Angle + 90.0f);
                    else Public(ERole::Planter, Angle, R, {0.90f, 0.90f, 0.70f}, 48.0f, Angle);
                }
                if (S.bDetails && S.SettlementDensity >= 1.0f && !bExtra && Index % 2 == 0)
                    Public(ERole::StreetPaving, Angle + 11.0f, R * 0.87f, {1.05f, 0.80f, 0.08f}, 8.0f, Angle + 90.0f);
            }
            if (S.bProps && S.SettlementDensity >= 1.25f && Radius > 350.0f)
                Public(ERole::NoticeBoard, 225.0f, Radius * 0.76f, {1.10f, 0.65f, 1.25f}, 48.0f, 45.0f);
        }

        std::vector<FDressingRoad> Order;
        const bool bShuffleRoads = std::count_if(Roads.begin(), Roads.end(), [](const FRoadGeometry& Road) { return !Road.bSpline; }) > 8;
        for (std::size_t I = 0; I < Roads.size(); ++I)
        {
            const FRoadGeometry& Road = Roads[I];
            const float Length = Distance2D(Road.A, Road.B);
            if (Length < 280.0f || (Length < 650.0f && !Road.bSpline && S.SettlementDensity < 1.5f && I % 4 != 0)) continue;
            FDressingRoad Entry;
            Entry.Index = I; Entry.bSpline = Road.bSpline; Entry.bMajor = Road.Width >= S.StreetWidth * 0.99f;
            Entry.Priority = bShuffleRoads ? Hash(S.Seed, 730000 + static_cast<int>(I)) : static_cast<std::uint32_t>(I);
            Entry.Samples = DressingRoadSamples(Length, S.SettlementDensity);
            if (!Entry.Samples.empty()) Order.push_back(std::move(Entry));
        }
        // Splines retain input priority; large procedural networks are interleaved rather than consumed by generation order.
        std::stable_sort(Order.begin(), Order.end(), [](const FDressingRoad& A, const FDressingRoad& B)
        {
            if (A.bSpline != B.bSpline) return A.bSpline;
            if (A.bSpline) return A.Index < B.Index;
            if (A.bMajor != B.bMajor) return A.bMajor;
            return A.Priority < B.Priority;
        });
        std::size_t MaxSamples = 0;
        for (const FDressingRoad& Entry : Order) MaxSamples = std::max(MaxSamples, Entry.Samples.size());
        int Budget = S.SettlementDensity >= 1.9f ? 720 : (S.SettlementDensity >= 1.5f ? 480 : (S.SettlementDensity >= 0.75f ? 240 : 80));
        // Round-robin: every eligible road gets a first sample before longer roads consume extra tiers.
        for (std::size_t Part = 0; Part < MaxSamples && Budget > 0; ++Part) for (const FDressingRoad& Entry : Order)
        {
            if (Budget <= 0) break;
            if (Part >= Entry.Samples.size()) continue;
            const int I = static_cast<int>(Entry.Index); const FRoadGeometry& Road = Roads[Entry.Index];
            const FVector3 D = ClosestSegment(Road.A, Road.A, Road.B).Direction;
            const FVector3 N{-D.Y, D.X, 0.0f};
            const float Yaw = Degrees(std::atan2(D.Y, D.X));
            const FVector3 Mid = Lerp(Road.A, Road.B, Entry.Samples[Part]);
            for (int Side = -1; Side <= 1 && Budget > 0; Side += 2)
            {
                const int Code = (I + static_cast<int>(Part) + (Side > 0 ? 1 : 0)) % 5;
                const bool bProp = S.bProps && (Code == 1 || Code == 2 || Code == 4);
                const bool bDetail = S.bDetails && (Code == 0 || Code == 3);
                const bool bCurb = S.bDetails && (Code == 0 || Code == 2 || Code == 4);
                const bool bPaving = S.bDetails && (Code == 1 || Code == 3);
                if (!bProp && !bDetail && !bCurb && !bPaving) continue;
                const float Offset = Road.Width * 0.5f + 145.0f;
                FVector3 P = Add(Mid, {N.X * static_cast<float>(Side) * Offset, N.Y * static_cast<float>(Side) * Offset, 0.0f});
                const bool bFurnOk = !RoadBlockedAt(P, 65.0f, I) && !Hit(P, 60.0f) && !PathBlocked(S, P, 65.0f) && !PlazaBlocked(P, 35.0f);
                const FVector3 Curb = Add(Mid, {N.X * static_cast<float>(Side) * (Road.Width * 0.5f + 35.0f), N.Y * static_cast<float>(Side) * (Road.Width * 0.5f + 35.0f), 0.0f});
                const bool bCurbOk = !RoadBlockedAt(Curb, 20.0f, I) && !Hit(Curb, 15.0f) && !PathBlocked(S, Curb, 20.0f) && !PlazaBlocked(Curb, 15.0f);
                FVector3 Pavement = Add(Mid, {N.X * static_cast<float>(Side) * (Road.Width * 0.5f + 85.0f), N.Y * static_cast<float>(Side) * (Road.Width * 0.5f + 85.0f), 0.0f});
                const bool bPavOk = !RoadBlockedAt(Pavement, 25.0f, I) && !Hit(Pavement, 20.0f) && !PathBlocked(S, Pavement, 25.0f) && !PlazaBlocked(Pavement, 20.0f);
                if (!bFurnOk && !bCurbOk && !bPavOk) continue;
                --Budget;
                // The top density tier doubles the street layer: curbs and paving share the
                // sample but sit at their own offsets, so the public count keeps growing there
                // the furniture ring around an occupied spot cannot.
                const bool bDoubleStreet = S.SettlementDensity >= 1.9f;
                if (bCurb && bCurbOk) Emit(ERole::StreetCurb, {Curb.X, Curb.Y, Curb.Z + 9.0f}, {1.25f, 0.65f, 0.18f}, Yaw + (Side > 0 ? 0.0f : 180.0f), nullptr, Road.bSpline, Mid.Z);
                if ((bPaving || bDoubleStreet) && bPavOk)
                {
                    Emit(ERole::StreetPaving, {Pavement.X, Pavement.Y, Pavement.Z + 8.0f}, {1.25f, 0.95f, 0.08f}, Yaw, nullptr, Road.bSpline, Mid.Z);
                }
                if (bFurnOk)
                {
                    if (bDetail && Code == 0) Emit(ERole::StreetLantern, {P.X, P.Y, P.Z + 112.5f}, {0.65f, 0.65f, 2.25f}, Yaw, nullptr, Road.bSpline, Mid.Z);
                    if (bDetail && Code == 3) Emit(ERole::Bollard, {P.X, P.Y, P.Z + 45.0f}, {0.65f, 0.65f, 0.90f}, 0.0f, nullptr, Road.bSpline, Mid.Z);
                    if (bProp && Code == 1) Emit(ERole::StreetBench, {P.X, P.Y, P.Z + 37.5f}, {1.10f, 0.75f, 0.75f}, Yaw, nullptr, Road.bSpline, Mid.Z);
                    if (bProp && Code == 2) Emit(ERole::Planter, {P.X, P.Y, P.Z + 35.0f}, {0.90f, 0.90f, 0.70f}, Yaw, nullptr, Road.bSpline, Mid.Z);
                    if (bProp && Code == 4) Emit(ERole::NoticeBoard, {P.X, P.Y, P.Z + 62.5f}, {1.10f, 0.65f, 1.25f}, Yaw + 90.0f, nullptr, Road.bSpline, Mid.Z);
                }
            }
        }
    }
}
