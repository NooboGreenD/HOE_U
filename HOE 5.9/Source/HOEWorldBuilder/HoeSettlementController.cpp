#include "HoeSettlementController.h"

#include "Train/HoeRailNetwork.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "Math/RandomStream.h"
#include "Misc/SecureHash.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeSettlementController, Log, All);

namespace
{
	struct FPad2D
	{
		FVector2D Center;
		FVector2D Half;
		FVector2D X;
		FVector2D Y;
	};

	FVector2D ToLocal(const FPad2D& Pad, const FVector2D& Point)
	{
		const FVector2D Delta = Point - Pad.Center;
		return FVector2D(FVector2D::DotProduct(Delta, Pad.X), FVector2D::DotProduct(Delta, Pad.Y));
	}

	FVector2D ToWorld(const FPad2D& Pad, const FVector2D& Point)
	{
		return Pad.Center + Pad.X * Point.X + Pad.Y * Point.Y;
	}

	bool Overlaps(const FPad2D& A, const FPad2D& B)
	{
		const FVector2D Delta = B.Center - A.Center;
		const FVector2D Axes[] = { A.X, A.Y, B.X, B.Y };
		for (const FVector2D& Axis : Axes)
		{
			const double RA = FMath::Abs(FVector2D::DotProduct(A.X, Axis)) * A.Half.X + FMath::Abs(FVector2D::DotProduct(A.Y, Axis)) * A.Half.Y;
			const double RB = FMath::Abs(FVector2D::DotProduct(B.X, Axis)) * B.Half.X + FMath::Abs(FVector2D::DotProduct(B.Y, Axis)) * B.Half.Y;
			if (FMath::Abs(FVector2D::DotProduct(Delta, Axis)) >= RA + RB)
			{
				return false;
			}
		}
		return true;
	}

	bool Crosses(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FVector2D& D)
	{
		auto Cross = [](const FVector2D& U, const FVector2D& V) { return U.X * V.Y - U.Y * V.X; };
		const FVector2D AB = B - A, CD = D - C;
		const double Denominator = Cross(AB, CD);
		if (FMath::Abs(Denominator) < KINDA_SMALL_NUMBER)
		{
			return false;
		}
		const double T = Cross(C - A, CD) / Denominator;
		const double U = Cross(C - A, AB) / Denominator;
		return T >= 0.0 && T <= 1.0 && U >= 0.0 && U <= 1.0;
	}

	bool NearRail(const FPad2D& Original, double Clearance, const AHoeRailNetwork* Network)
	{
		if (!Network)
		{
			return false;
		}
		FPad2D Pad = Original;
		Pad.Half += FVector2D(Clearance);
		const FTransform ToWorld = Network->GetActorTransform();
		for (const FHoeRailLine& Line : Network->Lines)
		{
			for (int32 Index = 0; Index + 1 < Line.Points.Num(); ++Index)
			{
				const FVector2D A = ToLocal(Pad, FVector2D(ToWorld.TransformPosition(Line.Points[Index])));
				const FVector2D B = ToLocal(Pad, FVector2D(ToWorld.TransformPosition(Line.Points[Index + 1])));
				if ((FMath::Abs(A.X) <= Pad.Half.X && FMath::Abs(A.Y) <= Pad.Half.Y) ||
					(FMath::Abs(B.X) <= Pad.Half.X && FMath::Abs(B.Y) <= Pad.Half.Y))
				{
					return true;
				}
				const FVector2D C[] = { FVector2D(-Pad.Half.X, -Pad.Half.Y), FVector2D(Pad.Half.X, -Pad.Half.Y), Pad.Half, FVector2D(-Pad.Half.X, Pad.Half.Y) };
				for (int32 Side = 0; Side < 4; ++Side)
				{
					if (Crosses(A, B, C[Side], C[(Side + 1) % 4]))
					{
						return true;
					}
				}
			}
		}
		return false;
	}
}

