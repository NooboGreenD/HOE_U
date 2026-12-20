#pragma once

// Included by MedievalVillageLayout.h after the shared types and house builder.
namespace MedievalVillage::Layout
{
    inline constexpr float WaltRows[] = {0.22f, 0.28f, 0.39f, 0.45f, 0.52f, 0.59f, 0.71f, 0.78f, 0.845f, 0.90f, 0.945f, 0.975f};
    inline constexpr float HarborRows[] = {0.11f, 0.23f, 0.35f, 0.47f, 0.59f, 0.71f, 0.83f, 0.95f};
    inline constexpr float HarborEdges[] = {-105.0f, -75.0f, -37.5f, 0.0f, 37.5f, 75.0f, 105.0f};
    inline constexpr int WaltRowCount = 12;
    inline constexpr int HarborRowCount = 8;
    inline constexpr int HarborSectorCount = 6;

    struct FLargeSlot
    {
        int Cell = 0;
        int Slot = 0;
        int Count = 0;
    };

    inline FLargeSlot LargeSlot(int Index, int Count, const float* Weights, int Cells)
    {
        float Total = 0.0f;
        for (int Cell = 0; Cell < Cells; ++Cell) Total += Weights[Cell];
        float Prefix = 0.0f;
        int Start = 0;
        for (int Cell = 0; Cell < Cells; ++Cell)
        {
            Prefix += Weights[Cell];
            const int End = Cell == Cells - 1 ? Count : static_cast<int>(std::floor(Prefix * static_cast<float>(Count) / Total + 0.5f));
            if (Index >= Start && Index < End) return {Cell, Index - Start, End - Start};
            Start = End;
        }
        return {};
    }

    inline float HarborCanalWidth(float Radius)
    {
        return Radius * 0.055f;
    }

    inline float HarborMargin(float Radius, float RowRadius, float SectorSpan, float StreetWidth)
    {
        const float Distance = Radius * RowRadius;
        const float Gap = Degrees(std::atan2(HarborCanalWidth(Radius) * 0.5f + StreetWidth * 0.5f + 100.0f, Distance));
        return ClampFloat(Gap, 1.2f, SectorSpan * 0.32f);
    }

    inline int HarborGridCount(int Houses)
    {
        if (Houses < 16) return 0;
        if (Houses >= 1800) return 96;
        return ClampInt(((Houses * 64 + 600) / 1200 / 8) * 8, 8, 96);
    }

    inline FPlot HarborGridPlot(const FSettings& S, int Index, int Count)
    {
        const int Columns = Count < 8 ? Count : 8;
        const int Rows = (Count + Columns - 1) / Columns;
        const int Row = Index / Columns;
        const int Column = Index % Columns;
        const int RowCount = Row == Rows - 1 ? Count - Row * Columns : Columns;
        const float X = Columns == 1 ? 0.465f : 0.32f + 0.29f * (static_cast<float>(Column) + 0.5f * (Columns - RowCount)) / static_cast<float>(Columns - 1);
        const float Y = Rows == 1 ? 0.20f : 0.05f + 0.30f * static_cast<float>(Row) / static_cast<float>(Rows - 1);
        const FVector3 P{S.Radius * X, S.Radius * Y, 0.0f};
        const float Spacing = S.Radius * (Columns > 1 ? 0.29f / static_cast<float>(Columns - 1) : 0.29f);
        return {P, 0.0f, FitScale(S.HouseScale, Spacing, S.bRealisticHouseScale), DistrictFor(S, P)};
    }

    struct FHarborFanRange
    {
        float Start = 0.0f, End = 0.0f, First = 0.0f, Last = 0.0f, Available = 0.0f;
    };

    inline FHarborFanRange HarborFanRange(const FSettings& S, int Row, int Sector, float Margin)
    {
        if (Row < 0 || Row >= HarborRowCount || Sector < 0 || Sector >= HarborSectorCount) return {};
        const float Start = HarborEdges[Sector] + Margin, End = HarborEdges[Sector + 1] - Margin;
        FHarborFanRange Range{Start, End, End, Start, End - Start};
        if ((Sector != 3 && Sector != 4) || HarborGridCount(S.HouseCount) == 0) return Range;
        for (int Step = 0; Step <= 128; ++Step)
        {
            const float Angle = Start + (End - Start) * static_cast<float>(Step) / 128.0f;
            if (InHarborGrid(S.Radius, HarborPoint(S.Radius, HarborRows[Row], Angle), 0.018f))
            {
                if (Angle < Range.First) Range.First = Angle;
                if (Angle > Range.Last) Range.Last = Angle;
            }
        }
        if (Range.First > Range.Last) return Range;
        const float Step = (End - Start) / 128.0f;
        Range.First = ClampFloat(Range.First - Step, Start, End);
        Range.Last = ClampFloat(Range.Last + Step, Start, End);
        Range.Available = Range.First - Start + End - Range.Last;
        if (Range.Available < 2.0f) Range.Available = 0.0f;
        return Range;
    }

