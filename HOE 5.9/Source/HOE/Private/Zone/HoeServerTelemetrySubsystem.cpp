#include "Zone/HoeServerTelemetrySubsystem.h"
#include "Zone/HoeBotSwarm.h"
#include "Security/HoeAntiCheatSubsystem.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/NetConnection.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeShard, Log, All);

namespace HoeShardTelemetry
{
	constexpr double WindowSeconds = 5.0;
	constexpr double ReportEverySeconds = 30.0;
	constexpr int32 MaxSamples = 2880;         // 4 часа при окне 5 с (лестница шард-теста G4, Спринт 31)
	constexpr int32 HistogramBuckets = 1001;   // 0..999 мс + «>= 1000 мс»
	constexpr float HitchBudgetMultiplier = 2.0f;

	static TAutoConsoleVariable<int32> CVarTargetTickHz(
		TEXT("hoe.Telemetry.TargetTickHz"),
		30,
		TEXT("Целевой тикрейт сервера для бюджета кадра телеметрии (Гц). Переопределяется -HoeTickHz=N."),
		ECVF_Default);

	static float PercentileOfSorted(const TArray<float>& Sorted, float Percentile)
	{
		if (Sorted.Num() == 0)
		{
			return 0.0f;
		}
		const int32 Index = FMath::Clamp(FMath::CeilToInt(Percentile * Sorted.Num()) - 1, 0, Sorted.Num() - 1);
		return Sorted[Index];
	}

	static bool SaveJson(const TSharedRef<FJsonObject>& Root, const FString& Path)
	{
		FString Output;
		TSharedRef<TJsonWriter<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TPrettyJsonPrintPolicy<TCHAR>>::Create(&Output);
		if (!FJsonSerializer::Serialize(Root, Writer))
		{
			return false;
		}
		return FFileHelper::SaveStringToFile(Output, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	/** Авторитарный игровой мир (server/standalone) для консольных команд. */
	static UWorld* FindAuthorityGameWorld()
	{
		if (!GEngine)
		{
			return nullptr;
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			if (Ctx.WorldType != EWorldType::PIE && Ctx.WorldType != EWorldType::Game)
			{
				continue;
			}
			UWorld* World = Ctx.World();  // метод, не поле
			if (World && World->GetNetMode() != NM_Client)
			{
				return World;
			}
		}
		return nullptr;
	}

	static void ConsoleReport()
	{
		if (!GEngine)
		{
			return;
		}
		int32 Written = 0;
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			UWorld* World = Ctx.World();
			if (!World || !World->IsGameWorld())
			{
				continue;
			}
			if (UHoeServerTelemetrySubsystem* Telemetry = World->GetSubsystem<UHoeServerTelemetrySubsystem>())
			{
				Telemetry->WriteReport(TEXT("console"));
				++Written;
			}
		}
		UE_LOG(LogHoeShard, Display, TEXT("[HOE SHARD] hoe.Shard.Report: отчётов записано %d (Saved/ShardTelemetry/)"), Written);
	}

	static void ConsoleSpawnBots(const TArray<FString>& Args)
	{
		const int32 Count = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 100;
		UWorld* World = FindAuthorityGameWorld();
		UHoeServerTelemetrySubsystem* Telemetry = World ? World->GetSubsystem<UHoeServerTelemetrySubsystem>() : nullptr;
		if (!Telemetry)
		{
			UE_LOG(LogHoeShard, Warning, TEXT("[HOE SHARD] hoe.Shard.SpawnBots: нет серверного игрового мира (запустите PIE/сервер)"));
			return;
		}
		Telemetry->SpawnServerBots(Count);
	}

	static FAutoConsoleCommand CCmdShardReport(
		TEXT("hoe.Shard.Report"),
		TEXT("Записать отчёт телеметрии зоны в Saved/ShardTelemetry/ немедленно."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleReport));

	static FAutoConsoleCommand CCmdShardSpawnBots(
		TEXT("hoe.Shard.SpawnBots"),
		TEXT("Серверный рой ботов для шард-теста: hoe.Shard.SpawnBots <N> (по умолчанию 100, потолок StressMaxBots)."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&ConsoleSpawnBots));
}

bool UHoeServerTelemetrySubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	if (!World)
	{
		return false;
	}
	return World->WorldType == EWorldType::Game
		|| World->WorldType == EWorldType::PIE;
}

TStatId UHoeServerTelemetrySubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UHoeServerTelemetrySubsystem, STATGROUP_Tickables);
}

float UHoeServerTelemetrySubsystem::GetFrameBudgetMs() const
{
	return 1000.0f / static_cast<float>(FMath::Max(TargetTickHz, 1));
}

FString UHoeServerTelemetrySubsystem::GetTelemetryDir() const
{
	const FString Dir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("ShardTelemetry"));
	IFileManager::Get().MakeDirectory(*Dir, true);
	return Dir;
}

void UHoeServerTelemetrySubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	switch (InWorld.GetNetMode())
	{
	case NM_DedicatedServer: Role = TEXT("dedicated"); break;
	case NM_ListenServer:    Role = TEXT("listen"); break;
	case NM_Client:          Role = TEXT("client"); break;
	default:                 Role = TEXT("standalone"); break;
	}

	TargetTickHz = HoeShardTelemetry::CVarTargetTickHz.GetValueOnGameThread();
	int32 CmdTickHz = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("HoeTickHz="), CmdTickHz) && CmdTickHz > 0)
	{
		TargetTickHz = CmdTickHz;
	}
	TargetTickHz = FMath::Clamp(TargetTickHz, 1, 240);

	if (!FParse::Value(FCommandLine::Get(), TEXT("HoeTelemetryTag="), Tag) || Tag.IsEmpty())
	{
		Tag = Role;
	}

	MapName = InWorld.GetMapName();
	Port = InWorld.URL.Port;
	StartedUtc = FDateTime::UtcNow().ToIso8601();
	SessionId = FString::Printf(TEXT("%s_%s_%s"),
		*FDateTime::UtcNow().ToString(TEXT("%Y%m%d_%H%M%S")),
		*Tag,
		*FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8));

	FrameHistogram.Init(0, HoeShardTelemetry::HistogramBuckets);
	WindowFrameMs.Reset();
	Samples.Reset();
	TotalFrames = 0;
	TotalHitches = 0;
	WorstFrameMs = 0.0f;
	PeakConnections = 0;
	PeakOutKBps = 0.0;
	PeakMemoryMB = 0.0;

	SessionStartReal = FPlatformTime::Seconds();
	LastFrameReal = 0.0;
	WindowStartReal = SessionStartReal;
	LastReportReal = SessionStartReal;
	bStarted = true;

	WriteSessionMarker(false);
	UE_LOG(LogHoeShard, Display, TEXT("[HOE SHARD] Телеметрия зоны: сессия %s, роль %s, порт %d, карта %s, бюджет кадра %.1f мс (%d Гц)"),
		*SessionId, *Role, Port, *MapName, GetFrameBudgetMs(), TargetTickHz);

	// Фиксированная длительность шард-теста: штатный выход (маркер clean_exit=true). В PIE не действует.
	ExitAfterSec = 0.0;
	bExitRequested = false;
	float CmdExitAfterMin = 0.0f;
	if (InWorld.WorldType == EWorldType::Game && FParse::Value(FCommandLine::Get(), TEXT("HoeExitAfterMin="), CmdExitAfterMin) && CmdExitAfterMin > 0.0f)
	{
		// Отсчёт от первого игрового мира процесса: handoff грузит карту заново и не должен продлевать жизнь клиента.
		static const double FirstGameWorldReal = SessionStartReal;
		ExitAfterSec = FMath::Max(1.0, static_cast<double>(CmdExitAfterMin) * 60.0 - (SessionStartReal - FirstGameWorldReal));
		UE_LOG(LogHoeShard, Display, TEXT("[HOE SHARD] Штатный выход через %.1f мин (-HoeExitAfterMin)"), ExitAfterSec / 60.0);
	}

	int32 CmdBots = 0;
	if (InWorld.GetNetMode() != NM_Client && FParse::Value(FCommandLine::Get(), TEXT("HoeBots="), CmdBots) && CmdBots > 0)
	{
		SpawnServerBots(CmdBots);
	}
}

