#include "Enemy/HoeCrowdManager.h"
#include "Enemy/HoeEnemySpawnPoint.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Components/HoeHealthComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeCrowd, Log, All);

namespace
{
	/** Макс. одновременно атакующих (docs/04 §2.1 — токены толпы). */
	constexpr int32 MaxConcurrentAttackers = 3;
	constexpr float CrowdSpawnRadiusCm = 500.0f;
	constexpr float CrowdTickSeconds = 0.5f;
}

AHoeCrowdManager::AHoeCrowdManager()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AHoeCrowdManager::BeginPlay()
{
	Super::BeginPlay();

	// Сеть: менеджер и спавн толпы — только на сервере.
	if (!HasAuthority())
	{
		return;
	}

	UWorld* World = GetWorld();
	APawn* Player = UGameplayStatics::GetPlayerPawn(World, 0);
	if (!World || !Player)
	{
		UE_LOG(LogHoeCrowd, Warning, TEXT("[HOE] CrowdManager: игрок не найден — толпа не заспавнена"));
		Destroy();
		return;
	}

	// 6 членов толпы по кругу вокруг ближайшей свободной точки карты; вокруг игрока — только на тестовой карте без точек.
	FVector Center = Player->GetActorLocation();
	if (const AHoeEnemySpawnPoint* Point = AHoeEnemySpawnPoint::FindNearestFree(World, EHoeSpawnPointKind::Enemies, GetActorLocation()))
	{
		Center = Point->GetGroundLocation() + FVector(0.0f, 0.0f, 92.0f);
	}
	else if (AHoeEnemySpawnPoint::HasAny(World, EHoeSpawnPointKind::Enemies))
	{
		UE_LOG(LogHoeCrowd, Warning, TEXT("[HOE] CrowdManager: у всех точек стоят игроки — толпа не заспавнена"));
		Destroy();
		return;
	}

	for (int32 i = 0; i < 6; ++i)
	{
		const float Angle = static_cast<float>(i) * UE_TWO_PI / 6.0f;
		const FVector Location = Center + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0f) * CrowdSpawnRadiusCm;

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;

		AHoeWalkerEnemy* Member = World->SpawnActor<AHoeWalkerEnemy>(Location, (-FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0f)).Rotation(), Params);
		if (Member)
		{
			Members.Add(Member);
		}
	}

	UE_LOG(LogHoeCrowd, Log, TEXT("[HOE] Толпа заспавнена: %d/%d, лимит атакующих %d"), Members.Num(), 6, MaxConcurrentAttackers);

	World->GetTimerManager().SetTimer(TickTimerHandle, this, &AHoeCrowdManager::TickCrowd, CrowdTickSeconds, true);
}

void AHoeCrowdManager::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(TickTimerHandle);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeCrowdManager::TickCrowd()
{
	UWorld* World = GetWorld();
	const APawn* Player = UGameplayStatics::GetPlayerPawn(World, 0);
	if (!World || !Player)
	{
		return;
	}

	// Слоты атакующих распределяются жадно: ближайшие к игроку — атакуют.
	int32 AttackerSlots = UHoeCombatSettings::Get().CrowdMaxAttackers;

	TArray<AHoeWalkerEnemy*> AliveMembers;
	for (const TObjectPtr<AHoeWalkerEnemy>& MemberPtr : Members)
	{
		AHoeWalkerEnemy* Member = MemberPtr.Get();
		if (Member && Member->Health && Member->Health->IsAlive())
		{
			AliveMembers.Add(Member);
		}
	}

	AliveMembers.Sort([Player](const AHoeWalkerEnemy& A, const AHoeWalkerEnemy& B)
	{
		// NB: TArray<T*>::Sort передаёт предикату ссылки (dereference-wrapper), не указатели.
		const float DA = FVector::Dist2D(A.GetActorLocation(), Player->GetActorLocation());
		const float DB = FVector::Dist2D(B.GetActorLocation(), Player->GetActorLocation());
		return DA < DB;
	});

	for (AHoeWalkerEnemy* Member : AliveMembers)
	{
		const FVector ToPlayer = Player->GetActorLocation() - Member->GetActorLocation();
		const float Dist2D = FVector::Dist2D(ToPlayer, FVector::ZeroVector);

		const int32 Index = AliveMembers.IndexOfByKey(Member);
		const bool bCanAttack = (Index >= 0 && Index < AttackerSlots) && Dist2D <= 200.0f;

		if (bCanAttack)
		{
			// Атакующий: Walker сам ведёт цикл — ничего не делаем.
			continue;
		}

		// Маневрирующий: держит орбиту и НЕ атакует (подавляем цикл Walker телепортом дистанции).
		// Прототип: мягкое удержание орбиты через перемещение точки внимания —
		// Walker всё равно не ударит вне 200 см (лог «вне досягаемости»).
		const FVector OrbitPoint = Player->GetActorLocation() + (Member->GetActorLocation() - Player->GetActorLocation()).GetSafeNormal2D() * OrbitRadiusCm;
		if (FVector::Dist2D(Member->GetActorLocation(), OrbitPoint) > 100.0f && Dist2D < OrbitRadiusCm - 120.0f)
		{
			// Отходить от игрока к орбите, если подошёл слишком близко (не атакующий).
			Member->SetActorLocation(FMath::VInterpTo(Member->GetActorLocation(), OrbitPoint, CrowdTickSeconds, 1.0f), false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
}
