#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"
#include "HoeET40.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"
#include "Visual/HoeSmokeTrailComponent.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

AHoeTrainCar::AHoeTrainCar()
{
	// NB: bCanEverTick = true обязателен — MovementBaseUtility::AddTickDependency цепляет CMC к тику владельца базы!
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicateMovement(false);

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* MeshAsset = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;

	for (int32 Index = 0; Index < MaxParts; ++Index)
	{
		UStaticMeshComponent* Comp = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Part_%02d"), Index));
		Comp->SetupAttachment(RootComponent);
		Comp->SetMobility(EComponentMobility::Movable);
		Comp->SetStaticMesh(MeshAsset);
		Comp->SetCollisionObjectType(ECC_WorldStatic);
		Comp->SetCollisionResponseToAllChannels(ECR_Block);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetCanEverAffectNavigation(false);
		// Событий пересечения у вагонов нет, а их пересчёт на ходу стоил до 2 мс на кадр.
		Comp->SetGenerateOverlapEvents(false);
		Comp->SetVisibility(false);
		Parts.Add(Comp);
	}

	Interior = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Interior"));
	Interior->SetupAttachment(RootComponent);
	Interior->SetMobility(EComponentMobility::Movable);
	Interior->SetCollisionObjectType(ECC_WorldStatic);
	Interior->SetCollisionResponseToAllChannels(ECR_Block);
	Interior->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Interior->SetCanEverAffectNavigation(false);
	Interior->SetGenerateOverlapEvents(false);
	// Снаружи обстановку видно только в дверях, с 70 м её уже не разобрать.
	Interior->SetCullDistance(7000.0f);

	auto CreateLantern = [this](const TCHAR* Name, float Z) -> UPointLightComponent*
	{
		UPointLightComponent* Light = CreateDefaultSubobject<UPointLightComponent>(Name);
		Light->SetupAttachment(RootComponent);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(FVector(0.0f, 0.0f, Z));
		Light->SetLightColor(FLinearColor(1.0f, 0.56f, 0.18f));
		Light->SetIntensity(5200.0f);
		Light->SetAttenuationRadius(900.0f);
		Light->SetCastShadows(false);
		return Light;
	};
	CabinLantern = CreateLantern(TEXT("CabinLantern"), DeckHeightCm + 245.0f);
	UpperLantern = CreateLantern(TEXT("UpperLantern"), UpperDeckHeightCm + 225.0f);
}

int32 AHoeTrainCar::GetStoreys(int32 RoleIndex)
{
	static const int32 Storeys[NumCars] = { 2, 3, 2, 3, 3, 2, 2, 3, 2, 3, 2, 2 };
	return (RoleIndex >= 0 && RoleIndex < NumCars) ? Storeys[RoleIndex] : 1;
}

float AHoeTrainCar::GetHalfLengthCm(int32 RoleIndex)
{
	return (RoleIndex == LocomotiveRole) ? 950.0f : (RoleIndex == TenderRole) ? 400.0f : CarHalfLengthCm;
}

float AHoeTrainCar::GetHalfLengthCm() const
{
	return HoeET40::Active(OwningSegment) ? HoeET40::Pitch(CarRoleIndex)*.5f : GetHalfLengthCm(CarRoleIndex);
}

void AHoeTrainCar::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeTrainCar, CarRoleIndex);
	DOREPLIFETIME(AHoeTrainCar, OwningSegment);
	DOREPLIFETIME(AHoeTrainCar, bLocalFreightLoaded);
}

void AHoeTrainCar::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UpdateRunningGear();
	if (Smoke)
	{
		Smoke->SetPower(TrackSpeedCmPerSec / 1100.0f);
	}
}

void AHoeTrainCar::InitCarRole(int32 InRoleIndex)
{
	CarRoleIndex = InRoleIndex;
	ApplyCarRoleConfig();
}

void AHoeTrainCar::SetOwningSegment(AHoeTrainSegment* InSegment)
{
	OwningSegment = InSegment;
	RefreshTickDependency();
}