void UHoeServerTelemetrySubsystem::Tick(float DeltaTime)
{
	if (!bStarted)
	{
		return;
	}

	const double NowReal = FPlatformTime::Seconds();
	if (LastFrameReal > 0.0)
	{
		const float FrameMs = static_cast<float>((NowReal - LastFrameReal) * 1000.0);
		WindowFrameMs.Add(FrameMs);
		++TotalFrames;
		WorstFrameMs = FMath::Max(WorstFrameMs, FrameMs);
		const int32 Bucket = FMath::Clamp(FMath::FloorToInt(FrameMs), 0, HoeShardTelemetry::HistogramBuckets - 1);
		++FrameHistogram[Bucket];
		if (FrameMs > GetFrameBudgetMs() * HoeShardTelemetry::HitchBudgetMultiplier)
		{
			++TotalHitches;
		}
	}
	LastFrameReal = NowReal;

	if (NowReal - WindowStartReal >= HoeShardTelemetry::WindowSeconds)
	{
		CloseWindow(NowReal);
	}
	if (NowReal - LastReportReal >= HoeShardTelemetry::ReportEverySeconds)
	{
		WriteReport(TEXT("periodic"));
	}
	if (ExitAfterSec > 0.0 && !bExitRequested && NowReal - SessionStartReal >= ExitAfterSec)
	{
		bExitRequested = true;
		UE_LOG(LogHoeShard, Display, TEXT("[HOE SHARD] Время шард-теста истекло — штатный выход процесса"));
		WriteReport(TEXT("exit_after"));
		FPlatformMisc::RequestExit(false);
	}
}

void UHoeServerTelemetrySubsystem::CloseWindow(double NowReal)
{
	FHoeTelemetrySample Sample;
	Sample.TimeSec = NowReal - SessionStartReal;
	Sample.Frames = WindowFrameMs.Num();
	const double WindowSec = FMath::Max(NowReal - WindowStartReal, KINDA_SMALL_NUMBER);
	Sample.AchievedHz = static_cast<float>(Sample.Frames / WindowSec);

	TArray<float> Sorted = WindowFrameMs;
	Sorted.Sort();
	Sample.FrameP50Ms = HoeShardTelemetry::PercentileOfSorted(Sorted, 0.50f);
	Sample.FrameP95Ms = HoeShardTelemetry::PercentileOfSorted(Sorted, 0.95f);
	Sample.FrameP99Ms = HoeShardTelemetry::PercentileOfSorted(Sorted, 0.99f);
	Sample.FrameMaxMs = Sorted.Num() > 0 ? Sorted.Last() : 0.0f;
	const float HitchMs = GetFrameBudgetMs() * HoeShardTelemetry::HitchBudgetMultiplier;
	for (const float FrameMs : WindowFrameMs)
	{
		if (FrameMs > HitchMs)
		{
			++Sample.Hitches;
		}
	}

	if (UWorld* World = GetWorld())
	{
		if (UNetDriver* NetDriver = World->GetNetDriver())
		{
			Sample.Connections = NetDriver->ClientConnections.Num();
			for (UNetConnection* Connection : NetDriver->ClientConnections)
			{
				if (Connection)
				{
					Sample.Channels += Connection->OpenChannels.Num();
				}
			}
			Sample.InKBps = static_cast<double>(NetDriver->InBytesPerSecond) / 1024.0;
			Sample.OutKBps = static_cast<double>(NetDriver->OutBytesPerSecond) / 1024.0;
		}
	}

	const FPlatformMemoryStats MemStats = FPlatformMemory::GetStats();
	Sample.UsedMemoryMB = static_cast<double>(MemStats.UsedPhysical) / (1024.0 * 1024.0);

	PeakConnections = FMath::Max(PeakConnections, Sample.Connections);
	PeakOutKBps = FMath::Max(PeakOutKBps, Sample.OutKBps);
	PeakMemoryMB = FMath::Max(PeakMemoryMB, Sample.UsedMemoryMB);

	if (Samples.Num() >= HoeShardTelemetry::MaxSamples)
	{
		Samples.RemoveAt(0);
	}
	Samples.Add(Sample);

	UE_LOG(LogHoeShard, Log, TEXT("[HOE SHARD] %s: %.1f Гц, кадр p95 %.1f / max %.1f мс (бюджет %.1f), хитчей %d, клиентов %d, каналов %d, out %.1f КБ/с, память %.0f МБ"),
		*Tag, Sample.AchievedHz, Sample.FrameP95Ms, Sample.FrameMaxMs, GetFrameBudgetMs(), Sample.Hitches,
		Sample.Connections, Sample.Channels, Sample.OutKBps, Sample.UsedMemoryMB);

	WindowFrameMs.Reset();
	WindowStartReal = NowReal;
}

