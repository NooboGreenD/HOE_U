#include "World/HoeDistrictMap.h"

#include "Components/SceneComponent.h"
#include "EngineUtils.h"

AHoeDistrictMap::AHoeDistrictMap()
{
	PrimaryActorTick.bCanEverTick = false;
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

const AHoeDistrictMap* AHoeDistrictMap::Find(const UWorld* World, const FVector& Place, const AHoeDistrictMap* Known)
{
	const AHoeDistrictMap* Best = nullptr;
	const AHoeDistrictMap* SeaMatch = nullptr;
	double BestDistance = TNumericLimits<double>::Max();
	for (TActorIterator<AHoeDistrictMap> It(World); It; ++It)
	{
		if (It->HasMap() && It->GetProvinceSample(FVector2D(Place)) != 0)
		{
			return *It;
		}
		if (It->IsSeaSheet())
		{
			const double ReachSq = FMath::Square(static_cast<double>(It->SeaReachCm));
			if (!SeaMatch && It->SeaPoints.ContainsByPredicate([&](const FVector2D& Point) { return FVector2D::DistSquared(Point, FVector2D(Place)) < ReachSq; }))
			{
				SeaMatch = *It;
			}
			continue;
		}
		// Листы перекрываются (Поморье и набросок Колыбели): внутри обоих решает ближайшая опорная точка района.
		// Показанный лист чуть ближе остальных: на перекрытии остаётся он.
		double Distance = It->GetDistanceTo(FVector2D(Place));
		if (Distance <= 0.0 && !It->Districts.IsEmpty())
		{
			double Nearest = TNumericLimits<double>::Max();
			for (const FHoeDistrict& District : It->Districts)
			{
				for (const FVector2D& Point : District.Points)
				{
					Nearest = FMath::Min(Nearest, FVector2D::Distance(Point, FVector2D(Place)));
				}
			}
			Distance = -1.0e9 + Nearest;          // любой лист под игроком ближе листов вдали
		}
		Distance -= *It == Known ? 1.0 : 0.0;
		if (!Best || Distance < BestDistance)
		{
			Best = *It;
			BestDistance = Distance;
		}
	}
	return SeaMatch ? SeaMatch : Best;
}

const AHoeDistrictMap* AHoeDistrictMap::FindSea(const UWorld* World)
{
	for (TActorIterator<AHoeDistrictMap> It(World); It; ++It)
	{
		if (It->IsSeaSheet() && It->HasMap())
		{
			return *It;
		}
	}
	return nullptr;
}

double AHoeDistrictMap::GetDistanceTo(const FVector2D& Place) const
{
	// Карта без листа (старые уровни) действует везде.
	return HasMap() ? FMath::Sqrt(FBox2D(MapOrigin, MapOrigin + MapSize).ComputeSquaredDistanceToPoint(Place)) : 0.0;
}

int32 AHoeDistrictMap::FindDistrict(const FVector& Location, int32 Current) const
{
	const FVector2D Place(Location);
	const uint8 Province = GetProvinceSample(Place);
	if (Province != 0 && Province != MAX_uint8 && Districts.IsValidIndex(Province - 1))
	{
		return Province - 1;
	}
	int32 Best = INDEX_NONE;
	double BestDistance = TNumericLimits<double>::Max();
	double CurrentDistance = TNumericLimits<double>::Max();
	for (int32 Index = 0; Index < Districts.Num(); ++Index)
	{
		for (const FVector2D& Point : Districts[Index].Points)
		{
			const double Distance = FVector2D::Distance(Place, Point);
			if (Distance < BestDistance)
			{
				BestDistance = Distance;
				Best = Index;
			}
			if (Index == Current)
			{
				CurrentDistance = FMath::Min(CurrentDistance, Distance);
			}
		}
	}
	return CurrentDistance <= BestDistance + BorderMarginCm ? Current : Best;
}

EHoeBiomeId AHoeDistrictMap::GetClimateAt(const FVector& Location, EHoeBiomeId Fallback) const
{
	const int32 Index = FindDistrict(Location);
	if (Districts.IsValidIndex(Index) && Districts[Index].bOwnClimate)
	{
		return Districts[Index].Climate;
	}
	return bOwnClimate ? Climate : Fallback;
}


bool AHoeDistrictMap::SetProvinceGrid(const FVector2D& Origin, double StepCm, int32 SizeX, int32 SizeY, const TArray<uint8>& Samples)
{
	if (Origin.ContainsNaN() || !FMath::IsFinite(StepCm) || StepCm <= 0 || SizeX < 2 || SizeY < 2
		|| static_cast<int64>(SizeX) * SizeY != Samples.Num()
		|| Samples.ContainsByPredicate([this](uint8 Index) { return Index != 0 && Index != MAX_uint8 && !Districts.IsValidIndex(Index - 1); }))
	{
		return false;
	}
	Modify();
	ProvinceGridOrigin = Origin;
	ProvinceGridStepCm = StepCm;
	ProvinceGridSize = FIntPoint(SizeX, SizeY);
	ProvinceGrid = Samples;
	MarkPackageDirty();
	return true;
}

uint8 AHoeDistrictMap::GetProvinceSample(const FVector2D& Place) const
{
	if (ProvinceGrid.IsEmpty() || ProvinceGridStepCm <= 0.0)
	{
		return 0;
	}
	const FVector2D Cell = (Place - ProvinceGridOrigin) / ProvinceGridStepCm;
	if (Cell.ContainsNaN() || Cell.X < 0 || Cell.Y < 0 || Cell.X > ProvinceGridSize.X - 1 || Cell.Y > ProvinceGridSize.Y - 1)
	{
		return 0;
	}
	const int32 Index = FMath::RoundToInt(Cell.Y) * ProvinceGridSize.X + FMath::RoundToInt(Cell.X);
	return ProvinceGrid.IsValidIndex(Index) ? ProvinceGrid[Index] : 0;
}
