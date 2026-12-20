#include "HoeStationController.h"

#include "HoeRailPathController.h"
#include "Train/HoeStationHub.h"
#include "Components/ArrowComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Engine/EngineTypes.h"
#include "Engine/World.h"
#include "EngineUtils.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeStationController, Log, All);

AHoeStationController::AHoeStationController()
{
	PrimaryActorTick.bCanEverTick = false;
	bIsSpatiallyLoaded = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	DockMarker = CreateDefaultSubobject<UArrowComponent>(TEXT("DockMarker"));
	DockMarker->SetupAttachment(Root);
	DockMarker->ArrowSize = 8.0f;
	DockMarker->SetHiddenInGame(true);
}

bool AHoeStationController::CalculateTransform(FTransform& OutTransform)
{
	if (!GIsEditor || !GetWorld() || GetWorld()->IsGameWorld())
	{
		LastReport = TEXT("Доступно только в редакторе, вне PIE.");
		return false;
	}
	if (!RailPath || !RailPath->RailSpline || RailPath->RailSpline->GetNumberOfSplinePoints() < 2)
	{
		LastReport = TEXT("Выберите контроллер пути.");
		return false;
	}
	const USplineComponent* Spline = RailPath->RailSpline;
	if (DockDistanceCm < 0.0 || DockDistanceCm > Spline->GetSplineLength())
	{
		LastReport = TEXT("DockDistanceCm находится за пределами сплайна.");
		return false;
	}
	const FVector Dock = Spline->GetLocationAtDistanceAlongSpline(DockDistanceCm, ESplineCoordinateSpace::World);
	FVector Tangent = Spline->GetTangentAtDistanceAlongSpline(DockDistanceCm, ESplineCoordinateSpace::World);
	Tangent.Z = 0.0;
	if (!Tangent.Normalize())
	{
		LastReport = TEXT("Невозможно определить горизонтальное направление пути.");
		return false;
	}
	FRotator Rotation = Tangent.Rotation();
	if (PlatformSide < 0)
	{
		Rotation.Yaw += 180.0;
	}
	Rotation.Normalize();
	// AHoeStationHub::GetDockLocation() = ActorTransform * (-2000, 545, 0).
	const FVector Origin = Dock - Rotation.RotateVector(FVector(-2000.0, 545.0, 0.0));
	OutTransform = FTransform(Rotation, Origin, FVector::OneVector);
	return true;
}

void AHoeStationController::AlignToRail()
{
	FTransform Transform;
	if (!CalculateTransform(Transform))
	{
		return;
	}
	if (!ManagedStation)
	{
		LastReport = TEXT("Привязка рассчитана. Нажмите CreateOrUpdateStation для создания станции.");
		SetActorTransform(Transform, false, nullptr);
		return;
	}
	ManagedStation->Modify();
	ManagedStation->SetActorTransform(Transform, false, nullptr, ETeleportType::TeleportPhysics);
	ManagedStation->RerunConstructionScripts();
	ManagedStation->MarkPackageDirty();
	LastReport = TEXT("Станция выровнена: Dock совпадает с путём, перрон параллелен ему. Сохраните карту явно.");
	UE_LOG(LogHoeStationController, Display, TEXT("[HOE Station] %s"), *LastReport);
}

void AHoeStationController::CreateOrUpdateStation()
{
	FTransform Transform;
	if (!CalculateTransform(Transform))
	{
		return;
	}
	if (StationTitle.TrimStartAndEnd().IsEmpty())
	{
		LastReport = TEXT("Название станции не может быть пустым.");
		return;
	}
	if (!ManagedStation)
	{
		for (TActorIterator<AHoeStationHub> It(GetWorld()); It; ++It)
		{
			if (It->StationTitle == StationTitle)
			{
				if (ManagedStation)
				{
					ManagedStation = nullptr;
					LastReport = TEXT("Несколько станций уже используют это название. Выберите ManagedStation вручную.");
					return;
				}
				ManagedStation = *It;
			}
		}
	}
	if (!ManagedStation)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ManagedStation = GetWorld()->SpawnActor<AHoeStationHub>(Transform.GetLocation(), Transform.Rotator(), Params);
	}
	if (!ManagedStation)
	{
		LastReport = TEXT("Не удалось создать станцию.");
		return;
	}
	ManagedStation->SetOwner(this);
	ManagedStation->SetIsSpatiallyLoaded(false);
	ManagedStation->Modify();
	ManagedStation->StationTitle = StationTitle;
	ManagedStation->PlatformModel = PlatformModel;
	ManagedStation->CanopyMesh = CanopyMesh;
	ManagedStation->bHomeStation = bHomeStation;
	AlignToRail();
	ManagedStation->SetActorLabel(FString::Printf(TEXT("Station_%s"), *StationTitle));
}
