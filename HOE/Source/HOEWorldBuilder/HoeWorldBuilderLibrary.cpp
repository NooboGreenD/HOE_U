#include "HoeWorldBuilderLibrary.h"

#include "Engine/World.h"
#include "Landscape.h"
#include "LandscapeDataAccess.h"
#include "LandscapeInfo.h"
#include "LandscapeLayerInfoObject.h"
#include "LandscapeSubsystem.h"
#include "Materials/MaterialInterface.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"
#include "WorldPartition/HLOD/HLODLayer.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionRuntimeHash.h"
#include "WorldPartition/RuntimeHashSet/RuntimePartition.h"
#include "WorldPartition/RuntimeHashSet/WorldPartitionRuntimeHashSet.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, HOEWorldBuilder);

DEFINE_LOG_CATEGORY_STATIC(LogHoeWorldBuilder, Log, All);

namespace
{
	constexpr int32 Subsections = 2;
	constexpr int32 SubsectionQuads = 63;
	constexpr double ScaleZ = 150.0;

	struct FFineGrid
	{
		explicit FFineGrid(const FHoeLandscapeGrid& In)
			: G(In), SizeX((In.CoarseX - 1) * In.Upsample + 1), SizeY((In.CoarseY - 1) * In.Upsample + 1)
		{
		}

		FVector2D ToWorld(int32 X, int32 Y) const { return G.Origin + FVector2D(X, Y) * G.QuadCm; }

		/** Клетки вокруг отрезка AB с запасом Reach: Visit(индекс, расстояние до отрезка, доля пути от A к B). */
		template <typename FVisit>
		void ForEachNear(const FVector2D& A, const FVector2D& B, double Reach, FVisit&& Visit) const
		{
			const FVector2D Lo = (FVector2D::Min(A, B) - G.Origin - FVector2D(Reach, Reach)) / G.QuadCm;
			const FVector2D Hi = (FVector2D::Max(A, B) - G.Origin + FVector2D(Reach, Reach)) / G.QuadCm;
			const int32 X0 = FMath::Max(0, FMath::FloorToInt32(Lo.X)), X1 = FMath::Min(SizeX - 1, FMath::CeilToInt32(Hi.X));
			const int32 Y0 = FMath::Max(0, FMath::FloorToInt32(Lo.Y)), Y1 = FMath::Min(SizeY - 1, FMath::CeilToInt32(Hi.Y));
			const FVector2D AB = B - A;
			const double Length2 = FMath::Max(AB.SizeSquared(), 1.0);
			for (int32 Y = Y0; Y <= Y1; ++Y)
			{
				for (int32 X = X0; X <= X1; ++X)
				{
					const FVector2D P = ToWorld(X, Y);
					const double T = FMath::Clamp(FVector2D::DotProduct(P - A, AB) / Length2, 0.0, 1.0);
					Visit(Y * SizeX + X, FVector2D::Distance(P, A + AB * T), T);
				}
			}
		}

		const FHoeLandscapeGrid& G;
		const int32 SizeX;
		const int32 SizeY;
	};

	double Cubic(double A, double B, double C, double D, double T)
	{
		return B + 0.5 * T * (C - A + T * (2.0 * A - 5.0 * B + 4.0 * C - D + T * (3.0 * (B - C) + D - A)));
	}

	double SampleHeight(const FHoeLandscapeGrid& G, const TArray<float>& H, int32 X, int32 Y)
	{
		const int32 Upsample = G.Upsample;
		const int32 CX = X / Upsample;
		const int32 CY = Y / Upsample;
		const double TX = static_cast<double>(X % Upsample) / Upsample;
		const double TY = static_cast<double>(Y % Upsample) / Upsample;
		double Rows[4];
		for (int32 J = 0; J < 4; ++J)
		{
			const int32 Row = FMath::Clamp(CY + J - 1, 0, G.CoarseY - 1) * G.CoarseX;
			auto At = [&H, &G, Row, CX](int32 I) { return static_cast<double>(H[Row + FMath::Clamp(CX + I, 0, G.CoarseX - 1)]); };
			Rows[J] = Cubic(At(-1), At(0), At(1), At(2), TX);
		}
		return Cubic(Rows[0], Rows[1], Rows[2], Rows[3], TY);
	}