    inline float HarborFanAngle(const FHarborFanRange& Range, int Row, int Slot, int Count)
    {
        if (Count <= 0 || Range.Available <= 0.0f) return Range.Start;
        const float Fraction = (static_cast<float>(Slot) + (Row % 2 ? 0.60f : 0.50f)) / static_cast<float>(Count);
        const float Offset = Range.Available * Fraction;
        return Offset < Range.First - Range.Start ? Range.Start + Offset : Range.Last + Offset - (Range.First - Range.Start);
    }

    inline float HarborFanAngle(const FSettings& S, int Row, int Sector, float Margin, int Slot, int Count, float& /*Radius*/)
    {
        // The row radius is kept; fully blocked sectors are excluded by LargeCityPlot's weights.
        return HarborFanAngle(HarborFanRange(S, Row, Sector, Margin), Row, Slot, Count);
    }

    inline FPlot LargeCityPlot(const FSettings& S, int Index)
    {
        if (Index < 0 || Index >= S.HouseCount) return {};
        const float R = S.Radius;
        if (IsWaltLarge(S.Format))
        {
            float Weights[WaltRowCount];
            for (int Row = 0; Row < WaltRowCount; ++Row) Weights[Row] = WaltRows[Row] * WaltRows[Row];
            const FLargeSlot Slot = LargeSlot(Index, S.HouseCount, Weights, WaltRowCount);
            const int Row = Slot.Cell;
            const int Spoke = Slot.Slot % 8;
            const int Position = Slot.Slot / 8;
            const int PerSpoke = (Slot.Count + 7 - Spoke) / 8;
            const float Margin = 1.5f;
            const float Step = (45.0f - 2.0f * Margin) / static_cast<float>(PerSpoke);
            const float Angle = static_cast<float>(Spoke) * 45.0f + Margin + (static_cast<float>(Position) + (Row % 2 ? 0.65f : 0.50f)) * Step;
            const float Radius = R * WaltRows[Row];
            const FVector3 Center = WaltPoint(Radius, Angle);
            const float Spacing = Radius * Step * Pi / 180.0f * WaltAspect;
            const float Radial = R * 0.045f;
            return {Center, Angle + (Row % 2 ? 0.0f : 180.0f), FitScale(S.HouseScale, Spacing < Radial ? Spacing : Radial, S.bRealisticHouseScale), DistrictFor(S, Center)};
        }

        const int GridCount = HarborGridCount(S.HouseCount);
        if (Index < GridCount) return HarborGridPlot(S, Index, GridCount);
        const int FanCount = S.HouseCount - GridCount;
        float Weights[HarborRowCount * HarborSectorCount];
        for (int Row = 0; Row < HarborRowCount; ++Row)
        {
            for (int Sector = 0; Sector < HarborSectorCount; ++Sector)
            {
                const float Span = HarborEdges[Sector + 1] - HarborEdges[Sector];
                const float Margin = HarborMargin(R, HarborRows[Row], Span, S.StreetWidth);
                const float Available = HarborFanRange(S, Row, Sector, Margin).Available;
                Weights[Row * HarborSectorCount + Sector] = HarborRows[Row] * HarborRows[Row] * Available;
            }
        }
        const FLargeSlot Slot = LargeSlot(Index - GridCount, FanCount, Weights, HarborRowCount * HarborSectorCount);
        const int Row = Slot.Cell / HarborSectorCount;
        const int Sector = Slot.Cell % HarborSectorCount;
        const float Span = HarborEdges[Sector + 1] - HarborEdges[Sector];
        const float Margin = HarborMargin(R, HarborRows[Row], Span, S.StreetWidth);
        const FHarborFanRange Range = HarborFanRange(S, Row, Sector, Margin);
        const float Step = Range.Available / static_cast<float>(Slot.Count);
        const float Radius = HarborRows[Row];
        const float Angle = HarborFanAngle(Range, Row, Slot.Slot, Slot.Count);
        const FVector3 Center = HarborPoint(R, Radius, Angle);
        const float Spacing = R * Radius * Step * Pi / 180.0f;
        const float Radial = R * 0.075f;
        return {Center, Angle + (Row % 2 ? 180.0f : 90.0f), FitScale(S.HouseScale, Spacing < Radial ? Spacing : Radial, S.bRealisticHouseScale), DistrictFor(S, Center)};
    }

