#include "Train/HoeTrainCar.h"
#include "Train/HoeTrainSegment.h"
#include "HoeET20.h"
#include "HoeWestMotion.h"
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
	return HoeET20::Active(OwningSegment) ? HoeET20::Pitch(CarRoleIndex)*.5f : GetHalfLengthCm(CarRoleIndex);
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
	if (HoeET20::Active(OwningSegment)) AnimateWideDeck();
	else UpdateRunningGear();
	if (Smoke)
	{
		TInlineComponentArray<UHoeSmokeTrailComponent*> Streams(this);
		for (auto* Stream : Streams) Stream->SetPower(TrackSpeedCmPerSec / 1100.0f);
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
	if (HasActorBegunPlay() && HoeET20::Active(OwningSegment))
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
	if (HoeET20::Active(OwningSegment))
	{
		KitVisual = nullptr;
		if (GetNetMode() == NM_DedicatedServer) return;
		UStaticMesh* Body = HoeET20::Mesh(*(FString(HoeET20::Shell(CarRoleIndex)).Replace(TEXT("City_"),TEXT("Arc_"))+TEXT("_Hull")));
		if (!ensure(Body)) return;
		KitVisual = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		KitVisual->SetMobility(EComponentMobility::Movable);
		KitVisual->SetStaticMesh(Body);
		KitVisual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		KitVisual->SetGenerateOverlapEvents(false);
		KitVisual->SetCanEverAffectNavigation(false);
		KitVisual->SetupAttachment(RootComponent);
		KitVisual->RegisterComponent();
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

	const bool bCity = HoeET20::Active(OwningSegment);
	auto AddWheels = [this](const TCHAR* MeshName, float RadiusCm, TArray<float> AxlesX, bool bOuter = false)
	{
		UStaticMesh* Mesh = bOuter ? HoeET20::Mesh(MeshName) : FHoeArtKit::Load(GetWorld(), MeshName);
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
		if (bCity)
		{
			AddWheels(TEXT("Spoked"),268.f,{-1798.f,-1182.f,1030.f,1490.f,1950.f},true);
		}
		else
		{
			AddWheels(TEXT("SM_Kit_WheelDriver"), DriverRadiusCm, { -330.0f, MiddleDriverX, MainDriverX });
			AddWheels(TEXT("SM_Kit_WheelPilot"), 50.f, {550.f,720.f,-620.f,-780.f});
			for (const TCHAR* RodName : { TEXT("SM_Kit_SideRod"), TEXT("SM_Kit_SideRod"), TEXT("SM_Kit_MainRod"), TEXT("SM_Kit_MainRod") })
			{
				if (UStaticMeshComponent* Rod = FHoeArtKit::Dress(this, RootComponent, RodName, FTransform::Identity, {}))
				{
					Rod->SetCastShadow(false);
					Rods.Add(Rod);
				}
			}
		}
		if (!Smoke && GetNetMode() != NM_DedicatedServer)
		{
			Smoke = NewObject<UHoeSmokeTrailComponent>(this, NAME_None, RF_Transient);
			Smoke->SetupAttachment(RootComponent);
			Smoke->SetRelativeLocation(FVector(700.0f, 0.0f, 700.0f));
			Smoke->RegisterComponent();
			if (bCity)
			{
				UHoeSmokeTrailComponent* PortStream=NewObject<UHoeSmokeTrailComponent>(this,NAME_None,RF_Transient);
				PortStream->SetupAttachment(RootComponent);
				PortStream->SetRelativeLocation(FVector(1018,-528,2410));
				PortStream->RegisterComponent();
			}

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
			Smoke->SetRelativeLocation(FVector(1018, 528, 2410));
			Headlight->SetRelativeLocationAndRotation(FVector(2545, 0, 1054), FRotator(-4, 0, 0));
			Headlight->SetIntensity(21000.f);
			Headlight->SetAttenuationRadius(22000.f);
		}
	}
	else
	{
		if (bCity)
		{
			const float Rear = CarRoleIndex==TenderRole ? -1190.f : -1800.f;
			AddWheels(TEXT("Crossshaft"),96.f,{Rear-122.f,Rear+122.f,1678.f,1922.f},true);
		}
		else
		{
			const float BogieX = (CarRoleIndex == TenderRole) ? 230.f : 544.f;
			AddWheels(TEXT("SM_Kit_WheelBogie"),36.f,{-BogieX-85.f,-BogieX+85.f,BogieX-85.f,BogieX+85.f});
		}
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
			constexpr float RodOffset = 158.f;
			const float Y = Side ? RodOffset : -RodOffset;
			const FVector Pin(CrankCm * FMath::Cos(A), Y, RailTopCm + DriverRadiusCm + CrankCm * FMath::Sin(A));
			Rods[Side]->SetRelativeLocation(Pin + FVector(MiddleDriverX, 0.0f, 0.0f));
			const FVector MainPin = Pin + FVector(MainDriverX, Side ? 12.0f : -12.0f, 0.0f);
			const float Pitch = FMath::Asin((PistonZ - MainPin.Z) / MainRodCm);
			Rods[2 + Side]->SetRelativeLocationAndRotation(MainPin, FRotator(FMath::RadiansToDegrees(Pitch), 0.0f, 0.0f));
		}
	}
}