float UHoeServerTelemetrySubsystem::HistogramPercentileMs(float Percentile) const
{
	if (TotalFrames <= 0 || FrameHistogram.Num() == 0)
	{
		return 0.0f;
	}
	const int64 Target = FMath::Max<int64>(1, static_cast<int64>(FMath::CeilToDouble(Percentile * static_cast<double>(TotalFrames))));
	int64 Running = 0;
	for (int32 Bucket = 0; Bucket < FrameHistogram.Num(); ++Bucket)
	{
		Running += FrameHistogram[Bucket];
		if (Running >= Target)
		{
			return static_cast<float>(Bucket + 1);  // верхняя граница корзины 1 мс
		}
	}
	return static_cast<float>(FrameHistogram.Num());
}

void UHoeServerTelemetrySubsystem::WriteReport(const TCHAR* Reason)
{
	if (!bStarted)
	{
		return;
	}
	const double NowReal = FPlatformTime::Seconds();
	LastReportReal = NowReal;
	const double ElapsedSec = FMath::Max(NowReal - SessionStartReal, KINDA_SMALL_NUMBER);

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("format"), TEXT("hoe-shard-telemetry/1"));
	Root->SetStringField(TEXT("session_id"), SessionId);
	Root->SetStringField(TEXT("tag"), Tag);
	Root->SetStringField(TEXT("role"), Role);
	Root->SetStringField(TEXT("map"), MapName);
	Root->SetNumberField(TEXT("port"), Port);
	Root->SetStringField(TEXT("started_utc"), StartedUtc);
	Root->SetStringField(TEXT("written_utc"), FDateTime::UtcNow().ToIso8601());
	Root->SetStringField(TEXT("reason"), Reason);
	Root->SetNumberField(TEXT("target_tick_hz"), TargetTickHz);
	Root->SetNumberField(TEXT("frame_budget_ms"), GetFrameBudgetMs());
	Root->SetNumberField(TEXT("bots_requested"), BotsRequested);

	TSharedRef<FJsonObject> Summary = MakeShared<FJsonObject>();
	Summary->SetNumberField(TEXT("duration_min"), ElapsedSec / 60.0);
	Summary->SetNumberField(TEXT("total_frames"), static_cast<double>(TotalFrames));
	Summary->SetNumberField(TEXT("achieved_hz"), static_cast<double>(TotalFrames) / ElapsedSec);
	Summary->SetNumberField(TEXT("frame_p50_ms"), HistogramPercentileMs(0.50f));
	Summary->SetNumberField(TEXT("frame_p95_ms"), HistogramPercentileMs(0.95f));
	Summary->SetNumberField(TEXT("frame_p99_ms"), HistogramPercentileMs(0.99f));
	Summary->SetNumberField(TEXT("worst_frame_ms"), WorstFrameMs);
	Summary->SetNumberField(TEXT("hitches"), static_cast<double>(TotalHitches));
	Summary->SetNumberField(TEXT("hitch_pct"), TotalFrames > 0 ? 100.0 * static_cast<double>(TotalHitches) / static_cast<double>(TotalFrames) : 0.0);
	Summary->SetNumberField(TEXT("peak_connections"), PeakConnections);
	Summary->SetNumberField(TEXT("peak_out_kbps"), PeakOutKBps);
	Summary->SetNumberField(TEXT("peak_memory_mb"), PeakMemoryMB);
	Root->SetObjectField(TEXT("summary"), Summary);

	// Спринт 29 / F4.4: аномалии анти-чита контура 1 рядом с перф-сводкой (docs/16 §5).
	TSharedRef<FJsonObject> AntiCheat = MakeShared<FJsonObject>();
	// Без Get(): при закрытии мира порядок Deinitialize подсистем не задан — счётчики сессии нужны и после неё.
	const UHoeAntiCheatSubsystem* AC = GetWorld() ? GetWorld()->GetSubsystem<UHoeAntiCheatSubsystem>() : nullptr;
	if (AC && AC->HasSession())
	{
		AC->FillReport(*AntiCheat);
	}
	else
	{
		AntiCheat->SetBoolField(TEXT("active"), false);
	}
	Root->SetObjectField(TEXT("anticheat"), AntiCheat);

	TArray<TSharedPtr<FJsonValue>> SampleValues;
	SampleValues.Reserve(Samples.Num());
	for (const FHoeTelemetrySample& S : Samples)
	{
		TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
		Obj->SetNumberField(TEXT("t_sec"), S.TimeSec);
		Obj->SetNumberField(TEXT("frames"), S.Frames);
		Obj->SetNumberField(TEXT("hz"), S.AchievedHz);
		Obj->SetNumberField(TEXT("p50_ms"), S.FrameP50Ms);
		Obj->SetNumberField(TEXT("p95_ms"), S.FrameP95Ms);
		Obj->SetNumberField(TEXT("p99_ms"), S.FrameP99Ms);
		Obj->SetNumberField(TEXT("max_ms"), S.FrameMaxMs);
		Obj->SetNumberField(TEXT("hitches"), S.Hitches);
		Obj->SetNumberField(TEXT("connections"), S.Connections);
		Obj->SetNumberField(TEXT("channels"), S.Channels);
		Obj->SetNumberField(TEXT("in_kbps"), S.InKBps);
		Obj->SetNumberField(TEXT("out_kbps"), S.OutKBps);
		Obj->SetNumberField(TEXT("memory_mb"), S.UsedMemoryMB);
		SampleValues.Add(MakeShared<FJsonValueObject>(Obj));
	}
	Root->SetArrayField(TEXT("samples"), SampleValues);

	const FString Path = FPaths::Combine(GetTelemetryDir(), SessionId + TEXT(".json"));
	if (!HoeShardTelemetry::SaveJson(Root, Path))
	{
		UE_LOG(LogHoeShard, Warning, TEXT("[HOE SHARD] Не удалось записать отчёт %s"), *Path);
	}
}