void AHoeTrainCar::MoveCarAlongTrack(const FVector& WorldLoc, const FRotator& WorldRot, const FVector& WorldVelocity)
{
	if (RootComponent)
	{
		RootComponent->ComponentVelocity = WorldVelocity;
	}
	for (UStaticMeshComponent* Part : Parts)
	{
		if (Part)
		{
			Part->ComponentVelocity = WorldVelocity;
		}
	}
	if (Interior)
	{
		Interior->ComponentVelocity = WorldVelocity;
	}

	// Скачок длиннее вагона: перестановка состава, а не качение.
	const double StepCm = FVector::DotProduct(WorldLoc - GetActorLocation(), WorldRot.Vector());
	RolledCm += (FMath::Abs(StepCm) < CarHalfLengthCm) ? StepCm : 0.0;
	TrackSpeedCmPerSec = WorldVelocity.Size();

	SetActorLocationAndRotation(WorldLoc, WorldRot, false, nullptr, ETeleportType::None);
}

void AHoeTrainCar::BeginPlay()
{
	Super::BeginPlay();
	ApplyCarRoleConfig();
	RefreshKitVisual();
	RefreshTickDependency();
}

void AHoeTrainCar::OnRep_CarRoleIndex()
{
	ApplyCarRoleConfig();
	if (HasActorBegunPlay())
	{
		RefreshKitVisual();
	}
}

void AHoeTrainCar::OnRep_OwningSegment()
{
	RefreshTickDependency();
	// The segment reference may be mapped a frame after CarRoleIndex on clients.
	if (HasActorBegunPlay() && HoeET40::Active(OwningSegment))
	{
		ApplyCarRoleConfig();
		RefreshKitVisual();
	}
}

void AHoeTrainCar::RefreshTickDependency()
{
	if (OwningSegment)
	{
		// Цепочка тиков: AHoeTrainSegment -> AHoeTrainCar -> UCharacterMovementComponent.
		AddTickPrerequisiteActor(OwningSegment);
	}
}

void AHoeTrainCar::RefreshKitVisual()
{
	if (KitVisual)
	{
		KitVisual->DestroyComponent();
	}
	if (HoeET40::Active(OwningSegment))
	{
		KitVisual = nullptr;
		if (GetNetMode() == NM_DedicatedServer) return;
		UStaticMesh* Body = HoeET40::Mesh(HoeET40::Shell(CarRoleIndex));
		if (!ensure(Body)) return;
		KitVisual = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		KitVisual->SetMobility(EComponentMobility::Movable);
		KitVisual->SetStaticMesh(Body);
		KitVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		KitVisual->SetGenerateOverlapEvents(false);
		KitVisual->SetCanEverAffectNavigation(false);
		KitVisual->SetupAttachment(RootComponent);
		KitVisual->RegisterComponent();
		for (UStaticMeshComponent* Part : Parts) Part->SetVisibility(false);
		BuildRunningGear();
		return;
	}
	const TCHAR* ContinentalMesh = nullptr;
	switch (CarRoleIndex)
	{
	case PassengerEconomyRole: ContinentalMesh = TEXT("SM_Kit_PassengerEconomy"); break;
	case PassengerRestaurantRole: ContinentalMesh = TEXT("SM_Kit_PassengerRestaurant"); break;
	case PassengerCoupeRole: ContinentalMesh = TEXT("SM_Kit_PassengerCoupe"); break;
	case PassengerSVRole: ContinentalMesh = TEXT("SM_Kit_PassengerSV"); break;
	case FreightMailRole: ContinentalMesh = TEXT("SM_Kit_FreightMail"); break;
	case FreightBoxRole: ContinentalMesh = TEXT("SM_Kit_FreightBox"); break;
	case FreightGondolaRole: ContinentalMesh = TEXT("SM_Kit_FreightGondola"); break;
	case FreightPlatformRole: ContinentalMesh = TEXT("SM_Kit_FreightPlatform"); break;
	default: break;
	}
	const FString MeshName =
		(CarRoleIndex == LocomotiveRole) ? FString(TEXT("SM_Kit_Locomotive")) :
		(CarRoleIndex == TenderRole) ? FString(TEXT("SM_Kit_Tender")) :
		(CarRoleIndex == LocalCoachRole) ? FString(TEXT("SM_Kit_E09LocalCoach")) :
		(CarRoleIndex == LocalFreightRole) ? FString(TEXT("SM_Kit_E09LocalFlatcar")) :
		ContinentalMesh ? FString(ContinentalMesh) :
		FString::Printf(TEXT("SM_Kit_TrainCar_%02d"), CarRoleIndex);
	TArray<UStaticMeshComponent*> Hide;
	for (UStaticMeshComponent* Part : Parts)
	{
		Hide.Add(Part);
	}
	KitVisual = FHoeArtKit::Dress(this, RootComponent, MeshName, FTransform::Identity, Hide);
	BuildRunningGear();
	OnRep_LocalFreightLoaded();
}

