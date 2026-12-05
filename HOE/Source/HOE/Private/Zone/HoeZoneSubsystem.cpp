#include "Zone/HoeZoneSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Zone/HoeZoneBot.h"
#include "Zone/HoeZoneVolume.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/Engine.h"
#include "Engine/NetConnection.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Math/NumericLimits.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeZones, Log, All);

void UHoeZoneSubsystem::RegisterZone(AHoeZoneVolume* Zone)
{
	if (!Zone)
	{
		return;
	}

	Zones.Add(Zone);
	EnsureTimers();
}

void UHoeZoneSubsystem::UnregisterZone(AHoeZoneVolume* Zone)
{
	Zones.RemoveAll([Zone](const TWeakObjectPtr<AHoeZoneVolume>& Entry) { return !Entry.IsValid() || Entry.Get() == Zone; });
}

void UHoeZoneSubsystem::RegisterBot(AHoeZoneBot* Bot)
{
	if (!Bot)
	{
		return;
	}

	Bots.Add(Bot);
	EnsureTimers();
}

void UHoeZoneSubsystem::UnregisterBot(AHoeZoneBot* Bot)
{
	Bots.RemoveAll([Bot](const TWeakObjectPtr<AHoeZoneBot>& Entry) { return !Entry.IsValid() || Entry.Get() == Bot; });
}

void UHoeZoneSubsystem::EnsureTimers()
{
	UWorld* World = GetWorld();
	if (bTimersRunning || !World)
	{
		return;
	}

	bTimersRunning = true;
	World->GetTimerManager().SetTimer(PollTimerHandle, this, &UHoeZoneSubsystem::PollPlayerZones, 0.5f, true);
	World->GetTimerManager().SetTimer(LoadTimerHandle, this, &UHoeZoneSubsystem::LogLoadSnapshot, 5.0f, true);
	UE_LOG(LogHoeZones, Log, TEXT("[HOE] Подсистема зон: таймеры трекинга/нагрузки запущены"));
}

void UHoeZoneSubsystem::PollPlayerZones()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	Zones.RemoveAll([](const TWeakObjectPtr<AHoeZoneVolume>& Entry) { return !Entry.IsValid(); });

	for (int32 i = 0; i < UGameplayStatics::GetNumPlayerControllers(World); ++i)
	{
		const APlayerController* PC = UGameplayStatics::GetPlayerController(World, i);
		const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		if (!Pawn)
		{
			continue;
		}

		// Ближайшая зона по дистанции к центру (внутри радиуса = игрок в зоне).
		FName Found = NAME_None;
		float BestDistSq = TNumericLimits<float>::Max();
		for (const TWeakObjectPtr<AHoeZoneVolume>& Entry : Zones)
		{
			const AHoeZoneVolume* Zone = Entry.Get();
			if (!Zone)
			{
				continue;
			}

			const float DistSq = FVector::DistSquared(Pawn->GetActorLocation(), Zone->GetActorLocation());
			const float RadiusSq = FMath::Square(Zone->GetRadius());
			if (DistSq <= RadiusSq && DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				Found = Zone->GetZoneName();
			}
		}

		FName& Current = PlayerZones.FindOrAdd(i);
		if (Current != Found)
		{
			const FString From = Current == NAME_None ? TEXT("вне зон") : Current.ToString();
			const FString To = Found == NAME_None ? TEXT("вне зон") : Found.ToString();

			UE_LOG(LogHoeZones, Log, TEXT("[HOE] Handoff: игрок %d: %s -> %s (t=%.1f с)"), i, *From, *To, World->GetTimeSeconds());
			AHoeCharacter::NotifyActorToast(Pawn, 152, 2.0f, FColor::Turquoise, FString::Printf(TEXT("Зона: %s"), *To));

			Current = Found;
		}
	}
}

