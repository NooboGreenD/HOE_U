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
	constexpr int32 CoarseSize = 505;
	constexpr int32 Upsample = 4;
	constexpr int32 FineSize = (CoarseSize - 1) * Upsample + 1;
	constexpr int32 Subsections = 2;
	constexpr int32 SubsectionQuads = 63;
	constexpr uint32 ProxyComponents = 2;
	constexpr double QuadCm = 200.0;
	constexpr double ScaleZ = 150.0;
	constexpr double HalfCm = (FineSize - 1) * QuadCm * 0.5;

	double Cubic(double A, double B, double C, double D, double T)
	{
		return B + 0.5 * T * (C - A + T * (2.0 * A - 5.0 * B + 4.0 * C - D + T * (3.0 * (B - C) + D - A)));
	}

	double SampleHeight(const TArray<float>& H, int32 X, int32 Y)
	{
		const int32 CX = X / Upsample;
		const int32 CY = Y / Upsample;
		const double TX = static_cast<double>(X % Upsample) / Upsample;
		const double TY = static_cast<double>(Y % Upsample) / Upsample;
		double Rows[4];
		for (int32 J = 0; J < 4; ++J)
		{
			const int32 Row = FMath::Clamp(CY + J - 1, 0, CoarseSize - 1) * CoarseSize;
			auto At = [&H, Row, CX](int32 I) { return static_cast<double>(H[Row + FMath::Clamp(CX + I, 0, CoarseSize - 1)]); };
			Rows[J] = Cubic(At(-1), At(0), At(1), At(2), TX);
		}
		return Cubic(Rows[0], Rows[1], Rows[2], Rows[3], TY);
	}

	void PaintStroke(const FHoeTrackStroke& Stroke, TArray<uint8>& Mask)
	{
		const double Reach = Stroke.HalfWidthCm * 2.0;
		auto ToCell = [](double Cm) { return (Cm + HalfCm) / QuadCm; };
		for (int32 Index = 0; Index + 1 < Stroke.Points.Num(); ++Index)
		{
			const FVector2D A = Stroke.Points[Index];
			const FVector2D B = Stroke.Points[Index + 1];
			const int32 X0 = FMath::Max(0, FMath::FloorToInt32(ToCell(FMath::Min(A.X, B.X) - Reach)));
			const int32 X1 = FMath::Min(FineSize - 1, FMath::CeilToInt32(ToCell(FMath::Max(A.X, B.X) + Reach)));
			const int32 Y0 = FMath::Max(0, FMath::FloorToInt32(ToCell(FMath::Min(A.Y, B.Y) - Reach)));
			const int32 Y1 = FMath::Min(FineSize - 1, FMath::CeilToInt32(ToCell(FMath::Max(A.Y, B.Y) + Reach)));
			for (int32 Y = Y0; Y <= Y1; ++Y)
			{
				for (int32 X = X0; X <= X1; ++X)
				{
					const FVector2D P(X * QuadCm - HalfCm, Y * QuadCm - HalfCm);
					const double Dist = FVector2D::Distance(P, FMath::ClosestPointOnSegment2D(P, A, B));
					const double Weight = Stroke.Strength * (1.0 - FMath::SmoothStep(static_cast<double>(Stroke.HalfWidthCm), Reach, Dist));
					uint8& Cell = Mask[Y * FineSize + X];
					Cell = FMath::Max(Cell, static_cast<uint8>(FMath::Clamp(Weight, 0.0, 1.0) * 255.0));
				}
			}
		}
	}
}

ALandscape* UHoeWorldBuilderLibrary::CreateProvinceLandscape(UObject* WorldContext, UMaterialInterface* Material, const FString& LayerPackage,
	const TArray<float>& HeightsCm, const TArray<FHoeTrackStroke>& Strokes)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World || !Material || HeightsCm.Num() != CoarseSize * CoarseSize)
	{
		UE_LOG(LogHoeWorldBuilder, Error, TEXT("CreateProvinceLandscape: нужен мир, материал и %d высот (дано %d)"), CoarseSize * CoarseSize, HeightsCm.Num());
		return nullptr;
	}

	TArray<uint16> Heights;
	Heights.SetNumUninitialized(FineSize * FineSize);
	for (int32 Y = 0; Y < FineSize; ++Y)
	{
		for (int32 X = 0; X < FineSize; ++X)
		{
			Heights[Y * FineSize + X] = LandscapeDataAccess::GetTexHeight(static_cast<float>(SampleHeight(HeightsCm, X, Y) / ScaleZ));
		}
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
	Layer.LayerData.SetNumZeroed(FineSize * FineSize);
	for (const FHoeTrackStroke& Stroke : Strokes)
	{
		PaintStroke(Stroke, Layer.LayerData);
	}

	TMap<FGuid, TArray<uint16>> HeightData;
	HeightData.Add(FGuid(), MoveTemp(Heights));
	TMap<FGuid, TArray<FLandscapeImportLayerInfo>> LayerData;
	LayerData.Add(FGuid(), { MoveTemp(Layer) });

	ALandscape* Landscape = World->SpawnActor<ALandscape>(FVector(-HalfCm, -HalfCm, 0.0), FRotator::ZeroRotator);
	Landscape->LandscapeMaterial = Material;
	Landscape->SetActorRelativeScale3D(FVector(QuadCm, QuadCm, ScaleZ));
	Landscape->bAreNewLandscapeActorsSpatiallyLoaded = false;
	Landscape->Import(FGuid::NewGuid(), 0, 0, FineSize - 1, FineSize - 1, Subsections, SubsectionQuads, HeightData, nullptr, LayerData,
		ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());

	ULandscapeInfo* Info = Landscape->GetLandscapeInfo();
	Info->UpdateLayerInfoMap(Landscape);
	Landscape->AddTargetLayer(LayerName, FLandscapeTargetLayerSettings(LayerInfo));
	World->GetSubsystem<ULandscapeSubsystem>()->ChangeGridSize(Info, ProxyComponents);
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
