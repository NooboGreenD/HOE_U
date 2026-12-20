#pragma once

// Included by MedievalVillageLayout.h after the shared types and helpers.
namespace MedievalVillage::Layout
{
    template <typename TEmit>
    void BuildCanonicalFeatures(const FSettings& S, TEmit&& Emit)
    {
        const EFormat F = S.Format;
        const float R = S.Radius;
        const float W = S.StreetWidth;
        int Serial = 100000;

        const auto Item = [&](ERole Role, FVector3 P, FVector3 Scale, float Pitch = 0.0f, float Yaw = 0.0f, float Roll = 0.0f, int HouseIndex = -1, const FVector3& HouseAnchor = {})
        {
            Emit(FItem{Role, P, Scale, Pitch, Yaw, Roll, PointSeed(S.Seed, Serial++), DistrictFor(S, P), HouseIndex, HouseAnchor, 0, EDistrictType::Residential, false});
        };
        const auto Segment = [&](ERole Role, FVector3 A, FVector3 B, float Width, float Height, float ZOffset = 0.0f)
        {
            const float DX = B.X - A.X, DY = B.Y - A.Y, DZ = B.Z - A.Z;
            const float Horizontal = std::sqrt(DX * DX + DY * DY);
            const float Length = std::sqrt(DX * DX + DY * DY + DZ * DZ);
            if (Length < 1.0f) return;
            Item(Role, {(A.X + B.X) * 0.5f, (A.Y + B.Y) * 0.5f, (A.Z + B.Z) * 0.5f + ZOffset},
                {Length / 100.0f, Width / 100.0f, Height / 100.0f}, Degrees(std::atan2(DZ, Horizontal)), Degrees(std::atan2(DY, DX)));
        };
        const auto Arc = [&](ERole Role, float Radius, float Start, float End, int Parts, float Width, float Height, float Z, float Oval = 1.0f)
        {
            Parts = ClampInt(Parts, 1, 64);
            for (int Index = 0; Index < Parts; ++Index)
            {
                const float A = Start + (End - Start) * static_cast<float>(Index) / static_cast<float>(Parts);
                const float B = Start + (End - Start) * static_cast<float>(Index + 1) / static_cast<float>(Parts);
                FVector3 P = Polar(Radius, A, Z), Q = Polar(Radius, B, Z);
                P.Y *= Oval; Q.Y *= Oval;
                Segment(Role, P, Q, Width, Height);
            }
        };
        const auto Ring = [&](ERole Role, float Radius, int Parts, float Width, float Height, float Z, float Oval = 1.0f)
        {
            Arc(Role, Radius, 0.0f, 360.0f, Parts, Width, Height, Z, Oval);
        };
        const auto Fence = [&](FVector3 A, FVector3 B)
        {
            const float DX = B.X - A.X, DY = B.Y - A.Y;
            const float Length = std::sqrt(DX * DX + DY * DY);
            if (Length < 1.0f) return;
            const int Parts = ClampInt(static_cast<int>(Length / 180.0f), 1, 32);
            for (int Index = 0; Index < Parts; ++Index)
            {
                const float T = (static_cast<float>(Index) + 0.5f) / static_cast<float>(Parts);
                const float Yaw = Degrees(std::atan2(DY, DX));
                const FVector3 P{A.X + DX * T, A.Y + DY * T, A.Z + (B.Z - A.Z) * T};
                if (S.bFenceWhole) Item(ERole::Fence, P, {S.FenceScale, S.FenceScale, S.FenceScale}, 0.0f, Yaw);
                else
                {
                    Segment(ERole::FenceRail, Add(P, RotateLocal({-Length / static_cast<float>(Parts) * 0.5f, 0.0f, 65.0f * S.FenceScale}, Yaw)), Add(P, RotateLocal({Length / static_cast<float>(Parts) * 0.5f, 0.0f, 65.0f * S.FenceScale}, Yaw)), 18.0f * S.FenceScale, 16.0f * S.FenceScale);
                    Segment(ERole::FenceRail, Add(P, RotateLocal({-Length / static_cast<float>(Parts) * 0.5f, 0.0f, 105.0f * S.FenceScale}, Yaw)), Add(P, RotateLocal({Length / static_cast<float>(Parts) * 0.5f, 0.0f, 105.0f * S.FenceScale}, Yaw)), 18.0f * S.FenceScale, 16.0f * S.FenceScale);
                    Item(ERole::FencePost, Add(P, RotateLocal({-Length / static_cast<float>(Parts) * 0.5f, 0.0f, 75.0f * S.FenceScale}, Yaw)), {0.22f * S.FenceScale, 0.22f * S.FenceScale, 1.5f * S.FenceScale});
                }
            }
        };
        const auto OvalFence = [&](float Radius, float Oval, bool bGates)
        {
            const int Parts = 32;
            for (int Index = 0; Index < Parts; ++Index)
            {
                const float A = 360.0f * static_cast<float>(Index) / static_cast<float>(Parts);
                const float B = 360.0f * static_cast<float>(Index + 1) / static_cast<float>(Parts);
                const float Mid = (A + B) * 0.5f;
                if (bGates && (std::abs(Mid - 90.0f) < 12.0f || std::abs(Mid - 270.0f) < 12.0f)) continue;
                FVector3 P = Polar(Radius, A), Q = Polar(Radius, B);
                P.Y *= Oval; Q.Y *= Oval;
                Fence(P, Q);
            }
            if (bGates)
            {
                Item(ERole::CityGate, {0.0f, Radius * Oval, 150.0f}, {2.4f, 0.8f, 3.0f});
                Item(ERole::CityGate, {0.0f, -Radius * Oval, 150.0f}, {2.4f, 0.8f, 3.0f});
            }
        };
        const auto SquareWall = [&](FVector3 Center, float Half, bool bSingleGate, bool bTowers, bool bEastWest = false)
        {
            const FVector3 C[] = {{Center.X - Half, Center.Y - Half, Center.Z}, {Center.X + Half, Center.Y - Half, Center.Z}, {Center.X + Half, Center.Y + Half, Center.Z}, {Center.X - Half, Center.Y + Half, Center.Z}};
            for (int Index = 0; Index < 4; ++Index)
            {
                const FVector3 P = C[Index], Q = C[(Index + 1) % 4];
                const FVector3 Mid{(P.X + Q.X) * 0.5f, (P.Y + Q.Y) * 0.5f, P.Z};
                const bool bGate = bEastWest ? Index % 2 == 1 : (bSingleGate ? Index == 0 : Index % 2 == 0);
                if (bGate)
                {
                    const FVector3 D{(Q.X - P.X) * 0.08f, (Q.Y - P.Y) * 0.08f, 0.0f};
                    Segment(ERole::CityWall, P, Add(Mid, {-D.X, -D.Y, 0.0f}), 65.0f, 400.0f, 200.0f);
                    Segment(ERole::CityWall, Add(Mid, D), Q, 65.0f, 400.0f, 200.0f);
                    Item(ERole::CityGate, Add(Mid, {0.0f, 0.0f, 225.0f}), {3.0f, 0.9f, 4.5f}, 0.0f, Index % 2 ? 90.0f : 0.0f);
                }
                else Segment(ERole::CityWall, P, Q, 65.0f, 400.0f, 200.0f);
                if (bTowers && S.bTower) Item(ERole::CityTower, Add(P, {0.0f, 0.0f, 275.0f}), {3.0f, 3.0f, 5.5f});
            }
        };
        const auto StarFort = [&](FVector3 Center, float Radius)
        {
            for (int Index = 0; Index < 10; ++Index)
            {
                const float A = 360.0f * static_cast<float>(Index) / 10.0f;
                const float B = 360.0f * static_cast<float>(Index + 1) / 10.0f;
                const FVector3 P = Add(Center, Polar(Radius * (Index % 2 ? 0.64f : 1.0f), A));
                const FVector3 Q = Add(Center, Polar(Radius * ((Index + 1) % 2 ? 0.64f : 1.0f), B));
                Segment(ERole::CityWall, P, Q, 45.0f, 280.0f, 140.0f);
            }
        };
        const auto Rail = [&](FVector3 A, FVector3 B)
        {
            const float Yaw = Degrees(std::atan2(B.Y - A.Y, B.X - A.X));
            const FVector3 Offset = RotateLocal({0.0f, 35.0f, 0.0f}, Yaw);
            Segment(ERole::Rail, Add(A, {-Offset.X, -Offset.Y, 9.0f}), Add(B, {-Offset.X, -Offset.Y, 9.0f}), 12.0f, 14.0f);
            Segment(ERole::Rail, Add(A, {Offset.X, Offset.Y, 9.0f}), Add(B, {Offset.X, Offset.Y, 9.0f}), 12.0f, 14.0f);
            if (S.bDetails)
            {
                const float Length = std::sqrt((B.X - A.X) * (B.X - A.X) + (B.Y - A.Y) * (B.Y - A.Y));
                const int Sleepers = ClampInt(static_cast<int>(Length / 160.0f), 2, 80);
                for (int Index = 0; Index < Sleepers; ++Index)
                {
                    const float T = (static_cast<float>(Index) + 0.5f) / static_cast<float>(Sleepers);
                    Item(ERole::RailSleeper, {A.X + (B.X - A.X) * T, A.Y + (B.Y - A.Y) * T, 6.0f}, {0.22f, 1.25f, 0.12f}, 0.0f, Yaw);
                }
            }
        };
        const auto Whole = [&](ERole Role, FVector3 P, FVector3 Size, bool bWhole, float Yaw = 0.0f)
        {
            if (bWhole) Item(Role, P, {1.0f, 1.0f, 1.0f}, 0.0f, Yaw);
            else Item(Role, Add(P, {0.0f, 0.0f, Size.Z * 0.5f}), {Size.X / 100.0f, Size.Y / 100.0f, Size.Z / 100.0f}, 0.0f, Yaw);
        };
        const auto Station = [&](FVector3 P, float Yaw = 0.0f, bool bSignal = true)
        {
            if (!S.bCityLandmarks) return;
            Whole(ERole::Station, P, {420.0f, 280.0f, 360.0f}, S.bStationWhole, Yaw);
            if (S.bDetails && !S.bStationWhole)
            {
                if (bSignal) Whole(ERole::Mast, Add(P, RotateLocal({-230.0f, 0.0f, 0.0f}, Yaw)), {65.0f, 65.0f, 650.0f}, S.bMastWhole);
                Item(ERole::Timber, Add(P, {0.0f, 0.0f, 400.0f}), {4.8f, 3.0f, 0.18f}, 0.0f, Yaw);
            }
        };
        const auto Platform = [&](FVector3 P, float Length, float Yaw = 0.0f)
        {
            if (S.bRoads) Item(ERole::Platform, P, {Length / 100.0f, 2.4f, 0.35f}, 0.0f, Yaw);
        };
        const auto Field = [&](FVector3 P, float Length, float Width, float Yaw = 0.0f)
        {
            if (S.bGround) Item(ERole::Field, P, {Length / 100.0f, Width / 100.0f, 0.12f}, 0.0f, Yaw);
        };
        const auto Chapel = [&](FVector3 P, float Yaw = 0.0f)
        {
            if (!S.bCityLandmarks) return;
            Item(ERole::Chapel, Add(P, {0.0f, 0.0f, 140.0f}), {2.0f, 2.0f, 2.8f}, 0.0f, Yaw);
            if (S.bDetails) Item(ERole::TowerRoof, Add(P, {0.0f, 0.0f, 320.0f}), {2.8f, 2.8f, 1.3f});
        };
        const auto Crane = [&](FVector3 P, float Height = 850.0f, float Yaw = 0.0f)
        {
            if (!S.bCityLandmarks) return;
            Whole(ERole::Crane, P, {120.0f, 120.0f, Height}, S.bCraneWhole, Yaw);
            if (S.bDetails && !S.bCraneWhole) Item(ERole::Timber, Add(P, {0.0f, 0.0f, Height - 80.0f}), {4.0f, 0.45f, 0.35f}, 0.0f, Yaw);
        };
        const auto Kiln = [&](FVector3 P, float Height = 400.0f, float Yaw = 0.0f)
        {
            if (!S.bCityLandmarks) return;
            Whole(ERole::Kiln, P, {260.0f, 220.0f, Height}, S.bKilnWhole, Yaw);
            if (S.bDetails && !S.bKilnWhole) Item(ERole::MetalCore, Add(P, {80.0f, 0.0f, Height + 100.0f}), {0.65f, 0.65f, 2.0f});
        };
        const auto Roots = [&](FVector3 P, int Count = 4, float Radius = 320.0f)
        {
            if (!S.bVeins || !S.bDetails) return;
            for (int Index = 0; Index < Count; ++Index)
            {
                const float Angle = 360.0f * static_cast<float>(Index) / static_cast<float>(Count);
                Segment(ERole::VeinRoot, P, Add(P, Polar(Radius, Angle, 0.0f)), 28.0f, 18.0f);
            }
        };
        const auto StiltHouse = [&](const FPlot& Plot, int HouseIndex, float Height)
        {
            // Corner posts sit 90 cm inside the (variable) house footprint.
            float ShapeWidth = 640.0f, ShapeDepth = 460.0f;
            HouseShapeDims(HouseIndex, ShapeWidth, ShapeDepth);
            const float StiltX = (ShapeWidth * 0.5f - 90.0f) * Plot.Scale;
            const float StiltY = (ShapeDepth * 0.5f - 90.0f) * Plot.Scale;
            for (int Index = 0; Index < 4; ++Index)
            {
                const FVector3 Local{(Index & 1) ? StiltX : -StiltX, (Index & 2) ? StiltY : -StiltY, Height * 0.5f};
                Item(ERole::Stilt, Add({Plot.Center.X, Plot.Center.Y, 0.0f}, RotateLocal(Local, Plot.Yaw)), {0.28f * Plot.Scale, 0.28f * Plot.Scale, Height / 100.0f}, 0.0f, 0.0f, 0.0f, HouseIndex, Plot.Center);
            }
        };

        if (F == EFormat::VillageStation)
        {
            Station({0.0f, -0.48f * R, 0.0f});
            Platform({0.0f, -0.10f * R + 115.0f, 30.0f}, R * 1.45f);
            if (S.bCityLandmarks) { Kiln({0.73f * R, 0.65f * R, 0.0f}); Chapel({-0.80f * R, -0.75f * R}); }
            if (S.bCityLandmarks && S.bDetails) Item(ERole::Industrial, {0.60f * R, -0.67f * R, 120.0f}, {3.5f, 2.0f, 2.4f});
        }
        else if (F == EFormat::VillageClearing)
        {
            if (S.bCityLandmarks) { Kiln({-0.75f * R, -0.78f * R, 0.0f}); Kiln({-0.48f * R, -0.88f * R, 0.0f}); }
            if (S.bFences)
            {
                Item(ERole::CityGate, {R * 1.12f, 0.0f, 150.0f}, {2.4f, 0.8f, 3.0f}, 0.0f, 90.0f);
                Item(ERole::CityGate, {-R * 1.12f, 0.0f, 150.0f}, {2.4f, 0.8f, 3.0f}, 0.0f, 90.0f);
            }
            for (int Index = 0; Index < 4; ++Index) Field(Polar(R * 0.87f, 45.0f + 90.0f * static_cast<float>(Index), 2.0f), 240.0f, 140.0f, 45.0f + 90.0f * static_cast<float>(Index));
        }
        else if (F == EFormat::VillageRiver)
        {
            Crane({-0.62f * R, -0.30f * R, 0.0f}, 850.0f);
            Kiln({-0.73f * R, 0.53f * R, 0.0f});
            Chapel({0.45f * R, -0.90f * R});
            if (S.bWater && S.bRoads) Segment(ERole::Boardwalk, {-0.85f * R, -0.40f * R, 30.0f}, {0.65f * R, -0.40f * R, 30.0f}, W * 0.65f, 20.0f);
            if (S.bWater && S.bProps) Item(ERole::Ferry, {0.35f * R, -0.70f * R, 20.0f}, {3.0f, 1.2f, 0.5f});
        }
        else if (F == EFormat::VillageMarsh)
        {
            if (S.bRoads)
            {
                Ring(ERole::Boardwalk, R * 0.94f, 8, W * 0.72f, 25.0f, 140.0f);
                Ring(ERole::Boardwalk, R * 0.72f, 8, W * 0.52f, 22.0f, 420.0f);
                for (int Index = 0; Index < 4; ++Index)
                {
                    const FVector3 A = Polar(R * 0.25f, static_cast<float>(Index) * 90.0f, 140.0f);
                    const FVector3 B = Polar(R * 0.88f, static_cast<float>(Index) * 90.0f, 140.0f);
                    Segment(ERole::Boardwalk, A, B, W * 0.65f, 20.0f);
                    Segment(ERole::Boardwalk, B, Polar(R * 0.72f, static_cast<float>(Index) * 90.0f, 420.0f), W * 0.50f, 20.0f);
                }
                Segment(ERole::Boardwalk, {-R * 0.88f, 0.0f, 140.0f}, {-R * 1.25f, 0.0f, 0.0f}, W * 0.75f, 25.0f);
            }
            for (int Index = 0; Index < S.HouseCount; ++Index)
            {
                const FPlot Plot = JitterPlot(S, PlotFor(S, Index), Index);
                StiltHouse(Plot, Index, 140.0f);
            }
            if (S.bWater && S.bGround) Item(ERole::Island, {R * 0.92f, -R * 0.82f, 10.0f}, {R * 0.35f / 100.0f, R * 0.28f / 100.0f, 0.20f});
            if (S.bCityLandmarks) { Kiln({R * 0.92f, -R * 0.82f, 10.0f}); Crane({R * 0.72f, R * 0.82f, 0.0f}, 700.0f); }
            if (S.bTower) for (int Index = 0; Index < 4; ++Index) Whole(ERole::Mast, Polar(R * 1.05f, 45.0f + 90.0f * static_cast<float>(Index)), {70.0f, 70.0f, 650.0f}, S.bMastWhole);
            Roots({-0.72f * R, -0.72f * R, 5.0f}, 4, R * 0.12f);
        }
        else if (F == EFormat::VillageSteppeMill)
        {
            if (S.bCityLandmarks) Whole(ERole::Mill, {0.0f, 0.0f, 0.0f}, {340.0f, 340.0f, 6000.0f}, S.bMillWhole);
            if (S.bDetails && S.bCityLandmarks && !S.bMillWhole)
            {
                Item(ERole::Timber, {0.0f, 0.0f, 5200.0f}, {8.0f, 0.35f, 0.35f}, 0.0f, 0.0f, 35.0f);
                Item(ERole::Timber, {0.0f, 0.0f, 5200.0f}, {8.0f, 0.35f, 0.35f}, 0.0f, 0.0f, -35.0f);
            }
            for (int Index = 0; Index < 6; ++Index) Field(Polar(R * 0.78f, static_cast<float>(Index) * 60.0f, 2.0f), R * 0.28f, R * 0.10f, static_cast<float>(Index) * 60.0f);
            if (S.bDetails) Whole(ERole::Mast, {R * 1.05f, 0.0f, 0.0f}, {50.0f, 50.0f, 800.0f}, S.bMastWhole);
        }
        else if (F == EFormat::TownDunes)
        {
            if (S.bCityLandmarks) { Whole(ERole::Mine, {0.0f, 0.0f, 0.0f}, {650.0f, 650.0f, 1200.0f}, S.bMineWhole); Crane({0.35f * R, 0.0f, 0.0f}, 1200.0f); Crane({-0.35f * R, 0.0f, 0.0f}, 1200.0f); }
            if (S.bRoads) Ring(ERole::Boardwalk, R * 0.64f, 28, W, 25.0f, 140.0f);
            if (S.bRail) Rail({-R, -0.92f * R, 0.0f}, {-0.25f * R, -0.92f * R, 0.0f});
            Station({-0.72f * R, -0.92f * R, 0.0f}); Platform({-0.72f * R, -0.92f * R + 115.0f, 30.0f}, R * 0.55f);
            if (S.bTower) Whole(ERole::Mast, {0.83f * R, 0.72f * R, 0.0f}, {80.0f, 80.0f, 1800.0f}, S.bMastWhole);
        }
        else if (F == EFormat::TownDunesCaravan)
        {
            if (S.bCityWalls) SquareWall({}, R * 0.65f, true, true);
            if (S.bRoads)
            {
                Segment(ERole::Road, {-0.62f * R, 0.0f, 3.0f}, {0.62f * R, 0.0f, 3.0f}, W, 10.0f);
                Segment(ERole::Road, {0.0f, -0.90f * R, 3.0f}, {0.0f, 0.62f * R, 3.0f}, W, 10.0f);
                Item(ERole::Plaza, {0.0f, 0.0f, 6.0f}, {5.0f, 5.0f, 0.12f});
            }
            Field({-0.88f * R, 0.35f * R, 2.0f}, R * 0.35f, R * 0.25f); Field({0.88f * R, 0.35f * R, 2.0f}, R * 0.30f, R * 0.22f);
            if (S.bWell)
            {
                const FVector3 P{0.25f * R, 0.25f * R, 0.0f};
                if (S.bWellWhole) Item(ERole::Well, P, {S.WellScale, S.WellScale, S.WellScale});
                else { Item(ERole::WellBase, Add(P, {0.0f, 0.0f, 45.0f * S.WellScale}), {2.0f * S.WellScale, 2.0f * S.WellScale, 0.9f * S.WellScale}); Item(ERole::WellWater, Add(P, {0.0f, 0.0f, 92.0f * S.WellScale}), {1.5f * S.WellScale, 1.5f * S.WellScale, 0.08f * S.WellScale}); }
                Item(ERole::Cistern, {0.0f, 0.0f, 60.0f}, {2.6f, 2.6f, 1.2f});
                Item(ERole::WellWater, {0.0f, 0.0f, 125.0f}, {2.0f, 2.0f, 0.08f});
            }
            if (S.bDetails)
            {
                for (int Index = -1; Index <= 1; ++Index)
                {
                    const float P = static_cast<float>(Index) * R * 0.32f;
                    Item(ERole::Timber, {P, -0.48f * R, 110.0f}, {0.22f, 0.22f, 2.2f}); Item(ERole::Timber, {P, 0.48f * R, 110.0f}, {0.22f, 0.22f, 2.2f});
                    Item(ERole::Timber, {-0.48f * R, P, 110.0f}, {0.22f, 0.22f, 2.2f}); Item(ERole::Timber, {0.48f * R, P, 110.0f}, {0.22f, 0.22f, 2.2f});
                }
            }
            Crane({0.85f * R, -0.70f * R, 0.0f}, 650.0f);
        }
        else if (F == EFormat::TownMushroom)
        {
            if (S.bCityLandmarks) Whole(ERole::Hospital, {0.82f * R, 0.0f, 0.0f}, {700.0f, 240.0f, 380.0f}, S.bHospitalWhole);
            if (S.bFences) OvalFence(R * 0.98f, 0.78f, true);
            for (int Index = 0; Index < 6; ++Index) Field(Polar(R * 0.88f, static_cast<float>(Index) * 60.0f, 2.0f), 220.0f, 120.0f, static_cast<float>(Index) * 60.0f);
            if (S.bDetails) for (int Index = 0; Index < 4; ++Index) Item(ERole::Mushroom, Polar(R * 0.90f, 45.0f + 90.0f * static_cast<float>(Index), 80.0f), {0.8f, 0.8f, 1.6f});
        }
        else if (F == EFormat::TownLowlandsBoiling)
        {
            if (S.bCityLandmarks)
            {
                for (int Index = 0; Index < 6; ++Index) Kiln({(-0.28f + 0.28f * static_cast<float>(Index % 3)) * R, (Index / 3 ? 0.18f : -0.18f) * R, 0.0f});
                Item(ERole::Industrial, {-0.55f * R, 0.0f, 140.0f}, {3.0f, 2.4f, 2.8f});
            }
            if (S.bFences) OvalFence(R * 0.98f, 0.72f, true);
            Station({-0.75f * R, 0.92f * R, 0.0f}); Platform({-0.75f * R, 0.92f * R - 115.0f, 30.0f}, R * 0.55f);
            Roots({0.80f * R, 0.80f * R, 5.0f}, 5, R * 0.22f);
        }
        else if (F == EFormat::TownKapishcheRing || F == EFormat::TownKapishcheCamps)
        {
            if (S.bWater)
            {
                Item(ERole::Lake, {0.0f, 0.0f, 2.0f}, {R * 0.96f / 100.0f, R * 0.96f / 100.0f, 0.08f});
                Item(ERole::Island, {0.0f, 0.0f, 18.0f}, {R * 0.32f / 100.0f, R * 0.32f / 100.0f, 0.36f});
                // The west causeway stops short of the outer ring slot at 0.90 R:
                // a span to 0.88 R runs under that footprint on jittered seeds.
                Segment(ERole::Bridge, {-0.80f * R, 0.0f, 35.0f}, {0.0f, 0.0f, 35.0f}, W, 30.0f);
                if (F == EFormat::TownKapishcheCamps) Segment(ERole::Bridge, {0.0f, 0.88f * R, 35.0f}, {0.0f, 0.0f, 35.0f}, W, 30.0f);
            }
            if (S.bCityLandmarks)
            {
                Whole(ERole::Spire, {0.0f, 0.0f, 25.0f}, {320.0f, 320.0f, 15000.0f}, S.bSpireWhole);
                if (S.bDetails && !S.bSpireWhole) { Item(ERole::CityTower, {0.0f, 0.0f, 500.0f}, {4.5f, 4.5f, 10.0f}); Item(ERole::MetalCore, {0.0f, 0.0f, 9500.0f}, {1.8f, 1.8f, 110.0f}); }
                for (int Index = 0; Index < 8; ++Index) Chapel(Polar(R * 0.72f, static_cast<float>(Index) * 45.0f));
            }
            if (S.bRoads) Ring(ERole::Road, R * 0.82f, 32, W, 10.0f, 3.0f);
            if (F == EFormat::TownKapishcheRing)
            {
                Station({-0.85f * R, -0.65f * R, 0.0f}); Platform({-0.85f * R, -0.65f * R + 115.0f, 30.0f}, R * 0.45f);
            }
            else
            {
                if (S.bCityWalls) { StarFort({-0.60f * R, 0.60f * R, 0.0f}, R * 0.22f); SquareWall({0.0f, -0.73f * R, 0.0f}, R * 0.20f, true, false); }
                if (S.bFences) { Fence({0.52f * R, -0.18f * R, 0.0f}, {0.90f * R, -0.18f * R, 0.0f}); Fence({0.90f * R, -0.18f * R, 0.0f}, {0.90f * R, 0.18f * R, 0.0f}); Fence({0.90f * R, 0.18f * R, 0.0f}, {0.52f * R, 0.18f * R, 0.0f}); }
                if (S.bRail) Rail({-R, 0.60f * R, 0.0f}, {-0.35f * R, 0.60f * R, 0.0f});
            }
            Roots({0.16f * R, 0.0f, 8.0f}, 5, R * 0.14f);
        }
        else if (F == EFormat::TownBaronyCastle)
        {
            if (S.bCityWalls) SquareWall({}, R * 0.28f, true, true);
            if (S.bFences) OvalFence(R * 0.90f, 0.75f, true);
            if (S.bRoads) Ring(ERole::Road, R * 0.70f, 28, W, 10.0f, 3.0f, 0.82f);
            if (S.bWater)
            {
                // The 0.78 R house ring bottoms out at -0.858 R with its yawed
                // footprint, so the swamp top has to stay south of that line.
                Segment(ERole::Water, {-0.90f * R, -0.98f * R, 2.0f}, {0.90f * R, -0.98f * R, 2.0f}, R * 0.22f, 8.0f);
                Segment(ERole::Dock, {0.65f * R, -0.70f * R, 25.0f}, {0.65f * R, -0.95f * R, 25.0f}, W * 0.75f, 25.0f);
            }
            Field({-0.78f * R, 0.65f * R, 2.0f}, R * 0.30f, R * 0.20f);
            if (S.bFences) for (int Index = 0; Index < 2; ++Index) { const float Y = (0.38f + 0.25f * static_cast<float>(Index)) * R; Fence({0.64f * R, Y, 0.0f}, {0.92f * R, Y, 0.0f}); }
            if (S.bCityLandmarks) Whole(ERole::Mill, {0.72f * R, -0.60f * R, 0.0f}, {240.0f, 240.0f, 850.0f}, S.bMillWhole);
            Chapel({0.78f * R, 0.78f * R});
        }
        else if (F == EFormat::TownBaronyCove)
        {
            if (S.bWater)
            {
                Segment(ERole::Water, {-0.95f * R, -0.50f * R, 2.0f}, {0.95f * R, -0.50f * R, 2.0f}, R * 0.65f, 8.0f);
                for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Dock, {static_cast<float>(Index) * R * 0.45f, -0.20f * R, 25.0f}, {static_cast<float>(Index) * R * 0.45f, -0.70f * R, 25.0f}, W * 0.75f, 25.0f);
            }
            if (S.bRoads) Segment(ERole::Road, {-0.80f * R, 0.05f * R, 3.0f}, {0.80f * R, 0.05f * R, 3.0f}, W, 10.0f);
            if (S.bCityLandmarks) Item(ERole::Industrial, {0.65f * R, -0.25f * R, 140.0f}, {3.8f, 2.5f, 2.8f});
            if (S.bTower) { Whole(ERole::Mast, {0.82f * R, 0.75f * R, 0.0f}, {120.0f, 120.0f, 1200.0f}, S.bMastWhole); if (S.bCityWalls) Item(ERole::CityTower, {0.82f * R, 0.75f * R, 225.0f}, {2.5f, 2.5f, 4.5f}); }
            if (S.bWater && S.bProps) Item(ERole::Ferry, {-0.35f * R, -0.65f * R, 20.0f}, {3.0f, 1.2f, 0.5f});
        }
        else if (F == EFormat::TownSteppeRing)
        {
            const int Sectors = ClampInt(S.DistrictCount, 1, 8);
            if (S.bCityLandmarks) Whole(ERole::Mill, {0.0f, 0.0f, 0.0f}, {400.0f, 400.0f, 6000.0f}, S.bMillWhole);
            if (S.bRoads)
            {
                // The arcs sit at the midpoints between the house rings the
                // plot lays down (0.30..0.97), so every band clears both
                // neighbouring streets by half a band instead of straddling
                // one at a different pitch.
                const int SteppeRingCount = SteppeRings(S.HouseCount);
                if (SteppeRingCount <= 1) Ring(ERole::Road, R * 0.60f, 32, W * 0.75f, 10.0f, 3.0f);
                else for (int Index = 0; Index < SteppeRingCount - 1; ++Index) Ring(ERole::Road, R * (0.30f + 0.67f * (static_cast<float>(Index) + 0.5f) / static_cast<float>(SteppeRingCount - 1)), 32, W * 0.75f, 10.0f, 3.0f);
                for (int Index = 0; Index < Sectors; ++Index) Segment(ERole::Road, {0.0f, 0.0f, 3.0f}, Polar(R * 0.92f, 360.0f * static_cast<float>(Index) / static_cast<float>(Sectors), 3.0f), W * 0.75f, 10.0f);
            }
            if (S.bCityWalls)
            {
                for (int Index = 0; Index < 32; ++Index)
                {
                    const float A = 360.0f * static_cast<float>(Index) / 32.0f, B = 360.0f * static_cast<float>(Index + 1) / 32.0f;
                    if (std::abs(std::fmod((A + B) * 0.5f + 45.0f, 90.0f) - 45.0f) < 12.0f) continue;
                    Segment(ERole::CityWall, Polar(R * 0.98f, A), Polar(R * 0.98f, B), 70.0f, 400.0f, 200.0f);
                }
                for (int Index = 0; Index < 4; ++Index) Item(ERole::CityGate, Polar(R * 0.98f, 90.0f * static_cast<float>(Index), 225.0f), {3.0f, 0.9f, 4.5f}, 0.0f, 90.0f * static_cast<float>(Index) + 90.0f);
            }
            if (S.bRail) Rail({-R, -R * 1.05f, 0.0f}, {R, -R * 1.05f, 0.0f});
            Station({0.72f * R, -R * 1.05f, 0.0f}); Platform({0.72f * R, -R * 1.05f + 115.0f, 30.0f}, R * 0.55f);
            if (S.bDetails) for (int Index = -1; Index <= 1; ++Index) Whole(ERole::Mast, {static_cast<float>(Index) * R * 0.75f, -R * 1.10f, 0.0f}, {55.0f, 55.0f, 850.0f}, S.bMastWhole);
        }
        else if (F == EFormat::VillageSteppeFort)
        {
            if (S.bCityWalls) SquareWall({}, R * 0.78f, false, true, true);
            if (S.bRoads) { Segment(ERole::Road, {-0.72f * R, 0.23f * R, 3.0f}, {0.72f * R, 0.23f * R, 3.0f}, W, 10.0f); Segment(ERole::Road, {-0.72f * R, -0.23f * R, 3.0f}, {0.72f * R, -0.23f * R, 3.0f}, W, 10.0f); }
            const float StationY = R * 0.20f < 360.0f ? 360.0f : R * 0.20f;
            Station({0.0f, StationY, 0.0f}); Platform({0.0f, StationY + 115.0f, 30.0f}, R * 1.20f);
            Chapel({0.55f * R, 0.42f * R});
            if (S.bCityLandmarks) Item(ERole::Industrial, {-0.55f * R, -0.42f * R, 140.0f}, {3.0f, 2.0f, 2.8f});
            if (S.bDetails) for (int Index = -1; Index <= 1; Index += 2) Whole(ERole::Mast, {static_cast<float>(Index) * R, 0.0f, 0.0f}, {60.0f, 60.0f, 850.0f}, S.bMastWhole);
        }
        else if (F == EFormat::VillageMarshPump)
        {
            if (S.bWater)
            {
                Segment(ERole::Water, {0.15f * R, -0.92f * R, 2.0f}, {0.15f * R, 0.92f * R, 2.0f}, R * 0.25f, 8.0f);
                Segment(ERole::CanalBank, {-0.04f * R, -0.92f * R, 4.0f}, {-0.04f * R, 0.92f * R, 4.0f}, 45.0f, 15.0f);
                Segment(ERole::Bridge, {-0.35f * R, -0.60f * R, 35.0f}, {0.55f * R, -0.60f * R, 35.0f}, W, 30.0f);
                Segment(ERole::Dock, {0.15f * R, -0.85f * R, 25.0f}, {0.15f * R, -1.05f * R, 25.0f}, W * 0.75f, 25.0f);
            }
            Kiln({-0.12f * R, 0.0f, 0.0f}, 650.0f);
            if (S.bCityLandmarks) for (int Index = -1; Index <= 1; ++Index) Crane({0.15f * R, static_cast<float>(Index) * R * 0.55f, 0.0f}, 650.0f);
            if (S.bRoads)
            {
                for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Road, {-0.88f * R, static_cast<float>(Index) * R * 0.35f, 3.0f}, {-0.18f * R, static_cast<float>(Index) * R * 0.35f, 3.0f}, W * 0.75f, 10.0f);
                Segment(ERole::Road, {-0.58f * R, -0.75f * R, 3.0f}, {-0.58f * R, 0.75f * R, 3.0f}, W * 0.75f, 10.0f);
            }
            const bool bHouseBands = S.HouseCount > 12 && S.HouseCount <= 72;
            const float FieldX = bHouseBands ? (S.HouseCount > 24 ? -1.25f * R : -1.15f * R) : -R;
            const float FieldLength = bHouseBands ? (S.HouseCount > 24 ? R * 0.10f : R * 0.18f) : R * 0.26f;
            for (int Index = 0; Index < 6; ++Index) Field({FieldX, (-0.60f + 0.24f * static_cast<float>(Index)) * R, 2.0f}, FieldLength, R * 0.15f);
            Station({-0.65f * R, -0.92f * R, 0.0f}); Platform({-0.65f * R, -0.92f * R + 115.0f, 30.0f}, R * 0.50f);
            Roots({1.03f * R, -0.39f * R, 5.0f}, 5, R * 0.18f);
            if (S.bTrees && S.bDetails) for (int Index = 0; Index < 4; ++Index) Item(ERole::Mushroom, {R * (0.39f + 0.07f * static_cast<float>(Index % 2)), R * ((Index / 2) ? 0.3667f : -0.3667f), 65.0f}, {0.8f, 0.8f, 1.3f});
        }
        else if (F == EFormat::CityOkoCathedral)
        {
            if (S.bWater)
            {
                Item(ERole::Lake, {0.0f, 0.0f, 2.0f}, {R * 1.55f / 100.0f, R * 1.55f / 100.0f, 0.08f});
                Item(ERole::Island, {0.0f, 0.0f, 18.0f}, {R * 0.45f / 100.0f, R * 0.45f / 100.0f, 0.36f});
                Item(ERole::Oko, {0.35f * R, -0.28f * R, 7.0f}, {R * 0.22f / 100.0f, R * 0.16f / 100.0f, 0.08f});
            }
            if (S.bCityLandmarks) Whole(ERole::Spire, {0.0f, 0.0f, 25.0f}, {600.0f, 600.0f, 6000.0f}, S.bSpireWhole);
            for (int Index = 0; Index < 4; ++Index)
            {
                const FVector3 P = Polar(R * 0.62f, 90.0f * static_cast<float>(Index));
                if (S.bWater) { Item(ERole::Island, Add(P, {0.0f, 0.0f, 18.0f}), {R * 0.32f / 100.0f, R * 0.32f / 100.0f, 0.36f}); Segment(ERole::Bridge, {0.0f, 0.0f, 35.0f}, Add(P, {0.0f, 0.0f, 35.0f}), W, 30.0f); }
                Chapel(P, 90.0f * static_cast<float>(Index) + 180.0f);
            }
            if (S.bRoads) Arc(ERole::Road, R * 0.87f, 180.0f, 360.0f, 24, W, 10.0f, 3.0f);
            if (S.bRail) { Arc(ERole::Rail, R * 1.02f, 185.0f, 355.0f, 24, 12.0f, 14.0f, 9.0f); Arc(ERole::Rail, R * 1.02f + 70.0f, 185.0f, 355.0f, 24, 12.0f, 14.0f, 9.0f); }
            Station({0.0f, -0.92f * R, 0.0f}); Platform({0.0f, -0.92f * R + 115.0f, 30.0f}, R * 0.50f);
            Roots({0.0f, 0.0f, 8.0f}, 8, R * 0.42f);
        }
        else if (F == EFormat::CityCrossingDyuker)
        {
            if (S.bWater)
            {
                Segment(ERole::Water, {-0.95f * R, -0.62f * R, 2.0f}, {0.95f * R, -0.62f * R, 2.0f}, R * 0.55f, 8.0f);
                for (int Index = -2; Index <= 2; ++Index) { Item(ERole::Island, {static_cast<float>(Index) * R * 0.22f, -0.68f * R, 15.0f}, {1.5f, 3.0f, 0.3f}); Segment(ERole::Bridge, {static_cast<float>(Index) * R * 0.22f, -0.28f * R, 35.0f}, {static_cast<float>(Index) * R * 0.22f, -0.98f * R, 35.0f}, W * 0.45f, 30.0f); }
                Segment(ERole::Dock, {-0.72f * R, -0.45f * R, 25.0f}, {-0.72f * R, -0.85f * R, 25.0f}, W, 25.0f);
            }
            Station({0.0f, -0.28f * R, 0.0f}); Platform({0.0f, -0.28f * R + 115.0f, 30.0f}, R * 0.75f);
            if (S.bCityWalls) { SquareWall({0.0f, 0.30f * R, 0.0f}, R * 0.65f, false, true, true); StarFort({0.65f * R, -0.28f * R, 0.0f}, R * 0.20f); }
            if (S.bVeins && S.bDetails) { Segment(ERole::VeinRoot, {-0.80f * R, -0.72f * R, 8.0f}, {0.80f * R, -0.72f * R, 8.0f}, 45.0f, 25.0f); Segment(ERole::VeinRoot, {-0.80f * R, -0.55f * R, 8.0f}, {0.80f * R, -0.55f * R, 8.0f}, 45.0f, 25.0f); }
            if (S.bWater && S.bProps) Item(ERole::Ferry, {-0.65f * R, -0.75f * R, 20.0f}, {3.5f, 1.4f, 0.6f});
        }
        else if (F == EFormat::TownCrossingFerry)
        {
            if (S.bWater) Segment(ERole::Water, {-R, 0.0f, 2.0f}, {R, 0.0f, 2.0f}, R * 0.55f, 8.0f);
            for (int Index = 0; Index < 5; ++Index)
            {
                const float X = (-0.76f + 1.52f * static_cast<float>(Index) / 4.0f) * R;
                if (S.bWater) Item(ERole::Island, {X, 0.0f, 18.0f}, {R * (Index == 2 ? 1.10f : 0.28f) / 100.0f, R * (Index == 2 ? 1.10f : 0.28f) / 100.0f, 0.36f});
                Station({X, 0.0f, 25.0f}, 0.0f, false);
                if (S.bCityWalls) StarFort({X, 0.0f, 20.0f}, R * 0.12f);
                if (S.bTower) Whole(ERole::Mast, {X, R * 0.10f, 25.0f}, {70.0f, 70.0f, 900.0f}, S.bMastWhole);
                if (S.bWater) Segment(ERole::Dock, {X, -0.12f * R, 25.0f}, {X, -0.24f * R, 25.0f}, W * 0.65f, 25.0f);
                if (Index < 4 && S.bWater && S.bProps) Item(ERole::Ferry, {X + R * 0.19f, -0.15f * R, 20.0f}, {2.5f, 1.0f, 0.5f});
            }
            if (S.bRail) { Rail({-R, 0.0f, 0.0f}, {-0.82f * R, 0.0f, 0.0f}); Rail({0.82f * R, 0.0f, 0.0f}, {R, 0.0f, 0.0f}); }
            if (S.bRoads) for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Road, {-0.34f * R, static_cast<float>(Index) * R * 0.18f, 3.0f}, {0.34f * R, static_cast<float>(Index) * R * 0.18f, 3.0f}, W * 0.60f, 10.0f);
            if (S.bVeins && S.bDetails) Segment(ERole::VeinRoot, {-0.90f * R, 0.0f, 8.0f}, {0.90f * R, 0.0f, 8.0f}, 35.0f, 20.0f);
        }
        else if (F == EFormat::CityCapitalVertical)
        {
            const int Tiers = CapitalTiers(S.DistrictCount);
            for (int Tier = 0; Tier < Tiers; ++Tier)
            {
                const float Radius = R * (0.34f + 0.54f * static_cast<float>(Tier) / static_cast<float>(Tiers - 1));
                const float Z = 180.0f * static_cast<float>(Tiers - 1 - Tier);
                if (S.bRoads) Ring(ERole::Road, Radius, 32, W, 10.0f, Z + 3.0f);
                Ring(ERole::Terrace, Radius, 32, R * 0.12f, 16.0f, Z - 8.0f);
            }
            if (S.bRoads) for (int Index = 0; Index < 3; ++Index) Segment(ERole::Boardwalk, Polar(R * 0.35f, 120.0f * static_cast<float>(Index), 180.0f * static_cast<float>(Tiers - 1)), Polar(R * 0.88f, 120.0f * static_cast<float>(Index) + 45.0f, 0.0f), W * 0.65f, 20.0f);
            if (S.bCityLandmarks) { Whole(ERole::Spire, {0.0f, 0.0f, 180.0f * static_cast<float>(Tiers - 1)}, {450.0f, 450.0f, 9000.0f}, S.bSpireWhole); Item(ERole::Civic, {0.60f * R, 0.0f, 180.0f * static_cast<float>(Tiers - 2) + 180.0f}, {4.0f, 3.0f, 3.6f}); }
            if (S.bRail) for (int Index = -1; Index <= 1; ++Index) Rail({static_cast<float>(Index) * R * 0.25f, -R * 1.10f, 0.0f}, {0.0f, -R * 0.85f, 0.0f});
            Station({0.0f, -R * 0.95f, 0.0f}); Platform({0.0f, -R * 0.95f + 115.0f, 30.0f}, R * 0.45f);
            if (S.bWater) Arc(ERole::Water, R * 1.12f, 180.0f, 360.0f, 24, R * 0.16f, 8.0f, 2.0f);
            Roots({-0.72f * R, -0.72f * R, 8.0f}, 4, R * 0.15f);
        }
        else if (F == EFormat::TownGovernorate)
        {
            if (S.bCityWalls) SquareWall({}, R * 0.93f, false, true);
            Chapel({-0.32f * R, 0.30f * R});
            if (S.bCityLandmarks) Item(ERole::Civic, {0.0f, R * 0.29f, 180.0f}, {4.0f, 3.0f, 3.6f});
            Station({0.0f, -0.92f * R, 0.0f}); Platform({0.0f, -0.92f * R + 115.0f, 30.0f}, R * 0.70f);
            // The channel runs a perpendicular 0.21 R outside the grid corner so
            // the south-east plots (footprint plus capped jitter) stay dry; the
            // bridge follows it to the reach beyond the houses and the wall line.
            if (S.bWater) { Segment(ERole::Water, {0.9125f * R, -1.1469f * R, 2.0f}, {1.2125f * R, -0.7469f * R, 2.0f}, R * 0.18f, 8.0f); Segment(ERole::Bridge, {1.107f * R, -0.7615f * R, 35.0f}, {1.228f * R, -0.8523f * R, 35.0f}, W, 30.0f); }
            Roots({0.82f * R, -0.82f * R, 8.0f}, 4, R * 0.12f);
        }
        else if (F == EFormat::CityGovernorateFactory)
        {
            if (S.bCityLandmarks) { Item(ERole::Industrial, {0.0f, 0.0f, 220.0f}, {5.0f, 4.0f, 4.4f}); Kiln({0.25f * R, 0.05f * R, 0.0f}, 700.0f); Kiln({-0.25f * R, 0.05f * R, 0.0f}, 700.0f); Whole(ERole::Mine, {-0.70f * R, 0.65f * R, 0.0f}, {850.0f, 650.0f, 600.0f}, S.bMineWhole); Item(ERole::Civic, {0.60f * R, 0.55f * R, 180.0f}, {4.0f, 3.0f, 3.6f}); }
            if (S.bRail)
            {
                Ring(ERole::Rail, R * 0.32f, 32, 12.0f, 14.0f, 9.0f); Ring(ERole::Rail, R * 0.32f + 70.0f, 32, 12.0f, 14.0f, 9.0f);
                Rail({0.0f, 0.0f, 0.0f}, {-0.80f * R, 0.75f * R, 0.0f}); Rail({0.0f, 0.0f, 0.0f}, {0.80f * R, -0.75f * R, 0.0f}); Rail({0.0f, 0.0f, 0.0f}, {0.0f, -R, 0.0f});
            }
            if (S.bWater) { Segment(ERole::Water, {-0.95f * R, 0.78f * R, 2.0f}, {0.95f * R, 0.78f * R, 2.0f}, R * 0.18f, 8.0f); Segment(ERole::Bridge, {0.55f * R, 0.60f * R, 35.0f}, {0.55f * R, 0.95f * R, 35.0f}, W, 30.0f); }
            Station({0.0f, -0.92f * R, 0.0f}); Platform({0.0f, -0.92f * R + 115.0f, 30.0f}, R * 0.50f);
            Roots({-0.70f * R, 0.65f * R, 8.0f}, 6, R * 0.18f);
        }
        else if (F == EFormat::CityTerraces)
        {
            if (S.bWater) { Segment(ERole::Water, {-0.95f * R, -0.80f * R, 2.0f}, {-0.95f * R, 0.80f * R, 2.0f}, R * 0.25f, 8.0f); Segment(ERole::Dock, {-0.80f * R, -0.62f * R, 25.0f}, {-0.98f * R, -0.62f * R, 25.0f}, W, 25.0f); }
            if (S.bCityLandmarks) { Whole(ERole::Hospital, {0.30f * R, 0.20f * R, 180.0f}, {650.0f, 260.0f, 450.0f}, S.bHospitalWhole); Kiln({-0.30f * R, -0.62f * R, 0.0f}); }
            if (S.bDetails) Whole(ERole::Mast, {0.85f * R, 0.70f * R, 360.0f}, {65.0f, 65.0f, 950.0f}, S.bMastWhole);
            if (S.bRoads) { Segment(ERole::Boardwalk, {0.60f * R, -0.62f * R, 0.0f}, {0.78f * R, 0.0f, 180.0f}, W * 0.60f, 20.0f); Segment(ERole::Boardwalk, {0.78f * R, 0.0f, 180.0f}, {0.60f * R, 0.62f * R, 360.0f}, W * 0.60f, 20.0f); }
        }
        else if (F == EFormat::CityTwoShores)
        {
            if (S.bCityLandmarks) { Whole(ERole::Hospital, {-0.55f * R, 0.25f * R, 0.0f}, {650.0f, 260.0f, 450.0f}, S.bHospitalWhole); Kiln({0.0f, 0.35f * R, 0.0f}); }
            if (S.bWater) { Segment(ERole::Dock, {0.55f * R, -0.25f * R, 25.0f}, {0.75f * R, -0.25f * R, 25.0f}, W, 25.0f); if (S.bProps) Item(ERole::Ferry, {0.0f, -0.70f * R, 20.0f}, {3.5f, 1.4f, 0.6f}); }
            Chapel({-0.82f * R, -0.82f * R});
            if (S.bCityWalls) SquareWall({-0.55f * R, 0.25f * R, 0.0f}, R * 0.18f, true, true);
            Roots({-0.82f * R, -0.82f * R, 8.0f}, 5, R * 0.18f);
        }
        else if (F == EFormat::CityGlacier)
        {
            if (S.bWater)
            {
                for (int Index = -1; Index <= 1; Index += 2) Segment(ERole::Ice, {-0.95f * R, static_cast<float>(Index) * R * 0.43f, 20.0f}, {0.95f * R, static_cast<float>(Index) * R * 0.43f, 20.0f}, R * 0.08f, 40.0f);
            }
            if (S.bRoads) for (int Index = -1; Index <= 1; ++Index) Segment(ERole::Boardwalk, {-0.75f * R, static_cast<float>(Index) * R * 0.43f, 300.0f}, {0.75f * R, static_cast<float>(Index) * R * 0.43f, 300.0f}, W * 0.60f, 20.0f);
            if (S.bCityLandmarks) { Whole(ERole::Hospital, {-0.75f * R, 0.65f * R, 0.0f}, {650.0f, 260.0f, 450.0f}, S.bHospitalWhole); Kiln({-0.75f * R, 0.25f * R, 0.0f}); }
            if (S.bDetails) Whole(ERole::Mast, {0.80f * R, 0.75f * R, 0.0f}, {65.0f, 65.0f, 950.0f}, S.bMastWhole);
            Roots({0.80f * R, 0.80f * R, 8.0f}, 5, R * 0.18f);
        }
        else if (IsPristan(F))
        {
            if (S.bCityLandmarks)
            {
                const FVector3 Redoubts[] = {{-0.82f * R, 0.82f * R, 0.0f}, {0.82f * R, 0.82f * R, 0.0f}};
                for (const FVector3& P : Redoubts) Whole(ERole::FireRedoubt, P, {420.0f, 420.0f, 400.0f}, S.bFireRedoubtWhole);
                Crane({-0.70f * R, -0.10f * R, 0.0f}, 3500.0f); Crane({-0.45f * R, -0.10f * R, 0.0f}, 3500.0f);
                Station({0.80f * R, 0.82f * R, 0.0f}); Platform({0.80f * R, 0.82f * R - 115.0f, 30.0f}, R * 0.45f);
            }
            if (S.bWater && S.bProps)
            {
                const FVector3 Ferry = F == EFormat::CityCanal ? FVector3{-0.72f * R, -0.15f * R, 20.0f} : (F == EFormat::CityIslands ? FVector3{0.0f, -0.80f * R, 20.0f} : FVector3{0.72f * R, -0.72f * R, 20.0f});
                Item(ERole::Ferry, Ferry, {3.5f, 1.4f, 0.6f});
            }
            if (F == EFormat::CityIslands && S.bWater)
            {
                for (int Index = 0; Index < 4; ++Index) Item(ERole::Island, {(Index % 2 ? 0.45f : -0.45f) * R, (Index / 2 ? 0.45f : -0.45f) * R, 18.0f}, {R * 0.42f / 100.0f, R * 0.42f / 100.0f, 0.36f});
                for (int Index = 0; Index < 8; ++Index) Item(ERole::Island, Polar(R * 0.82f, 22.5f + 45.0f * static_cast<float>(Index), 18.0f), {R * 0.16f / 100.0f, R * 0.16f / 100.0f, 0.36f});
            }
            if ((F == EFormat::CityHarbor || F == EFormat::CityCanal) && S.bRoads)
            {
                const float End = F == EFormat::CityHarbor ? 0.82f * R : -0.10f * R;
                Segment(ERole::Boardwalk, {-0.82f * R, -0.08f * R, 240.0f}, {End, -0.08f * R, 240.0f}, W * 0.65f, 20.0f);
                const int Count = F == EFormat::CityHarbor ? 5 : 3;
                for (int Index = 0; Index < Count; ++Index) Item(ERole::Stilt, {-0.70f * R + (End + 0.70f * R) * static_cast<float>(Index) / static_cast<float>(Count - 1), -0.08f * R, 120.0f}, {0.35f, 0.35f, 2.4f});
            }
        }
        else if (F == EFormat::CityShrineRing)
        {
            if (S.bWater)
            {
                Item(ERole::Lake, {0.0f, 0.0f, 2.0f}, {R * 1.05f / 100.0f, R * 1.05f / 100.0f, 0.08f});
                Item(ERole::Oko, {0.0f, 0.0f, 7.0f}, {R * 0.24f / 100.0f, R * 0.18f / 100.0f, 0.08f});
                for (int Index = 0; Index < 16; ++Index) Segment(ERole::Dock, Polar(R * 0.48f, static_cast<float>(Index) * 22.5f, 25.0f), Polar(R * 0.68f, static_cast<float>(Index) * 22.5f, 25.0f), W * 0.45f, 25.0f);
            }
            if (S.bRail) { Ring(ERole::Rail, R * 1.04f, 48, 12.0f, 14.0f, 9.0f); Ring(ERole::Rail, R * 1.04f + 70.0f, 48, 12.0f, 14.0f, 9.0f); }
            Station({0.0f, -1.04f * R, 0.0f}); Platform({0.0f, -1.04f * R + 115.0f, 30.0f}, R * 0.55f);
            Roots({0.0f, 0.0f, 8.0f}, 8, R * 0.38f);
        }
        else if (F == EFormat::CityRadial)
        {
            // River and two canals with quay banks, a bridge over every road
            // crossing, then the five reference landmark zones: citadel,
            // palace park, arena, fountain square and the harbour quays.
            const int Spokes = ClampInt(S.DistrictCount > 0 ? S.DistrictCount : 6, 1, 8);
            const std::vector<FRadialWay> Ways = S.bWater ? CityRadialWaterways(R) : std::vector<FRadialWay>{};
            if (S.bWater)
            {
                const float QuayWidth = std::max(30.0f, R * 0.0021f);
                for (const FRadialWay& Way : Ways)
                {
                    for (size_t Index = 1; Index < Way.Pts.size(); ++Index)
                    {
                        const FVector3& A = Way.Pts[Index - 1];
                        const FVector3& B = Way.Pts[Index];
                        Segment(ERole::Water, A, B, Way.HalfWidth * 2.0f, 8.0f);
                        const float DX = B.X - A.X, DY = B.Y - A.Y;
                        const float Len = std::sqrt(DX * DX + DY * DY);
                        if (Len < 1.0f) continue;
                        const float Offset = Way.HalfWidth + R * 0.0011f;
                        const float NX = -DY / Len * Offset;
                        const float NY = DX / Len * Offset;
                        Segment(ERole::CanalBank, {A.X + NX, A.Y + NY, 4.0f}, {B.X + NX, B.Y + NY, 4.0f}, QuayWidth, 15.0f);
                        Segment(ERole::CanalBank, {A.X - NX, A.Y - NY, 4.0f}, {B.X - NX, B.Y - NY, 4.0f}, QuayWidth, 15.0f);
                    }
                }
                const auto Roads = CityRadialRoads(R, W, Spokes);
                std::vector<FRadialSpan> Dry, Bridges;
                SplitCityRadialRoads(Roads, Ways, R, Dry, Bridges);
                for (const FRadialSpan& Bridge : Bridges)
                    Segment(ERole::Bridge, Bridge.A, Bridge.B, Bridge.Width, 30.0f);
            }
            if (S.bCityLandmarks)
            {
                // Citadel: a walled precinct with a cathedral and gold spire.
                const FVector3 Citadel{-0.16f * R, 0.60f * R, 0.0f};
                const float CitadelR = 0.135f * R;
                if (S.bCityWalls)
                {
                    Arc(ERole::CityWall, CitadelR, 98.0f, 262.0f, 20, 70.0f, 400.0f, 200.0f);
                    Arc(ERole::CityWall, CitadelR, 278.0f, 442.0f, 20, 70.0f, 400.0f, 200.0f);
                    if (S.bTower)
                        for (int Index = 0; Index < 10; ++Index)
                        {
                            const float Angle = 36.0f * static_cast<float>(Index) + 18.0f;
                            if (std::abs(std::remainder(Angle - 90.0f, 360.0f)) < 14.0f || std::abs(std::remainder(Angle - 270.0f, 360.0f)) < 14.0f) continue;
                            Item(ERole::CityTower, Add(Citadel, Polar(CitadelR, Angle, 275.0f)), {3.0f, 3.0f, 4.8f});
                        }
                }
                Item(ERole::Chapel, Add(Citadel, {0.0f, 0.0f, 140.0f}), {4.6f, 4.6f, 6.2f}, 0.0f, 180.0f);
                Whole(ERole::Spire, Add(Citadel, {0.0f, 0.0f, 600.0f}), {320.0f, 320.0f, 7000.0f}, S.bSpireWhole);
                Item(ERole::Civic, Add(Citadel, Polar(0.060f * R, 40.0f)), {3.0f, 2.2f, 2.6f}, 0.0f, 40.0f);
                Item(ERole::Civic, Add(Citadel, Polar(0.060f * R, 140.0f)), {3.0f, 2.2f, 2.6f}, 0.0f, 140.0f);
                // Palace park: meadow, manor and a grove.
                const FVector3 Palace{0.38f * R, 0.46f * R, 0.0f};
                Field(Palace, 0.26f * R, 0.18f * R, 50.0f);
                Item(ERole::Civic, Add(Palace, Polar(0.055f * R, 20.0f)), {6.5f, 3.5f, 3.4f}, 0.0f, 50.0f);
                if (S.bTrees)
                    for (int Index = 0; Index < 14; ++Index)
                    {
                        const float Scale = 0.85f + Unit(S.Seed, 6100 + Index) * 0.5f;
                        const FVector3 Tree = Add(Palace, Polar(R * (0.030f + 0.100f * Unit(S.Seed, 6300 + Index)), Unit(S.Seed, 6200 + Index) * 360.0f));
                        if (S.bTreeWhole) Item(ERole::Tree, Tree, {Scale, Scale, Scale}, 0.0f, Unit(S.Seed, 6400 + Index) * 360.0f);
                        else
                        {
                            Item(ERole::Trunk, Add(Tree, {0.0f, 0.0f, 140.0f * Scale}), {0.55f * Scale, 0.55f * Scale, 2.8f * Scale});
                            Item(ERole::Canopy, Add(Tree, {0.0f, 0.0f, 350.0f * Scale}), {2.8f * Scale, 2.8f * Scale, 4.4f * Scale});
                            Item(ERole::Canopy, Add(Tree, {0.0f, 0.0f, 460.0f * Scale}), {2.15f * Scale, 2.15f * Scale, 3.3f * Scale});
                        }
                    }
                // Arena: concentric rings around the sand.
                const FVector3 Arena{0.31f * R, -0.09f * R, 0.0f};
                Item(ERole::Plaza, Add(Arena, {0.0f, 0.0f, 4.0f}), {0.0529f * R / 100.0f, 0.0529f * R / 100.0f, 0.12f});
                Item(ERole::Plaza, Add(Arena, {0.0f, 0.0f, 6.0f}), {0.030f * R / 100.0f, 0.030f * R / 100.0f, 0.12f});
                if (S.bCityWalls) Ring(ERole::CityWall, 0.046f * R, 24, 70.0f, 300.0f, 150.0f);
                if (S.bTower)
                    for (int Index = 0; Index < 12; ++Index)
                        Item(ERole::CityTower, Add(Arena, Polar(0.038f * R, 30.0f * static_cast<float>(Index), 240.0f)), {2.0f, 2.0f, 3.2f});
                Item(ERole::Civic, Add(Arena, Polar(0.046f * R, 0.0f)), {3.0f, 2.0f, 2.6f}, 0.0f, 0.0f);
                Item(ERole::Civic, Add(Arena, Polar(0.046f * R, 180.0f)), {3.0f, 2.0f, 2.6f}, 0.0f, 180.0f);
                // Fountain square.
                const FVector3 Square{0.12f * R, -0.42f * R, 0.0f};
                Item(ERole::Plaza, Add(Square, {0.0f, 0.0f, 4.0f}), {0.034f * R / 100.0f, 0.034f * R / 100.0f, 0.12f});
                Item(ERole::Fountain, Add(Square, {0.0f, 0.0f, 20.0f}), {1.6f, 1.6f, 2.2f});
                if (S.bDetails)
                    for (int Index = 0; Index < 10; ++Index)
                        Item(ERole::Bollard, Add(Square, Polar(0.030f * R, 36.0f * static_cast<float>(Index))), {0.4f, 0.4f, 0.9f});
                // Harbour on the south-east canal: warehouses, quay cranes,
                // moored masts and dock strips; it dries out with the water.
                if (S.bWater)
                {
                    const FVector3 Harbor{0.46f * R, -0.62f * R, 0.0f};
                    const float CanalAngle = -56.0f;
                    const float Half = R * 0.0125f * 0.5f;
                    for (int Index = 0; Index < 4; ++Index)
                    {
                        const float Along = (static_cast<float>(Index) - 1.5f) * 0.045f * R;
                        const FVector3 P = Add(Harbor, Add(Polar(Along, CanalAngle), Polar(Half + R * 0.020f, CanalAngle + 90.0f)));
                        Item(ERole::Civic, Add(P, {0.0f, 0.0f, 160.0f}), {3.2f, 2.2f, 2.4f}, 0.0f, CanalAngle);
                    }
                    for (int Index = 0; Index < 3; ++Index)
                    {
                        const float Along = (static_cast<float>(Index) - 1.0f) * 0.050f * R;
                        const FVector3 OnQuay = Add(Harbor, Add(Polar(Along, CanalAngle), Polar(-Half - R * 0.008f, CanalAngle + 90.0f)));
                        Whole(ERole::Crane, OnQuay, {120.0f, 120.0f, 850.0f}, S.bCraneWhole, CanalAngle);
                        const FVector3 MastP = Add(Harbor, Add(Polar(Along + 0.018f * R, CanalAngle), Polar(-Half - R * 0.016f, CanalAngle + 90.0f)));
                        Whole(ERole::Mast, MastP, {65.0f, 65.0f, 800.0f}, S.bMastWhole);
                    }
                    for (int Index = 0; Index < 3; ++Index)
                    {
                        const float Along0 = (static_cast<float>(Index) - 1.5f) * 0.050f * R;
                        const FVector3 D0 = Add(Harbor, Add(Polar(Along0, CanalAngle), Polar(-Half - R * 0.004f, CanalAngle + 90.0f)));
                        const FVector3 D1 = Add(Harbor, Add(Polar(Along0 + 0.040f * R, CanalAngle), Polar(-Half - R * 0.004f, CanalAngle + 90.0f)));
                        Segment(ERole::Dock, Add(D0, {0.0f, 0.0f, 25.0f}), Add(D1, {0.0f, 0.0f, 25.0f}), W * 0.65f, 25.0f);
                    }
                }
            }
        }
        else if (F == EFormat::CityCapital)
        {
            if (S.bCityLandmarks && (!S.bLandmarkWhole || S.bSpireWhole)) Whole(ERole::Spire, {0.0f, 0.0f, 0.0f}, {420.0f, 420.0f, 12000.0f}, S.bSpireWhole);
            if (S.bRail)
            {
                const int Spokes = ClampInt(S.DistrictCount, 1, 8);
                for (int Index = 0; Index < Spokes; ++Index) Rail({0.0f, 0.0f, 0.0f}, Polar(R * 0.98f, 360.0f * static_cast<float>(Index) / static_cast<float>(Spokes)));
                Ring(ERole::Rail, R * 0.22f, 32, 12.0f, 14.0f, 9.0f); Ring(ERole::Rail, R * 0.22f + 70.0f, 32, 12.0f, 14.0f, 9.0f);
            }
            Station({0.0f, -0.92f * R, 0.0f}); Platform({0.0f, -0.92f * R + 115.0f, 30.0f}, R * 0.60f);
        }
        else if (F == EFormat::CityConcentric)
        {
            if (S.bCityLandmarks && (!S.bLandmarkWhole || S.bSpireWhole)) Whole(ERole::Spire, {0.0f, 0.0f, 0.0f}, {420.0f, 420.0f, 12000.0f}, S.bSpireWhole);
            if (S.bWater) { Arc(ERole::Water, R * 1.10f, 180.0f, 360.0f, 24, R * 0.16f, 8.0f, 2.0f); Segment(ERole::Bridge, {0.0f, -0.95f * R, 35.0f}, {0.0f, -1.20f * R, 35.0f}, W, 30.0f); }
        }
    }
}