    inline FPlot JitterLargeCityPlot(const FSettings& S, FPlot Plot, int Index)
    {
        if (S.LayoutJitter <= 0.0f || S.HouseCount <= 1) return Plot;
        if (!IsWaltLarge(S.Format) && Index < HarborGridCount(S.HouseCount)) return Plot;
        const FVector3 C = IsWaltLarge(S.Format) ? FVector3{} : HarborCenter(S.Radius);
        const float Angle = Degrees(std::atan2(Plot.Center.Y - C.Y, Plot.Center.X - C.X));
        const float Tangent = (Unit(S.Seed, 11000 + Index) - 0.5f) * 2.0f * (S.Radius * 0.0008f < 250.0f ? S.Radius * 0.0008f : 250.0f) * S.LayoutJitter;
        const float Radial = (Unit(S.Seed, 13000 + Index) - 0.5f) * 2.0f * (S.Radius * 0.0005f < 160.0f ? S.Radius * 0.0005f : 160.0f) * S.LayoutJitter;
        Plot.Center = Add(Plot.Center, Polar(Tangent, Angle + 90.0f));
        Plot.Center = Add(Plot.Center, Polar(Radial, Angle));
        if (!IsWaltLarge(S.Format))
        {
            if (HarborGridCount(S.HouseCount) > 0 && InHarborGrid(S.Radius, Plot.Center, 0.018f))
            {
                const float Left = std::abs(Plot.Center.X - 0.282f * S.Radius);
                const float Right = std::abs(Plot.Center.X - 0.648f * S.Radius);
                const float Bottom = std::abs(Plot.Center.Y - 0.022f * S.Radius);
                const float Top = std::abs(Plot.Center.Y - 0.398f * S.Radius);
                const float Nearest = std::fmin(std::fmin(Left, Right), std::fmin(Bottom, Top));
                if (Nearest == Left) Plot.Center.X = 0.282f * S.Radius;
                else if (Nearest == Right) Plot.Center.X = 0.648f * S.Radius;
                else if (Nearest == Bottom) Plot.Center.Y = 0.022f * S.Radius;
                else Plot.Center.Y = 0.398f * S.Radius;
            }
            const float Radius = std::sqrt((Plot.Center.X - C.X) * (Plot.Center.X - C.X) + (Plot.Center.Y - C.Y) * (Plot.Center.Y - C.Y));
            float Shifted = Degrees(std::atan2(Plot.Center.Y - C.Y, Plot.Center.X - C.X));
            // Sector edges carry the canal clearance; the fan spokes run along
            // the sector MIDs, so a slot that lands on the midpoint has to be
            // walked off the street too (road half + house half + margin).
            // The spokes only start at 0.17 R: inner rows keep their slot.
            if (Radius >= 0.16f * S.Radius)
            {
                static const float MidLines[] = {-90.0f, -56.25f, -18.75f, 18.75f, 56.25f, 90.0f};
                const float RoadClearance = ClampFloat(Degrees(std::atan2(135.0f + 1100.0f + 150.0f, Radius)), 0.15f, 9.0f);
                for (const float Boundary : MidLines)
                {
                    if (std::abs(Shifted - Boundary) < RoadClearance)
                    {
                        const float Side = Angle < Boundary ? -1.0f : 1.0f;
                        Shifted = Boundary + Side * RoadClearance;
                        Plot.Center = HarborPoint(S.Radius, Radius / S.Radius, Shifted);
                    }
                }
            }
            for (int BoundaryIndex = 1; BoundaryIndex < 6; ++BoundaryIndex)
            {
                const float Boundary = HarborEdges[BoundaryIndex];
                const float Clearance = ClampFloat(Degrees(std::atan2(HarborCanalWidth(S.Radius) * 0.5f + 200.0f, Radius)), 0.0f, 9.0f);
                if (std::abs(Shifted - Boundary) < Clearance)
                {
                    const float Side = Angle < Boundary ? -1.0f : 1.0f;
                    Shifted = Boundary + Side * Clearance;
                    Plot.Center = HarborPoint(S.Radius, Radius / S.Radius, Shifted);
                }
            }
        }
        return Plot;
    }

    inline int LargeArcParts(float Radius, float Span)
    {
        return ClampInt(static_cast<int>(std::ceil(std::abs(Span) * Pi / 180.0f * Radius / 2200.0f)), 1, 192);
    }

    inline float LargeGateHalf(float Radius)
    {
        return ClampFloat(Degrees(std::atan2(450.0f, Radius)), 0.30f, 12.0f);
    }