AHoeSettlementController::AHoeSettlementController()
{
	PrimaryActorTick.bCanEverTick = false;
	// Контроллер ссылается на непространственный Landscape и должен загружаться вместе с картой.
	bIsSpatiallyLoaded = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	TrackLayerPackage = TEXT("/Game/HOE/Art/Environment/Ashwood/Materials/LI_Track");
	HouseMeshes.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Art/Environment/ProvinceW05/Meshes/SM_W05_House.SM_W05_House")));
	HouseMeshes.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_Cabin.SM_Ashwood_Cabin")));
	CivicMeshes.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Art/Kit/Meshes/SM_Kit_StationHouse.SM_Kit_StationHouse")));
	UtilityMeshes.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Art/Environment/ProvinceW05/Meshes/SM_W05_Barn.SM_W05_Barn")));
	HouseMeshes.Remove(nullptr);
	CivicMeshes.Remove(nullptr);
	UtilityMeshes.Remove(nullptr);
}

bool AHoeSettlementController::SamplePad(FPlacement& Placement) const
{
	if (!Landscape)
	{
		return false;
	}
	FPad2D Pad{ FVector2D(Placement.Transform.GetLocation()), Placement.Half, Placement.XAxis, Placement.YAxis };
	TArray<FVector2D> Points;
	for (int32 X = -1; X <= 1; ++X)
	{
		for (int32 Y = -1; Y <= 1; ++Y)
		{
			Points.Add(ToWorld(Pad, FVector2D(X * Placement.Half.X, Y * Placement.Half.Y)));
		}
	}
	const TArray<float> Heights = UHoeWorldBuilderLibrary::SampleSavedLandscape(Landscape, Points);
	if (Heights.Num() != Points.Num())
	{
		return false;
	}
	Placement.GroundMin = TNumericLimits<double>::Max();
	Placement.GroundMax = -TNumericLimits<double>::Max();
	for (const float Height : Heights)
	{
		if (!FMath::IsFinite(Height))
		{
			return false;
		}
		Placement.GroundMin = FMath::Min<double>(Placement.GroundMin, Height);
		Placement.GroundMax = FMath::Max<double>(Placement.GroundMax, Height);
	}
	Placement.Transform.SetLocation(FVector(Placement.Transform.GetLocation().X, Placement.Transform.GetLocation().Y, Placement.GroundMax));
	return true;
}

