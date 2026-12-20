#include "Security/HoeAntiCheatSubsystem.h"
#include "Security/HoeAntiCheatSettings.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/PrimitiveComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeAntiCheat, Log, All);

namespace HoeAntiCheat
{
	constexpr int32 KindCount = HoeAcKindCount;
	constexpr double SummaryEverySeconds = 60.0;
	constexpr double SyntheticWindowSeconds = 8.0;

	/** Debug-RPC плейтеста по умолчанию: разрешены в Development/DebugGame, запрещены в Shipping. */
	static bool DebugRpcsDefault()
	{
#if UE_BUILD_SHIPPING
		return false;
#else
		return true;
#endif
	}

	static bool IsHardKind(EHoeAcKind Kind)
	{
		switch (Kind)
		{
		case EHoeAcKind::Speed:
		case EHoeAcKind::Teleport:
		case EHoeAcKind::Fly:
		case EHoeAcKind::HarvestRange:
		case EHoeAcKind::InteractRange:
		case EHoeAcKind::AimOrigin:
			return true;
		default:
			return false;
		}
	}

	static FString PawnName(const APawn* Pawn)
	{
		if (!Pawn)
		{
			return TEXT("?");
		}
		if (const APlayerState* PS = Pawn->GetPlayerState())
		{
			const FString Name = PS->GetPlayerName();
			if (!Name.IsEmpty())
			{
				return Name;
			}
		}
		return Pawn->GetName();
	}

	static FString SerializeLine(const TSharedRef<FJsonObject>& Line)
	{
		FString Out;
		TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
		FJsonSerializer::Serialize(Line, Writer);
		return Out;
	}

	static void ScreenNote(const FColor Color, const FString& Text)
	{
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 6.0f, Color, Text);
		}
	}

	/** Мир-авторитет с активной подсистемой (для консоли без контекста). */
	static UHoeAntiCheatSubsystem* FindActiveSubsystem()
	{
		if (!GEngine)
		{
			return nullptr;
		}
		for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
		{
			UWorld* World = Ctx.World();
			if (!World)
			{
				continue;
			}
			if (UHoeAntiCheatSubsystem* AC = UHoeAntiCheatSubsystem::Get(World))
			{
				return AC;
			}
		}
		return nullptr;
	}

	static void ConsoleStatus()
	{
		UHoeAntiCheatSubsystem* AC = FindActiveSubsystem();
		if (!AC)
		{
			UE_LOG(LogHoeAntiCheat, Display, TEXT("[HOE AC] Контур 1 не активен (клиент, нет мира-авторитета или bEnabled=False)"));
			ScreenNote(FColor::Silver, TEXT("[HOE AC] Контур 1 не активен в этом мире"));
			return;
		}
		const FString Report = AC->BuildStatusReport();
		TArray<FString> Lines;
		Report.ParseIntoArrayLines(Lines);
		for (const FString& Line : Lines)
		{
			UE_LOG(LogHoeAntiCheat, Display, TEXT("%s"), *Line);
		}
		ScreenNote(FColor::Cyan, Lines.Num() > 0 ? Lines[0] : Report);
	}

	static void ConsoleReport()
	{
		if (UHoeAntiCheatSubsystem* AC = FindActiveSubsystem())
		{
			AC->WriteSummaryLine(TEXT("console"));
			ScreenNote(FColor::Cyan, TEXT("[HOE AC] Сводка записана в Saved/AntiCheat"));
		}
	}

	static void ConsoleCheat(const TArray<FString>& Args)
	{
#if UE_BUILD_SHIPPING
		UE_LOG(LogHoeAntiCheat, Warning, TEXT("[HOE AC] hoe.AC.Cheat недоступен в Shipping"));
#else
		UHoeAntiCheatSubsystem* AC = FindActiveSubsystem();
		if (!AC)
		{
			UE_LOG(LogHoeAntiCheat, Warning, TEXT("[HOE AC] hoe.AC.Cheat: нет активного мира-авторитета"));
			return;
		}
		const FString Which = Args.Num() > 0 ? Args[0].ToLower() : FString(TEXT("all"));
		const FString Result = AC->RunSyntheticCheat(Which);
		UE_LOG(LogHoeAntiCheat, Display, TEXT("%s"), *Result);
		ScreenNote(FColor::Orange, Result);
#endif
	}

	static FAutoConsoleCommand CCmdAcStatus(
		TEXT("hoe.AC.Status"),
		TEXT("Анти-чит контур 1: флаги, игроки, счётчики аномалий по типам, коррекции и отказы."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleStatus));

	static FAutoConsoleCommand CCmdAcReport(
		TEXT("hoe.AC.Report"),
		TEXT("Записать сводную строку анти-чита в Saved/AntiCheat/<session>.jsonl немедленно."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleReport));

	static FAutoConsoleCommand CCmdAcCheat(
		TEXT("hoe.AC.Cheat"),
		TEXT("Синтетический чит для проверки детекторов (сервер, не Shipping): hoe.AC.Cheat <speed|teleport|harvest|rpc|aim|all>."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&ConsoleCheat));
}

// ------------------------------------------------------------------ жизненный цикл

bool UHoeAntiCheatSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	if (!World)
	{
		return false;
	}
	return World->WorldType == EWorldType::Game
		|| World->WorldType == EWorldType::PIE;
}

void UHoeAntiCheatSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	if (!S.bEnabled || InWorld.GetNetMode() == NM_Client)
	{
		bActive = false;
		return;
	}

	switch (InWorld.GetNetMode())
	{
	case NM_DedicatedServer: Role = TEXT("dedicated"); break;
	case NM_ListenServer:    Role = TEXT("listen"); break;
	default:                 Role = TEXT("standalone"); break;
	}

	MapName = InWorld.GetMapName();
	StartedUtc = FDateTime::UtcNow().ToIso8601();
	SessionId = FString::Printf(TEXT("%s_%s_%s"),
		*FDateTime::UtcNow().ToString(TEXT("%Y%m%d_%H%M%S")),
		*Role,
		*FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8));

	const FString Dir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("AntiCheat"));
	IFileManager::Get().MakeDirectory(*Dir, true);
	LogPath = FPaths::Combine(Dir, SessionId + TEXT(".jsonl"));

	SessionStartReal = FPlatformTime::Seconds();
	LastSummaryReal = SessionStartReal;
	bActive = true;

	TSharedRef<FJsonObject> Header = MakeLine(TEXT("session"));
	Header->SetStringField(TEXT("role"), Role);
	Header->SetStringField(TEXT("map"), MapName);
	Header->SetStringField(TEXT("started_utc"), StartedUtc);
	Header->SetNumberField(TEXT("sample_interval_s"), S.SampleIntervalSeconds);
	Header->SetNumberField(TEXT("max_ground_speed_cm"), S.MaxGroundSpeedCm);
	Header->SetNumberField(TEXT("speed_tolerance"), S.SpeedTolerance);
	Header->SetNumberField(TEXT("teleport_distance_cm"), S.TeleportDistanceCm);
	Header->SetBoolField(TEXT("enforce"), Flag(TEXT("AntiCheat.Enforce")));
	WriteLine(Header);

	InWorld.GetTimerManager().SetTimer(SampleTimer, FTimerDelegate::CreateUObject(this, &UHoeAntiCheatSubsystem::SampleMovement),
		S.SampleIntervalSeconds, true);

	UE_LOG(LogHoeAntiCheat, Display, TEXT("[HOE AC] Контур 1 активен: сессия %s (%s), сэмпл %.2f с, порог %.0f см/с x%.2f, телепорт %.0f см, enforce=%d -> %s"),
		*SessionId, *Role, S.SampleIntervalSeconds, S.MaxGroundSpeedCm, S.SpeedTolerance, S.TeleportDistanceCm,
		Flag(TEXT("AntiCheat.Enforce")) ? 1 : 0, *LogPath);
}

void UHoeAntiCheatSubsystem::Deinitialize()
{
	if (bActive)
	{
		WriteSummaryLine(TEXT("world_end"));
		if (UWorld* World = GetWorld())
		{
			World->GetTimerManager().ClearTimer(SampleTimer);
		}
	}
	bActive = false;
	Tracks.Reset();
	Super::Deinitialize();
}

UHoeAntiCheatSubsystem* UHoeAntiCheatSubsystem::Get(const UObject* WorldContext)
{
	if (!WorldContext)
	{
		return nullptr;
	}
	UWorld* World = WorldContext->GetWorld();
	if (!World)
	{
		return nullptr;
	}
	UHoeAntiCheatSubsystem* AC = World->GetSubsystem<UHoeAntiCheatSubsystem>();
	return (AC && AC->bActive) ? AC : nullptr;
}

// ------------------------------------------------------------------ утилиты

bool UHoeAntiCheatSubsystem::Flag(const TCHAR* Name, bool bDefault)
{
	return UHoeSeasonSubsystem::IsFeatureEnabled(FName(Name), bDefault);
}

bool UHoeAntiCheatSubsystem::IsChecked(const APawn* Pawn)
{
	// Только пешки игроков на авторитете; боты роя (AHoeZoneBot) и NPC не проверяются.
	return Pawn && Pawn->HasAuthority() && Pawn->IsPlayerControlled();
}

double UHoeAntiCheatSubsystem::NowSeconds() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

bool UHoeAntiCheatSubsystem::ConsumeToken(FHoeAcBucket& Bucket, float PerSecond, float Burst) const
{
	const double Now = FPlatformTime::Seconds();
	if (Bucket.Tokens < 0.0f)
	{
		Bucket.Tokens = Burst;
		Bucket.LastRefill = Now;
	}
	Bucket.Tokens = FMath::Min(Burst, Bucket.Tokens + static_cast<float>((Now - Bucket.LastRefill) * PerSecond));
	Bucket.LastRefill = Now;
	if (Bucket.Tokens >= 1.0f)
	{
		Bucket.Tokens -= 1.0f;
		return true;
	}
	return false;
}

FHoeAcPlayerTrack& UHoeAntiCheatSubsystem::FindOrAddTrack(APawn* Pawn)
{
	FHoeAcPlayerTrack& Track = Tracks.FindOrAdd(TWeakObjectPtr<APawn>(Pawn));
	if (Track.Name.IsEmpty() || Track.Name == Pawn->GetName())
	{
		Track.Name = HoeAntiCheat::PawnName(Pawn);
	}
	return Track;
}

const TCHAR* UHoeAntiCheatSubsystem::GetKindName(EHoeAcKind Kind)
{
	switch (Kind)
	{
	case EHoeAcKind::Speed:         return TEXT("speed");
	case EHoeAcKind::Teleport:      return TEXT("teleport");
	case EHoeAcKind::Fly:           return TEXT("fly");
	case EHoeAcKind::HarvestRate:   return TEXT("harvest_rate");
	case EHoeAcKind::HarvestRange:  return TEXT("harvest_range");
	case EHoeAcKind::RpcRate:       return TEXT("rpc_rate");
	case EHoeAcKind::InteractRange: return TEXT("interact_range");
	case EHoeAcKind::AimOrigin:     return TEXT("aim_origin");
	case EHoeAcKind::EconRate:      return TEXT("econ_rate");
	case EHoeAcKind::DebugRpc:      return TEXT("debug_rpc");
	default:                        return TEXT("unknown");
	}
}

