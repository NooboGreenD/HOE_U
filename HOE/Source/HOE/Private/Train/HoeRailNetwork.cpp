#include "Train/HoeRailNetwork.h"
#include "HoeET20.h"
#include "HoeRailFurniture.h"
#include "Train/HoeStationHub.h"
#include "Visual/HoeArtKit.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeRail, Log, All);

namespace
{
bool IsExactReversePath(const FHoeRailLine& Candidate, const FHoeRailLine& Existing)
{
	// Opposite directions must remain separate routing records, but share one visual track.
	if (Candidate.Points.Num() != Existing.Points.Num() || Candidate.Points.Num() < 2)
	{
		return false;
	}
	for (int32 Index = 0; Index < Candidate.Points.Num(); ++Index)
	{
		if (!FVector::PointsAreNear(Candidate.Points[Index], Existing.Points[Existing.Points.Num() - 1 - Index], 0.01))
		{
			return false;
		}
	}
	return true;
}
}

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
	TBitArray<> Visited(false, Num);
	int32 Section = 0;
	do
	{
		Visited[Section] = true;
		const int32 Count = CountVariants(Section);
		const int32 First = Variants.IsValidIndex(Section) ? Variants[Section] : 0;
		const FHoeRailLine* Line = nullptr;
		int32 Next = INDEX_NONE;
		for (int32 Step = 0; Step < Count && !Line; ++Step)
		{
			const FHoeRailLine* Option = FindLine(Section, (First + Step) % Count);
			Next = (Option->NextSection == INDEX_NONE) ? (Section + 1) % Num : Option->NextSection;
			if (Option->Points.Num() > 1 && (Next == 0 || (Visited.IsValidIndex(Next) && !Visited[Next])))
			{
				Line = Option;
			}
		}
		if (!Line)
		{
			UE_LOG(LogHoeRail, Error, TEXT("[HOE] Маршрут не замкнут: тупик или круг мимо начала у стрелки %d"), Section);
			return {};
		}
		Route.Add(Line);
		Section = Next;
	}
	while (Section != 0);
	return Route;
}

TArray<int32> AHoeRailNetwork::GetRouteLines(const TArray<uint8>& Variants) const
{
	TArray<int32> Out;
	for (const FHoeRailLine* Line : WalkRoute(Variants))
	{
		Out.Add(static_cast<int32>(Line - Lines.GetData()));
	}
	return Out;
}

int32 AHoeRailNetwork::GetLineIndex(int32 Section, int32 Variant) const
{
	const FHoeRailLine* Line = FindLine(Section, Variant);
	return Line ? static_cast<int32>(Line - Lines.GetData()) : INDEX_NONE;
}

int32 AHoeRailNetwork::GetNextSection(int32 Line) const
{
	const int32 Next = Lines[Line].NextSection;
	return Next == INDEX_NONE ? (Lines[Line].Section + 1) % GetNumSections() : Next;
}

void AHoeRailNetwork::SelectLines(TConstArrayView<int32> LineIndexes, TArray<uint8>& Variants) const
{
	Variants.SetNumZeroed(GetNumSections());
	for (const int32 Index : LineIndexes)
	{
		uint8 Variant = 0;
		for (int32 Other = 0; Other < Index; ++Other)
		{
			Variant += (Lines[Other].Section == Lines[Index].Section) ? 1 : 0;
		}
		Variants[Lines[Index].Section] = Variant;
	}
}

void AHoeRailNetwork::ThrowSwitches(TConstArrayView<int32> LineIndexes)
{
	for (const int32 Index : LineIndexes)
	{
		const int32 Section = Lines[Index].Section;
		const int32 Current = GetLineIndex(Section, Switches.IsValidIndex(Section) ? Switches[Section] : 0);
		if (HasAuthority() && Current != INDEX_NONE && GetNextSection(Current) != GetNextSection(Index))
		{
			// У развилки обход и перрон не встречаются: линия задаёт направление однозначно.
			SelectLines(MakeArrayView(&Index, 1), Switches);
		}
	}
}

