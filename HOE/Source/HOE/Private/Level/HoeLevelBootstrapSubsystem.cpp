#include "Level/HoeLevelBootstrapSubsystem.h"
#include "HoeHarbour.h"

#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/EngineTypes.h"
#include "Kismet/GameplayStatics.h"
#include "CollisionQueryParams.h"

#include "Train/HoeStationHub.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "World/HoeBiomeManager.h"
#include "Weather/HoeWeatherDirector.h"
#include "Campaign/HoeCampaignChronicleBoard.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Interaction/HoeCraftingBench.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Interaction/HoeSteamBarrel.h"
#include "Interaction/HoeSteamVent.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Enemy/HoeShieldbearerEnemy.h"
#include "Interaction/HoeSynodShrine.h"
#include "PvP/HoeSeamRiftZone.h"
#include "PvP/HoeSupplyCaravan.h"

// Авто-развёртывание прототипа уровня при старте игрового мира (0=выкл, 1=вкл).
static TAutoConsoleVariable<int32> CVarAutoBuildBorPassazh(
	TEXT("hoe.AutoBuildBorPassazh"),
	0,
	TEXT("Авто-развёртывание прототипа уровня «Бор-Пассаж» на BeginPlay игрового мира (0=выкл, 1=вкл)."),
	ECVF_Default);

void UHoeLevelBootstrapSubsystem::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (!World.IsGameWorld())
	{
		return;
	}
	if (World.GetNetMode() == NM_Client)
	{
		return;
	}
	// Boats work on maps with no authored port, too.
	if (World.GetNetMode()==NM_Standalone && !UGameplayStatics::GetActorOfClass(&World,AHoeHarbour::StaticClass()))
	{
		World.SpawnActor<AHoeHarbour>();
	}
	if (CVarAutoBuildBorPassazh.GetValueOnGameThread() > 0)
	{
		BuildBorPassazhLevel(&World, FTransform::Identity);
		return;
	}
	// Готовая карта (BorPassazh.umap или Province_*): актёры уже расставлены,
	// поднимаем только директоров мира (экономика/биомы/погода/кампания), которых нет в .umap.
	if (IsAuthoredMap(&World))
	{
		EnsureWorldDirectors(&World);
		UE_LOG(LogTemp, Display, TEXT("[HOE] Карта %s: директоры мира подняты."), *World.GetMapName());
	}
}

bool UHoeLevelBootstrapSubsystem::IsAuthoredMap(const UWorld* World)
{
	// В PIE имя с префиксом: "UEDPIE_0_BorPassazh".
	const FString Name = World ? World->GetMapName() : FString();
	return Name.Contains(TEXT("BorPassazh")) || Name.Contains(TEXT("Province_"));
}

void UHoeLevelBootstrapSubsystem::EnsureWorldDirectors(UWorld* World)
{
	if (!World || World->GetNetMode() == NM_Client)
	{
		return;
	}
	AHoeRegionEconomyManager::GetOrSpawn(World);
	AHoeBiomeManager::GetOrSpawn(World);
	if (!UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass()))
	{
		FActorSpawnParameters DirParams;
		DirParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		DirParams.ObjectFlags |= RF_Transient;
		World->SpawnActor<AHoeWeatherDirector>(FVector::ZeroVector, FRotator::ZeroRotator, DirParams);
	}
	UHoeSeasonSubsystem::EnsureSeasonDirectors(World);
}