void AHoeTrainCar::SetLocalFreightLoaded(bool bLoaded)
{
	if (!HasAuthority() || CarRoleIndex != LocalFreightRole) return;
	bLocalFreightLoaded = bLoaded;
	if (HasActorBegunPlay()) OnRep_LocalFreightLoaded();
	ForceNetUpdate();
}

void AHoeTrainCar::OnRep_LocalFreightLoaded()
{
	if (CarRoleIndex != LocalFreightRole) return;
	if (bLocalFreightLoaded && !LocalFreightVisual)
	{
		LocalFreightVisual = FHoeArtKit::Dress(this, RootComponent,
			TEXT("/Game/HOE/Art/Environment/West/Meshes/SM_West_PeatStack"),
			FTransform(FVector(0, 0, DeckHeightCm)), {});
	}
	if (LocalFreightVisual) LocalFreightVisual->SetVisibility(bLocalFreightLoaded);
}

namespace
{
	// Размеры ходовой части из tools/ue-editor/build_kit_meshes.py (RAILTOP, locomotive, rods).
	constexpr float RailTopCm = 16.0f;
	constexpr float DriverRadiusCm = 104.0f;
	constexpr float CrankCm = 42.0f;
	constexpr float PistonZ = 152.0f;
	constexpr float MainRodCm = 420.0f;
	constexpr float MainDriverX = 150.0f;
	constexpr float MiddleDriverX = -90.0f;
}

void AHoeTrainCar::BuildRunningGear()
{
	for (UInstancedStaticMeshComponent* Wheels : WheelMeshes)
	{
		Wheels->DestroyComponent();
	}
	for (UStaticMeshComponent* Rod : Rods)
	{
		Rod->DestroyComponent();
	}
	WheelMeshes.Reset();
	WheelGroups.Reset();
	Rods.Reset();
	DrawnRolledCm = -1.0;

	const bool bCity = HoeET40::Active(OwningSegment);
	auto AddWheels = [this](const TCHAR* MeshName, float RadiusCm, TArray<float> AxlesX, bool bOuter = false)
	{
		UStaticMesh* Mesh = bOuter ? HoeET40::Mesh(MeshName) : FHoeArtKit::Load(GetWorld(), MeshName);
		if (!Mesh)
		{
			return;
		}
		UInstancedStaticMeshComponent* Wheels = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transient);
		Wheels->SetMobility(EComponentMobility::Movable);
		Wheels->SetStaticMesh(Mesh);
		Wheels->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Wheels->SetCanEverAffectNavigation(false);
		Wheels->SetGenerateOverlapEvents(false);
		Wheels->SetCastShadow(false);
		Wheels->SetVisibleInRayTracing(false);
		Wheels->SetupAttachment(RootComponent);
		Wheels->RegisterComponent();
		TArray<FTransform> Start;
		for (const float AxleX : AxlesX)
		{
			Start.Emplace(FVector(AxleX, 0.0f, RailTopCm + RadiusCm));
		}
		Wheels->AddInstances(Start, false);
		WheelMeshes.Add(Wheels);
		WheelGroups.Add({ MoveTemp(AxlesX), RadiusCm });
	};

	if (CarRoleIndex == LocomotiveRole)
	{
		AddWheels(TEXT("SM_Kit_WheelDriver"), DriverRadiusCm, { -330.0f, MiddleDriverX, MainDriverX });
		TArray<float> Pilots = bCity ? TArray<float>{ -1400.f, -1224.f, -1048.f, 1048.f, 1224.f, 1400.f } : TArray<float>{ 550.f, 720.f, -620.f, -780.f };
		AddWheels(TEXT("SM_Kit_WheelPilot"), 50.0f, Pilots);
		if (bCity)
		{
			AddWheels(TEXT("Driver"), DriverRadiusCm, { -330.f, MiddleDriverX, MainDriverX }, true);
			AddWheels(TEXT("Pilot"), 50.f, Pilots, true);
		}
		for (const TCHAR* RodName : { TEXT("SM_Kit_SideRod"), TEXT("SM_Kit_SideRod"), TEXT("SM_Kit_MainRod"), TEXT("SM_Kit_MainRod") })
		{
			if (UStaticMeshComponent* Rod = FHoeArtKit::Dress(this, RootComponent, RodName, FTransform::Identity, {}))
			{
				Rod->SetCastShadow(false);
				Rods.Add(Rod);
			}
		}
		if (!Smoke && GetNetMode() != NM_DedicatedServer)
		{
			Smoke = NewObject<UHoeSmokeTrailComponent>(this, NAME_None, RF_Transient);
			Smoke->SetupAttachment(RootComponent);
			Smoke->SetRelativeLocation(FVector(700.0f, 0.0f, 700.0f));
			Smoke->RegisterComponent();

			Headlight = NewObject<USpotLightComponent>(this, NAME_None, RF_Transient);
			Headlight->SetMobility(EComponentMobility::Movable);
			Headlight->SetupAttachment(RootComponent);
			Headlight->SetRelativeLocationAndRotation(FVector(905.0f, 0.0f, 530.0f), FRotator(-5.0f, 0.0f, 0.0f));
			Headlight->SetIntensityUnits(ELightUnits::Candelas);
			Headlight->SetIntensity(3000.0f);
			Headlight->SetLightColor(FLinearColor(1.0f, 0.74f, 0.42f));
			Headlight->SetInnerConeAngle(8.0f);
			Headlight->SetOuterConeAngle(26.0f);
			Headlight->SetAttenuationRadius(12000.0f);
			Headlight->SetCastShadows(false);
			Headlight->RegisterComponent();
		}
		if (bCity && Smoke && Headlight)
		{
			Smoke->SetRelativeLocation(FVector(460, 0, 2410));
			Headlight->SetRelativeLocationAndRotation(FVector(1575, 0, 1285), FRotator(-9, 0, 0));
			Headlight->SetIntensity(21000.f);
			Headlight->SetAttenuationRadius(22000.f);
		}
	}
	else
	{
		const float BogieX = bCity ? HoeET40::Pitch(CarRoleIndex)*.34f : ((CarRoleIndex == TenderRole) ? 230.0f : 544.0f);
		TArray<float> Axles = { -BogieX - 85.0f, -BogieX + 85.0f, BogieX - 85.0f, BogieX + 85.0f };
		// Reserve space for the transverse boarding steps on the power tender.
		if (bCity && CarRoleIndex == TenderRole) { Axles[2] = 192.f; Axles[3] = 362.f; }
		AddWheels(TEXT("SM_Kit_WheelBogie"), 36.f, Axles);
		if (bCity) AddWheels(TEXT("OuterWheel"), 36.f, Axles, true);
	}
	UpdateRunningGear();
}

