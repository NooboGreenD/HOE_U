#include "HoeWorldBuilderLibrary.h"

#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Serialization/BufferArchive.h"
#include "EngineUtils.h"
#include "Landscape.h"
#include "LandscapeComponent.h"
#include "LandscapeDataAccess.h"
#include "LandscapeEdit.h"
#include "LandscapeEditLayer.h"
#include "LandscapeInfo.h"
#include "LandscapeLayerInfoObject.h"
#include "LandscapeProxy.h"
#include "LandscapeHeightfieldCollisionComponent.h"
#include "LandscapeSubsystem.h"
#include "Materials/MaterialInterface.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"
#include "WorldPartition/HLOD/HLODLayer.h"
#include "World/HoeBiomeMap.h"
#include "World/HoeDistrictMap.h"

#include <limits>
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
	constexpr double LegacyScaleZ = 150.0;
	constexpr int32 ComponentQuads = Subsections * SubsectionQuads;

	double WorldHeight(uint16 Raw, const FTransform& Transform)
	{
		return Transform.GetLocation().Z + LandscapeDataAccess::GetLocalHeight(Raw) * Transform.GetScale3D().Z;
	}

	bool FitsHeight(double Height, double OriginZ, double ZScale)
	{
		const double Local = (Height - OriginZ) / ZScale;
		return FMath::IsFinite(Local) && Local >= LandscapeDataAccess::GetLocalHeight(0)
			&& Local <= LandscapeDataAccess::GetLocalHeight(MAX_uint16);
	}

	struct FSavedSurface
	{
		int32 X0 = 0, Y0 = 0, X1 = 0, Y1 = 0;
		FIntPoint RootSectionBase = FIntPoint::ZeroValue;
		FTransform Transform;
		TArray<uint16> Grid;
		TArray<uint8> Tracks;

		bool Read(ALandscape* Landscape, bool bReadTracks = false)
		{
			ULandscapeInfo* Info = Landscape ? Landscape->GetLandscapeInfo() : nullptr;
			if (!Info || !Info->GetLandscapeExtent(X0, Y0, X1, Y1) || X1 <= X0 || Y1 <= Y0)
			{
				return false;
			}
			Transform = Landscape->GetActorTransform();
			RootSectionBase = Landscape->GetSectionBase();
			const int32 Stride = X1 - X0 + 1;
			Grid.SetNumZeroed(Stride * (Y1 - Y0 + 1));
			FLandscapeEditDataInterface Edit(Info, false);
			Edit.GetHeightDataFast(X0, Y0, X1, Y1, Grid.GetData(), Stride);
			if (bReadTracks)
			{
				ULandscapeLayerInfoObject* Layer = Info->GetLayerInfoByName(TEXT("Track"), Landscape);
				if (!Layer)
				{
					return false;
				}
				Tracks.SetNumZeroed(Grid.Num());
				Edit.GetWeightDataFast(Layer, X0, Y0, X1, Y1, Tracks.GetData(), Stride);
			}
			return true;
		}

		bool Sample(const FVector2D& World, double& Z, double& EdgeDistanceCm, double* Track = nullptr) const
		{
			const FVector Local = Transform.InverseTransformPosition(FVector(World, Transform.GetLocation().Z));
			const double X = Local.X + RootSectionBase.X, Y = Local.Y + RootSectionBase.Y;
			if (X < X0 || Y < Y0 || X > X1 || Y > Y1)
			{
				return false;
			}
			const FVector Scale = Transform.GetScale3D();
			EdgeDistanceCm = FMath::Min(FMath::Min(X - X0, X1 - X) * Scale.X, FMath::Min(Y - Y0, Y1 - Y) * Scale.Y);
			const int32 IX = FMath::Min(FMath::FloorToInt32(X), X1 - 1), IY = FMath::Min(FMath::FloorToInt32(Y), Y1 - 1);
			const int32 Stride = X1 - X0 + 1;
			const int32 K = (IY - Y0) * Stride + IX - X0;
			Z = FMath::Lerp(FMath::Lerp(WorldHeight(Grid[K], Transform), WorldHeight(Grid[K + 1], Transform), X - IX),
				FMath::Lerp(WorldHeight(Grid[K + Stride], Transform), WorldHeight(Grid[K + Stride + 1], Transform), X - IX), Y - IY);
			if (Track)
			{
				*Track = FMath::Lerp(FMath::Lerp<double>(Tracks[K], Tracks[K + 1], X - IX),
					FMath::Lerp<double>(Tracks[K + Stride], Tracks[K + Stride + 1], X - IX), Y - IY);
			}
			return true;
		}
	};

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

	double SampleHeight(const FHoeLandscapeGrid& G, const TArray<float>& H, int32 X, int32 Y, bool bBounded = false)
	{
		const int32 Upsample = G.Upsample;
		const int32 CX = X / Upsample;
		const int32 CY = Y / Upsample;
		const double TX = static_cast<double>(X % Upsample) / Upsample;
		const double TY = static_cast<double>(Y % Upsample) / Upsample;
		const auto Interpolate = [bBounded](double A, double B, double C, double D, double T)
		{
			const double Value = Cubic(A, B, C, D, T);
			return bBounded ? FMath::Clamp(Value, FMath::Min(B, C), FMath::Max(B, C)) : Value;
		};
		double Rows[4];
		for (int32 J = 0; J < 4; ++J)
		{
			const int32 Row = FMath::Clamp(CY + J - 1, 0, G.CoarseY - 1) * G.CoarseX;
			auto At = [&H, &G, Row, CX](int32 I) { return static_cast<double>(H[Row + FMath::Clamp(CX + I, 0, G.CoarseX - 1)]); };
			Rows[J] = Interpolate(At(-1), At(0), At(1), At(2), TX);
		}
		return Interpolate(Rows[0], Rows[1], Rows[2], Rows[3], TY);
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

	void RebuildLandscapeCollisions(const TSet<ULandscapeComponent*>& Components)
	{
		TSet<ALandscapeProxy*> Proxies;
		for (ULandscapeComponent* Component : Components)
		{
			Component->UpdateCachedBounds();
			Component->UpdateComponentToWorld();
			if (ALandscapeProxy* Proxy = Component->GetLandscapeProxy())
			{
				Proxies.Add(Proxy);
			}
		}
		// The proxy API destroys and rebuilds collision data, including the
		// visibility-dominant layer. RecreateCollision() alone reuses stale holes.
		for (ALandscapeProxy* Proxy : Proxies)
		{
			Proxy->RecreateCollisionComponents();
		}
		for (ULandscapeComponent* Component : Components)
		{
			Component->UpdateCollisionLayerData();
			if (ULandscapeHeightfieldCollisionComponent* Collision = Component->GetCollisionComponent())
			{
				Collision->RecreateCollision();
			}
		}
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
	return CreateLandscapeWithDetail(WorldContext, Material, LayerPackage, Grid, HeightsCm, Carves, Strokes, nullptr, {}, {});
}

ALandscape* UHoeWorldBuilderLibrary::CreateLandscapeWithDetail(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
	const FHoeLandscapeGrid& Grid, const TArray<float>& HeightsCm, const TArray<FHoeCarveLine>& Carves, const TArray<FHoeTrackStroke>& Strokes,
	ALandscape* Detail, const TArray<float>& DetailWeights, const TArray<float>& DetailFallbackCm)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const FFineGrid Fine(Grid);
	if (!World || !Material || Grid.CoarseX < 2 || Grid.CoarseY < 2 || Grid.Upsample < 1 || Grid.QuadCm <= 0.0 || Grid.ProxyComponents < 1
		|| HeightsCm.Num() != Grid.CoarseX * Grid.CoarseY || (Fine.SizeX - 1) % ComponentQuads || (Fine.SizeY - 1) % ComponentQuads)
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("CreateLandscape: нужен мир, материал и %d x %d высот (дано %d), клеток по стороне кратно %d"),
			Grid.CoarseX, Grid.CoarseY, HeightsCm.Num(), ComponentQuads);
		return nullptr;
	}

	FSavedSurface Surface;
	if (Detail && (Detail->GetWorld() != World || DetailWeights.Num() != HeightsCm.Num()
		|| DetailFallbackCm.Num() != HeightsCm.Num() || !Surface.Read(Detail, true)))
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("Cannot read the authored detail Landscape or the detail grid dimensions are invalid."));
		return nullptr;
	}

	TArray<float> FineHeights;
	FineHeights.SetNumUninitialized(Fine.SizeX * Fine.SizeY);
	for (int32 Y = 0; Y < Fine.SizeY; ++Y)
	{
		for (int32 X = 0; X < Fine.SizeX; ++X)
		{
			FineHeights[Y * Fine.SizeX + X] = static_cast<float>(SampleHeight(Grid, HeightsCm, X, Y, Grid.bFitHeightRange));
		}
	}
	for (const FHoeCarveLine& Line : Carves)
	{
		Carve(Fine, Line, FineHeights);
	}
	TArray<uint8> DetailTracks;
	if (Detail)
	{
		DetailTracks.SetNumZeroed(FineHeights.Num());
		int32 Adjusted = 0;
		for (int32 Y = 0; Y < Fine.SizeY; ++Y)
		{
			for (int32 X = 0; X < Fine.SizeX; ++X)
			{
				const double Weight = FMath::Clamp(SampleHeight(Grid, DetailWeights, X, Y, true), 0.0, 1.0);
				double SourceZ, EdgeDistance, Track;
				if (Weight > 0.0 && Surface.Sample(Fine.ToWorld(X, Y), SourceZ, EdgeDistance, &Track))
				{
					// Fade only the saved detail residual at the old Landscape rectangle. The base
					// already contains E09, and the province feather must not be applied twice.
					const double Residual = SourceZ - SampleHeight(Grid, DetailFallbackCm, X, Y, true);
					const int32 Index = Y * Fine.SizeX + X;
					const double DetailWeight = Weight * FMath::SmoothStep(0.0, 2 * Grid.Upsample * Grid.QuadCm, EdgeDistance);
					FineHeights[Index] += static_cast<float>(DetailWeight * Residual);
					DetailTracks[Index] = static_cast<uint8>(FMath::RoundToInt(DetailWeight * Track));
					++Adjusted;
				}
			}
		}
		if (Adjusted == 0)
		{
			UE_LOG(LogHoeWorldBuilder, Error, TEXT("The authored Landscape detail does not overlap the destination weights."));
			return nullptr;
		}
		UE_LOG(LogHoeWorldBuilder, Display, TEXT("Restored saved detail at %d fine-grid samples from %s"), Adjusted, *Detail->GetActorLabel());
	}

	double MinZ = TNumericLimits<double>::Max(), MaxZ = -MinZ;
	for (float Height : FineHeights)
	{
		if (!FMath::IsFinite(Height))
		{
			UE_LOG(LogHoeWorldBuilder, Error, TEXT("Non-finite Landscape height before import."));
			return nullptr;
		}
		MinZ = FMath::Min(MinZ, static_cast<double>(Height));
		MaxZ = FMath::Max(MaxZ, static_cast<double>(Height));
	}
	double OriginZ = 0.0, ZScale = LegacyScaleZ;
	if (Grid.bFitHeightRange)
	{
		const double Margin = FMath::Max(500.0, (MaxZ - MinZ) * 0.02);
		const double LocalSpan = LandscapeDataAccess::GetLocalHeight(MAX_uint16) - LandscapeDataAccess::GetLocalHeight(0);
		ZScale = FMath::Max(LegacyScaleZ, FMath::CeilToDouble((MaxZ - MinZ + 2 * Margin) / LocalSpan));
		OriginZ = (MaxZ + MinZ) * 0.5;
	}
	if (!FitsHeight(MinZ, OriginZ, ZScale) || !FitsHeight(MaxZ, OriginZ, ZScale))
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("Landscape Z would clip: %.2f..%.2f cm at origin %.2f, scale %.2f. Enable FitHeightRange."),
			MinZ, MaxZ, OriginZ, ZScale);
		return nullptr;
	}
	UE_LOG(LogHoeWorldBuilder, Display, TEXT("Landscape height range %.2f..%.2f cm, origin Z %.2f, scale Z %.2f, resolution %.3f cm"),
		MinZ, MaxZ, OriginZ, ZScale, ZScale * LANDSCAPE_ZSCALE);
	TArray<uint16> Heights;
	Heights.SetNumUninitialized(FineHeights.Num());
	for (int32 Index = 0; Index < FineHeights.Num(); ++Index)
	{
		Heights[Index] = LandscapeDataAccess::GetTexHeight(static_cast<float>((FineHeights[Index] - OriginZ) / ZScale));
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
	Layer.LayerData = MoveTemp(DetailTracks);
	if (Layer.LayerData.IsEmpty())
	{
		Layer.LayerData.SetNumZeroed(FineHeights.Num());
	}
	for (const FHoeTrackStroke& Stroke : Strokes)
	{
		PaintStroke(Fine, Stroke, Layer.LayerData);
	}

	TMap<FGuid, TArray<uint16>> HeightData;
	HeightData.Add(FGuid(), MoveTemp(Heights));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> LayerData;
	LayerData.Add(FGuid(), { MoveTemp(Layer) });

	ALandscape* Landscape = World->SpawnActor<ALandscape>(FVector(Grid.Origin, OriginZ), FRotator::ZeroRotator);
	if (!Landscape)
	{
		return nullptr;
	}
	Landscape->LandscapeMaterial = Material;
	Landscape->SetActorRelativeScale3D(FVector(Grid.QuadCm, Grid.QuadCm, ZScale));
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

TArray<ALandscapeProxy*> UHoeWorldBuilderLibrary::LandscapeFamily(ALandscape* Landscape)
{
	TArray<ALandscapeProxy*> Family;
	if (Landscape)
	{
		for (TActorIterator<ALandscapeProxy> It(Landscape->GetWorld()); It; ++It)
		{
			if (It->GetLandscapeGuid() == Landscape->GetLandscapeGuid())
			{
				Family.Add(*It);
			}
		}
	}
	return Family;
}

FHoeLandscapeAudit UHoeWorldBuilderLibrary::AuditLandscape(ALandscape* Landscape, int32 ExpectedComponentsX, int32 ExpectedComponentsY)
{
	FHoeLandscapeAudit Stats;
	TMap<FIntPoint, ULandscapeComponent*> Components;
	for (ALandscapeProxy* Proxy : LandscapeFamily(Landscape))
	{
		TArray<ULandscapeComponent*> OnActor;
		Proxy->GetComponents<ULandscapeComponent>(OnActor);
		for (ULandscapeComponent* Component : OnActor)
		{
			++Stats.Components;
			const FIntPoint Base = Component->GetSectionBase();
			if (Components.Contains(Base))
			{
				++Stats.DuplicateComponents;
			}
			Components.Add(Base, Component);
		}
	}
	const FIntPoint Base = Landscape ? Landscape->GetSectionBase() : FIntPoint::ZeroValue;
	for (int32 Y = 0; Y < ExpectedComponentsY; ++Y)
	{
		for (int32 X = 0; X < ExpectedComponentsX; ++X)
		{
			Stats.MissingComponents += !Components.Contains(Base + FIntPoint(X, Y) * ComponentQuads);
		}
	}
	if (!Components.IsEmpty())
	{
		Stats.MinHeightCm = TNumericLimits<double>::Max();
		Stats.MaxHeightCm = -Stats.MinHeightCm;
	}
	struct FEdges
	{
		uint16 Side[4][ComponentQuads + 1];
	};
	TMap<FIntPoint, FEdges> Borders;
	for (const TPair<FIntPoint, ULandscapeComponent*>& Entry : Components)
	{
		FLandscapeComponentDataInterface Data(Entry.Value, 0, false);
		const FTransform Transform = Entry.Value->GetComponentTransform();
		for (int32 Y = 0; Y <= ComponentQuads; ++Y)
		{
			for (int32 X = 0; X <= ComponentQuads; ++X)
			{
				const uint16 Raw = Data.GetHeight(X, Y);
				const double Z = WorldHeight(Raw, Transform);
				Stats.MinHeightCm = FMath::Min(Stats.MinHeightCm, Z);
				Stats.MaxHeightCm = FMath::Max(Stats.MaxHeightCm, Z);
				Stats.LowLimitSamples += Raw == 0;
				Stats.HighLimitSamples += Raw == MAX_uint16;
			}
		}
		FEdges& Edge = Borders.Add(Entry.Key);
		for (int32 I = 0; I <= ComponentQuads; ++I)
		{
			Edge.Side[0][I] = Data.GetHeight(0, I);
			Edge.Side[1][I] = Data.GetHeight(ComponentQuads, I);
			Edge.Side[2][I] = Data.GetHeight(I, 0);
			Edge.Side[3][I] = Data.GetHeight(I, ComponentQuads);
		}
	}
	for (const TPair<FIntPoint, FEdges>& Entry : Borders)
	{
		for (int32 Axis = 0; Axis < 2; ++Axis)
		{
			const FIntPoint OtherKey = Entry.Key + (Axis == 0 ? FIntPoint(ComponentQuads, 0) : FIntPoint(0, ComponentQuads));
			if (const FEdges* Other = Borders.Find(OtherKey))
			{
				++Stats.EdgePairs;
				for (int32 I = 0; I <= ComponentQuads; ++I)
				{
					Stats.MismatchedEdgeSamples += Entry.Value.Side[2 * Axis + 1][I] != Other->Side[2 * Axis][I];
				}
			}
		}
	}
	return Stats;
}

bool UHoeWorldBuilderLibrary::ExportSeaFloor(ALandscape* Landscape, int32 ComponentsX, int32 ComponentsY)
{
	FSavedSurface S;
	if (!S.Read(Landscape) || S.X1-S.X0 != ComponentsX*ComponentQuads || S.Y1-S.Y0 != ComponentsY*ComponentQuads ||
		S.Grid.Contains(0) || !S.Transform.GetRotation().IsIdentity()) return false;
	const FVector Origin = S.Transform.TransformPosition(FVector(S.X0-S.RootSectionBase.X, S.Y0-S.RootSectionBase.Y, 0));
	const FVector Step = S.Transform.GetScale3D();
	FBufferArchive Bytes;
	int32 W=S.X1-S.X0+1, H=S.Y1-S.Y0+1;
	double X=Origin.X,Y=Origin.Y,DX=Step.X,DY=Step.Y,Z=WorldHeight(0,S.Transform),DZ=WorldHeight(1,S.Transform)-Z;
	Bytes << W << H << X << Y << DX << DY << Z << DZ;
	Bytes.Serialize(S.Grid.GetData(), S.Grid.Num()*sizeof(uint16));
	return FFileHelper::SaveArrayToFile(Bytes, *(FPaths::ProjectSavedDir()/TEXT("Sea")/(Landscape->GetActorLabel()+TEXT(".raw"))));
}

TArray<float> UHoeWorldBuilderLibrary::SampleSavedLandscape(ALandscape* Landscape, const TArray<FVector2D>& Points)
{
	TArray<float> Heights;
	FSavedSurface Surface;
	if (Surface.Read(Landscape))
	{
		Heights.Reserve(Points.Num());
		for (const FVector2D& Point : Points)
		{
			double Z, EdgeDistance;
			Heights.Add(Surface.Sample(Point, Z, EdgeDistance) ? static_cast<float>(Z) : std::numeric_limits<float>::quiet_NaN());
		}
	}
	return Heights;
}

int32 UHoeWorldBuilderLibrary::CutLandscapeHoles(UObject* WorldContext, const FHoeLandscapeGrid& Grid,
	const TArray<FHoeTrackStroke>& Holes, bool bRestore)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	ALandscape* Landscape = World ? FindLandscape(World, Grid) : nullptr;
	ULandscapeInfo* Info = Landscape ? Landscape->GetLandscapeInfo() : nullptr;
	ULandscapeLayerInfoObject* Visibility = ALandscapeProxy::VisibilityLayer;
	if (!Info || !Visibility || Grid.QuadCm <= 0.0)
	{
		return -1;
	}
	// SetAlphaData allocates the default edit layer only. The edit-layer merge
	// uses ALandscape::GetTargetLayerNames(), so an unregistered Visibility
	// target silently disappears from the final render/collision weightmaps.
	if (!Landscape->HasTargetLayer(Visibility->GetLayerName()))
	{
		Landscape->AddTargetLayer(Visibility->GetLayerName(), FLandscapeTargetLayerSettings(Visibility));
		Info->UpdateLayerInfoMap(Landscape);
	}
	const FFineGrid Fine(Grid);
	int32 Changed = 0;
	TSet<ULandscapeComponent*> Components;
	{
		FScopedSetLandscapeEditingLayer Scope(Landscape, Landscape->GetEditLayerConst(0)->GetGuid());
		FLandscapeEditDataInterface Edit(Info);
		for (const FHoeTrackStroke& Hole : Holes)
		{
			if (Hole.Points.IsEmpty() || Hole.HalfWidthCm <= 0.0f)
			{
				continue;
			}
			FBox2D Area(ForceInit);
			for (const FVector2D& Point : Hole.Points)
			{
				Area += FBox2D(Point, Point).ExpandBy(Hole.HalfWidthCm + Grid.QuadCm);
			}
			const int32 X0 = FMath::Clamp(FMath::FloorToInt32((Area.Min.X - Grid.Origin.X) / Grid.QuadCm), 0, Fine.SizeX - 1);
			const int32 Y0 = FMath::Clamp(FMath::FloorToInt32((Area.Min.Y - Grid.Origin.Y) / Grid.QuadCm), 0, Fine.SizeY - 1);
			const int32 X1 = FMath::Clamp(FMath::CeilToInt32((Area.Max.X - Grid.Origin.X) / Grid.QuadCm), 0, Fine.SizeX - 1);
			const int32 Y1 = FMath::Clamp(FMath::CeilToInt32((Area.Max.Y - Grid.Origin.Y) / Grid.QuadCm), 0, Fine.SizeY - 1);
			const int32 Stride = X1 - X0 + 1;
			TArray<uint8> Mask;
			Mask.SetNumZeroed(Stride * (Y1 - Y0 + 1));
			Edit.GetWeightDataFast(Visibility, X0, Y0, X1, Y1, Mask.GetData(), Stride);
			const uint8 Value = bRestore ? 0 : MAX_uint8;
			for (int32 Index = 0; Index + 1 < Hole.Points.Num(); ++Index)
			{
				Fine.ForEachNear(Hole.Points[Index], Hole.Points[Index + 1], Hole.HalfWidthCm,
					[&](int32 Cell, double Distance, double)
				{
					if (Distance > Hole.HalfWidthCm)
					{
						return;
					}
					const int32 X = Cell % Fine.SizeX, Y = Cell / Fine.SizeX;
					if (X < X0 || X > X1 || Y < Y0 || Y > Y1)
					{
						return;
					}
					uint8& Pixel = Mask[(Y - Y0) * Stride + X - X0];
					if (Pixel != Value)
					{
						Pixel = Value;
						++Changed;
					}
				});
			}
			if (Hole.Points.Num() == 1)
			{
				Fine.ForEachNear(Hole.Points[0], Hole.Points[0], Hole.HalfWidthCm,
					[&](int32 Cell, double Distance, double)
				{
					if (Distance > Hole.HalfWidthCm)
					{
						return;
					}
					const int32 X = Cell % Fine.SizeX, Y = Cell / Fine.SizeX;
					if (X < X0 || X > X1 || Y < Y0 || Y > Y1)
					{
						return;
					}
					uint8& Pixel = Mask[(Y - Y0) * Stride + X - X0];
					if (Pixel != Value)
					{
						Pixel = Value;
						++Changed;
					}
				});
			}
			Edit.SetAlphaData(Visibility, X0, Y0, X1, Y1, Mask.GetData(), Stride);
			Edit.GetComponentsInRegion(X0, Y0, X1, Y1, &Components);
		}
		Edit.Flush();
	}
	// SetAlphaData() changes the selected edit layer. Request a collision-enabled
	// merge and only then rebuild physics: the readback, not the edit-layer buffer,
	// is what turns a dominant Visibility weight into an empty collision quad.
	for (ULandscapeComponent* Component : Components)
	{
		Component->RequestWeightmapUpdate(true, true, true);
	}
	Landscape->ForceLayersFullUpdate();
	RebuildLandscapeCollisions(Components);
	ALandscapeProxy::InvalidateGeneratedComponentData(Components);
	if (!bRestore)
	{
		const FTransform LandscapeTransform = Landscape->GetActorTransform();
		const FIntPoint RootSectionBase = Landscape->GetSectionBase();
		auto IsFinalHole = [&](const FVector2D& Point)
		{
			const FVector Local = LandscapeTransform.InverseTransformPosition(FVector(Point, LandscapeTransform.GetLocation().Z));
			const int32 LandscapeX = FMath::RoundToInt32(Local.X + RootSectionBase.X);
			const int32 LandscapeY = FMath::RoundToInt32(Local.Y + RootSectionBase.Y);
			ULandscapeComponent* Component = Info->XYtoComponentMap.FindRef(FIntPoint(
				FMath::FloorToInt32(static_cast<float>(LandscapeX) / ComponentQuads),
				FMath::FloorToInt32(static_cast<float>(LandscapeY) / ComponentQuads)));
			if (!Component)
			{
				UE_LOG(LogHoeWorldBuilder, Error, TEXT("HOE_VISIBILITY_FINAL_HOLE reason=no_component Point=%.1f,%.1f Local=%d,%d"), Point.X, Point.Y, LandscapeX, LandscapeY);
				return false;
			}
			const FIntPoint Base = Component->GetSectionBase();
			const int32 X = LandscapeX - Base.X, Y = LandscapeY - Base.Y;
			const TArray<FWeightmapLayerAllocationInfo>& Allocations = Component->GetWeightmapLayerAllocations(FGuid());
			const TArray<UTexture2D*>& Textures = Component->GetWeightmapTextures(FGuid());
			const FWeightmapLayerAllocationInfo* Allocation = Allocations.FindByPredicate(
				[Visibility](const FWeightmapLayerAllocationInfo& A) { return A.LayerInfo == Visibility && A.IsAllocated(); });
			ULandscapeHeightfieldCollisionComponent* Collision = Component->GetCollisionComponent();
			if (!Allocation || !Collision || !Textures.IsValidIndex(Allocation->WeightmapTextureIndex))
			{
				UE_LOG(LogHoeWorldBuilder, Error, TEXT("HOE_VISIBILITY_FINAL_HOLE reason=allocation Component=%s Point=%.1f,%.1f Allocation=%d Collision=%d Textures=%d HoleMaterial=%d"),
					*Component->GetName(), Point.X, Point.Y, Allocation != nullptr, Collision != nullptr, Textures.Num(), Component->IsLandscapeHoleMaterialValid());
				return false;
			}
			UTexture2D* Texture = Textures[Allocation->WeightmapTextureIndex];
			TArray64<uint8> Pixels;
			if (X < 0 || Y < 0 || X >= Texture->Source.GetSizeX() || Y >= Texture->Source.GetSizeY() ||
				!Texture->Source.GetMipData(Pixels, 0))
			{
				UE_LOG(LogHoeWorldBuilder, Error, TEXT("HOE_VISIBILITY_FINAL_HOLE reason=texture_read Component=%s Point=%.1f,%.1f XY=%d,%d Size=%d,%d"),
					*Component->GetName(), Point.X, Point.Y, X, Y, Texture->Source.GetSizeX(), Texture->Source.GetSizeY());
				return false;
			}
			const uint8 Pixel = Pixels[4 * (X + Y * Texture->Source.GetSizeX()) + Allocation->WeightmapTextureChannel];
			if (Pixel < 128)
			{
				// UE 5.8 renders and builds collision from the composited edit layers.
				// The serialized base weightmap can legitimately retain zero here;
				// the authoritative physical check is DominantLayerData below.
				const int32 Offset = 4 * (X + Y * Texture->Source.GetSizeX());
				UE_LOG(LogHoeWorldBuilder, Verbose, TEXT("HOE_VISIBILITY_BASE_PIXEL Component=%s Point=%.1f,%.1f XY=%d,%d Texture=%d Channel=%d RGBA=%d,%d,%d,%d"),
					*Component->GetName(), Point.X, Point.Y, X, Y, Allocation->WeightmapTextureIndex, Allocation->WeightmapTextureChannel,
					Pixels[Offset], Pixels[Offset + 1], Pixels[Offset + 2], Pixels[Offset + 3]);
			}
			const int32 VisibilityIndex = Collision->ComponentLayerInfos.IndexOfByKey(Visibility);
			const int32 CX = X >> Component->CollisionMipLevel, CY = Y >> Component->CollisionMipLevel;
			const uint8* Dominant = static_cast<const uint8*>(Collision->DominantLayerData.LockReadOnly());
			const int32 Sample = CX + CY * (Collision->CollisionSizeQuads + 1);
			const bool Valid = Dominant && VisibilityIndex >= 0 && Sample >= 0 && Sample < Collision->DominantLayerData.GetElementCount() && Dominant[Sample] == VisibilityIndex;
			Collision->DominantLayerData.Unlock();
			if (!Valid)
			{
				UE_LOG(LogHoeWorldBuilder, Error, TEXT("HOE_VISIBILITY_COLLISION_MISMATCH Component=%s Point=%.1f,%.1f"), *Component->GetName(), Point.X, Point.Y);
			}
			return Valid;
		};
		for (const FHoeTrackStroke& Hole : Holes)
		{
			for (int32 Index = 0; Index < Hole.Points.Num(); ++Index)
			{
				const FVector2D Midpoint = Index + 1 < Hole.Points.Num() ? (Hole.Points[Index] + Hole.Points[Index + 1]) * 0.5 : Hole.Points[Index];
				if (!IsFinalHole(Hole.Points[Index]) || !IsFinalHole(Midpoint))
				{
					return -2;
				}
			}
		}
	}
	return Changed;
}