void AHoeRailNetwork::Measure() const
{
	if (LineLengthsCm.Num() == Lines.Num())
	{
		return;
	}
	// Перрон стоит у своей линии, соседний обход проходит в 12 м.
	constexpr double StopReachCm = 400.0;
	LineLengthsCm.Reset();
	Stops.Reset();
	const FTransform ToWorld = GetActorTransform();
	for (int32 Index = 0; Index < Lines.Num(); ++Index)
	{
		TArray<FVector> Points;
		for (const FVector& Point : Lines[Index].Points)
		{
			Points.Add(ToWorld.TransformPosition(Point));
		}
		double Total = 0.0;
		for (int32 Point = 0; Point + 1 < Points.Num(); ++Point)
		{
			Total += FVector::Dist(Points[Point], Points[Point + 1]);
		}
		LineLengthsCm.Add(Total);
		for (TActorIterator<AHoeStationHub> It(GetWorld()); It; ++It)
		{
			const FVector Dock = It->GetDockLocation();
			double Along = 0.0;
			double Best = StopReachCm;
			double BestAlong = -1.0;
			for (int32 Point = 0; Point + 1 < Points.Num(); ++Point)
			{
				const FVector Near = FMath::ClosestPointOnSegment(Dock, Points[Point], Points[Point + 1]);
				const double Distance = FVector::Dist(Near, Dock);
				if (Distance < Best)
				{
					Best = Distance;
					BestAlong = Along + FVector::Dist(Points[Point], Near);
				}
				Along += FVector::Dist(Points[Point], Points[Point + 1]);
			}
			if (BestAlong >= 0.0)
			{
				Stops.Add({ It->StationTitle, Index, BestAlong });
			}
		}
	}
}

const TArray<FHoeRailStop>& AHoeRailNetwork::GetStops() const
{
	Measure();
	return Stops;
}

double AHoeRailNetwork::GetLineLengthCm(int32 Line) const
{
	Measure();
	return LineLengthsCm[Line];
}

void AHoeRailNetwork::Explore(int32 From, const TSet<int32>& Blocked, TMap<int32, double>& OutCost, TMap<int32, int32>& OutVia) const
{
	// Обход на несколько метров длиннее перрона, но там поезд не останавливается.
	constexpr double StopPenaltyCm = 100000.0;
	const bool bFromHome = From == 0 && !Blocked.Contains(0);
	TSet<int32> Done;
	OutCost.Add(From, 0.0);
	while (true)
	{
		int32 Node = INDEX_NONE;
		for (const TPair<int32, double>& Item : OutCost)
		{
			if (!Done.Contains(Item.Key) && (Node == INDEX_NONE || Item.Value < OutCost[Node]))
			{
				Node = Item.Key;
			}
		}
		if (Node == INDEX_NONE)
		{
			return;
		}
		Done.Add(Node);
		if (Node == 0 && !bFromHome)
		{
			continue;
		}
		const double NodeCost = OutCost[Node];
		for (int32 Index = 0; Index < Lines.Num(); ++Index)
		{
			const int32 Next = GetNextSection(Index);
			if (Lines[Index].Section != Node || Lines[Index].Points.Num() < 2 || Done.Contains(Next) || (Next != 0 && Blocked.Contains(Next)))
			{
				continue;
			}
			const bool bStop = GetStops().ContainsByPredicate([Index](const FHoeRailStop& Stop) { return Stop.Line == Index; });
			const double Cost = NodeCost + GetLineLengthCm(Index) + (bStop ? StopPenaltyCm : 0.0);
			const double* Known = OutCost.Find(Next);
			if (!Known || Cost < *Known)
			{
				OutCost.Add(Next, Cost);
				OutVia.Add(Next, Index);
			}
		}
	}
}