void AHoeTrainCar::UpdateRunningGear()
{
	if (DrawnRolledCm == RolledCm)
	{
		return;
	}
	DrawnRolledCm = RolledCm;

	// Вперёд (+X) верх колеса идёт вперёд: в осях UE это отрицательный тангаж.
	auto AngleRad = [this](float RadiusCm) { return static_cast<float>(FMath::Fmod(RolledCm / RadiusCm, UE_DOUBLE_TWO_PI)); };
	for (int32 Group = 0; Group < WheelMeshes.Num(); ++Group)
	{
		const float RadiusCm = WheelGroups[Group].RadiusCm;
		const FQuat Spin = FRotator(-FMath::RadiansToDegrees(AngleRad(RadiusCm)), 0.0f, 0.0f).Quaternion();
		TArray<FTransform> Wheels;
		for (const float AxleX : WheelGroups[Group].AxlesX)
		{
			Wheels.Emplace(Spin, FVector(AxleX, 0.0f, RailTopCm + RadiusCm));
		}
		WheelMeshes[Group]->BatchUpdateInstancesTransforms(0, Wheels, false, true, false);
	}

	if (Rods.Num() == 4)
	{
		const float Angle = -AngleRad(DriverRadiusCm);
		for (int32 Side = 0; Side < 2; ++Side)
		{
			// Палец правой стороны сдвинут на четверть оборота, как у настоящего паровоза.
			const float A = Angle + Side * UE_HALF_PI;
			const float RodOffset = HoeET40::Active(OwningSegment) ? 228.f : 158.f;
			const float Y = Side ? RodOffset : -RodOffset;
			const FVector Pin(CrankCm * FMath::Cos(A), Y, RailTopCm + DriverRadiusCm + CrankCm * FMath::Sin(A));
			Rods[Side]->SetRelativeLocation(Pin + FVector(MiddleDriverX, 0.0f, 0.0f));
			const FVector MainPin = Pin + FVector(MainDriverX, Side ? 12.0f : -12.0f, 0.0f);
			const float Pitch = FMath::Asin((PistonZ - MainPin.Z) / MainRodCm);
			Rods[2 + Side]->SetRelativeLocationAndRotation(MainPin, FRotator(FMath::RadiansToDegrees(Pitch), 0.0f, 0.0f));
		}
	}
}

