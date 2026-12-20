#include "World/HoePlantingSettings.h"

#include "Data/PCGBasePointData.h"
#include "PCGContext.h"
#include "PCGGraphExecutionStateInterface.h"
#include "PCGPin.h"
#include "World/HoeBiomeMap.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeNature, Log, All);

namespace
{
	uint32 HashCell(int32 X, int32 Y, uint32 Salt)
	{
		return MurmurFinalize32(HashCombineFast(HashCombineFast(MurmurFinalize32(static_cast<uint32>(X)), MurmurFinalize32(static_cast<uint32>(Y) ^ 0x9E3779B9u)), Salt));
	}

	/** Густота посадки от 0 до 1. Шум рвёт края леса и открывает в нём поляны; он один на все слои. */
	float GetCover(EHoePlantingPlace Place, float Forest, double X, double Y)
	{
		if (Place == EHoePlantingPlace::Anywhere)
		{
			return 1.0f;
		}
		const float Noise = FMath::PerlinNoise2D(FVector2D(X, Y) / 14300.0) + 0.5f * FMath::PerlinNoise2D(FVector2D(Y, -X) / 4700.0);
		const float Value = Forest + 0.32f * Noise;
		const float Wood = FMath::SmoothStep(0.22f, 0.42f, Value);
		switch (Place)
		{
		case EHoePlantingPlace::Edge:
			return FMath::SmoothStep(0.08f, 0.22f, Value) * (1.0f - FMath::SmoothStep(0.36f, 0.55f, Value));
		case EHoePlantingPlace::Open:
			return 1.0f - Wood;
		default:
			return Wood;
		}
	}
}

TArray<FPCGPinProperties> UHoePlantingSettings::InputPinProperties() const
{
	// Вход нужен только для того, чтобы подключить узел размера сетки.
	TArray<FPCGPinProperties> Pins;
	Pins.Emplace(PCGPinConstants::DefaultInputLabel, EPCGDataType::Any);
	return Pins;
}

FPCGElementPtr UHoePlantingSettings::CreateElement() const
{
	return MakeShared<FHoePlantingElement>();
}

