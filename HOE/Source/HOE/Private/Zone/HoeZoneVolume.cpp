#include "Zone/HoeZoneVolume.h"
#include "Zone/HoeZoneSubsystem.h"

#include "Components/SphereComponent.h"
#include "Engine/CollisionProfile.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeZone, Log, All);

AHoeZoneVolume::AHoeZoneVolume()
{
	PrimaryActorTick.bCanEverTick = false;

	// Сеть: зоны спавнит сервер, клиентам — для визуализации границ.
	bReplicates = true;

	Bounds = CreateDefaultSubobject<USphereComponent>(TEXT("Bounds"));
	Bounds->InitSphereRadius(ZoneRadiusCm);
	Bounds->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RootComponent = Bounds;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereMesh.Succeeded())
	{
		Bounds->SetStaticMesh(SphereMesh.Object);
	}
}

void AHoeZoneVolume::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
}

void AHoeZoneVolume::BeginPlay()
{
	Super::BeginPlay();

	Bounds->SetSphereRadius(ZoneRadiusCm);

	if (HasAuthority())
	{
		if (UHoeZoneSubsystem* Zones = GetWorld()->GetSubsystem<UHoeZoneSubsystem>())
		{
			Zones->RegisterZone(this);
			UE_LOG(LogHoeZone, Log, TEXT("[HOE] Зона зарегистрирована: %s (радиус %.0f см)"), *ZoneName.ToString(), ZoneRadiusCm);
		}
	}
}

void AHoeZoneVolume::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (HasAuthority())
	{
		if (UHoeZoneSubsystem* Zones = GetWorld()->GetSubsystem<UHoeZoneSubsystem>())
		{
			Zones->UnregisterZone(this);
		}
	}

	Super::EndPlay(EndPlayReason);
}
