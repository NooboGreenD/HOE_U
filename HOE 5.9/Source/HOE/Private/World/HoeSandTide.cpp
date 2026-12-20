#include "World/HoeSandTide.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeResourceNodeVein.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeSandTide, Log, All);

namespace
{
	constexpr int32 RidgeCount = 3;
	constexpr double RidgeGapCm = 7000.0;
	constexpr double SegmentCm = 2000.0;
	constexpr double StrikeHalfCm = 900.0;
	constexpr float StrikeDamage = 14.0f;
	constexpr double StrikeEverySeconds = 1.0;
	constexpr double SirenEverySeconds = 6.0;
	constexpr int32 OreNodes = 8;
	constexpr float OreLifeSeconds = 240.0f;
}

AHoeSandTide::AHoeSandTide()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Ridges = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Ridges"));
	Ridges->SetupAttachment(RootComponent);
	Ridges->SetMobility(EComponentMobility::Movable);
	Ridges->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ridges->SetVisibility(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Wave(TEXT("/Game/HOE/Art/Kit/Meshes/SM_Kit_SandWave.SM_Kit_SandWave"));
	if (Wave.Succeeded())
	{
		Ridges->SetStaticMesh(Wave.Object);
	}
}

void AHoeSandTide::BeginPlay()
{
	Super::BeginPlay();
	const int32 PerRidge = FMath::CeilToInt(HalfSizeCm.Y * 2.0 / SegmentCm);
	if (GetNetMode() != NM_DedicatedServer)
	{
		TArray<FTransform> Start;
		Start.Init(FTransform::Identity, PerRidge * RidgeCount);
		Ridges->AddInstances(Start, false);
	}
	LastPhase = GetPhase();
}

double AHoeSandTide::Clock() const
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	const double Now = GameState ? GameState->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0;
	return FMath::Fmod(Now + ClockShift, FMath::Max<double>(PeriodSeconds, SirenSeconds + TideSeconds + 1.0));
}

EHoeSandTidePhase AHoeSandTide::GetPhase() const
{
	const double TideAt = FMath::Max<double>(PeriodSeconds, SirenSeconds + TideSeconds + 1.0) - TideSeconds;
	const double Now = Clock();
	return Now >= TideAt ? EHoeSandTidePhase::Tide : Now >= TideAt - SirenSeconds ? EHoeSandTidePhase::Siren : EHoeSandTidePhase::Calm;
}

float AHoeSandTide::GetSecondsToTide() const
{
	const double TideAt = FMath::Max<double>(PeriodSeconds, SirenSeconds + TideSeconds + 1.0) - TideSeconds;
	return static_cast<float>(FMath::Max(0.0, TideAt - Clock()));
}

void AHoeSandTide::SoundSirenNow()
{
	const double Period = FMath::Max<double>(PeriodSeconds, SirenSeconds + TideSeconds + 1.0);
	ClockShift += Period - TideSeconds - SirenSeconds - Clock();
}

double AHoeSandTide::RidgeAt(int32 Ridge) const
{
	const double Period = FMath::Max<double>(PeriodSeconds, SirenSeconds + TideSeconds + 1.0);
	const double Share = (Clock() - (Period - TideSeconds)) / TideSeconds;
	const double Way = HalfSizeCm.X * 2.0 + RidgeGapCm * (RidgeCount - 1);
	return -HalfSizeCm.X + Way * Share - RidgeGapCm * Ridge;
}

bool AHoeSandTide::GroundAt(const FVector& Where, FVector& OutGround) const
{
	// Галереи и дома стоят над песком: ищем именно ландшафт.
	TArray<FHitResult> Hits;
	const FVector Up(0.0, 0.0, 20000.0);
	GetWorld()->LineTraceMultiByObjectType(Hits, Where + Up, Where - Up, FCollisionObjectQueryParams(ECC_WorldStatic));
	for (const FHitResult& Hit : Hits)
	{
		if (Hit.GetComponent() && Hit.GetComponent()->GetClass()->GetName().Contains(TEXT("Landscape")))
		{
			OutGround = Hit.ImpactPoint;
			return true;
		}
	}
	return false;
}

void AHoeSandTide::TellNearby(const FString& Text, const FColor& Color, float Seconds) const
{
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		APawn* Pawn = It->Get() ? It->Get()->GetPawn() : nullptr;
		if (Pawn && FVector::DistXY(Pawn->GetActorLocation(), GetActorLocation()) < HalfSizeCm.X + 12000.0)
		{
			AHoeCharacter::NotifyActorToast(Pawn, 231, Seconds, Color, Text);
		}
	}
}

void AHoeSandTide::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const EHoeSandTidePhase Phase = GetPhase();
	const double Now = GetWorld()->GetTimeSeconds();
	if (HasAuthority())
	{
		if (Phase != LastPhase)
		{
			UE_LOG(LogHoeSandTide, Log, TEXT("[HOE] Песчаный прилив %s: %s"), *GetName(),
				Phase == EHoeSandTidePhase::Siren ? TEXT("сирена") : Phase == EHoeSandTidePhase::Tide ? TEXT("вал идёт") : TEXT("отлив"));
			if (Phase == EHoeSandTidePhase::Siren)
			{
				TellNearby(FString::Printf(TEXT("Сирена! Песчаный прилив через %d с: поднимайтесь на галереи"), FMath::RoundToInt(SirenSeconds)), FColor::Orange, 8.0f);
			}
			else if (Phase == EHoeSandTidePhase::Tide)
			{
				TellNearby(TEXT("Песок идёт! Внизу не устоять"), FColor::Red, 6.0f);
			}
			else if (LastPhase == EHoeSandTidePhase::Tide)
			{
				NextStrike.Reset();
				BareOre();
				TellNearby(TEXT("Отлив: песок обнажил руду. Через несколько минут её снова занесёт"), FColor::Yellow, 8.0f);
			}
		}
		if (Phase == EHoeSandTidePhase::Siren && Now >= NextSiren)
		{
			NextSiren = Now + SirenEverySeconds;
			UHoeAudioTactileSubsystem::BroadcastSpatialFeedback(GetWorld(), EHoeSoundCue::StationBell, GetActorLocation() + FVector(0.0, 0.0, 1500.0), 1.5f,
				EHoeTactileImpulse::None, 850.0f, static_cast<float>(HalfSizeCm.X) + 12000.0f);
		}
		if (Phase == EHoeSandTidePhase::Tide)
		{
			StrikePlayers();
		}
	}
	LastPhase = Phase;
	if (GetNetMode() != NM_DedicatedServer)
	{
		Ridges->SetVisibility(Phase == EHoeSandTidePhase::Tide);
		if (Phase == EHoeSandTidePhase::Tide)
		{
			ShowRidges();
		}
	}
}

