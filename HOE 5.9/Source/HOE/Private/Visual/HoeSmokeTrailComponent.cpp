#include "Visual/HoeSmokeTrailComponent.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

UHoeSmokeTrailComponent::UHoeSmokeTrailComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UHoeSmokeTrailComponent::BeginPlay()
{
	Super::BeginPlay();

	UStaticMesh* Sphere = nullptr;
	UMaterialInterface* Material = nullptr;
	if (GetNetMode() != NM_DedicatedServer)
	{
		Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Kit/Materials/M_Kit_Smoke.M_Kit_Smoke"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
	if (!Sphere || !Material)
	{
		SetComponentTickEnabled(false);
		return;
	}

	Puffs = NewObject<UInstancedStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
	Puffs->SetUsingAbsoluteLocation(true);
	Puffs->SetUsingAbsoluteRotation(true);
	Puffs->SetUsingAbsoluteScale(true);
	Puffs->SetMobility(EComponentMobility::Movable);
	Puffs->SetStaticMesh(Sphere);
	Puffs->SetMaterial(0, Material);
	if (Tint.IsSet())
	{
		if (UMaterialInstanceDynamic* Own = Puffs->CreateDynamicMaterialInstance(0, Material))
		{
			Own->SetVectorParameterValue(TEXT("Color"), Tint.GetValue());
		}
	}
	Puffs->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Puffs->SetCanEverAffectNavigation(false);
	Puffs->SetGenerateOverlapEvents(false);
	Puffs->SetCastShadow(false);
	Puffs->SetVisibleInRayTracing(false);
	Puffs->SetNumCustomDataFloats(1);
	Puffs->SetupAttachment(this);
	Puffs->RegisterComponent();

	// Все экземпляры создаются сразу и стоят у трубы с нулевой плотностью.
	Pool.SetNum(MaxPuffs);
	TArray<FTransform> Start;
	for (FPuff& Puff : Pool)
	{
		Puff.Location = GetComponentLocation();
		Start.Emplace(FQuat::Identity, Puff.Location, FVector(0.01f));
	}
	Puffs->AddInstances(Start, false, true);
}

void UHoeSmokeTrailComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Puffs)
	{
		return;
	}

	const FVector Chimney = GetComponentLocation();
	EmitDebt = !bEmitting ? 0.0f : FMath::Min(EmitDebt + DeltaTime * FMath::Lerp(1.5f, 9.0f, Power), 3.0f);
	for (; EmitDebt >= 1.0f; EmitDebt -= 1.0f)
	{
		FPuff& Puff = Pool[NextPuff];
		NextPuff = (NextPuff + 1) % MaxPuffs;
		Puff.Location = Chimney + FMath::VRand() * 15.0f * PuffScale;
		Puff.Velocity = FVector(FMath::FRandRange(-40.0f, 40.0f), FMath::FRandRange(-40.0f, 40.0f), FMath::Lerp(170.0f, 420.0f, Power) * FMath::Sqrt(PuffScale));
		Puff.Age = 0.0f;
		Puff.Life = FMath::Sqrt(PuffScale) * FMath::Lerp(5.0f, 7.5f, Power) * FMath::FRandRange(0.85f, 1.0f);
		Puff.Size = PuffScale * FMath::Lerp(0.7f, 1.15f, Power) * FMath::FRandRange(0.8f, 1.2f);
		Puff.Yaw = FMath::FRandRange(0.0f, 360.0f);
	}

	// Ветер сносит дым вбок, подъём со временем замедляется.
	const FVector Wind(60.0f, 110.0f, 70.0f);
	const APlayerController* Viewer = GetWorld()->GetFirstPlayerController();
	const APlayerCameraManager* Camera = Viewer ? Viewer->PlayerCameraManager.Get() : nullptr;
	TArray<FTransform> Transforms;
	Transforms.Reserve(MaxPuffs);
	for (int32 Index = 0; Index < MaxPuffs; ++Index)
	{
		FPuff& Puff = Pool[Index];
		Puff.Age += DeltaTime;
		const float T = (Puff.Life > 0.0f) ? Puff.Age / Puff.Life : 1.0f;
		if (T >= 1.0f)
		{
			// Погасший клуб ждёт у трубы, чтобы не растягивать границы компонента.
			Transforms.Emplace(FQuat::Identity, Chimney, FVector(0.01f));
			Puffs->SetCustomDataValue(Index, 0, 0.0f, false);
			continue;
		}
		Puff.Velocity = FMath::VInterpTo(Puff.Velocity, Wind, DeltaTime, 0.9f);
		Puff.Location += Puff.Velocity * DeltaTime;
		const float Scale = Puff.Size * FMath::Lerp(1.1f, 8.5f, FMath::Sqrt(T));
		Transforms.Emplace(FRotator(0.0f, Puff.Yaw, 0.0f).Quaternion(), Puff.Location, FVector(Scale, Scale, Scale * 0.85f));
		// Клуб у самой камеры редеет: на ходу дым не закрывает дорогу водителю.
		const float Near = Camera ? FMath::Clamp(static_cast<float>(FVector::Dist(Camera->GetCameraLocation(), Puff.Location) - Scale * 50.0f - 100.0f) / 700.0f, 0.0f, 1.0f) : 1.0f;
		Puffs->SetCustomDataValue(Index, 0, Near * FMath::Min(1.0f, T * 12.0f) * FMath::Pow(1.0f - T, 1.4f), false);
	}
	Puffs->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
}
