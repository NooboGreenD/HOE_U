#include "Visual/HoePaletteHelper.h"

#include "Components/MeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "UObject/ObjectKey.h"
#include "UObject/WeakObjectPtr.h"

namespace
{
	struct FHoeSwatchCacheKey
	{
		FObjectKey WorldKey;
		EHoePaletteSwatch Swatch = EHoePaletteSwatch::Fieldstone;

		bool operator==(const FHoeSwatchCacheKey& Other) const
		{
			return WorldKey == Other.WorldKey && Swatch == Other.Swatch;
		}

		friend uint32 GetTypeHash(const FHoeSwatchCacheKey& Key)
		{
			return HashCombine(GetTypeHash(Key.WorldKey), static_cast<uint32>(Key.Swatch));
		}
	};

	TMap<FHoeSwatchCacheKey, TWeakObjectPtr<UMaterialInterface>> GWorldSwatchCache;

	UMaterialInterface* LoadBaseShapeMaterial()
	{
		static TWeakObjectPtr<UMaterialInterface> CachedBase;
		if (!CachedBase.IsValid())
		{
			CachedBase = LoadObject<UMaterialInterface>(
				nullptr,
				TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
		}
		return CachedBase.Get();
	}
}

void FHoePaletteHelper::GetSwatchParams(
	EHoePaletteSwatch Swatch,
	FLinearColor& OutColor,
	float& OutRoughness,
	const TCHAR*& OutAssetName)
{
	OutAssetName = nullptr;
	switch (Swatch)
	{
		case EHoePaletteSwatch::Fieldstone:
			OutColor = FLinearColor(0.115f, 0.106f, 0.092f, 1.0f);
			OutRoughness = 0.90f;
			OutAssetName = TEXT("MI_Stone_Fieldstone");
			break;

		case EHoePaletteSwatch::TarredTimber:
			OutColor = FLinearColor(0.052f, 0.032f, 0.020f, 1.0f);
			OutRoughness = 0.84f;
			OutAssetName = TEXT("MI_Timber_Tarred");
			break;

		case EHoePaletteSwatch::KilnBrick:
			OutColor = FLinearColor(0.165f, 0.058f, 0.042f, 1.0f);
			OutRoughness = 0.86f;
			OutAssetName = TEXT("MI_Brick_Kiln");
			break;

		case EHoePaletteSwatch::WaxedCanvas:
			OutColor = FLinearColor(0.145f, 0.118f, 0.078f, 1.0f);
			OutRoughness = 0.78f;
			break;

		case EHoePaletteSwatch::WornBrass:
			OutColor = FLinearColor(0.480f, 0.285f, 0.075f, 1.0f);
			OutRoughness = 0.28f;
			OutAssetName = TEXT("MI_Brass_Worn");
			break;

		case EHoePaletteSwatch::BrassPatina:
			OutColor = FLinearColor(0.095f, 0.205f, 0.165f, 1.0f);
			OutRoughness = 0.48f;
			OutAssetName = TEXT("MI_Brass_Patina");
			break;

		case EHoePaletteSwatch::RailSteel:
			OutColor = FLinearColor(0.042f, 0.047f, 0.055f, 1.0f);
			OutRoughness = 0.34f;
			OutAssetName = TEXT("MI_Rail_Steel");
			break;

		case EHoePaletteSwatch::WarmLanternGlow:
			OutColor = FLinearColor(2.35f, 1.15f, 0.26f, 1.0f);
			OutRoughness = 0.18f;
			break;

		case EHoePaletteSwatch::VeinFlesh:
			OutColor = FLinearColor(0.016f, 0.024f, 0.032f, 1.0f);
			OutRoughness = 0.36f;
			OutAssetName = TEXT("MI_Vein_Flesh");
			break;

		case EHoePaletteSwatch::ShrineBlackMetal:
			OutColor = FLinearColor(0.024f, 0.027f, 0.036f, 1.0f);
			OutRoughness = 0.22f;
			OutAssetName = TEXT("MI_Shrine_BlackMetal");
			break;

		case EHoePaletteSwatch::ColdVeinPulse:
			OutColor = FLinearColor(0.10f, 1.75f, 1.65f, 1.0f);
			OutRoughness = 0.18f;
			break;

		case EHoePaletteSwatch::CorruptedViolet:
			OutColor = FLinearColor(0.85f, 0.20f, 1.55f, 1.0f);
			OutRoughness = 0.22f;
			break;

		case EHoePaletteSwatch::AshwoodLarchFoliage:
			OutColor = FLinearColor(0.460f, 0.115f, 0.024f, 1.0f);
			OutRoughness = 0.82f;
			OutAssetName = TEXT("MI_Ashwood_LarchFoliage");
			break;

		case EHoePaletteSwatch::ShrineLakeWater:
			OutColor = FLinearColor(0.014f, 0.032f, 0.045f, 1.0f);
			OutRoughness = 0.08f;
			break;

		case EHoePaletteSwatch::EnemyPressurer:
			OutColor = FLinearColor(0.320f, 0.045f, 0.038f, 1.0f);
			OutRoughness = 0.62f;
			break;

		default:
			OutColor = FLinearColor(0.18f, 0.18f, 0.18f, 1.0f);
			OutRoughness = 0.75f;
			break;
	}
}

UMaterialInterface* FHoePaletteHelper::ResolveSwatchMaterial(UWorld* World, EHoePaletteSwatch Swatch)
{
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return nullptr;
	}

