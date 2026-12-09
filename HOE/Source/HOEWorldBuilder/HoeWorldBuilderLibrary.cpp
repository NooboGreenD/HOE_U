#include "HoeWorldBuilderLibrary.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "LandscapeDataAccess.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeInfo.h"
#include "LandscapeLayerInfoObject.h"
#include "LandscapeSubsystem.h"
#include "Materials/MaterialInterface.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"
#include "WorldPartition/HLOD/HLODLayer.h"
#include "World/HoeBiomeMap.h"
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

	/** На карте несколько ландшафтов: материки и острова. Нужен тот, что создан по этой сетке. */
	ALandscape* FindLandscape(UWorld* World, const FHoeLandscapeGrid& Grid)
	{
		for (TActorIterator<ALandscape> It(World); It; ++It)
		{
			if (FVector2D::Distance(FVector2D(It->GetActorLocation()), Grid.Origin) < Grid.QuadCm)
			{
				return *It;
			}
		}
		return nullptr;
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

bool UHoeWorldBuilderLibrary::ShapeLandscape(UObject* WorldContext, const FString& LayerPackage, const FHoeLandscapeGrid& Grid,
	const TArray<FHoeCarveLine>& Carves, const TArray<FHoeTrackStroke>& Strokes)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	ALandscape* Landscape = World ? FindLandscape(World, Grid) : nullptr;
	ULandscapeInfo* Info = Landscape ? Landscape->GetLandscapeInfo() : nullptr;
	const ULandscapeEditLayerBase* EditLayer = Landscape ? Landscape->GetEditLayerConst(0) : nullptr;
	ULandscapeLayerInfoObject* LayerInfo = LoadObject<ULandscapeLayerInfoObject>(nullptr, *(LayerPackage + TEXT(".") + FPackageName::GetShortName(LayerPackage)));
	const FFineGrid Fine(Grid);
	FBox2D Area(ForceInit);
	for (const FHoeCarveLine& Line : Carves)
	{
		for (const FVector& P : Line.Points)
		{
			Area += FBox2D(FVector2D(P), FVector2D(P)).ExpandBy(Line.HalfWidthCm + Line.SlopeCm);
		}
	}
	for (const FHoeTrackStroke& Stroke : Strokes)
	{
		for (const FVector2D& P : Stroke.Points)
		{
			Area += FBox2D(P, P).ExpandBy(Stroke.HalfWidthCm * 2.0);
		}
	}
	if (!Info || !EditLayer || !LayerInfo || !Area.bIsValid)
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("ShapeLandscape: нужны ландшафт со слоем правок, слой %s и хотя бы одна линия"), *LayerPackage);
		return false;
	}
	const int32 X0 = FMath::Clamp(FMath::FloorToInt32((Area.Min.X - Grid.Origin.X) / Grid.QuadCm), 0, Fine.SizeX - 1);
	const int32 Y0 = FMath::Clamp(FMath::FloorToInt32((Area.Min.Y - Grid.Origin.Y) / Grid.QuadCm), 0, Fine.SizeY - 1);
	const int32 X1 = FMath::Clamp(FMath::CeilToInt32((Area.Max.X - Grid.Origin.X) / Grid.QuadCm), 0, Fine.SizeX - 1);
	const int32 Y1 = FMath::Clamp(FMath::CeilToInt32((Area.Max.Y - Grid.Origin.Y) / Grid.QuadCm), 0, Fine.SizeY - 1);
	const int32 Offset = Y0 * Fine.SizeX + X0;

	{
		FScopedSetLandscapeEditingLayer Scope(Landscape, EditLayer->GetGuid());
		FLandscapeEditDataInterface Edit(Info);
		TArray<uint16> Raw;
		Raw.SetNumZeroed(Fine.SizeX * Fine.SizeY);
		Edit.GetHeightDataFast(X0, Y0, X1, Y1, Raw.GetData() + Offset, Fine.SizeX);
		TArray<float> Heights;
		Heights.SetNumZeroed(Raw.Num());
		TArray<uint8> Mask;
		Mask.SetNumZeroed(Raw.Num());
		Edit.GetWeightDataFast(LayerInfo, X0, Y0, X1, Y1, Mask.GetData() + Offset, Fine.SizeX);
		for (int32 Y = Y0; Y <= Y1; ++Y)
		{
			for (int32 X = X0; X <= X1; ++X)
			{
				Heights[Y * Fine.SizeX + X] = static_cast<float>(LandscapeDataAccess::GetLocalHeight(Raw[Y * Fine.SizeX + X]) * ScaleZ);
			}
		}
		for (const FHoeCarveLine& Line : Carves)
		{
			Carve(Fine, Line, Heights);
		}
		for (const FHoeTrackStroke& Stroke : Strokes)
		{
			PaintStroke(Fine, Stroke, Mask);
		}
		for (int32 Y = Y0; Y <= Y1; ++Y)
		{
			for (int32 X = X0; X <= X1; ++X)
			{
				Raw[Y * Fine.SizeX + X] = LandscapeDataAccess::GetTexHeight(static_cast<float>(Heights[Y * Fine.SizeX + X] / ScaleZ));
			}
		}
		Edit.SetHeightData(X0, Y0, X1, Y1, Raw.GetData() + Offset, Fine.SizeX, true);
		Edit.SetAlphaData(LayerInfo, X0, Y0, X1, Y1, Mask.GetData() + Offset, Fine.SizeX);
		Edit.Flush();
	}
	Landscape->ForceLayersFullUpdate();
	return true;
}