void AHoeTrainCar::ApplyCarRoleConfig()
{
	const UWorld* World = GetWorld();
	const bool bPaint = World && World->GetNetMode() != NM_DedicatedServer && !HasAnyFlags(RF_ClassDefaultObject);
	int32 Used = 0;

	// Куб по границам (Min, Max) в осях вагона.
	auto AddBox = [this, bPaint, &Used](const FVector& Min, const FVector& Max, EHoePaletteSwatch Swatch, float Pitch = 0.0f)
	{
		if (!ensureMsgf(Parts.IsValidIndex(Used), TEXT("AHoeTrainCar: увеличьте MaxParts")) || !Parts[Used])
		{
			return;
		}
		UStaticMeshComponent* Part = Parts[Used++];
		Part->SetRelativeLocationAndRotation((Min + Max) * 0.5f, FRotator(Pitch, 0.0f, 0.0f));
		Part->SetRelativeScale3D((Max - Min) / 100.0f);
		Part->SetVisibility(true);
		Part->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		if (bPaint)
		{
			FHoePaletteHelper::ApplySwatch(Part, Swatch);
		}
	};

	const bool bCity = HoeET40::Active(OwningSegment);
	const int32 CoachCount = bCity ? HoeET40::Coaches : NumCars;
	const float L = bCity ? (HoeET40::Pitch(CarRoleIndex) - HoeET40::Joint) * .5f : CarHalfLengthCm;
	constexpr float W = CarHalfWidthCm;
	constexpr float D1 = DeckHeightCm;
	constexpr float D2 = UpperDeckHeightCm;
	const EHoePaletteSwatch Steel = EHoePaletteSwatch::RailSteel;
	const EHoePaletteSwatch Brass = EHoePaletteSwatch::WornBrass;
	const EHoePaletteSwatch Timber = EHoePaletteSwatch::TarredTimber;

	if (bCity && (CarRoleIndex == LocomotiveRole || CarRoleIndex == TenderRole))
	{
		const bool bCab = CarRoleIndex == LocomotiveRole;
		AddBox(FVector(-L, -W, 84), FVector(bCab ? L : 435, W, D1), Timber);
		if (!bCab) AddBox(FVector(435,-110,84), FVector(L,110,D1), Timber);
		for (const int32 Side : {-1,1})
		{
			const float Y = Side * (W - 10);
			AddBox(FVector(-L,Y-10,D1),FVector(bCab ? L : 435,Y+10,410),Steel);
			AddBox(FVector(-L,Side*173-83,D1),FVector(-L+18,Side*173+83,410),Steel);
			AddBox(FVector(-L-231,Side*96-5,D1),FVector(-L,Side*96+5,213),Brass);
			if (!bCab)
			{
				for (int32 Step=0; Step<3; ++Step)
				{
					const float Cy=Side*(135+50*Step);
					AddBox(FVector(435,Cy-25,68-24*Step),FVector(L,Cy+25,86-24*Step),Steel);
				}
			}
			// Pipe runs alongside a 2.2 m clear central aisle.
			AddBox(FVector(-L+22,Side*175-65,D1),FVector(bCab ? 830 : 410,Side*175+65,405),Steel);
		}
		AddBox(FVector(-L-270,-96,92), FVector(-L,96,109),Steel);
		AddBox(FVector(-L,-W,410),FVector(L,W,677),Steel);
		if (bCab)
		{
			AddBox(FVector(1220,-240,D1),FVector(L,240,240),Steel);
			AddBox(FVector(1610,-240,240),FVector(L,240,410),Steel);
			AddBox(FVector(1035,98,D1),FVector(1104,158,160),Timber);
		}
	}
	else if (CarRoleIndex == LocomotiveRole)
	{
		constexpr float F = CabFloorCm;
		AddBox(FVector(-470, -195, 40), FVector(950, 195, 243), Steel);      // рама и мостики
		AddBox(FVector(-470, -122, 243), FVector(890, 122, 472), Steel);     // котёл
		AddBox(FVector(650, -50, 472), FVector(750, 50, 690), Steel);        // труба
		AddBox(FVector(950, -220, 20), FVector(1060, 220, 150), Brass);      // отбойник
		AddBox(FVector(-950, -190, F - 30), FVector(-470, 190, F), Timber);  // пол кабины
		AddBox(FVector(-950, -130, 20), FVector(-470, 130, F - 30), Steel);  // задняя тележка
		AddBox(FVector(-482, -190, F), FVector(-466, 190, 500), Timber);     // лобовая стенка
		AddBox(FVector(-572, -122, F), FVector(-482, 122, 475), Steel);      // топка и приборы
		AddBox(FVector(-1010, -214, 455), FVector(-430, 214, 520), Steel);   // крыша
		AddBox(FVector(-685, 104, F), FVector(-626, 152, F + 52), Timber);   // кресло
		for (const double Side : { -1.0, 1.0 })
		{
			// Границы для правого борта, левый зеркальный.
			const auto AddSide = [&AddBox, Side](const FVector& Min, const FVector& Max, EHoePaletteSwatch Swatch)
			{
				const double Y0 = Min.Y * Side;
				const double Y1 = Max.Y * Side;
				AddBox(FVector(Min.X, FMath::Min(Y0, Y1), Min.Z), FVector(Max.X, FMath::Max(Y0, Y1), Max.Z), Swatch);
			};
			AddSide(FVector(-800, 178, F - 26), FVector(-470, 190, 455), Timber);   // борт
			AddSide(FVector(-950, 178, F), FVector(-934, 190, 455), Timber);        // стойка
			AddSide(FVector(-950, 90, F), FVector(-940, 190, F + 108), Brass);      // задние перила
			// Ступени положе, чем у модели: четыре подъёма по 33 см, иначе капсула на них не заходит.
			for (int32 Step = 1; Step <= 4; ++Step)
			{
				AddSide(FVector(-935, 190, 33 * Step - 33), FVector(-805, 190 + 34 * (5 - Step), 33 * Step), Steel);
			}
		}
	}
	else if (CarRoleIndex == TenderRole)
	{
		constexpr float F = TenderFloorCm;
		AddBox(FVector(-400, -225, 40), FVector(400, 225, F), Steel);
		AddBox(FVector(-290, -225, F), FVector(290, 92, 396), Steel);          // бункер и бак
		AddBox(FVector(-400, 215, F), FVector(400, 225, F + 104), Brass);      // перила мостика
		for (const float End : { -1.0f, 1.0f })
		{
			const float X0 = End > 0.0f ? 390.0f : -400.0f;
			AddBox(FVector(X0, -225, F), FVector(X0 + 10, -90, F + 104), Brass);
			AddBox(FVector(X0, 90, F), FVector(X0 + 10, 225, F + 104), Brass);
			AddBox(FVector(End > 0.0f ? 290 : -400, -225, F), FVector(End > 0.0f ? 400 : -290, -215, F + 104), Brass);
		}
		// Переходы в кабину и в вагон 0 с нахлёстом 12 см, как между вагонами.
		AddBox(FVector(400, -90, F - 14), FVector(492, 90, F - 1), Steel);
		AddBox(FVector(-400 - CarGapCm - 12, -90, D1 - 14), FVector(-400, 90, D1 - 1), Steel);
		AddBox(FVector(-400 - CarGapCm + 8, -98, D1), FVector(-400, -90, D1 + 105), Brass);
		AddBox(FVector(-400 - CarGapCm + 8, 90, D1), FVector(-400, 98, D1 + 105), Brass);
	}
	else if (CarRoleIndex == LocalCoachRole || CarRoleIndex == LocalFreightRole || IsContinentalPassenger(CarRoleIndex) || IsContinentalFreight(CarRoleIndex))
	{
		AddBox(FVector(-L, -W, 64), FVector(L, W, D1), Timber);
		const bool bPassengerBody = CarRoleIndex == LocalCoachRole || IsContinentalPassenger(CarRoleIndex) || CarRoleIndex == FreightMailRole || CarRoleIndex == FreightBoxRole;
		if (bPassengerBody)
		{
			for (double Side : { -1.0, 1.0 })
			{
				const double Y = Side * (W - 8.0);
				for (const TPair<double, double>& End : { TPair<double,double>(-L, -655), {-455,455}, {655,L} })
				{
					AddBox(FVector(End.Key, Y - 8, D1), FVector(End.Value, Y + 8, 344), Timber);
				}
				for (double X : { -340.0, -110.0, 110.0, 340.0 })
				{
					const double SeatY = Side * 163.0;
					AddBox(FVector(X - 38, SeatY - 55, D1), FVector(X + 38, SeatY + 55, D1 + 48), Timber);
				}
			}
			for (double X : { -L + 8.0, L - 8.0 })
				AddBox(FVector(X - 8, -W, D1), FVector(X + 8, W, 344), Timber);
			AddBox(FVector(-L, -W, 344), FVector(L, W, 370), Steel);
		}
		else if (CarRoleIndex == FreightGondolaRole)
		{
			for (const double Side : { -1.0, 1.0 })
			{
				AddBox(FVector(-L, Side * W - 9, D1), FVector(L, Side * W + 9, 285), Steel);
			}
			for (const double End : { -1.0, 1.0 })
			{
				AddBox(FVector(End * L - 9, -W, D1), FVector(End * L + 9, W, 285), Steel);
			}
		}
	}
	else
	{
		const bool bService = CarRoleIndex < NumServiceCars;
		const EHoePaletteSwatch Wall =
			(CarRoleIndex % 4 == 0) ? Timber :
			(CarRoleIndex % 4 == 1) ? EHoePaletteSwatch::KilnBrick :
			(CarRoleIndex % 4 == 2) ? EHoePaletteSwatch::BrassPatina :
			                          EHoePaletteSwatch::WaxedCanvas;

		AddBox(FVector(-L, -W, D1 - 24), FVector(L, W, D1), Steel);

		// Торцы первого этажа с проходом 180 см; у хвостового вагона проход закрыт поручнем, из вагона 0 выходят на тендер.
		for (const float End : { -1.0f, 1.0f })
		{
			const float X0 = (End > 0.0f) ? L - 16 : -L;
			AddBox(FVector(X0, -W, D1), FVector(X0 + 16, -90, D2 - 20), Wall);
			AddBox(FVector(X0, 90, D1), FVector(X0 + 16, W, D2 - 20), Wall);
			if (End < 0.0f && CarRoleIndex == CoachCount - 1)
			{
				AddBox(FVector(X0, -90, D1), FVector(X0 + 16, 90, D1 + 110), Brass);
			}
		}

		// Переход в следующий вагон. Нахлёст 12 см ниже пола: на дуге между вагонами не открывается щель.
		if (CarRoleIndex < CoachCount - 1)
		{
			const float GapEnd = -L - (bCity ? HoeET40::Joint : CarGapCm);
			AddBox(FVector(GapEnd - (bCity ? 30 : 12), -90, D1 - 14), FVector(-L, 90, D1 - 1), Steel);
			AddBox(FVector(GapEnd + 8, -98, D1), FVector(-L, -90, D1 + 105), Brass);
			AddBox(FVector(GapEnd + 8, 90, D1), FVector(-L, 98, D1 + 105), Brass);
		}

		if (bService)
		{
			// Двери 260 см с обеих сторон: сквозь стоящий состав можно пройти от перрона в бор.
			for (const float Side : { -1.0f, 1.0f })
			{
				const float Y0 = (Side > 0.0f) ? W - 16 : -W;
				AddBox(FVector(130, Y0, D1), FVector(L - 16, Y0 + 16, D2 - 20), Wall);
				AddBox(FVector(-L + 16, Y0, D1), FVector(-130, Y0 + 16, D2 - 20), Wall);
				AddBox(FVector(-130, Y0, D1 + 235), FVector(130, Y0 + 16, D2 - 20), Wall);
			}
			// Подножки со стороны бора (со стороны станции стоит перрон).
			AddBox(FVector(-130, W, 55), FVector(130, W + 50, 73), Steel);
			AddBox(FVector(-130, W + 50, 19), FVector(130, W + 100, 37), Steel);
		}
		else
		{
			// Жилой вагон: глухие борта. Улицу, комнаты и лавки даёт модель Interior.
			AddBox(FVector(-L + 16, -W, D1), FVector(L - 16, -W + 16, D2 - 20), Wall);
			AddBox(FVector(-L + 16, W - 16, D1), FVector(L - 16, W, D2 - 20), Wall);
		}

		{
			// Пол второго этажа с проёмом лестницы x -700..-250, y 130..244.
			AddBox(FVector(-L, -W, D2 - 20), FVector(L, 130, D2), Timber);
			AddBox(FVector(-250, 130, D2 - 20), FVector(L, W, D2), Timber);
			AddBox(FVector(-L, 130, D2 - 20), FVector(-700, W, D2), Timber);

			// Лестница 35°: центр плиты опущен вдоль нормали, чтобы верхняя грань сошлась с обоими полами.
			const float Run = 450.0f;
			const float Rise = D2 - D1;
			const float Angle = FMath::RadiansToDegrees(FMath::Atan2(Rise, Run));
			const float HalfLen = FMath::Sqrt(Run * Run + Rise * Rise) * 0.5f;
			const FVector Normal(Rise / (HalfLen * 2.0f), 0.0f, Run / (HalfLen * 2.0f));
			const FVector Mid = FVector(-475.0f, 187.0f, (D1 + D2) * 0.5f) - Normal * 6.0f;
			AddBox(Mid - FVector(HalfLen, 57, 6), Mid + FVector(HalfLen, 57, 6), Timber, -Angle);

			// Перила проёма.
			AddBox(FVector(-700, 122, D2), FVector(-250, 130, D2 + 95), Brass);
			AddBox(FVector(-250, 122, D2), FVector(-242, W - 16, D2 + 95), Brass);
		}

		// Второй этаж, крыша и закрытый третий этаж.
		const float Roof = D2 + 290;
		AddBox(FVector(-L, -W, D2), FVector(L, -W + 16, Roof), Wall);
		AddBox(FVector(-L, W - 16, D2), FVector(L, W, Roof), Wall);
		AddBox(FVector(-L, -W + 16, D2), FVector(-L + 16, W - 16, Roof), Wall);
		AddBox(FVector(L - 16, -W + 16, D2), FVector(L, W - 16, Roof), Wall);
		AddBox(FVector(-L, -W, Roof), FVector(L, W, Roof + 20), Brass);
		if (!bCity && GetStoreys(CarRoleIndex) == 3)
		{
			AddBox(FVector(-L + 60, -W + 20, Roof + 20), FVector(L - 60, W - 20, Roof + 290), Wall);
		}
	}

	if (bCity)
	{
		AddBox(FVector(-L,-730,780),FVector(L,730,860),Steel);
		AddBox(FVector(-L+60,-566,860),FVector(L-60,566,1735),Steel);
	}
	for (int32 Index = Used; Index < Parts.Num(); ++Index)
	{
		if (Parts[Index])
		{
			Parts[Index]->SetVisibility(false);
			Parts[Index]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}

	// Обстановку грузит и сервер: на ней держатся стены комнат и мебель.
	if (Interior && World && !HasAnyFlags(RF_ClassDefaultObject))
	{
		UStaticMesh* Mesh = nullptr;
		if (CarRoleIndex >= 0 && CarRoleIndex < CoachCount)
		{
			const int32 Fitout = CarRoleIndex < NumCars ? CarRoleIndex : 4 + (CarRoleIndex - 4) % (NumCars - 4);
			const FString Name = FString::Printf(TEXT("SM_Kit_TrainIn_%02d"), Fitout);
			Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/HOE/Art/Kit/Meshes/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
		Interior->SetStaticMesh(Mesh);
		Interior->SetCollisionEnabled(Mesh ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}

	// В кабине паровоза эти же фонари служат жаром топки и светом живой Жилы (ref-23).
	const bool bEngine = CarRoleIndex == LocomotiveRole;
	if (CabinLantern)
	{
		CabinLantern->SetVisibility(bCity || bEngine || CarRoleIndex < NumCars || CarRoleIndex == LocalCoachRole || IsContinentalPassenger(CarRoleIndex));
		CabinLantern->SetLightColor(bEngine ? FLinearColor(1.0f, 0.30f, 0.07f) : CarRoleIndex == 1 ? FLinearColor(1.0f, 0.48f, 0.14f) : FLinearColor(1.0f, 0.64f, 0.24f));
		if (bEngine)
		{
			CabinLantern->SetRelativeLocation(bCity ? FVector(1140,-65,308) : FVector(-625.0f, -55.0f, CabFloorCm + 70.0f));
			CabinLantern->SetIntensity(2600.0f);
			CabinLantern->SetAttenuationRadius(520.0f);
		}
	}
	if (UpperLantern)
	{
		UpperLantern->SetVisibility(bEngine || CarRoleIndex < CoachCount);
		if (bEngine)
		{
			UpperLantern->SetRelativeLocation(FVector(-640.0f, 20.0f, CabFloorCm + 175.0f));
			UpperLantern->SetLightColor(FLinearColor(0.10f, 0.90f, 0.95f));
			UpperLantern->SetIntensity(1500.0f);
			UpperLantern->SetAttenuationRadius(420.0f);
		}
	}
}