void AHoeSandTide::StrikePlayers()
{
	const double Now = GetWorld()->GetTimeSeconds();
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ACharacter* Char = It->Get() ? Cast<ACharacter>(It->Get()->GetPawn()) : nullptr;
		const UHoeHealthComponent* Health = Char ? Char->FindComponentByClass<UHoeHealthComponent>() : nullptr;
		if (!Health || !Health->IsAlive() || Now < NextStrike.FindRef(Char))
		{
			continue;
		}
		const FVector Local = GetActorTransform().InverseTransformPositionNoScale(Char->GetActorLocation());
		if (FMath::Abs(Local.X) > HalfSizeCm.X || FMath::Abs(Local.Y) > HalfSizeCm.Y)
		{
			continue;
		}
		bool bInRidge = false;
		for (int32 Ridge = 0; Ridge < RidgeCount; ++Ridge)
		{
			bInRidge |= FMath::Abs(Local.X - RidgeAt(Ridge)) < StrikeHalfCm;
		}
		FVector Ground = FVector::ZeroVector;
		if (!bInRidge || !GroundAt(Char->GetActorLocation(), Ground)
			|| Char->GetActorLocation().Z - Char->GetSimpleCollisionHalfHeight() > Ground.Z + SafeHeightCm)
		{
			continue;
		}
		NextStrike.Add(Char, Now + StrikeEverySeconds);
		Char->LaunchCharacter(GetActorForwardVector() * 900.0 + FVector(0.0, 0.0, 260.0), true, true);
		UGameplayStatics::ApplyDamage(Char, StrikeDamage, nullptr, this, nullptr);
		AHoeCharacter::NotifyActorToast(Char, 231, 3.0f, FColor::Red, TEXT("Вал песка сбил с ног: наверх, на галереи!"));
		UE_LOG(LogHoeSandTide, Log, TEXT("[HOE] Песчаный прилив сбил %s"), *Char->GetName());
	}
}

void AHoeSandTide::BareOre()
{
	int32 Placed = 0;
	for (int32 Try = 0; Try < OreNodes * 4 && Placed < OreNodes; ++Try)
	{
		const FVector Local(FMath::FRandRange(-0.45, 0.45) * HalfSizeCm.X, FMath::FRandRange(-0.8, 0.8) * HalfSizeCm.Y, 0.0);
		const FVector Where = GetActorTransform().TransformPositionNoScale(Local);
		FVector Ground = FVector::ZeroVector;
		if (!GroundAt(Where, Ground))
		{
			continue;
		}
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		UClass* Class = Placed % 4 == 3 ? AHoeResourceNodeVein::StaticClass() : AHoeResourceNode::StaticClass();
		if (AActor* Node = GetWorld()->SpawnActor<AActor>(Class, Ground + FVector(0.0, 0.0, 30.0), FRotator(0.0, FMath::FRandRange(0.0, 360.0), 0.0), Params))
		{
			Node->SetLifeSpan(OreLifeSeconds);
			++Placed;
		}
	}
	UE_LOG(LogHoeSandTide, Log, TEXT("[HOE] Отлив обнажил руду: %d"), Placed);
}

void AHoeSandTide::ShowRidges()
{
	const int32 PerRidge = FMath::CeilToInt(HalfSizeCm.Y * 2.0 / SegmentCm);
	const FTransform& Base = GetActorTransform();
	int32 Index = 0;
	for (int32 Ridge = 0; Ridge < RidgeCount; ++Ridge)
	{
		const double X = RidgeAt(Ridge);
		const bool bInside = FMath::Abs(X) < HalfSizeCm.X;
		for (int32 k = 0; k < PerRidge; ++k, ++Index)
		{
			const double Y = -HalfSizeCm.Y + (k + 0.5) * SegmentCm;
			// Край вала неровный и ниже середины, у границ места волна садится в песок.
			const double Edge = FMath::Clamp(FMath::Min((HalfSizeCm.Y - FMath::Abs(Y)) / 5000.0, (HalfSizeCm.X - FMath::Abs(X)) / 5000.0), 0.05, 1.0);
			const FVector Where = Base.TransformPositionNoScale(FVector(X + 500.0 * FMath::Sin(k * 1.7 + Ridge), Y, 0.0));
			FVector Ground = FVector::ZeroVector;
			const bool bShown = bInside && GroundAt(Where, Ground);
			Ridges->UpdateInstanceTransform(Index, FTransform(Base.GetRotation(), bShown ? Ground : Where - FVector(0.0, 0.0, 50000.0),
				FVector(1.0, 1.06, bShown ? Edge * (1.0 - 0.2 * Ridge) : 0.01)), true, false, true);
		}
	}
	Ridges->MarkRenderStateDirty();
}