	const FHoeSwatchCacheKey Key{ FObjectKey(World), Swatch };
	if (const TWeakObjectPtr<UMaterialInterface>* Found = GWorldSwatchCache.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}

	FLinearColor Color;
	float Roughness = 0.75f;
	const TCHAR* AssetName = nullptr;
	GetSwatchParams(Swatch, Color, Roughness, AssetName);

	// 1. Приоритет — реальный ассет MI_* из /Game/HOE/Art/Environment/Ashwood/Materials/ (если создан Editor-скриптом).
	if (AssetName != nullptr)
	{
		const FString PackagePath = FString::Printf(TEXT("/Game/HOE/Art/Environment/Ashwood/Materials/%s"), AssetName);
		if (FPackageName::DoesPackageExist(PackagePath))
		{
			const FString ObjectPath = FString::Printf(TEXT("%s.%s"), *PackagePath, AssetName);
			if (UMaterialInterface* AuthoredMat = LoadObject<UMaterialInterface>(nullptr, *ObjectPath))
			{
				GWorldSwatchCache.Add(Key, AuthoredMat);
				return AuthoredMat;
			}
		}
	}

	// 2. Бесшовный C++ фолбэк: один общий MID на (World, Swatch) поверх BasicShapeMaterial.
	UMaterialInterface* BaseMat = LoadBaseShapeMaterial();
	if (!BaseMat)
	{
		return nullptr;
	}

	UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(BaseMat, World);
	if (Mid)
	{
		Mid->SetVectorParameterValue(TEXT("Color"), Color);
		Mid->SetScalarParameterValue(TEXT("Roughness"), Roughness);
		GWorldSwatchCache.Add(Key, Mid);
	}
	return Mid;
}

void FHoePaletteHelper::ApplySwatch(UMeshComponent* MeshComp, EHoePaletteSwatch Swatch)
{
	if (!MeshComp || MeshComp->HasAnyFlags(RF_ClassDefaultObject))
	{
		return;
	}

	UWorld* World = MeshComp->GetWorld();
	UMaterialInterface* Mat = ResolveSwatchMaterial(World, Swatch);
	if (!Mat)
	{
		return;
	}

	if (MeshComp->Mobility != EComponentMobility::Movable)
	{
		MeshComp->SetMobility(EComponentMobility::Movable);
	}

	const int32 NumMats = FMath::Max(1, MeshComp->GetNumMaterials());
	for (int32 Idx = 0; Idx < NumMats; ++Idx)
	{
		MeshComp->SetMaterial(Idx, Mat);
	}
}

void FHoePaletteHelper::ApplyCustomColor(UMeshComponent* MeshComp, const FLinearColor& Color, float Roughness)
{
	if (!MeshComp || MeshComp->HasAnyFlags(RF_ClassDefaultObject))
	{
		return;
	}

	UWorld* World = MeshComp->GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}

	UMaterialInterface* BaseMat = LoadBaseShapeMaterial();
	if (!BaseMat)
	{
		return;
	}

	if (MeshComp->Mobility != EComponentMobility::Movable)
	{
		MeshComp->SetMobility(EComponentMobility::Movable);
	}

	UMaterialInstanceDynamic* Mid = Cast<UMaterialInstanceDynamic>(MeshComp->GetMaterial(0));
	if (!Mid || Mid->GetOuter() != MeshComp)
	{
		Mid = UMaterialInstanceDynamic::Create(BaseMat, MeshComp);
		if (Mid)
		{
			MeshComp->SetMaterial(0, Mid);
		}
	}

	if (Mid)
	{
		Mid->SetVectorParameterValue(TEXT("Color"), Color);
		Mid->SetScalarParameterValue(TEXT("Roughness"), Roughness);
	}
}