TArray<int32> AHoeRailNetwork::Unwind(int32 From, int32 To, const TMap<int32, int32>& Via) const
{
	TArray<int32> Out;
	for (int32 Node = To; Node != From; Node = Lines[Out[0]].Section)
	{
		Out.Insert(Via[Node], 0);
	}
	return Out;
}

bool AHoeRailNetwork::FindWay(int32 From, const TSet<int32>& Blocked, const FString& Title, FHoeRailWay& Out) const
{
	TMap<int32, double> Cost;
	TMap<int32, int32> Via;
	Explore(From, Blocked, Cost, Via);
	Out = FHoeRailWay();
	if (Title.IsEmpty())
	{
		if (!Cost.Contains(0))
		{
			return false;
		}
		Out.Lines = Unwind(From, 0, Via);
		for (const int32 Line : Out.Lines)
		{
			Out.LengthCm += GetLineLengthCm(Line);
		}
		return true;
	}

	const bool bFromHome = From == 0 && !Blocked.Contains(0);
	double BestCost = TNumericLimits<double>::Max();
	for (const FHoeRailStop& Stop : GetStops())
	{
		const int32 Section = Lines[Stop.Line].Section;
		const double* Reach = Cost.Find(Section);
		if (Stop.Title != Title || !Reach || *Reach + Stop.AlongCm >= BestCost)
		{
			continue;
		}
		FHoeRailWay Way;
		Way.Lines = Unwind(From, Section, Via);
		const int32 Next = GetNextSection(Stop.Line);
		// Перрон на линии от стрелки 0: круг уже замкнут. Иначе от перрона должна быть дорога домой.
		if ((Section != 0 || bFromHome) && Next != 0)
		{
			TSet<int32> Used = Blocked;
			Used.Add(Section);
			for (const int32 Line : Way.Lines)
			{
				Used.Add(Lines[Line].Section);
			}
			TMap<int32, double> RestCost;
			TMap<int32, int32> RestVia;
			if (!Used.Contains(Next))
			{
				Explore(Next, Used, RestCost, RestVia);
			}
			if (!RestCost.Contains(0))
			{
				continue;
			}
			Way.Rest = Unwind(Next, 0, RestVia);
		}
		for (const int32 Line : Way.Lines)
		{
			Way.LengthCm += GetLineLengthCm(Line);
		}
		Way.LengthCm += Stop.AlongCm;
		Way.Lines.Add(Stop.Line);
		BestCost = *Reach + Stop.AlongCm;
		Out = MoveTemp(Way);
	}
	return Out.Lines.Num() > 0;
}

void AHoeRailNetwork::BuildRoute(const TArray<uint8>& Variants, USplineComponent* OutRoute, TArray<double>& OutSectionStarts,
	TArray<double>& OutPointStarts) const
{
	BuildClosedPath(GetRouteLines(Variants), OutRoute, OutSectionStarts, OutPointStarts);
}

bool AHoeRailNetwork::SelectServiceLine(int32 LineIndex)
{
	if (!HasAuthority() || !Lines.IsValidIndex(LineIndex)) return false;
	const int32 Section = Lines[LineIndex].Section;
	if (!Switches.IsValidIndex(Section)) return false;
	int32 Variant = 0;
	for (int32 I = 0; I < LineIndex; ++I) Variant += Lines[I].Section == Section;
	if (Variant > MAX_uint8) return false;
	Switches[Section] = static_cast<uint8>(Variant);
	return true;
}

