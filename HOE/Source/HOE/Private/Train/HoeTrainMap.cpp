#include "Train/HoeTrainMap.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Train/HoeRailNetwork.h"
#include "Train/HoeTrainSegment.h"
#include "Visual/HoePaletteHelper.h"
#include "World/HoeDistrictMap.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// Лист внутри рамы SM_Kit_TrainMap (build_kit_meshes.py, train_map).
	constexpr double SheetWidthCm = 252.0;
	constexpr double SheetHeightCm = 227.0;
	constexpr double SheetCenterZ = 66.0;
	constexpr double SheetY = 8.0;
	/** Одна точка пути из двадцати пяти: на листе это два сантиметра. */
	constexpr int32 WallRailStep = 25;
}

AHoeTrainMap::AHoeTrainMap()
{
	InteractableTag = TEXT("TrainMap");
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	BoardMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoardMesh"));
	BoardMesh->SetupAttachment(RootComponent);
	BoardMesh->SetMobility(EComponentMobility::Movable);
	BoardMesh->SetRelativeLocation(FVector(0.0f, 3.0f, SheetCenterZ));
	BoardMesh->SetRelativeScale3D(FVector(2.64f, 0.06f, 2.40f));
	BoardMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BoardMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeTrainMap::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeTrainMap, TrainSegment);
}

bool AHoeTrainMap::CanInteract(const APawn* Interactor) const
{
	const AHoeDistrictMap* Map = AHoeDistrictMap::Find(GetWorld(), GetActorLocation());
	return Super::CanInteract(Interactor) && TrainSegment && Map && Map->HasMap() && AHoeRailNetwork::Find(GetWorld());
}

void AHoeTrainMap::ChooseStation(APawn* Interactor, const FString& Title)
{
	if (!HasAuthority() || !TrainSegment)
	{
		return;
	}
	const FString Answer = TrainSegment->SetDestination(Title);
	UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation(), 0.8f);
	AHoeCharacter::NotifyActorToast(Interactor, 166, 6.0f, FColor::Cyan, Answer);
	UpdatePins();
}

void AHoeTrainMap::BeginPlay()
{
	Super::BeginPlay();
	const AHoeDistrictMap* Map = AHoeDistrictMap::Find(GetWorld(), GetActorLocation());
	if (GetNetMode() != NM_DedicatedServer && Map && Map->HasMap())
	{
		BuildSheet(*Map);
		UpdatePins();
		GetWorldTimerManager().SetTimer(PinTimer, this, &AHoeTrainMap::UpdatePins, 1.0f, true);
	}
}

FVector AHoeTrainMap::ToSheet(const FVector2D& At) const
{
	const FVector2D Part = (At - World.Min) / World.GetSize();
	return FVector((Part.X - 0.5) * SheetWidthCm, SheetY, SheetCenterZ + (0.5 - Part.Y) * SheetHeightCm);
}