const TCHAR* UHoeAntiCheatSubsystem::GetSeverityName(EHoeAcKind Kind, EHoeAcAction Action)
{
	if (Kind == EHoeAcKind::DebugRpc)
	{
		return Action == EHoeAcAction::Allowed ? TEXT("info") : TEXT("hard");
	}
	return HoeAntiCheat::IsHardKind(Kind) ? TEXT("hard") : TEXT("soft");
}

const TCHAR* UHoeAntiCheatSubsystem::GetActionName(EHoeAcAction Action)
{
	switch (Action)
	{
	case EHoeAcAction::Logged:    return TEXT("logged");
	case EHoeAcAction::Corrected: return TEXT("corrected");
	case EHoeAcAction::Rejected:  return TEXT("rejected");
	case EHoeAcAction::Clamped:   return TEXT("clamped");
	case EHoeAcAction::Allowed:   return TEXT("allowed");
	default:                      return TEXT("?");
	}
}

TSharedRef<FJsonObject> UHoeAntiCheatSubsystem::MakeLine(const TCHAR* Type) const
{
	TSharedRef<FJsonObject> Line = MakeShared<FJsonObject>();
	Line->SetStringField(TEXT("format"), TEXT("hoe-anticheat/1"));
	Line->SetStringField(TEXT("type"), Type);
	Line->SetStringField(TEXT("session_id"), SessionId);
	Line->SetStringField(TEXT("utc"), FDateTime::UtcNow().ToIso8601());
	Line->SetNumberField(TEXT("t_sec"), FMath::RoundToDouble((FPlatformTime::Seconds() - SessionStartReal) * 100.0) / 100.0);
	return Line;
}

void UHoeAntiCheatSubsystem::WriteLine(const TSharedRef<FJsonObject>& Line)
{
	if (LogPath.IsEmpty())
	{
		return;
	}
	const FString Text = HoeAntiCheat::SerializeLine(Line) + TEXT("\n");
	FFileHelper::SaveStringToFile(Text, *LogPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,
		&IFileManager::Get(), FILEWRITE_Append);
	++LinesWritten;
}

void UHoeAntiCheatSubsystem::RecordAnomaly(APawn* Pawn, FHoeAcPlayerTrack* Track, EHoeAcKind Kind, EHoeAcAction Action,
	double Value, double Limit, const FString& Note)
{
	if (!bActive)
	{
		return;
	}
	const int32 K = static_cast<int32>(Kind);
	const double NowReal = FPlatformTime::Seconds();
	const bool bSynthetic = Track && NowSeconds() < Track->SyntheticUntil;
	const FString Severity = GetSeverityName(Kind, Action);

	++KindTotals[K];
	if (bSynthetic)
	{
		++SyntheticEvents;
	}
	else if (Severity == TEXT("hard"))
	{
		++HardViolations;
	}
	else if (Severity == TEXT("soft"))
	{
		++SoftEvents;
	}
	else
	{
		++InfoEvents;
	}
	if (Action == EHoeAcAction::Corrected)
	{
		++Corrections;
	}
	else if (Action == EHoeAcAction::Rejected || Action == EHoeAcAction::Clamped)
	{
		++Rejections;
	}

	if (Track)
	{
		++Track->Counts[K];
		const float Throttle = UHoeAntiCheatSettings::Get().LogThrottleSeconds;
		if (Throttle > 0.0f && Track->LastLogTime[K] > 0.0 && NowReal - Track->LastLogTime[K] < Throttle)
		{
			++Track->Suppressed[K];
			++LinesSuppressed;
			return;
		}
		Track->LastLogTime[K] = NowReal;
	}

	const FString Player = Track ? Track->Name : HoeAntiCheat::PawnName(Pawn);
	const FVector Loc = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;

	TSharedRef<FJsonObject> Line = MakeLine(TEXT("anomaly"));
	Line->SetStringField(TEXT("player"), Player);
	Line->SetStringField(TEXT("kind"), GetKindName(Kind));
	Line->SetStringField(TEXT("severity"), Severity);
	Line->SetStringField(TEXT("action"), GetActionName(Action));
	Line->SetNumberField(TEXT("value"), FMath::RoundToDouble(Value * 10.0) / 10.0);
	Line->SetNumberField(TEXT("limit"), FMath::RoundToDouble(Limit * 10.0) / 10.0);
	Line->SetNumberField(TEXT("x"), FMath::RoundToDouble(Loc.X));
	Line->SetNumberField(TEXT("y"), FMath::RoundToDouble(Loc.Y));
	Line->SetNumberField(TEXT("z"), FMath::RoundToDouble(Loc.Z));
	Line->SetNumberField(TEXT("count"), Track ? 1 + Track->Suppressed[K] : 1);
	Line->SetBoolField(TEXT("synthetic"), bSynthetic);
	if (!Note.IsEmpty())
	{
		Line->SetStringField(TEXT("note"), Note);
	}
	WriteLine(Line);
	if (Track)
	{
		Track->Suppressed[K] = 0;
	}

	UE_LOG(LogHoeAntiCheat, Warning, TEXT("[HOE AC] %s %s/%s: %s %.1f (порог %.1f)%s%s"),
		*Player, GetKindName(Kind), *Severity, GetActionName(Action), Value, Limit,
		Note.IsEmpty() ? TEXT("") : TEXT(" — "), *Note);
}

// ------------------------------------------------------------------ движение

void UHoeAntiCheatSubsystem::ResetBaseline(FHoeAcPlayerTrack& Track, const FVector& Loc, double Now, const AActor* Base, const FVector& BaseLoc) const
{
	Track.bHasSample = true;
	Track.PrevLoc = Loc;
	Track.PrevTime = Now;
	Track.PrevBase = Base;
	Track.PrevBaseLoc = BaseLoc;
	Track.LastMovedTime = Now;
	Track.LastGoodLoc = Loc;
	Track.bHasGood = true;
	Track.SpeedStrikes = 0;
	Track.Window.Reset();
}

