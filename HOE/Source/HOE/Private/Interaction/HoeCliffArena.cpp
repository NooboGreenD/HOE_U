#include "Interaction/HoeCliffArena.h"
#include "Character/HoeCharacter.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "GameFramework/Pawn.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeCliff, Log, All);

AHoeCliffArena::AHoeCliffArena()
{
	PrimaryActorTick.bCanEverTick = false;

	// Сеть (спринт 4): арена реплицируется всем клиентам.
	bReplicates = true;

	// Платформа 8x4x0.5 м: верх на +25 см относительно центра арены.
	Platform = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Platform"));
	Platform->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Platform->SetCollisionObjectType(ECC_WorldStatic);
	Platform->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Platform->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
	Platform->SetRelativeScale3D(FVector(8.0f, 4.0f, 0.5f));
	RootComponent = Platform;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		Platform->SetStaticMesh(CubeMesh.Object);
	}

	// KillVolume в пропасти за передним краем платформы, на 350 см ниже.
	KillBox = CreateDefaultSubobject<UBoxComponent>(TEXT("KillBox"));
	KillBox->SetupAttachment(Platform);
	KillBox->InitBoxExtent(FVector(150.0f, 200.0f, 150.0f));
	KillBox->SetRelativeLocation(FVector(520.0f, 0.0f, -350.0f));
	KillBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	KillBox->SetCollisionObjectType(ECC_WorldStatic);
	KillBox->SetGenerateOverlapEvents(true);
	KillBox->SetCollisionResponseToAllChannels(ECR_Ignore);
	KillBox->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
}

void AHoeCliffArena::BeginPlay()
{
	Super::BeginPlay();

	// NB: биндинг в BeginPlay (конструктор + AddDynamic — сбои сериализации делегатов).
	KillBox->OnComponentBeginOverlap.AddDynamic(this, &AHoeCliffArena::HandleKillOverlap);
}

void AHoeCliffArena::HandleKillOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	if (const APawn* Pawn = Cast<APawn>(OtherActor))
	{
		UE_LOG(LogHoeCliff, Log, TEXT("[HOE] Падение в пропасть: %s — килл-скрипт"), *GetNameSafe(OtherActor));
		if (GEngine)
		{
			AHoeCharacter::PushLocalPlayerToast(GetWorld(), 142, 2.0f, FColor::Red, TEXT("Пропасть!"));
		}
		OtherActor->TakeDamage(9999.0f, FDamageEvent(), nullptr, this);
	}
}
