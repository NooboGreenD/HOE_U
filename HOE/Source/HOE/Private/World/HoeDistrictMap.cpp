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

const AHoeDistrictMap* AHoeDistrictMap::Find(const UWorld* World, const FVector& Place)
{
	const AHoeDistrictMap* Best = nullptr;
	double BestDistance = TNumericLimits<double>::Max();
	for (TActorIterator<AHoeDistrictMap> It(World); It; ++It)
	{
		const double Distance = It->GetDistanceTo(FVector2D(Place));
		if (!Best || Distance < BestDistance)
		{
			Best = *It;
			BestDistance = Distance;
		}
	}
	return Best;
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