void UHoeAntiCheatSubsystem::SampleMovement()
{
	UWorld* World = GetWorld();
	if (!bActive || !World)
	{
		return;
	}

	// Прочистка треков уничтоженных пешек (смерть/выход).
	for (auto It = Tracks.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}

	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	const bool bMovement = Flag(TEXT("AntiCheat.Movement"));
	const double Now = NowSeconds();
	int32 Players = 0;

	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* PC = It->Get();
		ACharacter* Char = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
		if (!Char || !IsChecked(Char))
		{
			continue;
		}
		++Players;
		FHoeAcPlayerTrack& Track = FindOrAddTrack(Char);
		if (bMovement)
		{
			CheckCharacter(Char, Track, Now);
		}
		else
		{
			Track.bHasSample = false;
		}
	}

	PeakPlayers = FMath::Max(PeakPlayers, Players);
	PlayerSeconds += static_cast<double>(Players) * S.SampleIntervalSeconds;

	const double NowReal = FPlatformTime::Seconds();
	if (NowReal - LastSummaryReal >= HoeAntiCheat::SummaryEverySeconds)
	{
		WriteSummaryLine(TEXT("heartbeat"));
	}
}

void UHoeAntiCheatSubsystem::CheckCharacter(ACharacter* Char, FHoeAcPlayerTrack& Track, double Now)
{
	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	const FVector Loc = Char->GetActorLocation();
	const UPrimitiveComponent* BaseComp = Char->GetMovementBase();
	const AActor* BaseActor = BaseComp ? BaseComp->GetOwner() : nullptr;
	const FVector BaseLoc = BaseActor ? BaseActor->GetActorLocation() : FVector::ZeroVector;

	// Прикреплённого игрока везёт сервер: сани, канатка, кресло машиниста.
	if (!Track.bHasSample || Now < Track.GraceUntil || Char->GetAttachParentActor())
	{
		ResetBaseline(Track, Loc, Now, BaseActor, BaseLoc);
		return;
	}

	const double Dt = Now - Track.PrevTime;
	if (Dt <= KINDA_SMALL_NUMBER)
	{
		return;
	}

	// Движущаяся опора (вагон «Вечного Состава»): вычитаем её смещение, скорость запоминаем на BaseCarrySeconds.
	FVector BaseDelta = FVector::ZeroVector;
	const bool bSameBase = BaseActor && BaseActor == Track.PrevBase.Get();
	if (bSameBase)
	{
		BaseDelta = BaseLoc - Track.PrevBaseLoc;
		const float BaseSpeed = static_cast<float>(BaseDelta.Size2D() / Dt);
		if (BaseSpeed > 5.0f)
		{
			Track.BaseCarrySpeed = (Now < Track.BaseCarryUntil) ? FMath::Max(Track.BaseCarrySpeed, BaseSpeed) : BaseSpeed;
			Track.BaseCarryUntil = Now + S.BaseCarrySeconds;
		}
	}

	const FVector Rel = (Loc - Track.PrevLoc) - BaseDelta;
	const float Horizontal = static_cast<float>(Rel.Size2D());
	const float Rise = static_cast<float>(Rel.Z);
	const bool bMoved = Horizontal > 1.0f || FMath::Abs(Rise) > 1.0f;

	// Импульс: окно продлевается, пока персонаж в воздухе (не дольше LaunchHardUntil).
	const UCharacterMovementComponent* Move = Char->GetCharacterMovement();
	if (Now < Track.LaunchUntil && Move && Move->IsFalling())
	{
		Track.LaunchUntil = FMath::Min(FMath::Max(Track.LaunchUntil, Now + S.SampleIntervalSeconds * 2.0), Track.LaunchHardUntil);
	}
	const bool bLaunched = Now < Track.LaunchUntil;

	// Импланты ног поднимают потолок бега. MaxWalkSpeed здесь серверный: клиент его не подделает.
	float Allowed = FMath::Max(S.MaxGroundSpeedCm, Move ? Move->MaxWalkSpeed : 0.0f);
	if (bLaunched)
	{
		Allowed = FMath::Max(Allowed, Track.LaunchSpeed);
	}
	if (Now < Track.BaseCarryUntil)
	{
		Allowed += Track.BaseCarrySpeed;
	}
	Allowed *= S.SpeedTolerance;

	// Телепорт: скачок за один сэмпл; падение вниз не считается, простой до скачка засчитывается как лаг.
	const double IdleCredit = FMath::Clamp(Track.PrevTime - Track.LastMovedTime, 0.0, static_cast<double>(S.LagCreditSeconds));
	const double JumpElapsed = Dt + IdleCredit;
	const float JumpDist = static_cast<float>(FVector(Rel.X, Rel.Y, FMath::Max(Rel.Z, 0.0)).Size());
	const float JumpLimit = FMath::Max(S.TeleportDistanceCm, static_cast<float>(Allowed * JumpElapsed));
	if (JumpDist > JumpLimit)
	{
		const bool bEnforce = Flag(TEXT("AntiCheat.Enforce"));
		RecordAnomaly(Char, &Track, EHoeAcKind::Teleport, bEnforce ? EHoeAcAction::Corrected : EHoeAcAction::Logged, JumpDist, JumpLimit,
			FString::Printf(TEXT("скачок за %.2f с (простой %.2f с)"), Dt, IdleCredit));
		if (bEnforce && Track.bHasGood)
		{
			CorrectPosition(Char, Track, Now, EHoeAcKind::Teleport);
		}
		else
		{
			ResetBaseline(Track, Loc, Now, BaseActor, BaseLoc);
		}
		return;
	}

	// Скорость и подъём — среднее по окну SpeedWindowSeconds; сэмплы под импульсом в окно не идут.
	if (bLaunched)
	{
		Track.Window.Reset();
		Track.SpeedStrikes = 0;
	}
	else
	{
		FHoeAcMoveSample Sample;
		Sample.Time = Now;
		Sample.Dt = Dt;
		Sample.Horizontal = Horizontal;
		Sample.Rise = Rise;
		Track.Window.Add(Sample);
		while (Track.Window.Num() > 0 && Now - Track.Window[0].Time >= S.SpeedWindowSeconds)
		{
			Track.Window.RemoveAt(0, 1, EAllowShrinking::No);
		}

		double WinDt = 0.0;
		double WinHorizontal = 0.0;
		double WinRise = 0.0;
		for (const FHoeAcMoveSample& W : Track.Window)
		{
			WinDt += W.Dt;
			WinHorizontal += W.Horizontal;
			WinRise += W.Rise;
		}

		bool bClean = true;
		if (WinDt >= S.SpeedWindowSeconds * 0.75)
		{
			const float AvgHorizontal = static_cast<float>(WinHorizontal / WinDt);
			const float AvgRise = static_cast<float>(WinRise / WinDt);
			const bool bSpeed = AvgHorizontal > Allowed;
			const bool bFly = AvgRise > S.MaxRiseSpeedCm;
			if (bSpeed || bFly)
			{
				bClean = false;
				++Track.SpeedStrikes;
				const bool bEnforce = Flag(TEXT("AntiCheat.Enforce"));
				const bool bCorrect = bEnforce && Track.bHasGood && Track.SpeedStrikes >= S.SpeedStrikesToCorrect;
				const EHoeAcKind Kind = bSpeed ? EHoeAcKind::Speed : EHoeAcKind::Fly;
				RecordAnomaly(Char, &Track, Kind, bCorrect ? EHoeAcAction::Corrected : EHoeAcAction::Logged,
					bSpeed ? AvgHorizontal : AvgRise, bSpeed ? Allowed : S.MaxRiseSpeedCm,
					FString::Printf(TEXT("окно %.2f с, подряд %d"), WinDt, Track.SpeedStrikes));
				if (bCorrect)
				{
					CorrectPosition(Char, Track, Now, Kind);
					return;
				}
			}
			else
			{
				Track.SpeedStrikes = 0;
			}
		}
		else if (WinDt > KINDA_SMALL_NUMBER)
		{
			// Окно ещё не набрано (после коррекции или импульса): аномалию не пишем, но и точку возврата
			// не двигаем на превышении, иначе она уезжает вперёд вместе со спидхаком.
			bClean = WinHorizontal / WinDt <= Allowed && WinRise / WinDt <= S.MaxRiseSpeedCm;
		}
		if (bClean && Track.SpeedStrikes == 0)
		{
			Track.LastGoodLoc = Loc;
			Track.bHasGood = true;
		}
	}

	if (bMoved)
	{
		Track.LastMovedTime = Now;
	}
	Track.PrevLoc = Loc;
	Track.PrevTime = Now;
	Track.PrevBase = BaseActor;
	Track.PrevBaseLoc = BaseLoc;
}