bool FHoePlantingElement::ExecuteInternal(FPCGContext* Context) const
{
	TRACE_CPUPROFILER_EVENT_SCOPE(FHoePlantingElement::Execute);
	const UHoePlantingSettings* Settings = Context->GetInputSettings<UHoePlantingSettings>();
	if (!Settings->Map || !Context->ExecutionSource.IsValid())
	{
		PCGE_LOG(Error, GraphAndLog, INVTEXT("Не задана карта природы"));
		return true;
	}
	if (IsRunningDedicatedServer() && !Settings->bOnServer)
	{
		return true;
	}
	const UHoeBiomeMap& Map = *Settings->Map;
	const FBox Bounds = Context->ExecutionSource->GetExecutionState().GetBounds();
	const double Step = FMath::Max(50.0, Settings->StepCm);
	const int32 X0 = FMath::FloorToInt32(Bounds.Min.X / Step) - 1, X1 = FMath::CeilToInt32(Bounds.Max.X / Step) + 1;
	const int32 Y0 = FMath::FloorToInt32(Bounds.Min.Y / Step) - 1, Y1 = FMath::CeilToInt32(Bounds.Max.Y / Step) + 1;
	const double Foot = Settings->FootprintCm;

	TArray<FTransform> Transforms;
	TArray<int32> Seeds;
	for (int32 CY = Y0; CY <= Y1; ++CY)
	{
		for (int32 CX = X0; CX <= X1; ++CX)
		{
			const uint32 Hash = HashCell(CX, CY, static_cast<uint32>(Settings->Salt));
			FRandomStream Random(static_cast<int32>(Hash));
			const double X = (CX + 0.5 + Settings->Jitter * Random.FRandRange(-1.0f, 1.0f)) * Step;
			const double Y = (CY + 0.5 + Settings->Jitter * Random.FRandRange(-1.0f, 1.0f)) * Step;
			// Каждая точка принадлежит ровно одному участку.
			if (X < Bounds.Min.X || X >= Bounds.Max.X || Y < Bounds.Min.Y || Y >= Bounds.Max.Y)
			{
				continue;
			}
			const float Chance = Random.FRand();
			UHoeBiomeMap::FSample Here;
			if (!Map.Sample(X, Y, Here) || Here.ClearCm < FMath::Min<double>(Settings->MinClearCm + Foot, UHoeBiomeMap::MaxClearCm - 50.0f))
			{
				continue;
			}
			if (Settings->Biomes != 0 && !(Settings->Biomes & (1 << FMath::Min<int32>(Here.Biome, 30))))
			{
				continue;
			}
			float Cover = GetCover(Settings->Place, Here.Forest, X, Y);
			const double Reach = FMath::Max(Foot, 400.0);
			UHoeBiomeMap::FSample East, West, South, North;
			if (Cover * Settings->Fill <= (Foot > 0.0 ? 0.0f : Chance)
				|| !Map.Sample(X + Reach, Y, East) || !Map.Sample(X - Reach, Y, West) || !Map.Sample(X, Y + Reach, South) || !Map.Sample(X, Y - Reach, North))
			{
				continue;
			}
			if (Foot > 0.0)
			{
				Cover = (Cover + GetCover(Settings->Place, East.Forest, X + Reach, Y) + GetCover(Settings->Place, West.Forest, X - Reach, Y)
					+ GetCover(Settings->Place, South.Forest, X, Y + Reach) + GetCover(Settings->Place, North.Forest, X, Y - Reach)) / 5.0f;
				if (Cover * Settings->Fill <= 0.25f + 0.5f * Chance)
				{
					continue;
				}
			}
			const FVector Normal = FVector((West.Z - East.Z) / (2.0 * Reach), (North.Z - South.Z) / (2.0 * Reach), 1.0);
			if (Normal.Size2D() > Settings->MaxSlope)
			{
				continue;
			}
			const FVector Up = FMath::Lerp(FVector::UpVector, Normal.GetSafeNormal(), static_cast<double>(Settings->FollowSlope)).GetSafeNormal();
			const FQuat Spin(FRotator(Random.FRandRange(-1.0f, 1.0f) * Settings->Tilt, Random.FRand() * 360.0f, 0.0f));
			Transforms.Emplace(FQuat::FindBetweenNormals(FVector::UpVector, Up) * Spin, FVector(X, Y, Here.Z),
				FVector(Random.FRandRange(Settings->MinScale, Settings->MaxScale)));
			Seeds.Add(static_cast<int32>(MurmurFinalize32(Hash ^ 0x5bd1e995u) & MAX_int32));
		}
	}
	UE_LOG(LogHoeNature, Verbose, TEXT("Посадка %d: участок %s, точек %d"), Settings->Salt, *Bounds.GetCenter().ToCompactString(), Transforms.Num());
	if (Transforms.IsEmpty())
	{
		return true;
	}

	UPCGBasePointData* Points = FPCGContext::NewPointData_AnyThread(Context);
	Points->SetNumPoints(Transforms.Num());
	Points->SetExtents(FVector(50.0));
	Points->SetDensity(1.0f);
	Points->AllocateProperties(EPCGPointNativeProperties::Transform | EPCGPointNativeProperties::Seed);
	TPCGValueRange<FTransform> TransformRange = Points->GetTransformValueRange(false);
	TPCGValueRange<int32> SeedRange = Points->GetSeedValueRange(false);
	for (int32 Index = 0; Index < Transforms.Num(); ++Index)
	{
		TransformRange[Index] = Transforms[Index];
		SeedRange[Index] = Seeds[Index];
	}
	Context->OutputData.TaggedData.Emplace_GetRef().Data = Points;
	return true;
}