bool AHoeSettlementController::BuildPlan(TArray<FPlacement>& OutPlacements)
{
	OutPlacements.Reset();
	LastPlanHash.Reset();
	PreviewPlacementCount = 0;
	if (!GIsEditor || !GetWorld() || GetWorld()->IsGameWorld())
	{
		LastReport = TEXT("Доступно только в редакторе, вне PIE.");
		return false;
	}
	if (HouseMeshes.Num() == 0 || HouseMeshes.Contains(nullptr))
	{
		LastReport = TEXT("Задайте хотя бы один корректный HouseMesh.");
		return false;
	}
	if (!Landscape)
	{
		for (TActorIterator<ALandscape> It(GetWorld()); It; ++It)
		{
			Landscape = *It;
			break;
		}
	}
	if (!Landscape)
	{
		LastReport = TEXT("Выберите Landscape: по нему рассчитываются высоты площадок.");
		return false;
	}
	if (bFlattenBuildingPads && (TrackLayerPackage.IsEmpty() || LandscapeGrid.CoarseX < 2 || LandscapeGrid.CoarseY < 2 || LandscapeGrid.Upsample < 1))
	{
		LastReport = TEXT("Для выравнивания задайте TrackLayerPackage и корректную LandscapeGrid.");
		return false;
	}
	FRandomStream Random(RandomSeed);
	int32 RejectedSlope = 0, RejectedRail = 0;
	const int32 AttemptLimit = FMath::Max(100, BuildingCount * 100);
	for (int32 Attempt = 0; Attempt < AttemptLimit && OutPlacements.Num() < BuildingCount; ++Attempt)
	{
		const int32 Index = OutPlacements.Num();
		UStaticMesh* Mesh = nullptr;
		if (Index == 0 && CivicMeshes.Num() > 0)
		{
			Mesh = CivicMeshes[Random.RandRange(0, CivicMeshes.Num() - 1)];
		}
		else if (Index % 5 == 4 && UtilityMeshes.Num() > 0)
		{
			Mesh = UtilityMeshes[Random.RandRange(0, UtilityMeshes.Num() - 1)];
		}
		if (!Mesh)
		{
			Mesh = HouseMeshes[Random.RandRange(0, HouseMeshes.Num() - 1)];
		}
		if (!Mesh)
		{
			continue;
		}
		const double Angle = Index == 0 ? 0.0 : Random.FRandRange(0.0, 2.0 * PI);
		const double Radius = Index == 0 ? 0.0 : FMath::Sqrt(Random.FRand()) * (OuterRadiusCm - InnerRadiusCm) + InnerRadiusCm;
		const FVector Offset = Index == 0 ? FVector::ZeroVector : GetActorRotation().RotateVector(FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 0.0));
		const FVector Center = GetActorLocation() + Offset;
		const double Yaw = Index == 0 ? GetActorRotation().Yaw : GetActorRotation().Yaw + FMath::RadiansToDegrees(Angle) + 180.0;
		const FRotator Rotation(0.0, Yaw, 0.0);
		FPlacement Placement;
		Placement.Mesh = Mesh;
		Placement.Transform = FTransform(Rotation, Center);
		const FBoxSphereBounds Bounds = Mesh->GetBounds();
		Placement.Half = FVector2D(Bounds.BoxExtent.X, Bounds.BoxExtent.Y) + BuildingGapCm * 0.5;
		Placement.XAxis = FVector2D(FMath::Cos(FMath::DegreesToRadians(Yaw)), FMath::Sin(FMath::DegreesToRadians(Yaw)));
		Placement.YAxis = FVector2D(-Placement.XAxis.Y, Placement.XAxis.X);
		FPad2D Pad{ FVector2D(Center), Placement.Half, Placement.XAxis, Placement.YAxis };
		if (Index > 0)
		{
			FPad2D Vertical = Pad;
			Vertical.Center.X = GetActorLocation().X;
			Vertical.Half.X = StreetWidthCm * 0.5;
			FPad2D Horizontal = Pad;
			Horizontal.Center.Y = GetActorLocation().Y;
			Horizontal.Half.Y = StreetWidthCm * 0.5;
			if (Overlaps(Pad, Vertical) || Overlaps(Pad, Horizontal))
			{
				continue;
			}
		}
		bool bOverlap = false;
		for (const FPlacement& Other : OutPlacements)
		{
			if (Overlaps(Pad, FPad2D{ FVector2D(Other.Transform.GetLocation()), Other.Half, Other.XAxis, Other.YAxis }))
			{
				bOverlap = true;
				break;
			}
		}
		if (bOverlap)
		{
			continue;
		}
		if (NearRail(Pad, RailClearanceCm, AHoeRailNetwork::Find(GetWorld())))
		{
			++RejectedRail;
			continue;
		}
		if (!SamplePad(Placement))
		{
			LastReport = TEXT("Площадка выходит за границы Landscape.");
			return false;
		}
		if (bRejectBelowWaterLevel && Placement.GroundMin <= WaterLevelCm)
		{
			continue;
		}
		if (!bFlattenBuildingPads && Placement.GroundMax - Placement.GroundMin > MaxGroundDeltaCm)
		{
			++RejectedSlope;
			continue;
		}
		OutPlacements.Add(Placement);
	}
	if (OutPlacements.Num() < BuildingCount)
	{
		LastReport = FString::Printf(TEXT("Размещено %d из %d. Отклонено по рельсам %d, по склону %d. Увеличьте радиус или разрешите выравнивание."),
			OutPlacements.Num(), BuildingCount, RejectedRail, RejectedSlope);
		return false;
	}
	PreviewPlacementCount = OutPlacements.Num();
	LastReport = FString::Printf(TEXT("План готов: %d зданий; по рельсам отклонено %d, по склону %d."), OutPlacements.Num(), RejectedRail, RejectedSlope);
	return true;
}

void AHoeSettlementController::PreviewSettlement()
{
	TArray<FPlacement> Placements;
	BuildPlan(Placements);
	UE_LOG(LogHoeSettlementController, Display, TEXT("[HOE Settlement] %s"), *LastReport);
}

void AHoeSettlementController::ClearGenerated()
{
	for (AStaticMeshActor* Actor : GeneratedActors)
	{
		if (IsValid(Actor) && Actor->GetOwner() == this && Actor->ActorHasTag(TEXT("HoeSettlementGenerated")))
		{
			Actor->Modify();
			Actor->Destroy();
		}
	}
	GeneratedActors.Reset();
}