void UHoeAntiCheatSubsystem::CorrectPosition(ACharacter* Char, FHoeAcPlayerTrack& Track, double Now, EHoeAcKind Kind)
{
	// Сервер возвращает капсулу в последнюю валидную точку; CMC сам разошлёт ClientAdjustPosition владельцу.
	const FVector Target = Track.LastGoodLoc;
	Char->SetActorLocation(Target, false, nullptr, ETeleportType::TeleportPhysics);
	if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
	{
		Move->StopMovementImmediately();
	}
	const UPrimitiveComponent* BaseComp = Char->GetMovementBase();
	const AActor* BaseActor = BaseComp ? BaseComp->GetOwner() : nullptr;
	ResetBaseline(Track, Target, Now, BaseActor, BaseActor ? BaseActor->GetActorLocation() : FVector::ZeroVector);
	UE_LOG(LogHoeAntiCheat, Warning, TEXT("[HOE AC] %s: коррекция (%s) -> (%.0f, %.0f, %.0f)"),
		*Track.Name, GetKindName(Kind), Target.X, Target.Y, Target.Z);
}

// ------------------------------------------------------------------ хуки геймплея

void UHoeAntiCheatSubsystem::NotifyLegalTeleport(APawn* Pawn, const TCHAR* Reason)
{
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn))
	{
		return;
	}
	FHoeAcPlayerTrack& Track = AC->FindOrAddTrack(Pawn);
	Track.bHasSample = false;  // база сравнения переснимется в первом сэмпле после окна
	Track.GraceUntil = AC->NowSeconds() + UHoeAntiCheatSettings::Get().TeleportGraceSeconds;
	UE_LOG(LogHoeAntiCheat, Verbose, TEXT("[HOE AC] %s: легальный телепорт (%s)"), *Track.Name, Reason ? Reason : TEXT("?"));
}

void UHoeAntiCheatSubsystem::NotifyLegalLaunch(APawn* Pawn, const FVector& LaunchVelocity, bool bXYOverride)
{
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn))
	{
		return;
	}
	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	FHoeAcPlayerTrack& Track = AC->FindOrAddTrack(Pawn);
	const double Now = AC->NowSeconds();
	const float Horizontal = static_cast<float>(LaunchVelocity.Size2D()) + (bXYOverride ? 0.0f : S.MaxGroundSpeedCm);
	Track.LaunchSpeed = (Now < Track.LaunchUntil) ? FMath::Max(Track.LaunchSpeed, Horizontal) : Horizontal;
	Track.LaunchUntil = Now + S.LaunchGraceSeconds;
	Track.LaunchHardUntil = Now + S.LaunchGraceSeconds * 4.0f;
	Track.Window.Reset();
	Track.SpeedStrikes = 0;
}

