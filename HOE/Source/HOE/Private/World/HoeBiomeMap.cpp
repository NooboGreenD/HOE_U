#include "World/HoeBiomeMap.h"
#include "HoeWestPlantSurface.h"

#include "Compression/OodleDataCompressionUtil.h"

namespace
{
	template <typename T>
	double Bilinear(const TArray<T>& Data, int32 Index, int32 SizeX, double U, double V)
	{
		return FMath::Lerp(FMath::Lerp<double>(Data[Index], Data[Index + 1], U), FMath::Lerp<double>(Data[Index + SizeX], Data[Index + SizeX + 1], U), V);
	}

	template <typename T>
	void Pack(TArray<uint8>& Out, const TArray<T>& In)
	{
		FOodleCompressedArray::CompressTArray(Out, In, FOodleDataCompression::ECompressor::Kraken, FOodleDataCompression::ECompressionLevel::Optimal2);
	}
}

bool UHoeBiomeMap::Sample(double X, double Y, FSample& Out) const
{
	const double U = (X - Origin.X) / CellCm;
	const double V = (Y - Origin.Y) / CellCm;
	const int32 IX = FMath::FloorToInt32(U);
	const int32 IY = FMath::FloorToInt32(V);
	if (Heights.IsEmpty() || IX < 0 || IY < 0 || IX >= SizeX - 1 || IY >= SizeY - 1)
	{
		return false;
	}
	const int32 Index = IY * SizeX + IX;
	Out.Z = MinZ + StepZ * Bilinear(Heights, Index, SizeX, U - IX, V - IY);
	Out.Forest = static_cast<float>(Bilinear(Forest, Index, SizeX, U - IX, V - IY) / 255.0);
	Out.ClearCm = static_cast<float>(Bilinear(Clear, Index, SizeX, U - IX, V - IY) / 255.0) * MaxClearCm;
	Out.Biome = Biome.IsEmpty() ? 0 : Biome[Index];
	static const FName WestMap(TEXT("BM_W05Summits"));
	static const FName RangeMap(TEXT("BM_WestRanges"));
	if (GetFName()==WestMap) HoeWestPlant::Sample(X,Y,Out);
	else if (GetFName()==RangeMap) HoeWestPlant::SampleRanges(X,Y,Out);
	return true;
}

double UHoeBiomeMap::GetGroundZ(double X, double Y) const
{
	FSample Here;
	return Sample(X, Y, Here) ? Here.Z : 0.0;
}

bool UHoeBiomeMap::ClearAround(const FVector2D& Center, double RadiusCm)
{
	const FVector2D At = (Center - Origin) / CellCm;
	const int32 Reach = FMath::CeilToInt32((RadiusCm + MaxClearCm) / CellCm);
	if (Clear.IsEmpty() || At.X < 0.0 || At.Y < 0.0 || At.X >= SizeX || At.Y >= SizeY)
	{
		return false;
	}
	for (int32 Y = FMath::Max(0, FMath::FloorToInt32(At.Y) - Reach); Y <= FMath::Min(SizeY - 1, FMath::CeilToInt32(At.Y) + Reach); ++Y)
	{
		for (int32 X = FMath::Max(0, FMath::FloorToInt32(At.X) - Reach); X <= FMath::Min(SizeX - 1, FMath::CeilToInt32(At.X) + Reach); ++X)
		{
			const double Free = FMath::Clamp((FVector2D::Distance(FVector2D(X, Y), At) * CellCm - RadiusCm) / MaxClearCm, 0.0, 1.0);
			uint8& Cell = Clear[Y * SizeX + X];
			Cell = FMath::Min(Cell, static_cast<uint8>(FMath::RoundToInt32(Free * 255.0)));
		}
	}
	Modify();
	Pack(PackedClear, Clear);
	MarkPackageDirty();
	return true;
}

void UHoeBiomeMap::Store(const FVector2D& InOrigin, double InCellCm, int32 InSizeX, int32 InSizeY, const TArray<float>& HeightsCm,
	const TArray<uint8>& InForest, const TArray<uint8>& InClear, const TArray<uint8>& InBiome)
{
	check(HeightsCm.Num() == InSizeX * InSizeY && InForest.Num() == HeightsCm.Num() && InClear.Num() == HeightsCm.Num() && (InBiome.IsEmpty() || InBiome.Num() == HeightsCm.Num()));
	Modify();
	Origin = InOrigin;
	CellCm = InCellCm;
	SizeX = InSizeX;
	SizeY = InSizeY;
	MinZ = FMath::Min(HeightsCm);
	StepZ = FMath::Max(0.1, (FMath::Max(HeightsCm) - MinZ) / MAX_uint16);

	// Соседние высоты похожи: разности сжимаются в несколько раз лучше.
	TArray<uint16> Delta;
	Delta.SetNumUninitialized(HeightsCm.Num());
	uint16 Last = 0;
	for (int32 Index = 0; Index < Delta.Num(); ++Index)
	{
		const uint16 Value = static_cast<uint16>(FMath::Clamp(FMath::RoundToInt32((HeightsCm[Index] - MinZ) / StepZ), 0, MAX_uint16));
		Delta[Index] = static_cast<uint16>(Value - Last);
		Last = Value;
	}
	Pack(PackedHeights, Delta);
	Pack(PackedForest, InForest);
	Pack(PackedClear, InClear);
	PackedBiome.Empty();
	if (!InBiome.IsEmpty())
	{
		Pack(PackedBiome, InBiome);
	}
	Unpack();
	MarkPackageDirty();
}

void UHoeBiomeMap::PostLoad()
{
	Super::PostLoad();
	if (SizeX > 0 && !Unpack())
	{
		UE_LOG(LogTemp, Error, TEXT("[HOE] %s: карта природы повреждена, лес не вырастет"), *GetPathName());
	}
}

bool UHoeBiomeMap::Unpack()
{
	const int32 Num = SizeX * SizeY;
	if (!FOodleCompressedArray::DecompressToTArray(Heights, PackedHeights) || !FOodleCompressedArray::DecompressToTArray(Forest, PackedForest)
		|| !FOodleCompressedArray::DecompressToTArray(Clear, PackedClear) || Heights.Num() != Num || Forest.Num() != Num || Clear.Num() != Num)
	{
		Heights.Empty();
		return false;
	}
	Biome.Empty();
	if (!PackedBiome.IsEmpty() && (!FOodleCompressedArray::DecompressToTArray(Biome, PackedBiome) || Biome.Num() != Num))
	{
		Heights.Empty();
		Biome.Empty();
		return false;
	}
	uint16 Last = 0;
	for (uint16& Value : Heights)
	{
		Last = static_cast<uint16>(Last + Value);
		Value = Last;
	}
	return true;
}
