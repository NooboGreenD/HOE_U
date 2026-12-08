#include "Character/HoeBodyComponent.h"

#include "Character/HoeBodyAnim.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

namespace
{
	template <typename T>
	T* LoadPart(const FString& Folder, const FString& Name)
	{
		const FString Package = FString::Printf(TEXT("/Game/HOE/Art/Character/%s/%s"), *Folder, *Name);
		return FPackageName::DoesPackageExist(Package) ? LoadObject<T>(nullptr, *(Package + TEXT(".") + Name)) : nullptr;
	}
}

UHoeBodyComponent::UHoeBodyComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

USkeletalMeshComponent* UHoeBodyComponent::GetBody() const
{
	const ACharacter* Character = Cast<ACharacter>(GetOwner());
	return Character ? Character->GetMesh() : nullptr;
}

int32 UHoeBodyComponent::GetGradeLook(const FHoeItemDef& Def)
{
	return Def.bUnique ? GradeLooks - 1 : FMath::Clamp(static_cast<int32>(Def.Grade), 0, GradeLooks - 2);
}

void UHoeBodyComponent::Build()
{
	USkeletalMeshComponent* Body = GetBody();
	if (!Body || !GetWorld() || GetWorld()->GetNetMode() == NM_DedicatedServer || Skinned.Num() > 0)
	{
		return;
	}
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!Mesh)
	{
		return;
	}
	Body->SetSkeletalMesh(Mesh);
	Body->SetAnimInstanceClass(UHoeBodyAnim::StaticClass());
	if (UMaterialInterface* Material = LoadPart<UMaterialInterface>(TEXT("Materials"), TEXT("M_Hoe_Body")))
	{
		Skin = UMaterialInstanceDynamic::Create(Material, this);
		for (int32 Index = 0; Index < Body->GetNumMaterials(); ++Index)
		{
			Body->SetMaterial(Index, Skin);
		}
	}

	for (int32 Index = 0; Index < ArmourSlots + ImplantSlots; ++Index)
	{
		USkeletalMeshComponent* Part = NewObject<USkeletalMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		Part->SetupAttachment(Body);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->bUseAttachParentBound = true;
		Part->RegisterComponent();
		Part->SetLeaderPoseComponent(Body);
		Skinned.Add(Part);
	}
	for (int32 Index = 0; Index < 3; ++Index)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		Part->SetupAttachment(Body);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->RegisterComponent();
		Held.Add(Part);
	}
}

void UHoeBodyComponent::Paint(UMeshComponent* Mesh, int32 Grade)
{
	const int32 Slot = Mesh->GetMaterialIndex(TEXT("Accent"));
	if (Slot != INDEX_NONE)
	{
		Mesh->SetMaterial(Slot, LoadPart<UMaterialInterface>(TEXT("Materials"), FString::Printf(TEXT("MI_Gear_Grade%d"), Grade)));
	}
}

void UHoeBodyComponent::Wear(int32 Slot, const FString& Name, int32 Grade)
{
	USkeletalMeshComponent* Part = Skinned[Slot];
	USkeletalMesh* Mesh = Name.IsEmpty() ? nullptr : LoadPart<USkeletalMesh>(TEXT("Gear"), TEXT("SK_Gear_") + Name);
	if (Part->GetSkeletalMeshAsset() != Mesh)
	{
		Part->EmptyOverrideMaterials();
		Part->SetSkeletalMesh(Mesh);
		Part->SetLeaderPoseComponent(GetBody(), true);
	}
	Part->SetVisibility(Mesh != nullptr);
	if (Mesh)
	{
		Paint(Part, Grade);
	}
}

void UHoeBodyComponent::Hold(int32 Slot, const FHoeItemDef* Def, bool bInHand)
{
	UStaticMeshComponent* Part = Held[Slot];
	USkeletalMeshComponent* Body = GetBody();
	UStaticMesh* Mesh = Def ? LoadPart<UStaticMesh>(TEXT("Weapons"), TEXT("SM_Gear_") + Def->Look.ToString()) : nullptr;
	if (Part->GetStaticMesh() != Mesh)
	{
		Part->EmptyOverrideMaterials();
		Part->SetStaticMesh(Mesh);
	}
	Part->SetVisibility(Mesh != nullptr);
	if (!Mesh)
	{
		return;
	}
	Paint(Part, GetGradeLook(*Def));

	const bool bShield = Def->WeaponKind == EHoeWeaponKind::Shield;
	if (bInHand)
	{
		Part->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, bShield ? TEXT("HandGrip_L") : TEXT("HandGrip_R"));
		return;
	}

	// За спиной. Точки в пространстве стоящего тела: лицом на +Y, правая рука на -X. Под котлом кирасы вещи висят дальше.
	const UHoeInventoryComponent* Inventory = GetOwner()->FindComponentByClass<UHoeInventoryComponent>();
	const FHoeItemDef* Chest = Inventory ? Inventory->GetGear(EHoeGearPlace::Chest).GetDef() : nullptr;
	const double Back = Chest && Chest->Look == TEXT("EmpireCuirass") ? -30.0 : Chest && Chest->ArmourClass == EHoeArmourClass::Heavy ? -20.0 : -17.0;
	FTransform Place;
	switch (Def->WeaponKind)
	{
		case EHoeWeaponKind::Shield:
			Place = FTransform(FRotationMatrix::MakeFromXZ(FVector(0.0, -1.0, 0.0), FVector(0.1, 0.0, 1.0)).ToQuat(), FVector(0.0, Back - 2.0, 122.0));
			break;
		case EHoeWeaponKind::SteamRifle:
			Place = FTransform(FRotationMatrix::MakeFromYX(FVector(0.35, 0.0, 0.94), FVector(0.0, -1.0, 0.0)).ToQuat(), FVector(-12.0, Back - 4.0, 104.0));
			break;
		case EHoeWeaponKind::Sword:
		case EHoeWeaponKind::Blade:
			Place = FTransform(FRotationMatrix::MakeFromZX(FVector(0.45, 0.0, -0.89), FVector(0.0, -1.0, 0.0)).ToQuat(), FVector(-17.0, Back, 152.0));
			break;
		default:
			Place = FTransform(FRotationMatrix::MakeFromZX(FVector(-0.30, 0.0, 0.95), FVector(0.0, -1.0, 0.0)).ToQuat(), FVector(4.0, Back - 2.0, 112.0));
			break;
	}
	static const FName Bone(TEXT("spine_05"));
	const FTransform Ref(Body->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(Bone));
	Part->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Bone);
	Part->SetRelativeTransform(Place * Ref.Inverse());
}