bool UHoeAntiCheatSubsystem::AdmitHarvest(APawn* Pawn, const AActor* Node)
{
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn) || !Flag(TEXT("AntiCheat.Harvest")))
	{
		return true;
	}
	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	FHoeAcPlayerTrack& Track = AC->FindOrAddTrack(Pawn);
	const bool bEnforce = Flag(TEXT("AntiCheat.Enforce"));

	if (Node)
	{
		const float Dist = static_cast<float>(FVector::Dist(Pawn->GetActorLocation(), Node->GetActorLocation()));
		if (Dist > S.HarvestMaxDistanceCm)
		{
			AC->RecordAnomaly(Pawn, &Track, EHoeAcKind::HarvestRange, bEnforce ? EHoeAcAction::Rejected : EHoeAcAction::Logged,
				Dist, S.HarvestMaxDistanceCm, Node->GetName());
			if (bEnforce)
			{
				return false;
			}
		}
	}

	if (!AC->ConsumeToken(Track.Harvest, S.HarvestPerSecond, S.HarvestBurst))
	{
		AC->RecordAnomaly(Pawn, &Track, EHoeAcKind::HarvestRate, bEnforce ? EHoeAcAction::Rejected : EHoeAcAction::Logged,
			S.HarvestBurst, S.HarvestPerSecond, Node ? Node->GetName() : FString());
		return !bEnforce;
	}
	return true;
}

bool UHoeAntiCheatSubsystem::AdmitRpc(APawn* Pawn, EHoeAcRpcChannel Channel, const TCHAR* RpcName)
{
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn) || !Flag(TEXT("AntiCheat.RpcRate")))
	{
		return true;
	}
	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	FHoeAcPlayerTrack& Track = AC->FindOrAddTrack(Pawn);

	FHoeAcBucket* Bucket = &Track.Ui;
	float PerSecond = S.UiPerSecond;
	float Burst = S.UiBurst;
	if (Channel == EHoeAcRpcChannel::Interact)
	{
		Bucket = &Track.Interact;
		PerSecond = S.InteractPerSecond;
		Burst = S.InteractBurst;
	}
	else if (Channel == EHoeAcRpcChannel::Debug)
	{
		Bucket = &Track.Debug;
		PerSecond = S.DebugPerSecond;
		Burst = S.DebugBurst;
	}

	if (!AC->ConsumeToken(*Bucket, PerSecond, Burst))
	{
		const bool bEnforce = Flag(TEXT("AntiCheat.Enforce"));
		AC->RecordAnomaly(Pawn, &Track, EHoeAcKind::RpcRate, bEnforce ? EHoeAcAction::Rejected : EHoeAcAction::Logged,
			Burst, PerSecond, RpcName ? FString(RpcName) : FString());
		return !bEnforce;
	}
	return true;
}

bool UHoeAntiCheatSubsystem::AdmitInteract(APawn* Pawn, const AActor* Target)
{
	if (!AdmitRpc(Pawn, EHoeAcRpcChannel::Interact, TEXT("ServerInteract")))
	{
		return false;
	}
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn) || !Target || !Flag(TEXT("AntiCheat.RpcRate")))
	{
		return true;
	}
	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	const float Dist = static_cast<float>(FVector::Dist(Pawn->GetActorLocation(), Target->GetActorLocation()));
	if (Dist > S.InteractMaxDistanceCm)
	{
		const bool bEnforce = Flag(TEXT("AntiCheat.Enforce"));
		AC->RecordAnomaly(Pawn, &AC->FindOrAddTrack(Pawn), EHoeAcKind::InteractRange,
			bEnforce ? EHoeAcAction::Rejected : EHoeAcAction::Logged, Dist, S.InteractMaxDistanceCm, Target->GetName());
		return !bEnforce;
	}
	return true;
}

bool UHoeAntiCheatSubsystem::AdmitDebugRpc(APawn* Pawn, const TCHAR* RpcName)
{
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn))
	{
		return true;
	}
	FHoeAcPlayerTrack& Track = AC->FindOrAddTrack(Pawn);
	const FString Name = RpcName ? FString(RpcName) : FString();
	if (!Flag(TEXT("AntiCheat.DebugRpcs"), HoeAntiCheat::DebugRpcsDefault()))
	{
		AC->RecordAnomaly(Pawn, &Track, EHoeAcKind::DebugRpc, EHoeAcAction::Rejected, 1.0, 0.0, Name);
		return false;
	}
	if (!AdmitRpc(Pawn, EHoeAcRpcChannel::Debug, RpcName))
	{
		return false;
	}
	// Разрешено, но сессия помечается: экономика/KPI такой сессии «грязные» (info, не нарушение).
	AC->RecordAnomaly(Pawn, &Track, EHoeAcKind::DebugRpc, EHoeAcAction::Allowed, 1.0, 0.0, Name);
	return true;
}

FVector UHoeAntiCheatSubsystem::SanitizeAimOrigin(APawn* Pawn, const FVector& ClientOrigin, const TCHAR* RpcName)
{
	UHoeAntiCheatSubsystem* AC = Get(Pawn);
	if (!AC || !IsChecked(Pawn) || !Flag(TEXT("AntiCheat.AimOrigin")))
	{
		return ClientOrigin;
	}
	const UHoeAntiCheatSettings& S = UHoeAntiCheatSettings::Get();
	const FVector Eyes = Pawn->GetPawnViewLocation();
	const float Offset = static_cast<float>(FVector::Dist(Eyes, ClientOrigin));
	if (Offset <= S.AimOriginMaxOffsetCm)
	{
		return ClientOrigin;
	}
	const bool bEnforce = Flag(TEXT("AntiCheat.Enforce"));
	AC->RecordAnomaly(Pawn, &AC->FindOrAddTrack(Pawn), EHoeAcKind::AimOrigin, bEnforce ? EHoeAcAction::Clamped : EHoeAcAction::Logged,
		Offset, S.AimOriginMaxOffsetCm, RpcName ? FString(RpcName) : FString());
	return bEnforce ? Eyes : ClientOrigin;
}