void AHoeRailNetwork::BuildClosedPath(TConstArrayView<int32> LineIndexes, USplineComponent* OutRoute,
	TArray<double>& OutSectionStarts, TArray<double>& OutPointStarts) const
{
	OutSectionStarts.Reset();
	OutPointStarts.Reset();
	if (!OutRoute)
	{
		return;
	}

	const FTransform ToWorld = GetActorTransform();
	TArray<int32> FirstPoints;
	FirstPoints.Init(INDEX_NONE, GetNumSections());
	OutRoute->ClearSplinePoints(false);
	for (int32 LineIndex : LineIndexes)
	{
		const FHoeRailLine* Line = &Lines[LineIndex];
		FirstPoints[Line->Section] = OutRoute->GetNumberOfSplinePoints();
		// Последняя точка линии совпадает с первой точкой следующей.
		for (int32 Index = 0; Index < Line->Points.Num() - 1; ++Index)
		{
			OutRoute->AddSplinePoint(ToWorld.TransformPosition(Line->Points[Index]), ESplineCoordinateSpace::World, false);
		}
	}
	OutRoute->SetClosedLoop(true, false);
	OutRoute->UpdateSpline();
	double Total = 0.0;
	for (int32 Index = 0; Index < OutRoute->GetNumberOfSplinePoints(); ++Index)
	{
		OutPointStarts.Add(Total);
		Total += GetRouteSegmentLength(*OutRoute, Index);
	}
	OutPointStarts.Add(Total);
	for (const int32 Point : FirstPoints)
	{
		OutSectionStarts.Add(Point == INDEX_NONE ? -1.0 : OutPointStarts[Point]);
	}
}

double AHoeRailNetwork::GetRouteSegmentLength(const USplineComponent& Route, int32 Index, double Alpha)
{
	const int32 Next = (Index + 1) % FMath::Max(1, Route.GetNumberOfSplinePoints());
	const FVector P0 = Route.GetLocationAtSplinePoint(Index, ESplineCoordinateSpace::World);
	const FVector P1 = Route.GetLocationAtSplinePoint(Next, ESplineCoordinateSpace::World);
	const FVector T0 = Route.GetLeaveTangentAtSplinePoint(Index, ESplineCoordinateSpace::World);
	const FVector T1 = Route.GetArriveTangentAtSplinePoint(Next, ESplineCoordinateSpace::World);
	// Квадратура Гаусса по пяти точкам.
	static constexpr double Nodes[] = { 0.0, 0.5384693101056831, -0.5384693101056831, 0.9061798459386640, -0.9061798459386640 };
	static constexpr double Weights[] = { 0.5688888888888889, 0.4786286704993665, 0.4786286704993665, 0.2369268850561891, 0.2369268850561891 };
	double Length = 0.0;
	for (int32 Node = 0; Node < UE_ARRAY_COUNT(Nodes); ++Node)
	{
		Length += Weights[Node] * FMath::CubicInterpDerivative(P0, T0, P1, T1, 0.5 * Alpha * (1.0 + Nodes[Node])).Size();
	}
	return 0.5 * Alpha * Length;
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

	// West and East may share a level. East starts at section 200 (build_east.py).
	UStaticMesh* Twin = HoeET20::West(GetWorld()) ? HoeET20::Mesh(TEXT("Embankment")) : nullptr;
	// Полотно куском на 400 м: отсекается по частям и не тянет тени.
	constexpr float SegmentCm = 120.0f;
	constexpr int32 SegmentsPerMesh = 333;
	for (int32 LineIndex = 0; LineIndex < Lines.Num(); ++LineIndex)
	{
		const FHoeRailLine& Line = Lines[LineIndex];
		bool bReverseAlreadyDrawn = false;
		for (int32 ExistingIndex = 0; ExistingIndex < LineIndex; ++ExistingIndex)
		{
			if (IsExactReversePath(Line, Lines[ExistingIndex]))
			{
				bReverseAlreadyDrawn = true;
				break;
			}
		}
		if (bReverseAlreadyDrawn)
		{
			continue;
		}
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
			Track->SetStaticMesh(Twin && Line.Section >= 0 && Line.Section < 200 ? Twin : TrackMesh);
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
		if (Twin && Line.Section>=0 && Line.Section<200 && GetNetMode()!=NM_DedicatedServer)
			HoeWestRail::Dress(this,Spline,LineIndex);
		Spline->DestroyComponent();
	}
	if (Twin && GetNetMode()!=NM_DedicatedServer) HoeWestRail::Posts(this);
}
