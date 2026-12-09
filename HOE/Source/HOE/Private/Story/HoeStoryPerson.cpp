#include "Story/HoeStoryPerson.h"

#include "Character/HoeCharacter.h"
#include "Story/HoeStoryComponent.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"

AHoeStoryPerson::AHoeStoryPerson()
{
	InteractableTag = TEXT("StoryPerson");
	bReplicates = true;
	bAlwaysRelevant = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->InitCapsuleSize(28.0f, HalfHeightCm);
	Capsule->SetMobility(EComponentMobility::Movable);
	Capsule->SetCollisionObjectType(ECC_WorldDynamic);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Capsule->SetCanEverAffectNavigation(false);
	Capsule->CanCharacterStepUpOn = ECB_No;
	RootComponent = Capsule;

	BodyMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	BodyMesh->SetRelativeLocationAndRotation(FVector(0.0, 0.0, -HalfHeightCm), FRotator(0.0, -90.0, 0.0));
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BodyMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
}

void AHoeStoryPerson::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeStoryPerson, Who);
}

void AHoeStoryPerson::BeginPlay()
{
	Super::BeginPlay();
	Dress();
}

void AHoeStoryPerson::SetWho(FName InWho)
{
	Who = InWho;
	Dress();
}

void AHoeStoryPerson::OnRep_Who()
{
	Dress();
}

FString AHoeStoryPerson::GetTitle() const
{
	return Who == HoeStory::Agra ? TEXT("Жестянщица Агра") : Who == HoeStory::Dar ? TEXT("Кассир Дар Межевой") : TEXT("Пассажир");
}

void AHoeStoryPerson::Dress()
{
	if (Who.IsNone() || Clothes.Num() > 0 || !GetWorld() || GetWorld()->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!Mesh)
	{
		return;
	}
	BodyMesh->SetSkeletalMesh(Mesh);
	if (UMaterialInterface* Skin = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Character/Materials/M_Hoe_Body.M_Hoe_Body")))
	{
		for (int32 Index = 0; Index < BodyMesh->GetNumMaterials(); ++Index)
		{
			BodyMesh->SetMaterial(Index, Skin);
		}
	}
	if (UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle")))
	{
		BodyMesh->PlayAnimation(Idle, true);
	}

	const TArray<const TCHAR*> Looks = Who == HoeStory::Agra
		? TArray<const TCHAR*>{ TEXT("TinkerGoggles"), TEXT("TinkerApron"), TEXT("TinkerGloves"), TEXT("TinkerGreaves") }
		: TArray<const TCHAR*>{ TEXT("TrackCap"), TEXT("CarverJacket"), TEXT("TrackBoots") };
	UMaterialInterface* Trim = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/HOE/Art/Character/Materials/MI_Gear_Grade1.MI_Gear_Grade1"));
	for (const TCHAR* Look : Looks)
	{
		USkeletalMeshComponent* Part = NewObject<USkeletalMeshComponent>(this, NAME_None, RF_Transient);
		Part->SetupAttachment(BodyMesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->bUseAttachParentBound = true;
		Part->RegisterComponent();
		Part->SetSkeletalMesh(LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/HOE/Art/Character/Gear/SK_Gear_%s.SK_Gear_%s"), Look, Look)));
		Part->SetLeaderPoseComponent(BodyMesh, true);
		const int32 Accent = Part->GetMaterialIndex(TEXT("Accent"));
		if (Accent != INDEX_NONE && Trim)
		{
			Part->SetMaterial(Accent, Trim);
		}
		Clothes.Add(Part);
	}
}

void AHoeStoryPerson::Serve(AHoeCharacter& Character, FName Op)
{
	if (HasAuthority() && Character.Story)
	{
		Character.Story->Answer(Who, Op);
	}
}

AHoeSickbed::AHoeSickbed()
{
	InteractableTag = TEXT("Sickbed");
	// Для поиска ближнего предмета стола здесь нет: иначе он заслонял бы операционную.
	bActive = false;
	bAlwaysRelevant = true;
}

bool AHoeSickbed::CanInteract(const APawn* Interactor) const
{
	return Interactor && FindUnder(Interactor) == this;
}

bool AHoeSickbed::Admit(AHoeCharacter& Patient)
{
	if (AHoeBench* Seat = FindUnder(&Patient))
	{
		if (Seat == this)
		{
			return true;
		}
		// С другой скамьи сначала встают.
		Seat->Interact(&Patient);
	}
	// Сначала середина стола.
	for (const int32 Index : { 1, 0, 2 })
	{
		if (HasAuthority() && SeatAt(Patient, Index))
		{
			return true;
		}
	}
	return false;
}

AHoeSickbed* AHoeSickbed::Find(const UWorld* World)
{
	TActorIterator<AHoeSickbed> It(World);
	return It ? *It : nullptr;
}