void AHoeTrainMap::BuildSheet(const AHoeDistrictMap& Map)
{
	World = FBox2D(Map.MapOrigin, Map.MapOrigin + Map.MapSize);
	const auto Setup = [this](UStaticMeshComponent* Part, const TCHAR* MeshPath)
	{
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, MeshPath));
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCastShadow(false);
		Part->SetupAttachment(RootComponent);
	};
	const TCHAR* Cube = TEXT("/Engine/BasicShapes/Cube.Cube");
	const TCHAR* Sphere = TEXT("/Engine/BasicShapes/Sphere.Sphere");

	// Лист рисует тот же художник, что и карту на M: M_Kit_<имя картинки>.
	const FString SheetPath = FString::Printf(TEXT("/Game/HOE/Art/Kit/Materials/M_Kit_%s.M_Kit_%s"), *Map.MapArt, *Map.MapArt);
	if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, *SheetPath))
	{
		UStaticMeshComponent* Sheet = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Setup(Sheet, TEXT("/Engine/BasicShapes/Plane.Plane"));
		Sheet->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXY(FVector::XAxisVector, -FVector::ZAxisVector).ToQuat(),
			FVector(0.0, SheetY - 1.0, SheetCenterZ), FVector(SheetWidthCm / 100.0, SheetHeightCm / 100.0, 1.0)));
		Sheet->SetMaterial(0, Paint);
		Sheet->RegisterComponent();
	}

	if (const AHoeRailNetwork* Network = AHoeRailNetwork::Find(GetWorld()))
	{
		UInstancedStaticMeshComponent* Rails = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		Setup(Rails, Cube);
		Rails->RegisterComponent();
		UInstancedStaticMeshComponent* Pins = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		Setup(Pins, Sphere);
		Pins->RegisterComponent();

		const FTransform ToWorld = Network->GetActorTransform();
		TArray<FTransform> Threads;
		for (const FHoeRailLine& Line : Network->Lines)
		{
			// Пути другого материка на этот лист не попадают.
			if (Line.Points.IsEmpty() || !World.IsInside(FVector2D(ToWorld.TransformPosition(Line.Points[0]))))
			{
				continue;
			}
			const int32 Last = Line.Points.Num() - 1;
			for (int32 Index = 0; Index < Last; Index += WallRailStep)
			{
				const FVector A = ToSheet(FVector2D(ToWorld.TransformPosition(Line.Points[Index])));
				const FVector B = ToSheet(FVector2D(ToWorld.TransformPosition(Line.Points[FMath::Min(Index + WallRailStep, Last)])));
				Threads.Emplace((B - A).ToOrientationQuat(), (A + B) * 0.5, FVector((FVector::Dist(A, B) + 0.3) / 100.0, 0.006, 0.006));
			}
		}
		Rails->AddInstances(Threads, false);
		FHoePaletteHelper::ApplySwatch(Rails, EHoePaletteSwatch::EnemyPressurer);

		TArray<FTransform> Stations;
		for (const FHoeRailStop& Stop : Network->GetStops())
		{
			// Место перрона на линии с точностью до точки пути.
			const TArray<FVector>& Points = Network->Lines[Stop.Line].Points;
			const int32 Index = FMath::Clamp(FMath::RoundToInt32(Stop.AlongCm / Network->GetLineLengthCm(Stop.Line) * (Points.Num() - 1)), 0, Points.Num() - 1);
			const FVector2D At(ToWorld.TransformPosition(Points[Index]));
			if (World.IsInside(At))
			{
				Stations.Emplace(FQuat::Identity, ToSheet(At), FVector(0.04));
			}
		}
		Pins->AddInstances(Stations, false);
		FHoePaletteHelper::ApplySwatch(Pins, EHoePaletteSwatch::WornBrass);
	}

	const auto MakePin = [&](double Size, EHoePaletteSwatch Swatch)
	{
		UStaticMeshComponent* Pin = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Setup(Pin, Sphere);
		Pin->SetRelativeScale3D(FVector(Size));
		Pin->SetVisibility(false);
		Pin->RegisterComponent();
		FHoePaletteHelper::ApplySwatch(Pin, Swatch);
		return Pin;
	};
	TrainPin = MakePin(0.055, EHoePaletteSwatch::WarmLanternGlow);
	GoalPin = MakePin(0.065, EHoePaletteSwatch::ColdVeinPulse);
}

void AHoeTrainMap::UpdatePins()
{
	if (!TrainPin || !GoalPin || !TrainSegment)
	{
		return;
	}
	TrainPin->SetRelativeLocation(ToSheet(FVector2D(GetActorLocation())) + FVector(0.0, 2.0, 0.0));
	TrainPin->SetVisibility(true);

	const AHoeRailNetwork* Network = AHoeRailNetwork::Find(GetWorld());
	const FHoeRailStop* Goal = Network ? Network->GetStops().FindByPredicate([this](const FHoeRailStop& Stop)
	{
		return Stop.Title == TrainSegment->GetDestination();
	}) : nullptr;
	if (Goal)
	{
		const TArray<FVector>& Points = Network->Lines[Goal->Line].Points;
		const int32 Index = FMath::Clamp(FMath::RoundToInt32(Goal->AlongCm / Network->GetLineLengthCm(Goal->Line) * (Points.Num() - 1)), 0, Points.Num() - 1);
		GoalPin->SetRelativeLocation(ToSheet(FVector2D(Network->GetActorTransform().TransformPosition(Points[Index]))) + FVector(0.0, 1.0, 0.0));
	}
	GoalPin->SetVisibility(Goal != nullptr);
}
