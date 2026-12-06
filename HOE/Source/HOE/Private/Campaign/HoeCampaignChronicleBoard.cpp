#include "Campaign/HoeCampaignChronicleBoard.h"
#include "Character/HoeCharacter.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

AHoeCampaignChronicleBoard::AHoeCampaignChronicleBoard()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	InteractableTag = TEXT("Стенд Летописца [E — сводка сезона и вклад]");

	InteractSphere = CreateDefaultSubobject<USphereComponent>(TEXT("InteractSphere"));
	InteractSphere->InitSphereRadius(230.0f);
	InteractSphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	InteractSphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	InteractSphere->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	InteractSphere->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	RootComponent = InteractSphere;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));

	StandPostMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StandPostMesh"));
	StandPostMesh->SetupAttachment(RootComponent);
	StandPostMesh->SetMobility(EComponentMobility::Movable);
	StandPostMesh->SetRelativeLocation(FVector(0.0f, 0.0f, -18.0f));
	StandPostMesh->SetRelativeScale3D(FVector(0.26f, 0.85f, 1.35f));
	StandPostMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		StandPostMesh->SetStaticMesh(CubeMesh.Object);
	}

	BrassPlaqueMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BrassPlaqueMesh"));
	BrassPlaqueMesh->SetupAttachment(RootComponent);
	BrassPlaqueMesh->SetMobility(EComponentMobility::Movable);
	BrassPlaqueMesh->SetRelativeLocation(FVector(-12.0f, 0.0f, 34.0f));
	BrassPlaqueMesh->SetRelativeScale3D(FVector(0.12f, 0.96f, 0.72f));
	BrassPlaqueMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (CubeMesh.Succeeded())
	{
		BrassPlaqueMesh->SetStaticMesh(CubeMesh.Object);
	}

	ShardGaugeCrystalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("ShardGaugeCrystalMesh"));
	ShardGaugeCrystalMesh->SetupAttachment(RootComponent);
	ShardGaugeCrystalMesh->SetMobility(EComponentMobility::Movable);
	ShardGaugeCrystalMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 84.0f));
	ShardGaugeCrystalMesh->SetRelativeScale3D(FVector(0.28f, 0.28f, 0.44f));
	ShardGaugeCrystalMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (ConeMesh.Succeeded())
	{
		ShardGaugeCrystalMesh->SetStaticMesh(ConeMesh.Object);
	}

	ChronicleLamp = CreateDefaultSubobject<UPointLightComponent>(TEXT("ChronicleLamp"));
	ChronicleLamp->SetupAttachment(RootComponent);
	ChronicleLamp->SetMobility(EComponentMobility::Movable);
	ChronicleLamp->SetRelativeLocation(FVector(-25.0f, 0.0f, 75.0f));
	ChronicleLamp->SetLightColor(FLinearColor(1.0f, 0.68f, 0.24f));
	ChronicleLamp->SetIntensity(2600.0f);
	ChronicleLamp->SetAttenuationRadius(380.0f);
	ChronicleLamp->SetCastShadows(false);
}

void AHoeCampaignChronicleBoard::ApplyGreyboxPalette()
{
	FHoePaletteHelper::ApplySwatch(StandPostMesh, EHoePaletteSwatch::TarredTimber);
	FHoePaletteHelper::ApplySwatch(BrassPlaqueMesh, EHoePaletteSwatch::WornBrass);
	FHoePaletteHelper::ApplySwatch(ShardGaugeCrystalMesh, EHoePaletteSwatch::ColdVeinPulse);
}

void AHoeCampaignChronicleBoard::Interact(APawn* Interactor)
{
	if (!HasAuthority() || !Interactor)
	{
		return;
	}

	// Спринт 28 / F4.3: поставку принимает активный сезон (Game Feature-плагин); в межсезонье — сводка «волна не активна».
	FString DispatchMsg;
	FColor MsgColor = FColor::Cyan;
	UHoeSeasonSubsystem::SubmitDirectSupply(GetWorld(), Interactor, DispatchMsg, MsgColor);
	AHoeCharacter::NotifyActorToast(Interactor, 255, 6.2f, MsgColor, DispatchMsg);
}