	void PaintStroke(const FFineGrid& Fine, const FHoeTrackStroke& Stroke, TArray<uint8>& Mask)
	{
		const double Half = Stroke.HalfWidthCm;
		for (int32 Index = 0; Index + 1 < Stroke.Points.Num(); ++Index)
		{
			Fine.ForEachNear(Stroke.Points[Index], Stroke.Points[Index + 1], Half * 2.0, [&](int32 Cell, double Dist, double)
			{
				const double Weight = Stroke.Strength * (1.0 - FMath::SmoothStep(Half, Half * 2.0, Dist));
				Mask[Cell] = FMath::Max(Mask[Cell], static_cast<uint8>(FMath::Clamp(Weight, 0.0, 1.0) * 255.0));
			});
		}
	}

	/** Сначала для каждой клетки ищется ближайшая точка линии: иначе соседние отрезки сгладили бы землю дважды. */
	void Carve(const FFineGrid& Fine, const FHoeCarveLine& Line, TArray<float>& Heights)
	{
		const double Half = Line.HalfWidthCm;
		const double Reach = Half + FMath::Max(1.0, static_cast<double>(Line.SlopeCm));
		TMap<int32, TPair<double, double>> Nearest;
		for (int32 Index = 0; Index + 1 < Line.Points.Num(); ++Index)
		{
			const FVector& A = Line.Points[Index];
			const FVector& B = Line.Points[Index + 1];
			Fine.ForEachNear(FVector2D(A), FVector2D(B), Reach, [&](int32 Cell, double Dist, double T)
			{
				if (Dist < Reach)
				{
					TPair<double, double>& Best = Nearest.FindOrAdd(Cell, TPair<double, double>(Reach, 0.0));
					if (Dist < Best.Key)
					{
						Best = TPair<double, double>(Dist, FMath::Lerp(A.Z, B.Z, T));
					}
				}
			});
		}
		for (const TPair<int32, TPair<double, double>>& Item : Nearest)
		{
			float& H = Heights[Item.Key];
			H = static_cast<float>(FMath::Lerp(Item.Value.Value, static_cast<double>(H), FMath::SmoothStep(Half, Reach, Item.Value.Key)));
		}
	}
}

ALandscape* UHoeWorldBuilderLibrary::CreateProvinceLandscape(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
	const TArray<float>& HeightsCm, const TArray<FHoeTrackStroke>& Strokes)
{
	return CreateLandscape(WorldContext, Material, LayerPackage, FHoeLandscapeGrid(), HeightsCm, {}, Strokes);
}

