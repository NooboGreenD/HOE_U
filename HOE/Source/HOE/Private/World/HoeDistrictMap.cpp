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
	double BestDistance = TNumericLimits<double>::Max();
	for (TActorIterator<AHoeDistrictMap> It(World); It; ++It)
	{
		if (It->IsSeaSheet())
		{
			const double ReachSq = FMath::Square(static_cast<double>(It->SeaReachCm));
			if (It->SeaPoints.ContainsByPredicate([&](const FVector2D& Point) { return FVector2D::DistSquared(Point, FVector2D(Place)) < ReachSq; }))
			{
				return *It;
			}
			continue;
		}
		// Показанный лист чуть ближе остальных: на перекрытии остаётся он.
		const double Distance = It->GetDistanceTo(FVector2D(Place)) - (*It == Known ? 1.0 : 0.0);
		if (!Best || Distance < BestDistance)
		{
			Best = *It;
			BestDistance = Distance;
		}
	}
	return Best;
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