// The walkable proxy contains only the structural skin, sloped stair surfaces,
// glass guards and large furniture. It has no decorative rivets or tread lips.
void AHoeTrainCar::ConfigureWideDeck()
{
	const bool bEngine = CarRoleIndex == LocomotiveRole;
	const bool bPower = CarRoleIndex == TenderRole;
	// Only the new western cars need the extra articulated floors and sliders.
	// Keep the default subobjects and network names on all other stock untouched.
	const int32 Needed=bEngine ? 47 : CarRoleIndex==HoeET20::Coaches-1 ? MaxParts : 41;
	while (Parts.Num()<Needed)
	{
		auto* Extra=NewObject<UStaticMeshComponent>(this,*FString::Printf(TEXT("WestDrive_%02d"),Parts.Num()),RF_Transient);
		Extra->SetupAttachment(RootComponent);
		Extra->SetMobility(EComponentMobility::Movable);
		Extra->SetCollisionObjectType(ECC_WorldStatic);
		Extra->SetCollisionResponseToAllChannels(ECR_Block);
		Extra->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Extra->SetGenerateOverlapEvents(false);
		Extra->SetCanEverAffectNavigation(false);
		Extra->SetIsReplicated(false);
		Extra->SetNetAddressable();
		Extra->RegisterComponent();
		Parts.Add(Extra);
	}
	for (auto& Part : Parts)
	{
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetVisibility(false);
	}
	const FString Walk = FString(HoeET20::Shell(CarRoleIndex)) + TEXT("_Walk");
	Interior->SetStaticMesh(HoeET20::Mesh(*Walk));
	Interior->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Interior->SetVisibility(false);
	Interior->SetCastShadow(false);
	const auto Install = [this](int32 Index, const TCHAR* Key, FVector Pos, bool Solid)
	{
		UStaticMeshComponent* P = Parts[Index];
		P->SetStaticMesh(HoeET20::Mesh(Key));
		P->EmptyOverrideMaterials();
		P->SetRelativeTransform(FTransform(Pos));
		P->SetVisibility(true);
		P->SetCollisionEnabled(Solid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	};
	const FString WalkOver = bEngine ? TEXT("MainGrille") : bPower ? TEXT("TenderGrille") : TEXT("CoachGrille");
	Install(11,*WalkOver,FVector::ZeroVector,false);
	Install(12,*(WalkOver+TEXT("_Walk")),FVector::ZeroVector,true);
	Parts[12]->SetVisibility(false);
	Parts[12]->SetCastShadow(false);
	if (CarRoleIndex != HoeET20::Coaches-1)
	{
		for (int32 I=0;I<HoeWestMotion::Count;++I)
		{
			const int32 Slot=I==0 ? 0 : 33+I;
			const FVector At(-2990.+(I+.5)*87.5,0,HoeWestMotion::DeckZ);
			Install(Slot,TEXT("Vestibule"),At,true);
			Parts[Slot]->SetVisibility(false);
			Parts[Slot]->SetCastShadow(false);
			Install(23+I,TEXT("Flex"),At,false);
		}
	}
	if (CarRoleIndex == 0 || CarRoleIndex == 1)
	{
		Install(1,TEXT("Shutter"),FVector(0,-881,284),true);
	}
	if (bEngine)
	{
		for (int32 I=21; I<23; ++I) Install(I,TEXT("Beam460"),FVector::ZeroVector,false);
		for (int32 I=7; I<11; ++I) Install(I,I<9 ? TEXT("Beam616") : TEXT("Beam460"),FVector::ZeroVector,false);
		for (int32 I=13; I<17; ++I) Install(I,TEXT("Transfer"),FVector::ZeroVector,false);
		for (int32 I=17; I<21; ++I) Install(I,I<19 ? TEXT("Beam594") : TEXT("Beam453"),FVector::ZeroVector,false);
		for (int32 I=41;I<47;++I) Install(I,TEXT("Crosshead"),FVector::ZeroVector,false);
		for (int32 I=0; I<2; ++I)
		{
			Install(3+2*I,TEXT("Fly"),FVector(I ? 429 : -429,-346,384),false);
			Install(4+2*I,TEXT("Beam366"),FVector::ZeroVector,false);
		}
	}
	if (CarRoleIndex < HoeET20::Coaches || bEngine || bPower)
	{
		CabinLantern->SetRelativeLocation(FVector(0,0,492));
		CabinLantern->SetIntensity(bEngine ? 26000.f : 9800.f);
		CabinLantern->SetAttenuationRadius(1760.f);
		CabinLantern->SetLightColor(FLinearColor(1.f,.46f,.17f));
		UpperLantern->SetRelativeLocation(bEngine ? FVector(-332,0,1780) : FVector(0,0,1450));
		UpperLantern->SetIntensity(38000.f);
		UpperLantern->SetAttenuationRadius(2200.f);
		UpperLantern->SetLightColor(FLinearColor(1.f,.61f,.30f));
		CabinLantern->SetVisibility(true);
		UpperLantern->SetVisibility(true);
	}
	AnimateWideDeck();
}

void AHoeTrainCar::AnimateWideDeck()
{
	if (!OwningSegment) return;
	if (CarRoleIndex==0 || CarRoleIndex==1)
	{
		const bool bOpen = OwningSegment->GetTrainState()==EHoeTrainState::Docked && TrackSpeedCmPerSec < .01f;
		UStaticMeshComponent* P = Parts[1];
		if (P->IsVisible() == bOpen)
		{
			P->SetCollisionEnabled(bOpen ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
			P->SetVisibility(!bOpen);
		}
	}
	if (CarRoleIndex==LocomotiveRole && GetNetMode()!=NM_DedicatedServer)
	{
		for (int32 I=0; I<2; ++I)
		{
			const double A = -FMath::Fmod(RolledCm/211., UE_DOUBLE_TWO_PI) + I*UE_HALF_PI;
			Parts[3+I*2]->SetRelativeRotation(FRotator(FMath::RadiansToDegrees(A),0,0));
			const FVector Pin((I ? 429 : -429)+81*FMath::Cos(A),-286,384+81*FMath::Sin(A));
			const FVector Piston=HoeWestMotion::Crosshead(Pin,-286.,393.,366.,I ? -1. : 1.);
			Parts[4+I*2]->SetRelativeTransform(HoeWestMotion::Beam(Pin,Piston,366.));
			// Interior rams extend into the cylinders at +/-914.
			Parts[45+I]->SetRelativeTransform(FTransform(FRotator(0,I ? 180 : 0,0),Piston,FVector(.59,.72,.72)));
		}
	}
}

void AHoeTrainCar::PoseWideGear(const TArray<FTransform>& Axles)
{
	if (WheelMeshes.IsEmpty() || Axles.Num()!=WheelMeshes[0]->GetInstanceCount()) return;
	const bool bSteam=CarRoleIndex==LocomotiveRole;
	TArray<FTransform> Local;
	Local.Reserve(Axles.Num());
	for (const FTransform& Frame : Axles)
	{
		const double Radius=bSteam ? (Local.Num()<2 ? 286. : 194.) : 96.;
		const double Scale=bSteam ? Radius/268. : 1.;
		const FQuat Spin=FRotator(-FMath::RadiansToDegrees(FMath::Fmod(RolledCm/Radius,UE_DOUBLE_TWO_PI)),0,0).Quaternion();
		const FVector P=Frame.TransformPosition(FVector(0,0,Radius+16));
		Local.Add(FTransform(Frame.GetRotation()*Spin,P,FVector(Scale,1,Scale)).GetRelativeTransform(GetActorTransform()));
	}
	WheelMeshes[0]->BatchUpdateInstancesTransforms(0,Local,false,true,false);
	if (bSteam && Local.Num()==5)
	{
		// Drop gears carry motion below the inspection grilles, inside the fixed chassis.
		for (int32 I=0; I<4; ++I)
		{
			const double ShaftX = (I<2 ? -1490. : 1490.) + (I%2 ? 296. : -296.);
			Parts[13+I]->SetRelativeTransform(FTransform(FRotator(FMath::RadiansToDegrees(FMath::Fmod(RolledCm/166.,UE_DOUBLE_TWO_PI)),0,0),FVector(ShaftX,0,126)));
		}
		// Each pin follows its actual rolling axle frame, including on curves.
		for (int32 Pair=0; Pair<2; ++Pair)
		{
			for (int32 Side=0; Side<2; ++Side)
			{
				const FVector Pin(129,Side ? 827 : -827,0);
				const FVector StartPin=Local[2*Pair].TransformPosition(Pin);
				const FVector Span=Local[2*Pair+1].TransformPosition(Pin)-StartPin;
				Parts[7+Pair*2+Side]->SetRelativeTransform(FTransform(Span.Rotation(),StartPin,FVector(Span.Size()/(Pair ? 460. : 616.),1,1)));
				if (Pair)
				{
					const FVector Third=Local[4].TransformPosition(Pin);
					const FVector Extension=Third-StartPin-Span;
					Parts[21+Side]->SetRelativeTransform(FTransform(Extension.Rotation(),StartPin+Span,FVector(Extension.Size()/460.,1,1)));
				}
				const FVector PinEnd=Local[Pair ? 2 : 1].TransformPosition(FVector(129,Side ? 880 : -880,0));
				const double Length=Pair ? 453. : 594.;
				const FVector Guide=HoeWestMotion::Crosshead(PinEnd,Side ? 930. : -930.,284.,Length,Pair ? 1. : -1.);
				Parts[17+Pair*2+Side]->SetRelativeTransform(HoeWestMotion::Beam(PinEnd,Guide,Length));
				Parts[41+Pair*2+Side]->SetRelativeTransform(FTransform(FRotator(0,Pair ? 0 : 180,0),Guide));
			}
		}
	}
}

void AHoeTrainCar::AlignGangway(const AHoeTrainCar* Behind)
{
	if (!Behind || CarRoleIndex==HoeET20::Coaches-1) return;
	const HoeWestMotion::FSpan Join(Behind->GetActorTransform().GetRelativeTransform(GetActorTransform()));
	const bool bConnected=FVector::DistSquared(Join.A,Join.B)<1200.*1200.;
	HoeWestMotion::FFold Folds[HoeWestMotion::Count];
	if (bConnected) Join.Fit(Folds);
	for (int32 I=0;I<HoeWestMotion::Count;++I)
	{
		auto* Skin=Parts[23+I].Get();
		auto* Floor=Parts[I==0 ? 0 : 33+I].Get();
		const auto Collision=bConnected ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
		if (Floor->GetCollisionEnabled()!=Collision) Floor->SetCollisionEnabled(Collision);
		if (Skin->IsVisible()!=bConnected) Skin->SetVisibility(bConnected);
		if (!bConnected) continue;
		FTransform Pose=Folds[I].Pose;
		Pose.MultiplyScale3D(FVector(Folds[I].Stretch,1.,1.));
		if (GetNetMode()!=NM_DedicatedServer) Skin->SetRelativeTransform(Pose);
		// Floor and handrail have precisely the same centreline as the fabric.
		Pose.MultiplyScale3D(FVector(HoeWestMotion::Seal,1.,1.));
		Floor->SetRelativeTransform(Pose);
	}
}

void AHoeTrainCar::ApplyCarRoleConfig()
{
	if (HoeET20::Active(OwningSegment))
	{
		ConfigureWideDeck();
		return;
	}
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

	constexpr float L = CarHalfLengthCm;
	constexpr float W = CarHalfWidthCm;
	constexpr float D1 = DeckHeightCm;
	constexpr float D2 = UpperDeckHeightCm;
	const EHoePaletteSwatch Steel = EHoePaletteSwatch::RailSteel;
	const EHoePaletteSwatch Brass = EHoePaletteSwatch::WornBrass;
	const EHoePaletteSwatch Timber = EHoePaletteSwatch::TarredTimber;

	if (CarRoleIndex == LocomotiveRole)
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
			if (End < 0.0f && CarRoleIndex == NumCars - 1)
			{
				AddBox(FVector(X0, -90, D1), FVector(X0 + 16, 90, D1 + 110), Brass);
			}
		}

		// Переход в следующий вагон. Нахлёст 12 см ниже пола: на дуге между вагонами не открывается щель.
		if (CarRoleIndex < NumCars - 1)
		{
			const float GapEnd = -L - CarGapCm;
			AddBox(FVector(GapEnd - 12, -90, D1 - 14), FVector(-L, 90, D1 - 1), Steel);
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
		if (GetStoreys(CarRoleIndex) == 3)
		{
			AddBox(FVector(-L + 60, -W + 20, Roof + 20), FVector(L - 60, W - 20, Roof + 290), Wall);
		}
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
		if (CarRoleIndex >= 0 && CarRoleIndex < NumCars)
		{
			const int32 Fitout = CarRoleIndex;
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
		CabinLantern->SetVisibility(bEngine || CarRoleIndex < NumCars || CarRoleIndex == LocalCoachRole || IsContinentalPassenger(CarRoleIndex));
		CabinLantern->SetLightColor(bEngine ? FLinearColor(1.0f, 0.30f, 0.07f) : CarRoleIndex == 1 ? FLinearColor(1.0f, 0.48f, 0.14f) : FLinearColor(1.0f, 0.64f, 0.24f));
		if (bEngine)
		{
			CabinLantern->SetRelativeLocation(FVector(-625.0f, -55.0f, CabFloorCm + 70.0f));
			CabinLantern->SetIntensity(2600.0f);
			CabinLantern->SetAttenuationRadius(520.0f);
		}
	}
	if (UpperLantern)
	{
		UpperLantern->SetVisibility(bEngine || CarRoleIndex < NumCars);
		if (bEngine)
		{
			UpperLantern->SetRelativeLocation(FVector(-640.0f, 20.0f, CabFloorCm + 175.0f));
			UpperLantern->SetLightColor(FLinearColor(0.10f, 0.90f, 0.95f));
			UpperLantern->SetIntensity(1500.0f);
			UpperLantern->SetAttenuationRadius(420.0f);
		}
	}
}