    template <typename TEmit>
    void BuildLargeCity(const FSettings& S, TEmit&& Emit)
    {
        const float R = S.Radius;
        const float W = S.StreetWidth;
        const bool bWalt = IsWaltLarge(S.Format);
        int Serial = 0;
        const auto Item = [&](ERole Role, FVector3 P, FVector3 Scale, float Pitch = 0.0f, float Yaw = 0.0f, float Roll = 0.0f, int District = -1, int HouseIndex = -1, const FVector3& HouseAnchor = {})
        {
            Emit(FItem{Role, P, Scale, Pitch, Yaw, Roll, PointSeed(S.Seed, Serial++), District >= 0 ? District : DistrictFor(S, P), HouseIndex, HouseAnchor});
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
        const auto Arc = [&](ERole Role, FVector3 Center, float Radius, float Start, float End, float Width, float Height, float Z)
        {
            const int Parts = LargeArcParts(Radius, End - Start);
            for (int Index = 0; Index < Parts; ++Index)
            {
                const float A = Start + (End - Start) * static_cast<float>(Index) / static_cast<float>(Parts);
                const float B = Start + (End - Start) * static_cast<float>(Index + 1) / static_cast<float>(Parts);
                const FVector3 APoint = bWalt ? Add(Center, WaltPoint(Radius, A, Z)) : Add(Center, Polar(Radius, A, Z));
                const FVector3 BPoint = bWalt ? Add(Center, WaltPoint(Radius, B, Z)) : Add(Center, Polar(Radius, B, Z));
                Segment(Role, APoint, BPoint, Width, Height);
            }
        };
        const auto Whole = [&](ERole Role, FVector3 P, FVector3 Size, bool bWhole, float Yaw = 0.0f)
        {
            if (bWhole) Item(Role, P, {1.0f, 1.0f, 1.0f}, 0.0f, Yaw);
            else Item(Role, Add(P, {0.0f, 0.0f, Size.Z * 0.5f}), {Size.X / 100.0f, Size.Y / 100.0f, Size.Z / 100.0f}, 0.0f, Yaw);
        };
        const auto Gate = [&](FVector3 P, float Angle)
        {
            Item(ERole::CityGate, Add(P, {0.0f, 0.0f, 300.0f}), {6.0f, 1.2f, 6.0f}, 0.0f, Angle + 90.0f);
        };
        const auto Tower = [&](FVector3 P)
        {
            if (S.bTower) Item(ERole::CityTower, Add(P, {0.0f, 0.0f, 450.0f * S.TowerScale}), {4.5f * S.TowerScale, 4.5f * S.TowerScale, 9.0f * S.TowerScale});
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
                const int Sleepers = ClampInt(static_cast<int>(Length / 160.0f), 2, 160);
                for (int Index = 0; Index < Sleepers; ++Index)
                {
                    const float T = (static_cast<float>(Index) + 0.5f) / static_cast<float>(Sleepers);
                    Item(ERole::RailSleeper, {A.X + (B.X - A.X) * T, A.Y + (B.Y - A.Y) * T, 6.0f}, {0.22f, 1.25f, 0.12f}, 0.0f, Yaw);
                }
            }
        };
        const auto Fence = [&](FVector3 Center, float Yaw)
        {
            if (S.bFenceWhole) Item(ERole::Fence, Center, {S.FenceScale, S.FenceScale, S.FenceScale}, 0.0f, Yaw);
            else
            {
                Item(ERole::FenceRail, Add(Center, {0.0f, 0.0f, 65.0f * S.FenceScale}), {1.8f * S.FenceScale, 0.18f * S.FenceScale, 0.16f * S.FenceScale}, 0.0f, Yaw);
                Item(ERole::FenceRail, Add(Center, {0.0f, 0.0f, 105.0f * S.FenceScale}), {1.8f * S.FenceScale, 0.18f * S.FenceScale, 0.16f * S.FenceScale}, 0.0f, Yaw);
                for (int Side = -1; Side <= 1; Side += 2) Item(ERole::FencePost, Add(Center, RotateLocal({static_cast<float>(Side) * 85.0f * S.FenceScale, 0.0f, 75.0f * S.FenceScale}, Yaw)), {0.22f * S.FenceScale, 0.22f * S.FenceScale, 1.5f * S.FenceScale});
            }
        };
        const auto StarFort = [&](FVector3 Center, float Radius)
        {
            for (int Index = 0; Index < 10; ++Index)
            {
                const float A = 360.0f * static_cast<float>(Index) / 10.0f;
                const float B = 360.0f * static_cast<float>(Index + 1) / 10.0f;
                Segment(ERole::CityWall, Add(Center, Polar(Radius * (Index % 2 ? 0.62f : 1.0f), A)), Add(Center, Polar(Radius * ((Index + 1) % 2 ? 0.62f : 1.0f), B)), 100.0f, 500.0f, 250.0f);
            }
            Tower(Center);
        };

        if (S.bGround)
        {
            if (bWalt)
            {
                Item(ERole::Ground, {0.0f, 0.0f, -10.0f}, {R * 2.25f / 100.0f, R * 2.25f * WaltAspect / 100.0f, 0.20f});
                const float Step = R * 0.09f;
                for (int Index = 0; Index < 20; ++Index)
                {
                    const float X = (-0.855f + 0.09f * static_cast<float>(Index)) * R;
                    const float Edge = std::abs(X) + Step * 0.5f;
                    const float Height = 2.0f * WaltAspect * std::sqrt(0.92f * R * 0.92f * R - Edge * Edge);
                    const FVector3 P{X, 0.0f, 1.0f};
                    const int Zone = LargeCityZone(S, P);
                    Item(ERole::DistrictGround, P, {(Step + 1.0f) / 100.0f, Height / 100.0f, 0.02f}, 0.0f, 0.0f, 0.0f, S.DistrictCount == 3 ? Zone : DistrictFor(S, P));
                }
            }
            else
            {
                Item(ERole::Ground, {0.25f * R, 0.0f, -10.0f}, {R * 1.55f / 100.0f, R * 2.0f / 100.0f, 0.20f});
                const FVector3 P{0.465f * R, 0.20f * R, 1.0f};
                Item(ERole::DistrictGround, P, {R * 0.33f / 100.0f, R * 0.36f / 100.0f, 0.02f}, 0.0f, 0.0f, 0.0f, S.DistrictCount >= 3 ? 2 : 0);
            }
        }

        if (bWalt)
        {
            if (S.bRoads)
            {
                const float Roads[] = {0.18f, 0.34f, 0.49f, 0.66f, 0.80f, 0.91f, 0.98f};
                for (float Radius : Roads) Arc(ERole::Road, {}, R * Radius, 0.0f, 360.0f, W * 0.85f, 10.0f, 3.0f);
                for (int Index = 0; Index < 8; ++Index)
                {
                    const float Angle = static_cast<float>(Index) * 45.0f;
                    const float End = Index % 2 ? 0.88f : 0.98f;
                    Segment(ERole::Road, WaltPoint(R * 0.10f, Angle, 3.0f), WaltPoint(R * End, Angle, 3.0f), W * (Index % 2 ? 1.0f : 2.0f), 10.0f);
                }
                Segment(ERole::Road, {0.0f, -0.92f * R, 3.0f}, {0.0f, -1.12f * R, 3.0f}, W * 2.0f, 10.0f);
                Item(ERole::Plaza, {0.0f, 0.0f, 6.0f}, {R * 0.20f / 100.0f, R * 0.20f / 100.0f, 0.12f});
            }
            if (S.bCityWalls)
            {
                const float CitadelRadius = R * 0.15f;
                const float CitadelHalf = LargeGateHalf(CitadelRadius);
                for (int Index = 0; Index < 4; ++Index)
                {
                    const float A = static_cast<float>(Index) * 90.0f;
                    Arc(ERole::CityWall, {}, CitadelRadius, A + CitadelHalf, A + 90.0f - CitadelHalf, 110.0f, 600.0f, 300.0f);
                    Gate(WaltPoint(CitadelRadius, A), A);
                }
                const float Walls[] = {0.36f, 0.68f};
                for (float Radius : Walls)
                {
                    const float Half = LargeGateHalf(R * Radius);
                    for (int Index = 0; Index < 8; ++Index)
                    {
                        const float A = static_cast<float>(Index) * 45.0f;
                        Arc(ERole::CityWall, {}, R * Radius, A + Half, A + 45.0f - Half, 160.0f, 700.0f, 350.0f);
                        if (Index % 2 == 0) Gate(WaltPoint(R * Radius, A), A);
                    }
                    if (S.bTower)
                    {
                        for (int Index = 0; Index < 8; ++Index) Tower(WaltPoint(R * Radius, 22.5f + static_cast<float>(Index) * 45.0f));
                    }
                }
                for (int Index = 0; Index < 12; ++Index)
                {
                    const float A = 15.0f + static_cast<float>(Index) * 30.0f;
                    const float B = A + 30.0f;
                    const float Mid = (A + B) * 0.5f;
                    const float Half = LargeGateHalf(R * 0.92f);
                    const bool bGate = std::abs(std::fmod(Mid + 45.0f, 90.0f) - 45.0f) < 0.1f;
                    if (bGate)
                    {
                        Arc(ERole::CityWall, {}, R * 0.92f, A + 8.0f, Mid - Half, 160.0f, 700.0f, 350.0f);
                        Arc(ERole::CityWall, {}, R * 0.92f, Mid + Half, B - 8.0f, 160.0f, 700.0f, 350.0f);
                        Gate(WaltPoint(R * 0.92f, Mid), Mid);
                    }
                    else Arc(ERole::CityWall, {}, R * 0.92f, A + 8.0f, B - 8.0f, 160.0f, 700.0f, 350.0f);
                    Segment(ERole::CityWall, WaltPoint(R * 0.92f, A - 8.0f, 350.0f), WaltPoint(R, A, 350.0f), 160.0f, 700.0f);
                    Segment(ERole::CityWall, WaltPoint(R, A, 350.0f), WaltPoint(R * 0.92f, A + 8.0f, 350.0f), 160.0f, 700.0f);
                    Tower(WaltPoint(R, A));
                }
            }
            if (S.bWater)
            {
                Arc(ERole::Water, {}, R * 1.10f, 180.0f, 360.0f, R * 0.10f, 8.0f, 2.0f);
                Arc(ERole::CanalBank, {}, R * 1.045f, 180.0f, 360.0f, 70.0f, 18.0f, 4.0f);
                Segment(ERole::Bridge, {0.0f, -0.92f * R, 35.0f}, {0.0f, -1.20f * R, 35.0f}, W * 2.0f, 35.0f);
            }
            if (S.bCityLandmarks)
            {
                if (S.bSpireWhole || !S.bLandmarkWhole)
                {
                    Whole(ERole::Spire, {}, {420.0f, 420.0f, 12000.0f}, S.bSpireWhole);
                    if (S.bDetails && !S.bSpireWhole) Item(ERole::MetalCore, {0.0f, 0.0f, 8500.0f}, {1.8f, 1.8f, 70.0f});
                }
                else Item(ERole::Landmark, {}, {1.0f, 1.0f, 1.0f});
                for (int Index = 0; Index < 4; ++Index)
                {
                    const float Angle = 45.0f + 90.0f * static_cast<float>(Index);
                    const FVector3 P = WaltPoint(R * 0.13f, Angle);
                    Item(ERole::Civic, Add(P, {0.0f, 0.0f, 180.0f}), {4.0f, 3.0f, 3.6f}, 0.0f, Angle + 180.0f);
                }
            }
        }
        else
        {
            const FVector3 Center = HarborCenter(R);
            if (S.bRoads)
            {
                const float Roads[] = {0.17f, 0.34f, 0.54f, 0.74f, 0.94f};
                for (float Radius : Roads) Arc(ERole::Road, Center, R * Radius, -105.0f, 105.0f, W * 0.85f, 10.0f, 3.0f);
                for (int Sector = 0; Sector < HarborSectorCount; ++Sector)
                {
                    const float Angle = (HarborEdges[Sector] + HarborEdges[Sector + 1]) * 0.5f;
                    Segment(ERole::Road, HarborPoint(R, 0.17f, Angle, 3.0f), HarborPoint(R, 0.97f, Angle, 3.0f), W * 1.5f, 10.0f);
                }
                Segment(ERole::Road, {-0.32f * R, -0.58f * R, 3.0f}, {-0.32f * R, 0.58f * R, 3.0f}, W * 2.0f, 10.0f);
                Item(ERole::Plaza, HarborPoint(R, 0.34f, 18.75f, 6.0f), {R * 0.09f / 100.0f, R * 0.09f / 100.0f, 0.12f});
                for (int Index = 0; Index < 7; ++Index)
                {
                    const float X = (0.32f + 0.29f * (static_cast<float>(Index) + 0.5f) / 7.0f) * R;
                    const float Y = (0.05f + 0.30f * (static_cast<float>(Index) + 0.5f) / 7.0f) * R;
                    Segment(ERole::Road, {X, 0.04f * R, 3.0f}, {X, 0.37f * R, 3.0f}, W * 0.65f, 10.0f);
                    Segment(ERole::Road, {0.30f * R, Y, 3.0f}, {0.63f * R, Y, 3.0f}, W * 0.65f, 10.0f);
                }
            }
            if (S.bCityWalls)
            {
                const float Bastions[] = {-105.0f, -75.0f, -37.5f, 0.0f, 37.5f, 75.0f, 105.0f};
                const float Half = LargeGateHalf(R * 0.97f);
                for (int Index = 0; Index < 6; ++Index)
                {
                    const float A = Bastions[Index], B = Bastions[Index + 1];
                    const float Mid = (A + B) * 0.5f;
                    Arc(ERole::CityWall, Center, R * 0.97f, A + 4.0f, Mid - Half, 140.0f, 650.0f, 325.0f);
                    Arc(ERole::CityWall, Center, R * 0.97f, Mid + Half, B - 4.0f, 140.0f, 650.0f, 325.0f);
                    Gate(HarborPoint(R, 0.97f, Mid), Mid);
                }
                for (int Index = 0; Index < 7; ++Index)
                {
                    const float A = Bastions[Index];
                    if (Index > 0) Segment(ERole::CityWall, HarborPoint(R, 0.97f, A - 4.0f, 325.0f), HarborPoint(R, 1.02f, A, 325.0f), 140.0f, 650.0f);
                    if (Index < 6) Segment(ERole::CityWall, HarborPoint(R, 1.02f, A, 325.0f), HarborPoint(R, 0.97f, A + 4.0f, 325.0f), 140.0f, 650.0f);
                    Tower(HarborPoint(R, 1.02f, A));
                }
                if (S.bWater)
                {
                    for (int Side = -1; Side <= 1; Side += 2)
                    {
                        const FVector3 Fort{-0.85f * R, static_cast<float>(Side) * 0.62f * R, 0.0f};
                        if (S.bGround) Item(ERole::Island, Add(Fort, {0.0f, 0.0f, 10.0f}), {R * 0.24f / 100.0f, R * 0.24f / 100.0f, 0.20f});
                        StarFort(Fort, R * 0.10f);
                        Segment(ERole::Bridge, {-0.32f * R, static_cast<float>(Side) * 0.62f * R, 35.0f}, Fort, W, 30.0f, 35.0f);
                    }
                }
            }
            if (S.bWater)
            {
                Item(ERole::Water, {-0.70f * R, 0.0f, 2.0f}, {R * 0.70f / 100.0f, R * 0.62f / 100.0f, 0.08f});
                Segment(ERole::CanalBank, {-0.32f * R, -0.58f * R, 4.0f}, {-0.32f * R, 0.58f * R, 4.0f}, 80.0f, 18.0f);
                for (int Index = 1; Index < 6; ++Index)
                {
                    const float Angle = HarborEdges[Index];
                    const FVector3 A = HarborPoint(R, 0.08f, Angle, 2.0f);
                    const FVector3 B = HarborPoint(R, 0.78f, Angle, 2.0f);
                    Segment(ERole::Water, A, B, HarborCanalWidth(R), 8.0f);
                    for (int Side = -1; Side <= 1; Side += 2)
                    {
                        const FVector3 Offset = Polar(HarborCanalWidth(R) * 0.5f + 45.0f, Angle + 90.0f * static_cast<float>(Side));
                        Segment(ERole::CanalBank, Add(A, {Offset.X, Offset.Y, 2.0f}), Add(B, {Offset.X, Offset.Y, 2.0f}), 70.0f, 18.0f);
                    }
                    const float Crossings[] = {0.34f, 0.54f, 0.74f};
                    for (float Crossing : Crossings)
                    {
                        const FVector3 P = HarborPoint(R, Crossing, Angle, 35.0f);
                        const FVector3 Offset = Polar(HarborCanalWidth(R) * 0.5f + 150.0f, Angle + 90.0f);
                        Segment(ERole::Bridge, Add(P, {-Offset.X, -Offset.Y, 0.0f}), Add(P, Offset), W * 1.5f, 30.0f);
                    }
                }
                for (int Index = 0; Index < 5; ++Index)
                {
                    const float Y = (-0.50f + 0.25f * static_cast<float>(Index)) * R;
                    Segment(ERole::Dock, {-0.32f * R, Y, 25.0f}, {-0.86f * R + (Index % 2 ? 0.08f * R : 0.0f), Y, 25.0f}, W * 1.3f, 30.0f);
                }
                if (S.bRoads)
                {
                    Segment(ERole::Boardwalk, {-0.36f * R, -0.58f * R, 240.0f}, {-0.36f * R, 0.58f * R, 240.0f}, W * 1.2f, 25.0f);
                    for (int Index = 0; Index < 6; ++Index) Item(ERole::Stilt, {-0.36f * R, (-0.55f + 0.22f * static_cast<float>(Index)) * R, 120.0f}, {0.35f, 0.35f, 2.4f});
                }
                if (S.bProps) Item(ERole::Ferry, {-0.78f * R, -0.12f * R, 20.0f}, {3.5f, 1.4f, 0.6f});
            }
            if (S.bRail) Rail({-0.38f * R, 0.80f * R, 0.0f}, {0.30f * R, 0.80f * R, 0.0f});
            if (S.bCityLandmarks)
            {
                const FVector3 Station{-0.05f * R, 0.78f * R, 0.0f};
                Whole(ERole::Station, Station, {420.0f, 280.0f, 360.0f}, S.bStationWhole);
                if (S.bRoads) Item(ERole::Platform, {Station.X, Station.Y + 115.0f, 30.0f}, {R * 0.55f / 100.0f, 2.4f, 0.35f});
                if (S.bDetails && !S.bStationWhole)
                {
                    Whole(ERole::Mast, {-0.05f * R - 230.0f, 0.78f * R, 0.0f}, {65.0f, 65.0f, 650.0f}, S.bMastWhole);
                    Item(ERole::Timber, Add(Station, {0.0f, 0.0f, 400.0f}), {4.8f, 3.0f, 0.18f});
                }
                for (int Index = 0; Index < 3; ++Index)
                {
                    const FVector3 P{-0.32f * R, (-0.40f + 0.40f * static_cast<float>(Index)) * R, 0.0f};
                    Whole(ERole::Crane, P, {120.0f, 120.0f, 3500.0f}, S.bCraneWhole, 180.0f);
                    if (S.bDetails && !S.bCraneWhole) Item(ERole::Timber, Add(P, {0.0f, 0.0f, 3420.0f}), {4.0f, 0.45f, 0.35f}, 0.0f, 180.0f);
                }
                for (int Side = -1; Side <= 1; Side += 2) Whole(ERole::FireRedoubt, HarborPoint(R, 0.84f, static_cast<float>(Side) * 72.0f), {420.0f, 420.0f, 400.0f}, S.bFireRedoubtWhole);
                for (int Index = 0; Index < 4; ++Index)
                {
                    const float Y[] = {-0.40f, -0.22f, 0.22f, 0.40f};
                    const FVector3 P{-0.10f * R, Y[Index] * R, 0.0f};
                    Item(ERole::Industrial, Add(P, {0.0f, 0.0f, 180.0f}), {4.0f, 2.8f, 3.6f}, 0.0f, 90.0f);
                }
                const FVector3 Civic = HarborPoint(R, 0.34f, 18.75f);
                if (S.bLandmarkWhole) Item(ERole::Landmark, Civic, {1.0f, 1.0f, 1.0f});
                else Item(ERole::Civic, Add(Civic, {0.0f, 0.0f, 180.0f}), {4.0f, 3.0f, 3.6f});
            }
        }

        for (int Index = 0; Index < S.HouseCount; ++Index)
        {
            const FPlot Plot = JitterPlot(S, PlotFor(S, Index), Index);
            BuildHouse(S, Plot, Index, Item, Plot.District);
        }

        if (S.bRoads)
        {
            for (int Index = 0; Index < S.DistrictCount; ++Index)
            {
                FVector3 P;
                if (bWalt)
                {
                    if (S.DistrictCount == 3)
                    {
                        const float X[] = {-0.50f, 0.0f, 0.50f};
                        const float Y[] = {0.12f, -0.50f, 0.12f};
                        P = {R * X[Index], R * Y[Index], 6.0f};
                    }
                    else P = WaltPoint(R * 0.50f, -30.0f + 360.0f * (static_cast<float>(Index) + 0.5f) / static_cast<float>(S.DistrictCount), 6.0f);
                }
                else
                {
                    const int Sector = ClampInt(static_cast<int>((static_cast<float>(Index) + 0.5f) * static_cast<float>(HarborSectorCount) / static_cast<float>(S.DistrictCount)), 0, HarborSectorCount - 1);
                    const float Angle = (HarborEdges[Sector] + HarborEdges[Sector + 1]) * 0.5f;
                    const float Radius = S.DistrictCount > HarborSectorCount ? 0.52f + 0.08f * static_cast<float>(Index % 2) : 0.56f;
                    P = HarborPoint(R, Radius, Angle, 6.0f);
                }
                Item(ERole::DistrictPlaza, P, {R * 0.045f / 100.0f, R * 0.045f / 100.0f, 0.12f}, 0.0f, 0.0f, 0.0f, Index);
            }
        }
        if (S.bProps)
        {
            const FVector3 Market = bWalt ? WaltPoint(R * 0.17f, 22.5f) : HarborPoint(R, 0.34f, 18.75f);
            for (int Index = 0; Index < 8; ++Index)
            {
                const float Angle = 360.0f * static_cast<float>(Index) / 8.0f;
                Item(ERole::MarketStall, Add(Market, Polar(R * 0.035f, Angle, 65.0f)), {1.6f, 1.1f, 1.3f}, 0.0f, Angle + 90.0f);
            }
        }
        if (S.bTrees)
        {
            for (int Index = 0; Index < S.TreeCount; ++Index)
            {
                const float T = (static_cast<float>(Index) + 0.5f) / static_cast<float>(S.TreeCount);
                const FVector3 P = bWalt ? WaltPoint(R * 1.15f, 10.0f + 160.0f * T) : HarborPoint(R, 1.10f, -95.0f + 190.0f * T);
                const float Scale = S.TreeScale * (0.85f + Unit(S.Seed, 4000 + Index) * 0.35f);
                if (S.bTreeWhole) Item(ERole::Tree, P, {Scale, Scale, Scale}, 0.0f, Unit(S.Seed, 5000 + Index) * 360.0f);
                else
                {
                    Item(ERole::Trunk, Add(P, {0.0f, 0.0f, 140.0f * Scale}), {0.55f * Scale, 0.55f * Scale, 2.8f * Scale});
                    Item(ERole::Canopy, Add(P, {0.0f, 0.0f, 350.0f * Scale}), {2.8f * Scale, 2.8f * Scale, 4.4f * Scale});
                    Item(ERole::Canopy, Add(P, {0.0f, 0.0f, 460.0f * Scale}), {2.15f * Scale, 2.15f * Scale, 3.3f * Scale});
                }
            }
        }
        if (S.bVeins)
        {
            const FVector3 P = bWalt ? WaltPoint(R * 1.12f, 135.0f) : HarborPoint(R, 1.08f, -75.0f);
            Item(ERole::Vein, Add(P, {0.0f, 0.0f, 100.0f}), {1.25f, 1.25f, 2.0f});
            if (S.bFences) for (int Index = 0; Index < 4; ++Index) Fence(Add(P, Polar(115.0f, static_cast<float>(Index) * 90.0f)), static_cast<float>(Index) * 90.0f + 90.0f);
        }
    }
}