void AHoeSettlementController::ClearSettlement()
{
	if (!GIsEditor || !GetWorld() || GetWorld()->IsGameWorld())
	{
		LastReport = TEXT("Доступно только в редакторе, вне PIE.");
		return;
	}
	Modify();
	const int32 Count = GeneratedActors.Num();
	ClearGenerated();
	LastPlanHash.Reset();
	PreviewPlacementCount = 0;
	LastReport = FString::Printf(TEXT("Удалено %d собственных объектов; Landscape не изменён."), Count);
	MarkPackageDirty();
}

void AHoeSettlementController::GenerateSettlement()
{
	TArray<FPlacement> Placements;
	if (!BuildPlan(Placements))
	{
		return;
	}
	if (bFlattenBuildingPads)
	{
		TArray<FHoeCarveLine> Carves;
		TArray<FHoeTrackStroke> Streets;
		for (const FPlacement& Placement : Placements)
		{
			FHoeCarveLine Carve;
			const FVector Center = Placement.Transform.GetLocation();
			Carve.Points = { Center - FVector(Placement.XAxis, 0.0) * 10.0, Center + FVector(Placement.XAxis, 0.0) * 10.0 };
			Carve.HalfWidthCm = static_cast<float>(Placement.Half.Size() + 100.0);
			Carve.SlopeCm = PadSlopeCm;
			Carves.Add(Carve);
		}
		for (int32 Axis = 0; Axis < 2; ++Axis)
		{
			const FVector Direction = GetActorRotation().RotateVector(Axis == 0 ? FVector::ForwardVector : FVector::RightVector);
			FHoeTrackStroke Street;
			Street.Points = { FVector2D(GetActorLocation() - Direction * OuterRadiusCm), FVector2D(GetActorLocation() + Direction * OuterRadiusCm) };
			Street.HalfWidthCm = StreetWidthCm * 0.5;
			Street.Strength = 0.95f;
			Streets.Add(Street);
		}
		if (!UHoeWorldBuilderLibrary::ShapeLandscape(GetWorld(), TrackLayerPackage, LandscapeGrid, Carves, Streets))
		{
			LastReport = TEXT("Не удалось выровнять Landscape. Здания не созданы.");
			return;
		}
		for (FPlacement& Placement : Placements)
		{
			if (!SamplePad(Placement))
			{
				LastReport = TEXT("После выравнивания не удалось измерить площадку. Здания не созданы.");
				return;
			}
		}
	}
	Modify();
	ClearGenerated();
	FString Signature = FString::Printf(TEXT("%d|%d|%.3f"), RandomSeed, BuildingCount, OuterRadiusCm);
	for (int32 Index = 0; Index < Placements.Num(); ++Index)
	{
		const FPlacement& Placement = Placements[Index];
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(Placement.Transform.GetLocation(), Placement.Transform.Rotator(), Params);
		if (!Actor)
		{
			LastReport = TEXT("Не удалось создать здание. Повторите генерацию после проверки карты.");
			return;
		}
		Actor->SetOwner(this);
		Actor->SetIsSpatiallyLoaded(false);
		Actor->Tags.Add(TEXT("HoeSettlementGenerated"));
		Actor->SetActorLabel(FString::Printf(TEXT("%s_%02d"), *SettlementTitle, Index));
		Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Static);
		Actor->GetStaticMeshComponent()->SetStaticMesh(Placement.Mesh);
		GeneratedActors.Add(Actor);
		const FVector P = Placement.Transform.GetLocation();
		Signature += FString::Printf(TEXT("|%s;%.3f;%.3f;%.3f;%.3f"), *Placement.Mesh->GetName(), P.X, P.Y, P.Z, Placement.Transform.Rotator().Yaw);
	}
	LastPlanHash = FMD5::HashAnsiString(*Signature);
	LastReport = FString::Printf(TEXT("Создано %d зданий. Повторная генерация заменяет только их. Сохраните карту явно."), GeneratedActors.Num());
	MarkPackageDirty();
	UE_LOG(LogHoeSettlementController, Display, TEXT("[HOE Settlement] %s %s"), *LastReport, *LastPlanHash);
}
