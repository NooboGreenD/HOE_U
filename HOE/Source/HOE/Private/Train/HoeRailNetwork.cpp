#include "Train/HoeRailNetwork.h"
#include "Visual/HoeArtKit.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeRail, Log, All);

AHoeRailNetwork::AHoeRailNetwork()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
#if WITH_EDITORONLY_DATA
	// Поезд идёт через всю провинцию, поэтому сеть не выгружается по ячейкам.
	bIsSpatiallyLoaded = false;
#endif
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeRailNetwork::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeRailNetwork, Switches);
}

AHoeRailNetwork* AHoeRailNetwork::Find(const UWorld* World)
{
	TActorIterator<AHoeRailNetwork> It(World);
	return It ? *It : nullptr;
}

int32 AHoeRailNetwork::GetNumSections() const
{
	int32 Num = 0;
	for (const FHoeRailLine& Line : Lines)
	{
		Num = FMath::Max(Num, Line.Section + 1);
	}
	return Num;
}

int32 AHoeRailNetwork::CountVariants(int32 Section) const
{
	int32 Count = 0;
	for (const FHoeRailLine& Line : Lines)
	{
		Count += (Line.Section == Section) ? 1 : 0;
	}
	return Count;
}

const FHoeRailLine* AHoeRailNetwork::FindLine(int32 Section, int32 Variant) const
{
	for (const FHoeRailLine& Line : Lines)
	{
		if (Line.Section == Section && Variant-- == 0)
		{
			return &Line;
		}
	}
	return nullptr;
}

FString AHoeRailNetwork::GetSelectedTitle(int32 Section) const
{
	const FHoeRailLine* Line = FindLine(Section, Switches.IsValidIndex(Section) ? Switches[Section] : 0);
	return Line ? Line->Title : FString();
}

void AHoeRailNetwork::CycleSwitch(int32 Section)
{
	const int32 Variants = CountVariants(Section);
	if (HasAuthority() && Switches.IsValidIndex(Section) && Variants > 1)
	{
		Switches[Section] = static_cast<uint8>((Switches[Section] + 1) % Variants);
		UE_LOG(LogHoeRail, Log, TEXT("[HOE] Стрелка перегона %d: %s"), Section, *GetSelectedTitle(Section));
	}
}

TArray<const FHoeRailLine*> AHoeRailNetwork::WalkRoute(const TArray<uint8>& Variants) const
{
	TArray<const FHoeRailLine*> Route;
	const int32 Num = GetNumSections();
	int32 Section = 0;
	do
	{
		const FHoeRailLine* Line = FindLine(Section, Variants.IsValidIndex(Section) ? Variants[Section] : 0);
		if (!Line || Line->Points.Num() < 2 || Route.Num() >= Num)
		{
			UE_LOG(LogHoeRail, Error, TEXT("[HOE] Маршрут не замкнут: тупик или круг мимо начала у стрелки %d"), Section);
			return {};
		}
		Route.Add(Line);
		Section = (Line->NextSection == INDEX_NONE) ? (Section + 1) % Num : Line->NextSection;
	}
	while (Section != 0);
	return Route;
}

void AHoeRailNetwork::BuildRoute(const TArray<uint8>& Variants, USplineComponent* OutRoute, TArray<float>& OutSectionStarts) const
{
	OutSectionStarts.Reset();
	if (!OutRoute)
	{
		return;
	}

	const FTransform ToWorld = GetActorTransform();
	TArray<int32> FirstPoints;
	FirstPoints.Init(INDEX_NONE, GetNumSections());
	OutRoute->ClearSplinePoints(false);
	for (const FHoeRailLine* Line : WalkRoute(Variants))
	{
		FirstPoints[Line->Section] = OutRoute->GetNumberOfSplinePoints();
		// Последняя точка линии совпадает с первой точкой следующей.
		for (int32 Index = 0; Index < Line->Points.Num() - 1; ++Index)
		{
			OutRoute->AddSplinePoint(ToWorld.TransformPosition(Line->Points[Index]), ESplineCoordinateSpace::World, false);
		}
	}
	OutRoute->SetClosedLoop(true, false);
	OutRoute->UpdateSpline();
	for (const int32 Point : FirstPoints)
	{
		OutSectionStarts.Add(Point == INDEX_NONE ? -1.0f : OutRoute->GetDistanceAlongSplineAtSplinePoint(Point));
	}
}

void AHoeRailNetwork::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority())
	{
		Switches.SetNumZeroed(GetNumSections());
	}

	UStaticMesh* TrackMesh = FHoeArtKit::Load(GetWorld(), TEXT("SM_Kit_TrackSegment"));
	if (!TrackMesh)
	{
		return;
	}

	// Полотно куском на 400 м: отсекается по частям и не тянет тени.
	constexpr float SegmentCm = 120.0f;
	constexpr int32 SegmentsPerMesh = 333;
	for (const FHoeRailLine& Line : Lines)
	{
		USplineComponent* Spline = NewObject<USplineComponent>(this, NAME_None, RF_Transient);
		Spline->SetupAttachment(RootComponent);
		Spline->RegisterComponent();
		Spline->SetSplinePoints(Line.Points, ESplineCoordinateSpace::Local, true);

		const float Length = Spline->GetSplineLength();
		const int32 Count = FMath::CeilToInt(Length / SegmentCm);
		for (int32 First = 0; First < Count; First += SegmentsPerMesh)
		{
			TArray<FTransform> Segments;
			for (int32 Index = First; Index < FMath::Min(Count, First + SegmentsPerMesh); ++Index)
			{
				const float Dist = Length * Index / Count;
				Segments.Emplace(
					Spline->GetRotationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local),
					Spline->GetLocationAtDistanceAlongSpline(Dist, ESplineCoordinateSpace::Local));
			}
			UInstancedStaticMeshComponent* Track = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
			Track->SetStaticMesh(TrackMesh);
			Track->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Track->SetCanEverAffectNavigation(false);
			Track->SetCastShadow(false);
			Track->SetCullDistances(0, 250000);
			Track->bAffectDynamicIndirectLighting = false;
			Track->bAffectDistanceFieldLighting = false;
			Track->SetVisibleInRayTracing(false);
			Track->SetupAttachment(RootComponent);
			Track->RegisterComponent();
			Track->AddInstances(Segments, false);
			TrackMeshes.Add(Track);
		}
		Spline->DestroyComponent();
	}
}
