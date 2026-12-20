#include "Enemy/HoeDummyEnemy.h"
#include "Components/HoeHealthComponent.h"
#include "Enemy/HoePressurerEnemy.h"
#include "Enemy/HoeShieldbearerEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeEnemy, Log, All);

AHoeDummyEnemy::AHoeDummyEnemy()
{
	PrimaryActorTick.bCanEverTick = false;
	bUseControllerRotationYaw = false;

	// Сеть (спринт 4): враги спавнятся на сервере и реплицируются клиентам.
	bReplicates = true;
	SetReplicateMovement(true);

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(GetCapsuleComponent());
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->SetRelativeScale3D(FVector(0.9f, 0.9f, 1.8f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
	}

	static ConstructorHelpers::FObjectFinder<UMaterialInterface> BaseMat(TEXT("/Engine/BasicShapes/BasicShapeMaterial"));
	if (BaseMat.Succeeded())
	{
		BodyMesh->SetMaterial(0, BaseMat.Object);
	}

	Health = CreateDefaultSubobject<UHoeHealthComponent>(TEXT("Health"));
}

void AHoeDummyEnemy::BeginPlay()
{
	Super::BeginPlay();

	// Читаемость класса угрозы по цвету до контакта (docs/12 §1.2):
	EHoePaletteSwatch ThreatSwatch = EHoePaletteSwatch::Fieldstone;
	if (IsA<AHoeShieldbearerEnemy>())
	{
		ThreatSwatch = EHoePaletteSwatch::BrassPatina;
	}
	else if (IsA<AHoePressurerEnemy>())
	{
		ThreatSwatch = EHoePaletteSwatch::EnemyPressurer;
	}
	else if (IsA<AHoeWalkerEnemy>())
	{
		ThreatSwatch = EHoePaletteSwatch::VeinFlesh;
	}
	FHoePaletteHelper::ApplySwatch(BodyMesh, ThreatSwatch);

	// Силуэт вместо куба. Модель висит на BodyMesh и повторяет его позу; детали-индикаторы состояния остаются видимыми.
	static const TMap<FString, FString> Silhouettes =
	{
		{ TEXT("HoeDummyEnemy"), TEXT("SM_Kit_EnemyDummy") },
		{ TEXT("HoeWalkerEnemy"), TEXT("SM_Kit_EnemyWalker") },
		{ TEXT("HoePressurerEnemy"), TEXT("SM_Kit_EnemyPressurer") },
		{ TEXT("HoeShieldbearerEnemy"), TEXT("SM_Kit_EnemyShieldbearer") },
		{ TEXT("HoeBrassStagEnemy"), TEXT("SM_Kit_BrassStag") },
		{ TEXT("HoeBurrowerEnemy"), TEXT("SM_Kit_Burrower") },
		{ TEXT("HoeMycoBearEnemy"), TEXT("SM_Kit_MycoBear") },
		{ TEXT("HoeEchoPilgrim"), TEXT("SM_Kit_EchoPilgrim") },
		{ TEXT("HoeNodeGuardianBoss"), TEXT("SM_Kit_NodeGuardian") },
	};
	if (const FString* Silhouette = Silhouettes.Find(GetClass()->GetName()))
	{
		bHasSilhouette = FHoeArtKit::Dress(this, BodyMesh, *Silhouette, FTransform::Identity, { BodyMesh.Get() }) != nullptr;
	}

	Health->OnDied.AddDynamic(this, &AHoeDummyEnemy::HandleDied);
	UE_LOG(LogHoeEnemy, Log, TEXT("[HOE] Манекен готов: %s (HP %.0f)"), *GetName(), Health->GetMax());
}

void AHoeDummyEnemy::HandleDied()
{
	UE_LOG(LogHoeEnemy, Log, TEXT("[HOE] Манекен %s уничтожен"), *GetName());
	Destroy();
}

float AHoeDummyEnemy::ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser)
{
	return RawDamage;
}

bool AHoeDummyEnemy::InterceptLethalBlow(APawn* AttackerPawn)
{
	return false;
}

void AHoeDummyEnemy::GrantBestiaryDrops(APawn* KillerPawn)
{
}

void AHoeDummyEnemy::OnShovedByPlayer(APawn* ShoverPawn)
{
}