void UHoeZoneSubsystem::LogLoadSnapshot()
{
	// Спринт 9: оценка FPS сервера = кадров за реальную секунду между снапшотами.
	// Игровой таймер течёт со скоростью реального времени, поэтому дельта секунд не
	// информативна (первая версия всегда давала ~1 FPS) — считаем кадры.
	// GetFrameCount возвращает GFrameCounter (верифицировано в 5.8 доках); прямой
	// include Misc/CoreGlobals.h в 5.8 НЕ существует (C1083) — только через Kismet.
	// Граница: в PIE это FPS всего процесса (миры тикают в одном цикле); точный сервер —
	// Run Under One Process OFF / отдельный -server процесс (QUICKSTART_IRIS).
	const double NowReal = FPlatformTime::Seconds();
	const uint64 NowFrame = static_cast<uint64>(FMath::Max(UKismetSystemLibrary::GetFrameCount(), 0));
	if (LastSnapshotRealTime > 0.0 && LastSnapshotFrame > 0)
	{
		const double SnapshotDelta = NowReal - LastSnapshotRealTime;
		const uint64 FrameDelta = NowFrame - LastSnapshotFrame;
		if (SnapshotDelta > KINDA_SMALL_NUMBER && FrameDelta > 0)
		{
			UE_LOG(LogHoeZones, Log, TEXT("[HOE] Сервер: ~%.0f FPS (кадров %llu за %.1f с; в PIE это FPS процесса — точный сервер: Run Under One Process OFF)"),
				static_cast<double>(FrameDelta) / SnapshotDelta, FrameDelta, SnapshotDelta);
		}
	}
	LastSnapshotRealTime = NowReal;
	LastSnapshotFrame = NowFrame;

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	Bots.RemoveAll([](const TWeakObjectPtr<AHoeZoneBot>& Entry) { return !Entry.IsValid(); });
	Zones.RemoveAll([](const TWeakObjectPtr<AHoeZoneVolume>& Entry) { return !Entry.IsValid(); });

	const int32 MaxWarn = UHoeCombatSettings::Get().MaxActorsPerZoneWarn;

	for (const TWeakObjectPtr<AHoeZoneVolume>& ZoneEntry : Zones)
	{
		const AHoeZoneVolume* Zone = ZoneEntry.Get();
		if (!Zone)
		{
			continue;
		}

		int32 BotCount = 0;
		for (const TWeakObjectPtr<AHoeZoneBot>& BotEntry : Bots)
		{
			const AHoeZoneBot* Bot = BotEntry.Get();
			if (Bot && FVector::DistSquared(Bot->GetActorLocation(), Zone->GetActorLocation()) <= FMath::Square(Zone->GetRadius()))
			{
				++BotCount;
			}
		}

		// Дедуп спама (профиль #5): предупреждение — при входе зоны в превышение
		// (edge-trigger), а не каждый снапшот; при возврате в бюджет — строка Log.
		const bool bIsOverBudget = BotCount > MaxWarn;
		const bool bWasOverBudget = LastBudgetWarnCount.FindRef(Zone->GetZoneName()) > MaxWarn;
		LastBudgetWarnCount.Add(Zone->GetZoneName(), BotCount);

		if (bIsOverBudget && !bWasOverBudget)
		{
			UE_LOG(LogHoeZones, Warning, TEXT("[HOE] Зона %s: ботов %d > бюджета %d (docs/06 §6)"), *Zone->GetZoneName().ToString(), BotCount, MaxWarn);
		}
		else if (!bIsOverBudget && bWasOverBudget)
		{
			UE_LOG(LogHoeZones, Log, TEXT("[HOE] Зона %s: ботов %d — снова в бюджете %d"), *Zone->GetZoneName().ToString(), BotCount, MaxWarn);
		}
	}

	UE_LOG(LogHoeZones, Log, TEXT("[HOE] Снапшот: зон %d, ботов %d, игроков %d"), Zones.Num(), Bots.Num(), UGameplayStatics::GetNumPlayerControllers(World));

	// Спринт 9: программный счётчик каналов (метрика Iris-сравнения, QUICKSTART_IRIS).
	if (UNetDriver* NetDriver = World->GetNetDriver())
	{
		const int32 ConnectionCount = NetDriver->ClientConnections.Num();
		if (ConnectionCount > 0)
		{
			int32 TotalChannels = 0;
			for (UNetConnection* Connection : NetDriver->ClientConnections)
			{
				if (Connection)
				{
					TotalChannels += Connection->OpenChannels.Num();
				}
			}
			UE_LOG(LogHoeZones, Log, TEXT("[HOE] Сеть: подключений %d, каналов всего %d (в среднем %d на клиента)"),
				ConnectionCount, TotalChannels, TotalChannels / ConnectionCount);
		}
	}
}