TArray<uint8> UHoeWorldBuilderLibrary::SampleLandscapeVisibility(ALandscape* Landscape, const TArray<FVector2D>& Points)
{
	TArray<uint8> Result;
	ULandscapeInfo* Info = Landscape ? Landscape->GetLandscapeInfo() : nullptr;
	ULandscapeLayerInfoObject* Visibility = ALandscapeProxy::VisibilityLayer;
	if (!Info || !Visibility)
	{
		return Result;
	}
	int32 X0, Y0, X1, Y1;
	if (!Info->GetLandscapeExtent(X0, Y0, X1, Y1))
	{
		return Result;
	}
	const FTransform Transform = Landscape->GetActorTransform();
	const FIntPoint Root = Landscape->GetSectionBase();
	FLandscapeEditDataInterface Edit(Info, false);
	Result.Reserve(Points.Num());
	for (const FVector2D& Point : Points)
	{
		const FVector Local = Transform.InverseTransformPosition(FVector(Point, Transform.GetLocation().Z));
		const int32 X = FMath::RoundToInt32(Local.X + Root.X), Y = FMath::RoundToInt32(Local.Y + Root.Y);
		uint8 Value = 0;
		if (X >= X0 && X <= X1 && Y >= Y0 && Y <= Y1)
		{
			Edit.GetWeightDataFast(Visibility, X, Y, X, Y, &Value, 0);
		}
		Result.Add(Value);
	}
	return Result;
}