ALandscape* UHoeWorldBuilderLibrary::CreateLandscape(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
	const FHoeLandscapeGrid& Grid, const TArray<float>& HeightsCm, const TArray<FHoeCarveLine>& Carves, const TArray<FHoeTrackStroke>& Strokes)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const FFineGrid Fine(Grid);
	constexpr int32 ComponentQuads = Subsections * SubsectionQuads;
	if (!World || !Material || Grid.CoarseX < 2 || Grid.CoarseY < 2 || Grid.Upsample < 1 || Grid.QuadCm <= 0.0 || Grid.ProxyComponents < 1
		|| HeightsCm.Num() != Grid.CoarseX * Grid.CoarseY || (Fine.SizeX - 1) % ComponentQuads || (Fine.SizeY - 1) % ComponentQuads)
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("CreateLandscape: нужен мир, материал и %d x %d высот (дано %d), клеток по стороне кратно %d"),
			Grid.CoarseX, Grid.CoarseY, HeightsCm.Num(), ComponentQuads);
		return nullptr;
	}

	TArray<float> FineHeights;
	FineHeights.SetNumUninitialized(Fine.SizeX * Fine.SizeY);
	for (int32 Y = 0; Y < Fine.SizeY; ++Y)
	{
		for (int32 X = 0; X < Fine.SizeX; ++X)
		{
			FineHeights[Y * Fine.SizeX + X] = static_cast<float>(SampleHeight(Grid, HeightsCm, X, Y));
		}
	}
	for (const FHoeCarveLine& Line : Carves)
	{
		Carve(Fine, Line, FineHeights);
	}
	TArray<uint16> Heights;
	Heights.SetNumUninitialized(FineHeights.Num());
	for (int32 Index = 0; Index < FineHeights.Num(); ++Index)
	{
		Heights[Index] = LandscapeDataAccess::GetTexHeight(static_cast<float>(FineHeights[Index] / ScaleZ));
	}

	const FName LayerName(TEXT("Track"));
	const FString LayerAsset = FPackageName::GetShortName(LayerPackage);
	ULandscapeLayerInfoObject* LayerInfo = LoadObject<ULandscapeLayerInfoObject>(nullptr, *(LayerPackage + TEXT(".") + LayerAsset), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!LayerInfo)
	{
		UPackage* Package = CreatePackage(*LayerPackage);
		LayerInfo = NewObject<ULandscapeLayerInfoObject>(Package, *LayerAsset, RF_Public | RF_Standalone);
		LayerInfo->SetLayerName(LayerName, false);
		LayerInfo->SetBlendMethod(ELandscapeTargetLayerBlendMethod::None, false);
		Package->MarkPackageDirty();
	}
	FLandscapeImportLayerInfo Layer(LayerName);
	Layer.LayerInfo = LayerInfo;
	Layer.LayerData.SetNumZeroed(FineHeights.Num());
	for (const FHoeTrackStroke& Stroke : Strokes)
	{
		PaintStroke(Fine, Stroke, Layer.LayerData);
	}

	TMap<FGuid, TArray<uint16>> HeightData;
	HeightData.Add(FGuid(), MoveTemp(Heights));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> LayerData;
	LayerData.Add(FGuid(), { MoveTemp(Layer) });

	ALandscape* Landscape = World->SpawnActor<ALandscape>(FVector(Grid.Origin, 0.0), FRotator::ZeroRotator);
	Landscape->LandscapeMaterial = Material;
	Landscape->SetActorRelativeScale3D(FVector(Grid.QuadCm, Grid.QuadCm, ScaleZ));
	Landscape->bAreNewLandscapeActorsSpatiallyLoaded = false;
	Landscape->Import(FGuid::NewGuid(), 0, 0, Fine.SizeX - 1, Fine.SizeY - 1, Subsections, SubsectionQuads, HeightData, nullptr, LayerData,
		ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());

	ULandscapeInfo* Info = Landscape->GetLandscapeInfo();
	Info->UpdateLayerInfoMap(Landscape);
	Landscape->AddTargetLayer(LayerName, FLandscapeTargetLayerSettings(LayerInfo));
	World->GetSubsystem<ULandscapeSubsystem>()->ChangeGridSize(Info, static_cast<uint32>(Grid.ProxyComponents));
	Landscape->ForceLayersFullUpdate();
	return Landscape;
}

bool UHoeWorldBuilderLibrary::SetStreamingGrid(UObject* WorldContext, int32 CellSizeCm, int32 LoadingRangeCm, const UHLODLayer* FarLayer)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	UWorldPartition* Partition = World ? World->GetWorldPartition() : nullptr;
	UWorldPartitionRuntimeHashSet* Hash = Partition ? Cast<UWorldPartitionRuntimeHashSet>(Partition->RuntimeHash) : nullptr;
	const FArrayProperty* ListProperty = FindFProperty<FArrayProperty>(UWorldPartitionRuntimeHashSet::StaticClass(), TEXT("RuntimePartitions"));
	if (!Hash || !ListProperty)
	{
		return false;
	}
	FScriptArrayHelper List(ListProperty, ListProperty->ContainerPtrToValuePtr<void>(Hash));
	if (List.Num() == 0)
	{
		return false;
	}
	FRuntimePartitionDesc& Desc = *reinterpret_cast<FRuntimePartitionDesc*>(List.GetRawPtr(0));
	URuntimePartition* Main = Desc.MainLayer;
	const FUInt32Property* CellProperty = Main ? FindFProperty<FUInt32Property>(Main->GetClass(), TEXT("CellSize")) : nullptr;
	if (!CellProperty)
	{
		return false;
	}
	Hash->Modify();
	Main->Modify();
	if (FarLayer)
	{
		// Раздел «загружен всегда» движок достраивает сам при открытии карты (FixupHLODSetup).
		Desc.HLODSetups.Empty();
		FRuntimePartitionHLODSetup& Setup = Desc.HLODSetups.AddDefaulted_GetRef();
		Setup.HLODLayers.Add(FarLayer);
		Setup.bIsSpatiallyLoaded = false;
	}
	Main->LoadingRange = LoadingRangeCm;
	CellProperty->SetPropertyValue_InContainer(Main, static_cast<uint32>(CellSizeCm));
	Main->MarkPackageDirty();
	return true;
}
