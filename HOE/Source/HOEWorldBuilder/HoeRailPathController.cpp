#include "HoeRailPathController.h"

#include "Train/HoeRailNetwork.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/EngineTypes.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoePathController, Log, All);

AHoeRailPathController::AHoeRailPathController()
{
	PrimaryActorTick.bCanEverTick = false;
	bIsSpatiallyLoaded = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	RailSpline = CreateDefaultSubobject<USplineComponent>(TEXT("RailSpline"));
	RailSpline->SetupAttachment(Root);
	RailSpline->SetClosedLoop(false);
	RailSpline->ClearSplinePoints(false);
	RailSpline->AddSplinePoint(FVector(-6000.0, 0.0, 0.0), ESplineCoordinateSpace::Local, false);
	RailSpline->AddSplinePoint(FVector(6000.0, 0.0, 0.0), ESplineCoordinateSpace::Local, false);
	RailSpline->SetSplinePointType(0, ESplinePointType::Curve, false);
	RailSpline->SetSplinePointType(1, ESplinePointType::Curve, false);
	RailSpline->UpdateSpline();

	PreviewTrack = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("PreviewTrack"));
	PreviewTrack->SetupAttachment(Root);
	PreviewTrack->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PreviewTrack->SetCanEverAffectNavigation(false);
	PreviewTrack->SetHiddenInGame(true);
	PreviewTrack->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Track(TEXT("/Game/HOE/Art/Kit/Meshes/SM_Kit_TrackSegment.SM_Kit_TrackSegment"));
	if (Track.Succeeded())
	{
		PreviewTrack->SetStaticMesh(Track.Object);
	}
}

void AHoeRailPathController::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (!GetWorld() || !GetWorld()->IsGameWorld())
	{
		BuildPreview();
	}
}

bool AHoeRailPathController::BuildSample(TArray<FVector>& WorldPoints)
{
	WorldPoints.Reset();
	bPreviewValid = false;
	PreviewLengthCm = 0.0;
	PreviewMinimumRadiusCm = 0.0;
	PreviewMaximumGrade = 0.0;
	if (!GIsEditor || !GetWorld() || GetWorld()->IsGameWorld())
	{
		LastReport = TEXT("Доступно только в редакторе, вне PIE.");
		return false;
	}
	if (!RailSpline || RailSpline->GetNumberOfSplinePoints() < 2)
	{
		LastReport = TEXT("Нужны хотя бы две точки сплайна.");
		return false;
	}
	const double Length = RailSpline->GetSplineLength();
	if (Length < SampleSpacingCm)
	{
		LastReport = TEXT("Перегон короче шага семплирования.");
		return false;
	}
	const int32 Segments = FMath::Max(1, FMath::CeilToInt(Length / SampleSpacingCm));
	for (int32 Index = 0; Index <= Segments; ++Index)
	{
		WorldPoints.Add(RailSpline->GetLocationAtDistanceAlongSpline(Length * Index / Segments, ESplineCoordinateSpace::World));
	}
	PreviewLengthCm = Length;
	double MinimumRadius = TNumericLimits<double>::Max();
	for (int32 Index = 1; Index + 1 < WorldPoints.Num(); ++Index)
	{
		const FVector2D A(WorldPoints[Index - 1]), B(WorldPoints[Index]), C(WorldPoints[Index + 1]);
		const double SideA = (B - A).Size(), SideB = (C - B).Size(), SideC = (A - C).Size();
		const double Area2 = FMath::Abs((B.X - A.X) * (C.Y - A.Y) - (B.Y - A.Y) * (C.X - A.X));
		if (Area2 > 0.01 && SideA > KINDA_SMALL_NUMBER && SideB > KINDA_SMALL_NUMBER && SideC > KINDA_SMALL_NUMBER)
		{
			MinimumRadius = FMath::Min(MinimumRadius, SideA * SideB * SideC / (2.0 * Area2));
		}
	}
	PreviewMinimumRadiusCm = MinimumRadius == TNumericLimits<double>::Max() ? 1000000000.0 : MinimumRadius;
	for (int32 Index = 0; Index + 1 < WorldPoints.Num(); ++Index)
	{
		const double Horizontal = FVector2D::Distance(FVector2D(WorldPoints[Index]), FVector2D(WorldPoints[Index + 1]));
		if (Horizontal < 1.0)
		{
			LastReport = FString::Printf(TEXT("Вертикальный или нулевой участок %d."), Index);
			return false;
		}
		PreviewMaximumGrade = FMath::Max(PreviewMaximumGrade, FMath::Abs(WorldPoints[Index + 1].Z - WorldPoints[Index].Z) / Horizontal);
	}
	bPreviewValid = PreviewMinimumRadiusCm >= MinimumRadiusCm && PreviewMaximumGrade <= MaximumGrade;
	LastReport = bPreviewValid
		? FString::Printf(TEXT("Готово: %.1f м; R min %.1f м; уклон %.3f %%."), Length / 100.0, PreviewMinimumRadiusCm / 100.0, PreviewMaximumGrade * 100.0)
		: FString::Printf(TEXT("Проверка не пройдена: R min %.1f м (нужно %.1f); уклон %.3f %% (максимум %.3f %%)."),
			PreviewMinimumRadiusCm / 100.0, MinimumRadiusCm / 100.0, PreviewMaximumGrade * 100.0, MaximumGrade * 100.0);
	return bPreviewValid;
}