AHoeDistrictMap* UHoeWorldBuilderLibrary::MapAtLocation(UObject* WorldContext, const FVector& Place)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? const_cast<AHoeDistrictMap*>(AHoeDistrictMap::Find(World, Place)) : nullptr;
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
	const FTransform Transform = Landscape->GetActorTransform();
	const double OriginZ = Transform.GetLocation().Z, ZScale = Transform.GetScale3D().Z;
	TSet<ULandscapeComponent*> Components;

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
				Heights[Y * Fine.SizeX + X] = static_cast<float>(WorldHeight(Raw[Y * Fine.SizeX + X], Transform));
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
				const float Height = Heights[Y * Fine.SizeX + X];
				if (!FitsHeight(Height, OriginZ, ZScale))
				{
					UE_LOG(LogHoeWorldBuilder, Error, TEXT("ShapeLandscape would clip the new height %.2f cm; no changes were made."), Height);
					return false;
				}
				Raw[Y * Fine.SizeX + X] = LandscapeDataAccess::GetTexHeight(static_cast<float>((Height - OriginZ) / ZScale));
			}
		}
		Edit.SetHeightData(X0, Y0, X1, Y1, Raw.GetData() + Offset, Fine.SizeX, true);
		Edit.SetAlphaData(LayerInfo, X0, Y0, X1, Y1, Mask.GetData() + Offset, Fine.SizeX);
		Edit.Flush();
		Edit.GetComponentsInRegion(X0, Y0, X1, Y1, &Components);
	}
	// SetHeightData refreshes the rendered heightfield, but streamed proxies can
	// retain their previous physics until their collision components are rebuilt.
	// Keep the walking surface identical to the saved sculpt, just as CutLandscapeHoles does.
	RebuildLandscapeCollisions(Components);
	ALandscapeProxy::InvalidateGeneratedComponentData(Components);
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