void UHoeAntiCheatSubsystem::ReportEconRateLimited(const AActor* WalletOwner, const TCHAR* Op, double SinceLastMs)
{
	APawn* Pawn = Cast<APawn>(const_cast<AActor*>(WalletOwner));
	UHoeAntiCheatSubsystem* AC = Get(WalletOwner);
	if (!AC)
	{
		return;
	}
	FHoeAcPlayerTrack* Track = (Pawn && IsChecked(Pawn)) ? &AC->FindOrAddTrack(Pawn) : nullptr;
	AC->RecordAnomaly(Pawn, Track, EHoeAcKind::EconRate, EHoeAcAction::Rejected, SinceLastMs,
		UHoeCombatSettings::Get().EconOpMinIntervalSeconds * 1000.0, Op ? FString(Op) : FString());
}

// ------------------------------------------------------------------ отчёты

void UHoeAntiCheatSubsystem::FillCounters(FJsonObject& Out) const
{
	Out.SetBoolField(TEXT("active"), bActive);
	Out.SetBoolField(TEXT("enforce"), Flag(TEXT("AntiCheat.Enforce")));
	Out.SetNumberField(TEXT("player_minutes"), PlayerSeconds / 60.0);
	Out.SetNumberField(TEXT("peak_players"), PeakPlayers);
	Out.SetNumberField(TEXT("hard_violations"), HardViolations);
	Out.SetNumberField(TEXT("soft_events"), SoftEvents);
	Out.SetNumberField(TEXT("info_events"), InfoEvents);
	Out.SetNumberField(TEXT("synthetic_events"), SyntheticEvents);
	Out.SetNumberField(TEXT("corrections"), Corrections);
	Out.SetNumberField(TEXT("rejections"), Rejections);
	Out.SetNumberField(TEXT("lines_written"), LinesWritten);
	Out.SetNumberField(TEXT("lines_suppressed"), LinesSuppressed);

	TSharedRef<FJsonObject> ByKind = MakeShared<FJsonObject>();
	for (int32 K = 0; K < HoeAntiCheat::KindCount; ++K)
	{
		ByKind->SetNumberField(GetKindName(static_cast<EHoeAcKind>(K)), KindTotals[K]);
	}
	Out.SetObjectField(TEXT("by_kind"), ByKind);

	TArray<TSharedPtr<FJsonValue>> PlayerValues;
	for (const auto& Pair : Tracks)
	{
		int32 Total = 0;
		TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
		Obj->SetStringField(TEXT("player"), Pair.Value.Name);
		for (int32 K = 0; K < HoeAntiCheat::KindCount; ++K)
		{
			if (Pair.Value.Counts[K] > 0)
			{
				Obj->SetNumberField(GetKindName(static_cast<EHoeAcKind>(K)), Pair.Value.Counts[K]);
				Total += Pair.Value.Counts[K];
			}
		}
		if (Total > 0)
		{
			PlayerValues.Add(MakeShared<FJsonValueObject>(Obj));
		}
	}
	Out.SetArrayField(TEXT("players"), PlayerValues);
}

void UHoeAntiCheatSubsystem::FillReport(FJsonObject& Out) const
{
	Out.SetStringField(TEXT("session_id"), SessionId);
	Out.SetStringField(TEXT("log"), LogPath);
	FillCounters(Out);
}

void UHoeAntiCheatSubsystem::FillMetrics(const UObject* WorldContext, FJsonObject& Out)
{
	const UHoeAntiCheatSubsystem* AC = Get(WorldContext);
	Out.SetBoolField(TEXT("anticheat_active"), AC != nullptr);
	Out.SetNumberField(TEXT("anticheat_hard_violations"), AC ? AC->HardViolations : 0);
	Out.SetNumberField(TEXT("anticheat_soft_events"), AC ? AC->SoftEvents : 0);
	Out.SetNumberField(TEXT("anticheat_debug_rpc_events"), AC ? AC->KindTotals[static_cast<int32>(EHoeAcKind::DebugRpc)] : 0);
	Out.SetNumberField(TEXT("anticheat_corrections"), AC ? AC->Corrections : 0);
	Out.SetNumberField(TEXT("anticheat_rejections"), AC ? AC->Rejections : 0);
}

void UHoeAntiCheatSubsystem::WriteSummaryLine(const TCHAR* Reason)
{
	if (!bActive)
	{
		return;
	}
	LastSummaryReal = FPlatformTime::Seconds();
	TSharedRef<FJsonObject> Line = MakeLine(TEXT("summary"));
	Line->SetStringField(TEXT("reason"), Reason ? Reason : TEXT(""));
	Line->SetStringField(TEXT("role"), Role);
	Line->SetStringField(TEXT("map"), MapName);
	Line->SetNumberField(TEXT("duration_min"), (LastSummaryReal - SessionStartReal) / 60.0);
	FillCounters(*Line);
	WriteLine(Line);
}