void UHoeLevelBootstrapSubsystem::SpawnGroundedAt(UWorld* World, TSubclassOf<AActor> Class, const FVector& DesiredXY, const FRotator& Rot, float HeightOffsetCm, const FVector& Scale)
{
	if (!World || !Class)
	{
		return;
	}
	FVector Pos = DesiredXY;
	FHitResult GroundHit;
	FCollisionQueryParams QueryParams(TEXT("HoeLevelBootstrapGround"), false, nullptr);
	if (World->LineTraceSingleByChannel(
		GroundHit,
		Pos + FVector(0.0f, 0.0f, 350.0f),
		Pos - FVector(0.0f, 0.0f, 1200.0f),
		ECC_WorldStatic,
		QueryParams))
	{
		Pos.Z = GroundHit.ImpactPoint.Z + HeightOffsetCm;
	}
	else
	{
		Pos.Z += HeightOffsetCm;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AActor* Spawned = World->SpawnActor<AActor>(Class, Pos, Rot, Params);
	if (Spawned && !Scale.Equals(FVector::OneVector))
	{
		Spawned->SetActorScale3D(Scale);
	}
}

void UHoeLevelBootstrapSubsystem::BuildBorPassazhLevel(UWorld* World, const FTransform& InOrigin)
{
	if (!World)
	{
		return;
	}
	if (World->GetNetMode() == NM_Client)
	{
		return;
	}

	const FVector Origin = InOrigin.GetLocation();
	const FVector Forward = InOrigin.GetRotation().GetForwardVector().GetSafeNormal2D();
	const FVector Right = InOrigin.GetRotation().GetRightVector().GetSafeNormal2D();
	const FRotator FacePlayer = (-Forward).Rotation();

	// 1) Директоры мира: экономика региона, 9 биомов, погода, кампания Сезона 1.
	EnsureWorldDirectors(World);

	// 2) Станция «Бор-Пассаж» + «Вечный Состав» (4 вагона, купе VWS) + перрон 36 м + 3 вехи кольца.
	if (!UGameplayStatics::GetActorOfClass(World, AHoeStationHub::StaticClass()))
	{
		// X = 800: выставлено вручную на BorPassazh.umap (docs/borpassazh_layout.json, 2026-12-06).
		FVector StationPos = Origin + Forward * 800.0f - Right * 700.0f;
		FHitResult GroundHit;
		FCollisionQueryParams QueryParams(TEXT("HoeLevelBootstrapStation"), false, nullptr);
		if (World->LineTraceSingleByChannel(
			GroundHit,
			StationPos + FVector(0.0f, 0.0f, 300.0f),
			StationPos - FVector(0.0f, 0.0f, 1200.0f),
			ECC_WorldStatic,
			QueryParams))
		{
			StationPos.Z = GroundHit.ImpactPoint.Z;
		}
		// Поворот -90° от «входа»: перрон и 3 вагона панорамно перед лицом, петля рельс уходит вперёд.
		const FRotator StationRot(0.0f, Forward.Rotation().Yaw - 90.0f, 0.0f);
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Params.ObjectFlags |= RF_Transient;
		World->SpawnActor<AHoeStationHub>(StationPos, StationRot, Params);
	}

	// 3) Пристанционная ремесленная площадка (слева), боевой дозор (справа), ветки S1, караван, «Шов».
	UHoeSeasonSubsystem::EnsureSeasonDirectors(World);
	SpawnGroundedAt(World, AHoeCraftingBench::StaticClass(), Origin - Right * 380.0f + Forward * 120.0f, FacePlayer, 0.0f);
	SpawnGroundedAt(World, AHoeResourceNode::StaticClass(), Origin - Right * 560.0f + Forward * 40.0f, FacePlayer, 30.0f);
	SpawnGroundedAt(World, AHoeResourceNode::StaticClass(), Origin - Right * 560.0f + Forward * 210.0f, FacePlayer, 30.0f);
	SpawnGroundedAt(World, AHoeResourceNodeVein::StaticClass(), Origin - Right * 720.0f + Forward * 40.0f, FacePlayer, 30.0f);
	SpawnGroundedAt(World, AHoeResourceNodeVein::StaticClass(), Origin - Right * 720.0f + Forward * 210.0f, FacePlayer, 30.0f);

	SpawnGroundedAt(World, AHoeSteamBarrel::StaticClass(), Origin + Right * 560.0f + Forward * 180.0f, FacePlayer, 45.0f);
	SpawnGroundedAt(World, AHoeSteamVent::StaticClass(), Origin + Right * 740.0f + Forward * 80.0f, FacePlayer, 0.0f, FVector(0.6f, 0.6f, 0.4f));
	SpawnGroundedAt(World, AHoeWalkerEnemy::StaticClass(), Origin + Right * 2620.0f + Forward * 3100.0f, FacePlayer, 92.0f);
	SpawnGroundedAt(World, AHoeShieldbearerEnemy::StaticClass(), Origin + Right * 2595.0f + Forward * 3350.0f, FacePlayer, 92.0f);

	SpawnGroundedAt(World, AHoeSynodShrine::StaticClass(), Origin - Right * 380.0f - Forward * 220.0f, FacePlayer, 0.0f);
	SpawnGroundedAt(World, AHoeCampaignChronicleBoard::StaticClass(), Origin - Right * 220.0f + Forward * 220.0f, FacePlayer, 65.0f);
	SpawnGroundedAt(World, AHoeSupplyCaravan::StaticClass(), Origin + Right * 1500.0f + Forward * 260.0f, Right.Rotation(), 0.0f);
	SpawnGroundedAt(World, AHoeSeamRiftZone::StaticClass(), Origin + Forward * 2800.0f + Right * 900.0f, FRotator::ZeroRotator, 0.0f);

	UE_LOG(LogTemp, Display, TEXT("[БОР-ПАССАЖ] Прототип уровня развёрнут: станция + Состав (4 вагона, купе VWS) + Летописец S1 | Слева: Верстак+Молельня | Справа: Караван | Вдали: «Шов»."));
}

void UHoeLevelBootstrapSubsystem::BuildBorPassazhLevelInCurrentWorld()
{
	UWorld* World = nullptr;
	if (GEngine)
	{
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType != EWorldType::PIE && Ctx.WorldType != EWorldType::Game)
			{
				continue;
			}
			// FWorldContext::World() — метод (не поле); мир может быть ещё не создан.
			UWorld* CtxWorld = Ctx.World();
			if (!CtxWorld || CtxWorld->GetNetMode() == NM_Client)
			{
				// Спавн авторитарен: в PIE с несколькими клиентами берём серверный/standalone мир.
				continue;
			}
			World = CtxWorld;
			break;
		}
	}
	if (!World)
	{
		UE_LOG(LogTemp, Warning, TEXT("[БОР-ПАССАЖ] Игровой мир не найден — запустите PIE/Game перед вызовом hoe.BuildBorPassazhLevel."));
		return;
	}
	BuildBorPassazhLevel(World, FTransform::Identity);
}

// Консольная команда: разово разворачивает прототип уровня в текущем игровом мире.
static FAutoConsoleCommand CCmdBuildBorPassazh(
	TEXT("hoe.BuildBorPassazhLevel"),
	TEXT("Развернуть процедурный прототип уровня «Бор-Пассаж» в текущем игровом мире."),
	FConsoleCommandDelegate::CreateStatic(&UHoeLevelBootstrapSubsystem::BuildBorPassazhLevelInCurrentWorld));