void UHoeServerTelemetrySubsystem::WriteSessionMarker(bool bCleanExit) const
{
	const FString Dir = FPaths::Combine(GetTelemetryDir(), TEXT("sessions"));
	IFileManager::Get().MakeDirectory(*Dir, true);

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("format"), TEXT("hoe-session-marker/1"));
	Root->SetStringField(TEXT("session_id"), SessionId);
	Root->SetStringField(TEXT("tag"), Tag);
	Root->SetStringField(TEXT("role"), Role);
	Root->SetStringField(TEXT("map"), MapName);
	Root->SetStringField(TEXT("started_utc"), StartedUtc);
	Root->SetStringField(TEXT("updated_utc"), FDateTime::UtcNow().ToIso8601());
	Root->SetBoolField(TEXT("clean_exit"), bCleanExit);
	Root->SetNumberField(TEXT("duration_min"), (FPlatformTime::Seconds() - SessionStartReal) / 60.0);

	HoeShardTelemetry::SaveJson(Root, FPaths::Combine(Dir, SessionId + TEXT(".json")));
}

int32 UHoeServerTelemetrySubsystem::SpawnServerBots(int32 Count)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client || Count <= 0)
	{
		return 0;
	}

	// SpawnActorDeferred: размер роя задаётся ДО BeginPlay (иначе рой возьмёт ZoneBotCount) — как в AHoeStressTest.
	const FTransform SwarmTransform(FRotator::ZeroRotator, FVector(0.0f, 0.0f, 100.0f));
	AHoeBotSwarm* Swarm = World->SpawnActorDeferred<AHoeBotSwarm>(
		AHoeBotSwarm::StaticClass(),
		SwarmTransform,
		nullptr,
		nullptr,
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Swarm)
	{
		return 0;
	}
	Swarm->SetSpawnCountOverride(Count);
	Swarm->FinishSpawning(SwarmTransform);

	BotsRequested += Count;
	UE_LOG(LogHoeShard, Display, TEXT("[HOE SHARD] Серверный рой: запрошено %d ботов (всего за сессию %d; потолок StressMaxBots)"), Count, BotsRequested);
	return Count;
}

void UHoeServerTelemetrySubsystem::Deinitialize()
{
	if (bStarted)
	{
		CloseWindow(FPlatformTime::Seconds());
		WriteReport(TEXT("world_end"));
		WriteSessionMarker(true);
		UE_LOG(LogHoeShard, Display, TEXT("[HOE SHARD] Сессия %s закрыта штатно (clean_exit=true)"), *SessionId);
		bStarted = false;
	}
	Super::Deinitialize();
}