bool UHoeWorldBuilderLibrary::FillBiomeMap(UObject* WorldContext, UHoeBiomeMap* Map, const FHoeLandscapeGrid& Grid, const TArray<float>& Forest,
	const TArray<FHoeTrackStroke>& Obstacles, const TArray<uint8>& Biomes, const TArray<float>& Water)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const ALandscape* Landscape = World ? FindLandscape(World, Grid) : nullptr;
	ULandscapeInfo* Info = Landscape ? Landscape->GetLandscapeInfo() : nullptr;
	const FFineGrid Fine(Grid);
	if (!Map || !Info || Forest.Num() != Grid.CoarseX * Grid.CoarseY || (!Biomes.IsEmpty() && Biomes.Num() != Forest.Num())
		|| Water.Num() != Forest.Num())
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("FillBiomeMap: нужны карта, ландшафт и %d x %d значений леса"), Grid.CoarseX, Grid.CoarseY);
		return false;
	}

	const int32 Num = Fine.SizeX * Fine.SizeY;
	TArray<uint16> Raw;
	Raw.SetNumZeroed(Num);
	FLandscapeEditDataInterface Edit(Info);
	Edit.GetHeightDataFast(0, 0, Fine.SizeX - 1, Fine.SizeY - 1, Raw.GetData(), 0);
	TArray<float> Heights;
	TArray<uint8> Wood;
	Heights.SetNumUninitialized(Num);
	Wood.SetNumUninitialized(Num);
	const FTransform ToWorld = Landscape->GetActorTransform();
	for (int32 Y = 0; Y < Fine.SizeY; ++Y)
	{
		for (int32 X = 0; X < Fine.SizeX; ++X)
		{
			const int32 Index = Y * Fine.SizeX + X;
			Heights[Index] = static_cast<float>(ToWorld.GetLocation().Z + ToWorld.GetScale3D().Z * LandscapeDataAccess::GetLocalHeight(Raw[Index]));
			Wood[Index] = static_cast<uint8>(FMath::RoundToInt32(255.0 * FMath::Clamp(SampleHeight(Grid, Forest, X, Y), 0.0, 1.0)));
		}
	}

	TArray<uint8> Clear;
	Clear.Init(MAX_uint8, Num);
	for (const FHoeTrackStroke& Line : Obstacles)
	{
		for (int32 Index = 0; Index < FMath::Max(1, Line.Points.Num() - 1); ++Index)
		{
			const FVector2D A = Line.Points[Index];
			const FVector2D B = Line.Points[FMath::Min(Index + 1, Line.Points.Num() - 1)];
			Fine.ForEachNear(A, B, Line.HalfWidthCm + UHoeBiomeMap::MaxClearCm, [&Clear, &Line](int32 Cell, double Dist, double)
			{
				const double Free = FMath::Clamp((Dist - Line.HalfWidthCm) / UHoeBiomeMap::MaxClearCm, 0.0, 1.0);
				Clear[Cell] = FMath::Min(Clear[Cell], static_cast<uint8>(FMath::RoundToInt32(Free * 255.0)));
			});
		}
	}

	// Расстояние до воды: ноль в затопленных клетках, дальше растёт от клетки к клетке (два прохода).
	constexpr float WetMarginCm = 40.0f;
	TArray<float> Shore;
	Shore.SetNumUninitialized(Num);
	int32 NumWet = 0;
	for (int32 Index = 0; Index < Num; ++Index)
	{
		const int32 CX = FMath::Min((Index % Fine.SizeX + Grid.Upsample / 2) / Grid.Upsample, Grid.CoarseX - 1);
		const int32 CY = FMath::Min((Index / Fine.SizeX + Grid.Upsample / 2) / Grid.Upsample, Grid.CoarseY - 1);
		const bool bWet = Heights[Index] < Water[CY * Grid.CoarseX + CX] + WetMarginCm;
		Shore[Index] = bWet ? 0.0f : UHoeBiomeMap::MaxClearCm * 2.0f;
		NumWet += bWet;
	}
	const float Side = static_cast<float>(Grid.QuadCm);
	const float Diagonal = Side * UE_SQRT_2;
	for (const int32 Dir : { 1, -1 })
	{
		for (int32 Step = 0; Step < Num; ++Step)
		{
			const int32 Index = Dir > 0 ? Step : Num - 1 - Step;
			const int32 X = Index % Fine.SizeX;
			const int32 Y = Index / Fine.SizeX;
			const auto Pull = [&](int32 DX, int32 DY, float Cost)
			{
				const int32 NX = X + DX * Dir;
				const int32 NY = Y + DY * Dir;
				if (NX >= 0 && NX < Fine.SizeX && NY >= 0 && NY < Fine.SizeY)
				{
					Shore[Index] = FMath::Min(Shore[Index], Shore[NY * Fine.SizeX + NX] + Cost);
				}
			};
			Pull(-1, 0, Side);
			Pull(0, -1, Side);
			Pull(-1, -1, Diagonal);
			Pull(1, -1, Diagonal);
		}
	}
	for (int32 Index = 0; Index < Num; ++Index)
	{
		const float Free = FMath::Clamp((Shore[Index] - 0.5f * Side) / UHoeBiomeMap::MaxClearCm, 0.0f, 1.0f);
		Clear[Index] = FMath::Min(Clear[Index], static_cast<uint8>(FMath::RoundToInt32(Free * 255.0f)));
	}
	UE_LOG(LogHoeWorldBuilder, Display, TEXT("FillBiomeMap: под водой %d клеток из %d"), NumWet, Num);

	TArray<uint8> Biome;
	if (!Biomes.IsEmpty())
	{
		Biome.SetNumUninitialized(Num);
		for (int32 Index = 0; Index < Num; ++Index)
		{
			const int32 CX = FMath::Min((Index % Fine.SizeX + Grid.Upsample / 2) / Grid.Upsample, Grid.CoarseX - 1);
			const int32 CY = FMath::Min((Index / Fine.SizeX + Grid.Upsample / 2) / Grid.Upsample, Grid.CoarseY - 1);
			Biome[Index] = Biomes[CY * Grid.CoarseX + CX];
		}
	}
	Map->Store(Grid.Origin, Grid.QuadCm, Fine.SizeX, Fine.SizeY, Heights, Wood, Clear, Biome);
	return true;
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