void UHoeBodyComponent::SetHandsFree(bool bFree)
{
	if (bHandsFree != bFree)
	{
		bHandsFree = bFree;
		Refresh();
	}
}

void UHoeBodyComponent::Refresh()
{
	const UHoeInventoryComponent* Inventory = GetOwner() ? GetOwner()->FindComponentByClass<UHoeInventoryComponent>() : nullptr;
	if (Skinned.Num() == 0 || !Inventory)
	{
		return;
	}
	const EHoeGearPlace Armour[ArmourSlots] = { EHoeGearPlace::Head, EHoeGearPlace::Chest, EHoeGearPlace::Hands, EHoeGearPlace::Legs };
	for (int32 Index = 0; Index < ArmourSlots; ++Index)
	{
		const FHoeItemDef* Def = Inventory->GetGear(Armour[Index]).GetDef();
		// Без шлема видны волосы и лицо.
		Wear(Index, Def ? Def->Look.ToString() : Index == 0 ? FString(TEXT("Head")) : FString(), Def ? GetGradeLook(*Def) : 0);
	}

	// Протез занимает место живой руки или ноги: материал тела и одежды срезает всё ниже сустава.
	// Порядок: правая рука, левая рука, правая нога, левая нога. 1: от локтя или колена, 2: от плеча или бедра.
	FVector4 Cut(0.0, 0.0, 0.0, 0.0);
	for (int32 Socket = 0; Socket < ImplantSlots; ++Socket)
	{
		const FHoeItemDef* Def = FHoeCraftLibrary::Find(Inventory->GetImplant(Socket));
		const EHoeImplantSlot Place = FHoeCraftLibrary::GetSocketSlot(Socket);
		const bool bPair = FHoeCraftLibrary::GetSlotMaxCount(Place) == 2;
		Wear(ArmourSlots + Socket, !Def ? FString() : bPair ? FString::Printf(TEXT("%s_%d"), *Def->Look.ToString(), Socket % 2) : Def->Look.ToString(), Def ? GetGradeLook(*Def) : 0);
		if (Def && (Place == EHoeImplantSlot::Hands || Place == EHoeImplantSlot::Legs))
		{
			const bool bWhole = Def->Look == TEXT("ImplHandCleaver") || Def->Look == TEXT("ImplLegStrut");
			Cut[(Place == EHoeImplantSlot::Legs ? 2 : 0) + Socket % 2] = bWhole ? 2.0 : 1.0;
		}
	}
	GetBody()->SetCustomPrimitiveDataVector4(0, Cut);
	for (int32 Index = 0; Index < ArmourSlots; ++Index)
	{
		Skinned[Index]->SetCustomPrimitiveDataVector4(0, Cut);
	}

	const bool bSpare = Inventory->IsSpareInHands();
	Hold(0, Inventory->GetGear(EHoeGearPlace::Weapon).GetDef(), !bSpare && !bHandsFree);
	Hold(1, Inventory->GetGear(EHoeGearPlace::SpareWeapon).GetDef(), bSpare && !bHandsFree);
	Hold(2, Inventory->GetGear(EHoeGearPlace::Shield).GetDef(), Inventory->GetShieldInHands() != nullptr && !bHandsFree);

	// Тлен на теле (docs/03 §7-8): Знак Эхо с 25, Тлен с 50, Шёпот с 75, на Пути Эхо свечение ровное и холодное.
	const UHoeTaintComponent* Taint = GetOwner()->FindComponentByClass<UHoeTaintComponent>();
	if (Skin && Taint)
	{
		const int32 Amount = Taint->GetTaint();
		const bool bEcho = Taint->IsEchoPathActive();
		Skin->SetScalarParameterValue(TEXT("Taint"), bEcho ? 0.7f : Amount >= 75 ? 0.8f : Amount >= 50 ? 0.5f : Amount >= 25 ? 0.25f : 0.0f);
		Skin->SetVectorParameterValue(TEXT("TaintColor"), bEcho || Amount < 50 ? FLinearColor(0.045f, 0.420f, 0.460f) : FLinearColor(0.240f, 0.032f, 0.360f));
	}
}

void UHoeBodyComponent::GetParts(TArray<UPrimitiveComponent*>& OutParts) const
{
	OutParts.Add(GetBody());
	for (USkeletalMeshComponent* Part : Skinned)
	{
		OutParts.Add(Part);
	}
	for (UStaticMeshComponent* Part : Held)
	{
		OutParts.Add(Part);
	}
}