void AHoeRailPathController::BuildPreview()
{
	TArray<FVector> Points;
	BuildSample(Points);
	if (!PreviewTrack)
	{
		return;
	}
	PreviewTrack->ClearInstances();
	if (Points.Num() < 2)
	{
		return;
	}
	const FTransform ToLocal = GetActorTransform().Inverse();
	for (int32 Index = 0; Index + 1 < Points.Num(); ++Index)
	{
		const FVector Delta = Points[Index + 1] - Points[Index];
		const double Distance = Delta.Size();
		const int32 Count = FMath::Max(1, FMath::CeilToInt(Distance / 120.0));
		for (int32 Part = 0; Part < Count; ++Part)
		{
			const FVector Direction = Delta / Distance;
			const FRotator Rotation = FRotationMatrix::MakeFromXZ(Direction, FVector::UpVector).Rotator();
			const FVector Position = Points[Index] + Delta * (static_cast<double>(Part) / Count);
			PreviewTrack->AddInstance(FTransform(Rotation, ToLocal.TransformPosition(Position)), false);
		}
	}
	PreviewTrack->MarkRenderStateDirty();
	UE_LOG(LogHoePathController, Display, TEXT("[HOE Path] %s"), *LastReport);
}

void AHoeRailPathController::ApplyToNetwork()
{
	TArray<FVector> Points;
	if (!BuildSample(Points) || !bPreviewValid)
	{
		return;
	}
	AHoeRailNetwork* Network = TargetNetwork ? TargetNetwork.Get() : AHoeRailNetwork::Find(GetWorld());
	if (!Network)
	{
		Network = GetWorld()->SpawnActor<AHoeRailNetwork>();
		if (!Network)
		{
			LastReport = TEXT("Не удалось создать сеть.");
			bPreviewValid = false;
			return;
		}
		Network->SetActorLabel(TEXT("HoeRailNetwork"));
	}
	TargetNetwork = Network;
	int32 Index = BoundNetwork == Network && Network->Lines.IsValidIndex(BoundLineIndex) ? BoundLineIndex : INDEX_NONE;
	if (Index == INDEX_NONE)
	{
		for (int32 Other = 0; Other < Network->Lines.Num(); ++Other)
		{
			if (Network->Lines[Other].Section == Section && Network->Lines[Other].Title == LineTitle)
			{
				if (Index != INDEX_NONE)
				{
					LastReport = TEXT("Есть несколько записей с такими Section и Title. Выберите уникальные значения.");
					bPreviewValid = false;
					return;
				}
				Index = Other;
			}
		}
	}
	else
	{
		for (int32 Other = 0; Other < Network->Lines.Num(); ++Other)
		{
			if (Other != Index && Network->Lines[Other].Section == Section && Network->Lines[Other].Title == LineTitle)
			{
				LastReport = TEXT("Другая запись уже использует эти Section и Title.");
				bPreviewValid = false;
				return;
			}
		}
	}
	FHoeRailLine Line;
	Line.Title = LineTitle;
	Line.Section = Section;
	Line.NextSection = NextSection;
	const FTransform ToNetwork = Network->GetActorTransform().Inverse();
	for (const FVector& Point : Points)
	{
		Line.Points.Add(ToNetwork.TransformPosition(Point));
	}
	Network->Modify();
	if (Index == INDEX_NONE)
	{
		Index = Network->Lines.Add(Line);
	}
	else
	{
		Network->Lines[Index] = MoveTemp(Line);
	}
	BoundNetwork = Network;
	BoundLineIndex = Index;
	Network->PostEditChange();
	Network->MarkPackageDirty();
	LastReport = FString::Printf(TEXT("Записан перегон %d в сети из %d записей. Сохраните карту явно."), Index, Network->Lines.Num());
	UE_LOG(LogHoePathController, Display, TEXT("[HOE Path] %s"), *LastReport);
}