FString UHoeAntiCheatSubsystem::BuildStatusReport() const
{
	FString Report = FString::Printf(TEXT("[HOE AC] Контур 1 %s (%s): нарушений %d, мягких %d, debug %d, синтетика %d, коррекций %d, отказов %d, игроко-мин %.1f"),
		bActive ? TEXT("активен") : TEXT("выключен"), *Role, HardViolations, SoftEvents,
		KindTotals[static_cast<int32>(EHoeAcKind::DebugRpc)], SyntheticEvents, Corrections, Rejections, PlayerSeconds / 60.0);
	Report += FString::Printf(TEXT("\n  Флаги: Movement=%d Harvest=%d RpcRate=%d AimOrigin=%d Enforce=%d DebugRpcs=%d"),
		Flag(TEXT("AntiCheat.Movement")) ? 1 : 0,
		Flag(TEXT("AntiCheat.Harvest")) ? 1 : 0,
		Flag(TEXT("AntiCheat.RpcRate")) ? 1 : 0,
		Flag(TEXT("AntiCheat.AimOrigin")) ? 1 : 0,
		Flag(TEXT("AntiCheat.Enforce")) ? 1 : 0,
		Flag(TEXT("AntiCheat.DebugRpcs"), HoeAntiCheat::DebugRpcsDefault()) ? 1 : 0);
	FString Kinds;
	for (int32 K = 0; K < HoeAntiCheat::KindCount; ++K)
	{
		Kinds += FString::Printf(TEXT(" %s=%d"), GetKindName(static_cast<EHoeAcKind>(K)), KindTotals[K]);
	}
	Report += TEXT("\n  По типам:") + Kinds;
	for (const auto& Pair : Tracks)
	{
		Report += FString::Printf(TEXT("\n  %s: speed=%d teleport=%d fly=%d harvest=%d rpc=%d"),
			*Pair.Value.Name,
			Pair.Value.Counts[static_cast<int32>(EHoeAcKind::Speed)],
			Pair.Value.Counts[static_cast<int32>(EHoeAcKind::Teleport)],
			Pair.Value.Counts[static_cast<int32>(EHoeAcKind::Fly)],
			Pair.Value.Counts[static_cast<int32>(EHoeAcKind::HarvestRate)] + Pair.Value.Counts[static_cast<int32>(EHoeAcKind::HarvestRange)],
			Pair.Value.Counts[static_cast<int32>(EHoeAcKind::RpcRate)] + Pair.Value.Counts[static_cast<int32>(EHoeAcKind::InteractRange)]);
	}
	Report += TEXT("\n  Лог: ") + LogPath;
	return Report;
}

FString UHoeAntiCheatSubsystem::RunSyntheticCheat(const FString& Which)
{
	UWorld* World = GetWorld();
	ACharacter* Char = nullptr;
	if (World)
	{
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			APlayerController* PC = It->Get();
			Char = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
			if (Char && IsChecked(Char))
			{
				break;
			}
			Char = nullptr;
		}
	}
	if (!Char)
	{
		return TEXT("[HOE AC] Синтетика: нет пешки игрока на сервере");
	}

	FHoeAcPlayerTrack& Track = FindOrAddTrack(Char);
	Track.SyntheticUntil = NowSeconds() + HoeAntiCheat::SyntheticWindowSeconds;
	const bool bAll = Which == TEXT("all");
	TArray<FString> Done;

	if (bAll || Which == TEXT("harvest"))
	{
		int32 Rejected = 0;
		for (int32 i = 0; i < 20; ++i)
		{
			Rejected += AdmitHarvest(Char, nullptr) ? 0 : 1;
		}
		Done.Add(FString::Printf(TEXT("harvest: 20 ударов за кадр, отклонено %d"), Rejected));
	}
	if (bAll || Which == TEXT("rpc"))
	{
		int32 Rejected = 0;
		for (int32 i = 0; i < 30; ++i)
		{
			Rejected += AdmitRpc(Char, EHoeAcRpcChannel::Interact, TEXT("SyntheticFlood")) ? 0 : 1;
		}
		Done.Add(FString::Printf(TEXT("rpc: 30 интерактов за кадр, отклонено %d"), Rejected));
	}
	if (bAll || Which == TEXT("aim"))
	{
		const FVector Fake = Char->GetActorLocation() + FVector(5000.0f, 0.0f, 0.0f);
		const FVector Safe = SanitizeAimOrigin(Char, Fake, TEXT("SyntheticAim"));
		Done.Add(FString::Printf(TEXT("aim: точка прицела +50 м -> %s"), Safe.Equals(Fake) ? TEXT("пропущена (Enforce=0)") : TEXT("заменена глазами пешки")));
	}
	if (bAll || Which == TEXT("teleport"))
	{
		// Сырой SetActorLocation без NotifyLegalTeleport: сэмплер обязан поймать скачок и вернуть игрока.
		const FVector Jump = Char->GetActorForwardVector() * 3000.0f + FVector(0.0f, 0.0f, 60.0f);
		Char->SetActorLocation(Char->GetActorLocation() + Jump, false, nullptr, ETeleportType::TeleportPhysics);
		Done.Add(TEXT("teleport: скачок 30 м вперёд без легального уведомления"));
	}
	if (bAll || Which == TEXT("speed"))
	{
		if (UCharacterMovementComponent* Move = Char->GetCharacterMovement())
		{
			const float OldSpeed = Move->MaxWalkSpeed;
			Move->MaxWalkSpeed = 2400.0f;
			TWeakObjectPtr<UCharacterMovementComponent> WeakMove(Move);
			FTimerHandle Restore;
			World->GetTimerManager().SetTimer(Restore, FTimerDelegate::CreateLambda([WeakMove, OldSpeed]()
			{
				if (UCharacterMovementComponent* M = WeakMove.Get())
				{
					M->MaxWalkSpeed = OldSpeed;
				}
			}), 6.0f, false);
			Done.Add(TEXT("speed: MaxWalkSpeed 2400 на 6 с — держи W (хост) или жди коррекции"));
		}
	}

	if (Done.Num() == 0)
	{
		Track.SyntheticUntil = 0.0;
		return TEXT("[HOE AC] hoe.AC.Cheat <speed|teleport|harvest|rpc|aim|all>");
	}
	return TEXT("[HOE AC] Синтетика (") + Track.Name + TEXT("): ") + FString::Join(Done, TEXT("; "));
}
