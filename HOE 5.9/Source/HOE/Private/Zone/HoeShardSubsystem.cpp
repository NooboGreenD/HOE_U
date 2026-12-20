#include "Zone/HoeShardSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeTrainCar.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameSession.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Guid.h"
#include "Misc/Parse.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeShardTopology, Log, All);

namespace HoeShard
{
	static constexpr int32 ToastHandoff = 261;
	static constexpr int32 ToastCampaign = 262;
	/** Клиент не ушёл по ClientTravel за это время — кик (снапшот уже отдан токеном, двойного присутствия не допускаем). */
	static constexpr double StuckTravelSeconds = 20.0;

	static FString JsonToString(const TSharedRef<FJsonObject>& Obj)
	{
		FString Out;
		const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
		FJsonSerializer::Serialize(Obj, Writer);
		return Out;
	}

	static UHoeShardSubsystem* FindActive()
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
			UHoeShardSubsystem* Shard = World->GetSubsystem<UHoeShardSubsystem>();
			if (Shard && Shard->IsActive())
			{
				return Shard;
			}
		}
		return nullptr;
	}

	static void ConsoleStatus()
	{
		UHoeShardSubsystem* Shard = FindActive();
		if (!Shard)
		{
			UE_LOG(LogHoeShardTopology, Display, TEXT("[SHARD] Топология не активна (нет -HoeShardZone=, клиент или PIE)"));
			return;
		}
		TArray<FString> Lines;
		Shard->BuildStatusReport().ParseIntoArrayLines(Lines);
		for (const FString& Line : Lines)
		{
			UE_LOG(LogHoeShardTopology, Display, TEXT("%s"), *Line);
		}
	}

	static void ConsolePush(const TArray<FString>& Args)
	{
		UHoeShardSubsystem* Shard = FindActive();
		if (!Shard)
		{
			UE_LOG(LogHoeShardTopology, Warning, TEXT("[SHARD] hoe.Shard.Push: топология не активна"));
			return;
		}
		const int32 Index = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : -1;
		const int32 Pushed = Shard->DebugPushAcrossBorder(Index);
		UE_LOG(LogHoeShardTopology, Display, TEXT("[SHARD] hoe.Shard.Push: за границу переброшено игроков: %d"), Pushed);
	}

	static FAutoConsoleCommand CCmdShardStatus(
		TEXT("hoe.Shard.Status"),
		TEXT("Топология шарда (Спринт 30): зона процесса, метасервер, игроки, handoff in/out/abort, кампания шарда, Iris-порог."),
		FConsoleCommandDelegate::CreateStatic(&ConsoleStatus));

	static FAutoConsoleCommand CCmdShardPush(
		TEXT("hoe.Shard.Push"),
		TEXT("Тест handoff: перебросить игрока за границу соседней зоны (сервер). hoe.Shard.Push [индекс игрока, по умолчанию все]."),
		FConsoleCommandWithArgsDelegate::CreateStatic(&ConsolePush));
}

// ------------------------------------------------------------------ жизненный цикл

bool UHoeShardSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE);
}

void UHoeShardSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	bActive = false;

	FString ZoneArg;
	if (InWorld.GetNetMode() == NM_Client || InWorld.GetNetMode() == NM_Standalone
		|| !FParse::Value(FCommandLine::Get(), TEXT("HoeShardZone="), ZoneArg) || ZoneArg.IsEmpty())
	{
		return;
	}

	const UHoeShardSettings& S = UHoeShardSettings::Get();
	const FHoeShardZoneDef* Found = S.Zones.FindByPredicate([&ZoneArg](const FHoeShardZoneDef& Z) { return Z.Name.ToString().Equals(ZoneArg, ESearchCase::IgnoreCase); });
	if (!Found)
	{
		UE_LOG(LogHoeShardTopology, Error, TEXT("[SHARD] Зона «%s» не описана в [/Script/HOE.HoeShardSettings] Zones — топология выключена"), *ZoneArg);
		return;
	}
	LocalZone = *Found;

	AdvertiseHost = LocalZone.Host;
	FParse::Value(FCommandLine::Get(), TEXT("HoeShardHost="), AdvertiseHost);
	AdvertisePort = LocalZone.Port;
	int32 CmdPort = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("port="), CmdPort) && CmdPort > 0)
	{
		AdvertisePort = CmdPort;
	}
	else if (InWorld.URL.Port > 0)
	{
		AdvertisePort = InWorld.URL.Port;
	}

	MetaServerUrl = S.MetaServerUrl;
	FParse::Value(FCommandLine::Get(), TEXT("HoeMetaServer="), MetaServerUrl);
	MetaServerUrl.TrimStartAndEndInline();
	while (MetaServerUrl.EndsWith(TEXT("/")))
	{
		MetaServerUrl.LeftChopInline(1);
	}
	FParse::Value(FCommandLine::Get(), TEXT("HoeShardPingPongSec="), PingPongSeconds);

	InstanceId = FString::Printf(TEXT("%s-%s"), *LocalZone.Name.ToString(), *FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(12));
	bActive = true;

	FTimerManager& TM = InWorld.GetTimerManager();
	TM.SetTimer(PollTimer, this, &UHoeShardSubsystem::PollPlayers, S.PollIntervalSeconds, true);
	TM.SetTimer(HeartbeatTimer, this, &UHoeShardSubsystem::Heartbeat, S.HeartbeatSeconds, true, 0.1f);
	TM.SetTimer(ReportTimer, this, &UHoeShardSubsystem::FlushReport, S.ReportSeconds, true);
	TM.SetTimer(CampaignTimer, this, &UHoeShardSubsystem::PollCampaign, S.CampaignPollSeconds, true, 2.0f);
	if (PingPongSeconds > 0.0f)
	{
		TM.SetTimer(PingPongTimer, this, &UHoeShardSubsystem::PingPongTick, PingPongSeconds, true);
	}

	const FString PingPongNote = (PingPongSeconds > 0.0f) ? FString::Printf(TEXT(", пинг-понг каждые %.0f с"), PingPongSeconds) : FString();
	UE_LOG(LogHoeShardTopology, Log,
		TEXT("[SHARD] Зона %s активна: X ∈ [%.0f; %.0f), объявлен %s:%d, метасервер %s, владелец региона=%s, гистерезис %.0f см%s"),
		*LocalZone.Name.ToString(), LocalZone.MinX, LocalZone.MaxX, *AdvertiseHost, AdvertisePort, *MetaServerUrl,
		IsRegionAuthority(&InWorld) ? TEXT("да") : TEXT("нет"), S.HandoffHysteresisCm, *PingPongNote);
}

void UHoeShardSubsystem::Deinitialize()
{
	if (bActive)
	{
		UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Зона %s закрыта: handoff out %d · in %d · abort %d · claim-fail %d · пик игроков %d"),
			*LocalZone.Name.ToString(), HandoffsOut, HandoffsIn, HandoffsAborted, ClaimsFailed, PeakPlayers);
	}
	bActive = false;
	Players.Reset();
	HandedOffPawns.Reset();
	Super::Deinitialize();
}

// ------------------------------------------------------------------ статические хуки

UHoeShardSubsystem* UHoeShardSubsystem::Get(const UObject* WorldContext)
{
	UWorld* World = (WorldContext && GEngine) ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UHoeShardSubsystem>() : nullptr;
}

bool UHoeShardSubsystem::IsTopologyActive(const UObject* WorldContext)
{
	const UHoeShardSubsystem* Shard = Get(WorldContext);
	return Shard && Shard->bActive;
}

bool UHoeShardSubsystem::IsRegionAuthority(const UObject* WorldContext)
{
	const UHoeShardSubsystem* Shard = Get(WorldContext);
	if (!Shard || !Shard->bActive)
	{
		return true;
	}
	return Shard->LocalZone.Name == UHoeShardSettings::Get().RegionOwnerZone;
}

bool UHoeShardSubsystem::ShouldSuppressEndPlaySave(const APawn* Pawn)
{
	const UHoeShardSubsystem* Shard = Pawn ? Get(Pawn) : nullptr;
	if (!Shard || !Shard->bActive)
	{
		return false;
	}
	return Shard->HandedOffPawns.Contains(TWeakObjectPtr<const APawn>(Pawn));
}

const TCHAR* UHoeShardSubsystem::TrackKey(EHoeCampaignRoleTrack Track)
{
	switch (Track)
	{
		case EHoeCampaignRoleTrack::CraftAndLine:    return TEXT("CraftAndLine");
		case EHoeCampaignRoleTrack::ReconAndCaravan: return TEXT("ReconAndCaravan");
		case EHoeCampaignRoleTrack::CombatAndSeam:   return TEXT("CombatAndSeam");
		default:                                     return TEXT("Unknown");
	}
}

void UHoeShardSubsystem::ReportCampaignContribution(UWorld* World, EHoeCampaignRoleTrack Track, int32 Points)
{
	UHoeShardSubsystem* Shard = World ? World->GetSubsystem<UHoeShardSubsystem>() : nullptr;
	if (!Shard || !Shard->bActive || Points <= 0)
	{
		return;
	}
	Shard->PendingCampaign.FindOrAdd(FString(TrackKey(Track))) += Points;
}

void UHoeShardSubsystem::ReportWheelFlow(UWorld* World, const TCHAR* FlowName, int32 Delta)
{
	UHoeShardSubsystem* Shard = World ? World->GetSubsystem<UHoeShardSubsystem>() : nullptr;
	if (!Shard || !Shard->bActive || !FlowName || Delta == 0)
	{
		return;
	}
	Shard->PendingWheels.FindOrAdd(FString(FlowName)) += Delta;
}

// ------------------------------------------------------------------ HTTP

FString UHoeShardSubsystem::MakeUrl(const TCHAR* Path) const
{
	return MetaServerUrl + Path;
}

void UHoeShardSubsystem::PostJson(const TCHAR* Path, const TSharedRef<FJsonObject>& Body, TFunction<void(int32, TSharedPtr<FJsonObject>)> OnDone) const
{
	PostRaw(Path, HoeShard::JsonToString(Body), MoveTemp(OnDone));
}

void UHoeShardSubsystem::PostRaw(const TCHAR* Path, const FString& Body, TFunction<void(int32, TSharedPtr<FJsonObject>)> OnDone) const
{
	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(MakeUrl(Path));
	Req->SetVerb(TEXT("POST"));
	Req->SetHeader(TEXT("Content-Type"), TEXT("application/json; charset=utf-8"));
	Req->SetTimeout(UHoeShardSettings::Get().HttpTimeoutSeconds);
	Req->SetContentAsString(Body);
	Req->OnProcessRequestComplete().BindLambda(
		[OnDone = MoveTemp(OnDone)](FHttpRequestPtr, FHttpResponsePtr Resp, bool bOk)
		{
			int32 Code = 0;
			TSharedPtr<FJsonObject> Json;
			if (bOk && Resp.IsValid())
			{
				Code = Resp->GetResponseCode();
				const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Resp->GetContentAsString());
				FJsonSerializer::Deserialize(Reader, Json);
			}
			if (OnDone)
			{
				OnDone(Code, Json);
			}
		});
	Req->ProcessRequest();
}

void UHoeShardSubsystem::GetJson(const TCHAR* Path, TFunction<void(int32, TSharedPtr<FJsonObject>)> OnDone) const
{
	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(MakeUrl(Path));
	Req->SetVerb(TEXT("GET"));
	Req->SetTimeout(UHoeShardSettings::Get().HttpTimeoutSeconds);
	Req->OnProcessRequestComplete().BindLambda(
		[OnDone = MoveTemp(OnDone)](FHttpRequestPtr, FHttpResponsePtr Resp, bool bOk)
		{
			int32 Code = 0;
			TSharedPtr<FJsonObject> Json;
			if (bOk && Resp.IsValid())
			{
				Code = Resp->GetResponseCode();
				const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Resp->GetContentAsString());
				FJsonSerializer::Deserialize(Reader, Json);
			}
			if (OnDone)
			{
				OnDone(Code, Json);
			}
		});
	Req->ProcessRequest();
}

// ------------------------------------------------------------------ реестр, отчёты, кампания

void UHoeShardSubsystem::Heartbeat()
{
	if (!bActive)
	{
		return;
	}
	const int32 Count = CountPlayers();
	PeakPlayers = FMath::Max(PeakPlayers, Count);
	const int32 IrisThreshold = UHoeShardSettings::Get().IrisReviewClientThreshold;
	if (!bIrisReviewLogged && Count >= IrisThreshold)
	{
		bIrisReviewLogged = true;
		UE_LOG(LogHoeShardTopology, Warning,
			TEXT("[SHARD] IRIS REVIEW: в зоне %s %d реальных клиентов (порог %d) — пора повторить замер QUICKSTART_IRIS Шаги 1–3 (docs/16 §6.5)"),
			*LocalZone.Name.ToString(), Count, IrisThreshold);
	}

	TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
	Body->SetStringField(TEXT("zone"), LocalZone.Name.ToString());
	Body->SetStringField(TEXT("instance"), InstanceId);
	Body->SetStringField(TEXT("host"), AdvertiseHost);
	Body->SetNumberField(TEXT("port"), AdvertisePort);
	Body->SetNumberField(TEXT("min_x"), LocalZone.MinX);
	Body->SetNumberField(TEXT("max_x"), LocalZone.MaxX);
	Body->SetNumberField(TEXT("players"), Count);
	Body->SetBoolField(TEXT("region_owner"), IsRegionAuthority(GetWorld()));

	TWeakObjectPtr<UHoeShardSubsystem> WeakThis(this);
	PostJson(TEXT("/shard/register"), Body, [WeakThis](int32 Code, TSharedPtr<FJsonObject> Json)
	{
		UHoeShardSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		const bool bOnline = (Code == 200);
		if (bOnline != Self->bMetaServerOnline)
		{
			double Alive = 0.0;
			if (Json.IsValid())
			{
				Json->TryGetNumberField(TEXT("zones_alive"), Alive);
			}
			UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Метасервер %s (%s), живых зон: %d"),
				bOnline ? TEXT("на связи") : TEXT("НЕДОСТУПЕН — границы закрыты"), *Self->MetaServerUrl, static_cast<int32>(Alive));
		}
		Self->bMetaServerOnline = bOnline;
	});
}

void UHoeShardSubsystem::FlushReport()
{
	if (!bActive || bReportInFlight)
	{
		return;
	}
	if (InFlightReportBody.IsEmpty())
	{
		if (PendingCampaign.Num() == 0 && PendingWheels.Num() == 0)
		{
			return;
		}
		TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
		Body->SetStringField(TEXT("zone"), LocalZone.Name.ToString());
		Body->SetStringField(TEXT("instance"), InstanceId);
		Body->SetNumberField(TEXT("seq"), static_cast<double>(++ReportSeq));
		TSharedRef<FJsonObject> Camp = MakeShared<FJsonObject>();
		for (const TPair<FString, int64>& It : PendingCampaign)
		{
			Camp->SetNumberField(It.Key, static_cast<double>(It.Value));
		}
		TSharedRef<FJsonObject> Wheels = MakeShared<FJsonObject>();
		for (const TPair<FString, int64>& It : PendingWheels)
		{
			Wheels->SetNumberField(It.Key, static_cast<double>(It.Value));
		}
		Body->SetObjectField(TEXT("campaign"), Camp);
		Body->SetObjectField(TEXT("wheels"), Wheels);
		InFlightReportBody = HoeShard::JsonToString(Body);
		PendingCampaign.Reset();
		PendingWheels.Reset();
	}

	bReportInFlight = true;
	TWeakObjectPtr<UHoeShardSubsystem> WeakThis(this);
	PostRaw(TEXT("/shard/report"), InFlightReportBody, [WeakThis](int32 Code, TSharedPtr<FJsonObject>)
	{
		UHoeShardSubsystem* Self = WeakThis.Get();
		if (!Self)
		{
			return;
		}
		Self->bReportInFlight = false;
		if (Code == 200 || Code == 400)
		{
			// 200 — принят (или дубль), 400 — битый батч: повтор бессмысленен.
			Self->InFlightReportBody.Reset();
		}
		// Иначе (сеть/таймаут) — то же тело с тем же seq уйдёт в следующий тик: метасервер отбросит дубль.
	});
}

void UHoeShardSubsystem::PollCampaign()
{
	if (!bActive)
	{
		return;
	}
	TWeakObjectPtr<UHoeShardSubsystem> WeakThis(this);
	GetJson(TEXT("/campaign"), [WeakThis](int32 Code, TSharedPtr<FJsonObject> Json)
	{
		UHoeShardSubsystem* Self = WeakThis.Get();
		if (!Self || Code != 200 || !Json.IsValid())
		{
			return;
		}
		double Total = 0.0;
		Json->TryGetNumberField(TEXT("total"), Total);
		FString ByZone;
		const TSharedPtr<FJsonObject>* ZonesObj = nullptr;
		if (Json->TryGetObjectField(TEXT("by_zone"), ZonesObj) && ZonesObj && ZonesObj->IsValid())
		{
			// UE 5.8: ключи FJsonObject::Values — UE::TSharedString, не FString; идём по статическим зонам из настроек.
			for (const FHoeShardZoneDef& Zone : UHoeShardSettings::Get().Zones)
			{
				const FString Key = Zone.Name.ToString();
				double Pts = 0.0;
				if ((*ZonesObj)->TryGetNumberField(Key, Pts))
				{
					ByZone += FString::Printf(TEXT("%s%s %d"), ByZone.IsEmpty() ? TEXT("") : TEXT(" · "), *Key, static_cast<int32>(Pts));
				}
			}
		}
		const int64 NewTotal = static_cast<int64>(Total);
		if (NewTotal != Self->ShardCampaignTotal)
		{
			Self->ShardCampaignTotal = NewTotal;
			Self->ShardCampaignByZone = ByZone;
			const FString Msg = FString::Printf(TEXT("[ЛЕТОПИСЕЦ] Кампания шарда: %lld очков вклада (%s)"), NewTotal, *ByZone);
			UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] %s"), *Msg);
			for (const TPair<TWeakObjectPtr<APlayerController>, FHoeShardPlayerTrack>& It : Self->Players)
			{
				Self->Toast(It.Value.Pawn.Get(), HoeShard::ToastCampaign, FColor::Emerald, Msg);
			}
		}
	});
}

// ------------------------------------------------------------------ зоны

const FHoeShardZoneDef* UHoeShardSubsystem::FindZoneForX(float X) const
{
	for (const FHoeShardZoneDef& Z : UHoeShardSettings::Get().Zones)
	{
		if (X >= Z.MinX && X < Z.MaxX)
		{
			return &Z;
		}
	}
	return nullptr;
}

const FHoeShardZoneDef* UHoeShardSubsystem::FindNeighbourZone(float DirectionSign) const
{
	const FHoeShardZoneDef* Best = nullptr;
	for (const FHoeShardZoneDef& Z : UHoeShardSettings::Get().Zones)
	{
		if (Z.Name == LocalZone.Name)
		{
			continue;
		}
		if (DirectionSign > 0.0f && Z.MinX >= LocalZone.MaxX - 1.0f && (!Best || Z.MinX < Best->MinX))
		{
			Best = &Z;
		}
		if (DirectionSign < 0.0f && Z.MaxX <= LocalZone.MinX + 1.0f && (!Best || Z.MaxX > Best->MaxX))
		{
			Best = &Z;
		}
	}
	return Best;
}

int32 UHoeShardSubsystem::CountPlayers() const
{
	int32 Count = 0;
	for (const TPair<TWeakObjectPtr<APlayerController>, FHoeShardPlayerTrack>& It : Players)
	{
		Count += It.Key.IsValid() ? 1 : 0;
	}
	return Count;
}

FHoeShardPlayerTrack* UHoeShardSubsystem::FindTrack(const APlayerController* PC)
{
	return PC ? Players.Find(TWeakObjectPtr<APlayerController>(const_cast<APlayerController*>(PC))) : nullptr;
}

FString UHoeShardSubsystem::SanitizeId(const FString& In)
{
	FString Out;
	for (const TCHAR Ch : In)
	{
		if (FChar::IsAlnum(Ch) && Ch < 128)
		{
			Out.AppendChar(Ch);
		}
		else if (Ch == TEXT('_') || Ch == TEXT('-'))
		{
			Out.AppendChar(Ch);
		}
		if (Out.Len() >= 48)
		{
			break;
		}
	}
	return Out;
}

void UHoeShardSubsystem::Toast(APawn* Pawn, int32 Key, const FColor& Color, const FString& Message) const
{
	if (Pawn)
	{
		AHoeCharacter::NotifyActorToast(Pawn, Key, 5.0f, Color, Message);
	}
}

void UHoeShardSubsystem::FreezePawn(APawn* Pawn, bool bFreeze) const
{
	ACharacter* Char = Cast<ACharacter>(Pawn);
	UCharacterMovementComponent* Move = Char ? Char->GetCharacterMovement() : nullptr;
	if (!Move)
	{
		return;
	}
	if (bFreeze)
	{
		Move->StopMovementImmediately();
		Move->DisableMovement();
	}
	else if (Move->MovementMode == MOVE_None)
	{
		Move->SetMovementMode(MOVE_Walking);
	}
}

void UHoeShardSubsystem::PushInsideOwnZone(APawn* Pawn) const
{
	if (!Pawn)
	{
		return;
	}
	const float Inset = UHoeShardSettings::Get().PushBackInsetCm;
	FVector Loc = Pawn->GetActorLocation();
	const float Lo = LocalZone.MinX + Inset;
	const float Hi = LocalZone.MaxX - Inset;
	Loc.X = (Lo < Hi) ? FMath::Clamp(Loc.X, static_cast<double>(Lo), static_cast<double>(Hi)) : static_cast<double>(LocalZone.MinX + LocalZone.MaxX) * 0.5;
	Pawn->TeleportTo(Loc + FVector(0.0f, 0.0f, 30.0f), Pawn->GetActorRotation(), false, false);
	UHoeAntiCheatSubsystem::NotifyLegalTeleport(Pawn, TEXT("ShardBorderPushBack"));
}

// ------------------------------------------------------------------ логин / прибытие

void UHoeShardSubsystem::OnPlayerLogin(APlayerController* PC, const FString& Options)
{
	if (!bActive || !PC)
	{
		return;
	}
	FHoeShardPlayerTrack& Track = Players.FindOrAdd(TWeakObjectPtr<APlayerController>(PC));
	Track = FHoeShardPlayerTrack();
	Track.PlayerId = SanitizeId(UGameplayStatics::ParseOption(Options, TEXT("HoePlayerId")));
	Track.PendingToken = SanitizeId(UGameplayStatics::ParseOption(Options, TEXT("HoeHandoff")));
	UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Логин в %s: игрок «%s»%s"), *LocalZone.Name.ToString(),
		Track.PlayerId.IsEmpty() ? TEXT("(без HoePlayerId — слот Resonator_N)") : *Track.PlayerId,
		Track.PendingToken.IsEmpty() ? TEXT("") : TEXT(", входящий handoff"));
}

void UHoeShardSubsystem::OnPlayerLogout(AController* Exiting)
{
	if (!bActive)
	{
		return;
	}
	Players.Remove(TWeakObjectPtr<APlayerController>(Cast<APlayerController>(Exiting)));
}

void UHoeShardSubsystem::OnPlayerPawnReady(APlayerController* PC)
{
	FHoeShardPlayerTrack* Track = bActive ? FindTrack(PC) : nullptr;
	AHoeCharacter* Character = PC ? Cast<AHoeCharacter>(PC->GetPawn()) : nullptr;
	if (!Track || !Character || Track->bPawnReadyHandled)
	{
		return;
	}
	Track->bPawnReadyHandled = true;
	Track->Pawn = Character;
	Track->ArrivedAt = GetWorld()->GetTimeSeconds();

	// Стабильный слот persistence между процессами: Player_<id>; без id — локальный Resonator_N (как до Спринта 30).
	if (UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>())
	{
		Econ->EnsureWorldCallsignAssigned();
		if (Track->PlayerId.IsEmpty())
		{
			Track->PlayerId = Econ->GetSlotSlug();
		}
		else
		{
			Econ->SetPersistentSlotOverride(Track->PlayerId.StartsWith(TEXT("Resonator_")) ? Track->PlayerId : TEXT("Player_") + Track->PlayerId);
		}
	}

	if (!Track->PendingToken.IsEmpty())
	{
		ClaimHandoff(PC, Character);
		return;
	}

	LoadFromDisk(Character, TEXT("ShardLogin"));
	const float X = Character->GetActorLocation().X;
	if (X < LocalZone.MinX || X >= LocalZone.MaxX)
	{
		// PlayerStart карты лежит в чужой полосе — ставим на точку входа своей зоны, а не отдаём соседу сразу после логина.
		if (!LocalZone.SpawnPoint.IsNearlyZero())
		{
			Character->TeleportTo(LocalZone.SpawnPoint, Character->GetActorRotation(), false, false);
			UHoeAntiCheatSubsystem::NotifyLegalTeleport(Character, TEXT("ShardZoneSpawn"));
		}
		else
		{
			PushInsideOwnZone(Character);
		}
	}
	Toast(Character, HoeShard::ToastHandoff, FColor::Cyan,
		FString::Printf(TEXT("[ШАРД] Зона %s · игрок %s"), *LocalZone.Name.ToString(), *Track->PlayerId));
}

void UHoeShardSubsystem::LoadFromDisk(AHoeCharacter* Character, const TCHAR* Why)
{
	if (!Character || !UHoeCombatSettings::Get().bEnableAutoPersistence)
	{
		return;
	}
	if (UHoePersistenceSubsystem* Persist = GetWorld()->GetSubsystem<UHoePersistenceSubsystem>())
	{
		const bool bLoaded = Persist->LoadCharacterSnapshot(Character);
		UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] %s: профиль с диска %s"), Why, bLoaded ? TEXT("загружен") : TEXT("не найден — свежий персонаж"));
	}
}

void UHoeShardSubsystem::ClaimHandoff(APlayerController* PC, AHoeCharacter* Character)
{
	FHoeShardPlayerTrack* Track = FindTrack(PC);
	if (!Track)
	{
		return;
	}
	Track->bClaimInFlight = true;
	FreezePawn(Character, true);

	TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
	Body->SetStringField(TEXT("token"), Track->PendingToken);
	Body->SetStringField(TEXT("zone"), LocalZone.Name.ToString());
	Body->SetStringField(TEXT("player_id"), Track->PlayerId);

	TWeakObjectPtr<UHoeShardSubsystem> WeakThis(this);
	TWeakObjectPtr<APlayerController> WeakPC(PC);
	TWeakObjectPtr<AHoeCharacter> WeakChar(Character);
	PostJson(TEXT("/handoff/claim"), Body, [WeakThis, WeakPC, WeakChar](int32 Code, TSharedPtr<FJsonObject> Json)
	{
		UHoeShardSubsystem* Self = WeakThis.Get();
		AHoeCharacter* Char = WeakChar.Get();
		if (!Self || !Char)
		{
			return;
		}
		FHoeShardPlayerTrack* T = Self->FindTrack(WeakPC.Get());
		if (T)
		{
			T->bClaimInFlight = false;
			T->PendingToken.Reset();
		}

		const TSharedPtr<FJsonObject>* SnapPtr = nullptr;
		const TSharedPtr<FJsonObject>* ArrPtr = nullptr;
		if (Code == 200 && Json.IsValid() && Json->TryGetObjectField(TEXT("snapshot"), SnapPtr) && SnapPtr)
		{
			double Lat = 0.0;
			Json->TryGetNumberField(TEXT("latency_ms"), Lat);
			Json->TryGetObjectField(TEXT("arrival"), ArrPtr);
			Self->FinishArrival(WeakPC.Get(), Char, *SnapPtr, ArrPtr ? *ArrPtr : TSharedPtr<FJsonObject>(), static_cast<int32>(Lat));
			return;
		}

		// Токен просрочен/повторён/чужой или метасервер молчит: снапшот не применяем, берём HandoffOut-сейв с диска.
		FString Err = TEXT("нет ответа");
		if (Json.IsValid())
		{
			Json->TryGetStringField(TEXT("error"), Err);
		}
		++Self->ClaimsFailed;
		UE_LOG(LogHoeShardTopology, Warning, TEXT("[SHARD] Claim handoff отклонён (HTTP %d, %s) — профиль с диска"), Code, *Err);
		Self->LoadFromDisk(Char, TEXT("ClaimFallback"));
		Self->FreezePawn(Char, false);
		Self->Toast(Char, HoeShard::ToastHandoff, FColor::Orange,
			FString::Printf(TEXT("[ШАРД] Переход без токена (%s): профиль восстановлен из сохранения"), *Err));
	});
}

void UHoeShardSubsystem::FinishArrival(APlayerController* PC, AHoeCharacter* Character, const TSharedPtr<FJsonObject>& Snapshot, const TSharedPtr<FJsonObject>& Arrival, int32 LatencyMs)
{
	UHoePersistenceSubsystem* Persist = GetWorld()->GetSubsystem<UHoePersistenceSubsystem>();
	const bool bApplied = Persist && Persist->ApplyCharacterSnapshotObject(Character, Snapshot, TEXT("HandoffClaim"));

	if (Arrival.IsValid())
	{
		double X = 0.0, Y = 0.0, Z = 0.0, Yaw = 0.0;
		Arrival->TryGetNumberField(TEXT("x"), X);
		Arrival->TryGetNumberField(TEXT("y"), Y);
		Arrival->TryGetNumberField(TEXT("z"), Z);
		Arrival->TryGetNumberField(TEXT("yaw"), Yaw);
		const FVector Dest(X, Y, Z + 30.0);
		const FRotator Rot(0.0, Yaw, 0.0);
		if (!Character->TeleportTo(Dest, Rot, false, false))
		{
			Character->TeleportTo(Dest + FVector(0.0, 0.0, 120.0), Rot, false, false);
		}
		if (PC)
		{
			PC->ClientSetRotation(Rot);
		}
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(Character, TEXT("ShardHandoffArrival"));
	}
	FreezePawn(Character, false);

	++HandoffsIn;
	ArrivalLatencySumMs += LatencyMs;
	if (FHoeShardPlayerTrack* Track = FindTrack(PC))
	{
		Track->ArrivedAt = GetWorld()->GetTimeSeconds();
	}
	const UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>();
	UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Handoff IN -> %s: %s, снапшот %s, колёсы %d, токен→claim %d мс"),
		*LocalZone.Name.ToString(), Econ ? *Econ->GetSlotSlug() : TEXT("?"), bApplied ? TEXT("применён") : TEXT("НЕ применён"),
		Econ ? Econ->GetWheels() : 0, LatencyMs);
	Toast(Character, HoeShard::ToastHandoff, bApplied ? FColor::Cyan : FColor::Orange,
		FString::Printf(TEXT("[ШАРД] Переход в зону %s (%d мс)%s"), *LocalZone.Name.ToString(), LatencyMs,
			bApplied ? TEXT("") : TEXT(" — профиль не применён, см. лог")));
}

// ------------------------------------------------------------------ граница и handoff OUT

void UHoeShardSubsystem::PollPlayers()
{
	if (!bActive)
	{
		return;
	}
	const UHoeShardSettings& S = UHoeShardSettings::Get();
	const double Now = GetWorld()->GetTimeSeconds();
	HandedOffPawns.RemoveAll([](const TWeakObjectPtr<const APawn>& P) { return !P.IsValid(); });

	TArray<TWeakObjectPtr<APlayerController>> Keys;
	Players.GetKeys(Keys);
	for (const TWeakObjectPtr<APlayerController>& Key : Keys)
	{
		APlayerController* PC = Key.Get();
		FHoeShardPlayerTrack* Track = Players.Find(Key);
		if (!PC || !Track)
		{
			Players.Remove(Key);
			continue;
		}
		APawn* Pawn = PC->GetPawn();
		if (!Pawn || !Track->bPawnReadyHandled || Track->bClaimInFlight)
		{
			continue;
		}
		if (Track->bHandoffOut)
		{
			if (Now - Track->LastAttemptAt > HoeShard::StuckTravelSeconds)
			{
				UE_LOG(LogHoeShardTopology, Warning, TEXT("[SHARD] %s не ушёл по ClientTravel за %.0f с — кик (снапшот уже передан токеном)"),
					*Track->PlayerId, HoeShard::StuckTravelSeconds);
				Track->bHandoffOut = false;
				AGameModeBase* GM = GetWorld()->GetAuthGameMode();
				if (GM && GM->GameSession)
				{
					GM->GameSession->KickPlayer(PC, FText::FromString(TEXT("Shard handoff timeout")));
				}
			}
			continue;
		}
		if (Now - Track->ArrivedAt < S.ArrivalGraceSeconds || Now - Track->LastAttemptAt < S.RetrySeconds)
		{
			continue;
		}
		const float X = Pawn->GetActorLocation().X;
		if (X >= LocalZone.MinX - S.HandoffHysteresisCm && X < LocalZone.MaxX + S.HandoffHysteresisCm)
		{
			continue;
		}
		// «Вечный Состав» симулируется каждым процессом независимо: пассажира не передаём, пока он стоит на вагоне —
		// handoff случится, когда сойдёт с поезда уже в чужой полосе (docs/16 §6.4).
		if (Cast<AHoeTrainCar>(APawn::GetMovementBaseActor(Pawn)) != nullptr)
		{
			continue;
		}
		Track->LastAttemptAt = Now;
		const FHoeShardZoneDef* Target = FindZoneForX(X);
		if (!Target || Target->Name == LocalZone.Name)
		{
			UE_LOG(LogHoeShardTopology, Warning, TEXT("[SHARD] %s вышел за край мира шарда (X=%.0f) — откат"), *Track->PlayerId, X);
			PushInsideOwnZone(Pawn);
			continue;
		}
		BeginHandoff(PC, *Track, *Target);
	}
}

void UHoeShardSubsystem::BeginHandoff(APlayerController* PC, FHoeShardPlayerTrack& Track, const FHoeShardZoneDef& Target)
{
	AHoeCharacter* Character = Cast<AHoeCharacter>(PC->GetPawn());
	UHoePersistenceSubsystem* Persist = GetWorld()->GetSubsystem<UHoePersistenceSubsystem>();
	const TSharedPtr<FJsonObject> Snapshot = (Character && Persist) ? Persist->BuildCharacterSnapshotObject(Character, TEXT("HandoffOut")) : nullptr;
	if (!Snapshot.IsValid())
	{
		AbortHandoff(PC, TEXT("снапшот не собран"));
		return;
	}
	// Страховочная копия на диск: если токен потеряется, сосед восстановит игрока из Player_<id>.json.
	Persist->SaveCharacterSnapshot(Character, TEXT("HandoffOut"));
	FreezePawn(Character, true);
	Track.bHandoffOut = true;

	const UHoeShardSettings& S = UHoeShardSettings::Get();
	const FVector Loc = Character->GetActorLocation();
	const float Lo = Target.MinX + S.HandoffHysteresisCm;
	const float Hi = Target.MaxX - S.HandoffHysteresisCm;
	TSharedRef<FJsonObject> Arrival = MakeShared<FJsonObject>();
	Arrival->SetNumberField(TEXT("x"), (Lo < Hi) ? static_cast<double>(FMath::Clamp(static_cast<float>(Loc.X), Lo, Hi)) : Loc.X);
	Arrival->SetNumberField(TEXT("y"), Loc.Y);
	Arrival->SetNumberField(TEXT("z"), Loc.Z);
	Arrival->SetNumberField(TEXT("yaw"), PC->GetControlRotation().Yaw);

	TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
	Body->SetStringField(TEXT("player_id"), Track.PlayerId);
	Body->SetStringField(TEXT("from_zone"), LocalZone.Name.ToString());
	Body->SetStringField(TEXT("to_zone"), Target.Name.ToString());
	Body->SetObjectField(TEXT("snapshot"), Snapshot);
	Body->SetObjectField(TEXT("arrival"), Arrival);

	UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Handoff begin: %s %s -> %s (X=%.0f)"), *Track.PlayerId, *LocalZone.Name.ToString(), *Target.Name.ToString(), Loc.X);

	TWeakObjectPtr<UHoeShardSubsystem> WeakThis(this);
	TWeakObjectPtr<APlayerController> WeakPC(PC);
	const FString TargetName = Target.Name.ToString();
	PostJson(TEXT("/handoff/begin"), Body, [WeakThis, WeakPC, TargetName](int32 Code, TSharedPtr<FJsonObject> Json)
	{
		UHoeShardSubsystem* Self = WeakThis.Get();
		APlayerController* P = WeakPC.Get();
		if (!Self || !P)
		{
			return;
		}
		FHoeShardPlayerTrack* T = Self->FindTrack(P);
		FString Token, Host, Err = TEXT("метасервер недоступен");
		double Port = 0.0;
		if (Json.IsValid())
		{
			Json->TryGetStringField(TEXT("token"), Token);
			Json->TryGetStringField(TEXT("host"), Host);
			Json->TryGetNumberField(TEXT("port"), Port);
			Json->TryGetStringField(TEXT("error"), Err);
		}
		if (!T || Code != 200 || Token.IsEmpty() || Host.IsEmpty() || Port <= 0.0)
		{
			Self->AbortHandoff(P, FString::Printf(TEXT("зона %s: %s"), *TargetName, *Err));
			return;
		}
		if (APawn* Pawn = P->GetPawn())
		{
			Self->HandedOffPawns.AddUnique(TWeakObjectPtr<const APawn>(Pawn));
		}
		T->LastAttemptAt = Self->GetWorld()->GetTimeSeconds();
		++Self->HandoffsOut;
		const FString Url = FString::Printf(TEXT("%s:%d?HoeHandoff=%s?HoePlayerId=%s"), *Host, static_cast<int32>(Port), *SanitizeId(Token), *T->PlayerId);
		UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Handoff OUT %s -> %s: ClientTravel %s:%d"), *T->PlayerId, *TargetName, *Host, static_cast<int32>(Port));
		Self->Toast(P->GetPawn(), HoeShard::ToastHandoff, FColor::Cyan, FString::Printf(TEXT("[ШАРД] Переход в зону %s…"), *TargetName));
		P->ClientTravel(Url, TRAVEL_Absolute, false);
	});
}

void UHoeShardSubsystem::AbortHandoff(APlayerController* PC, const FString& Why)
{
	FHoeShardPlayerTrack* Track = FindTrack(PC);
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (Track)
	{
		Track->bHandoffOut = false;
		Track->LastAttemptAt = GetWorld()->GetTimeSeconds();
	}
	if (Pawn)
	{
		HandedOffPawns.Remove(TWeakObjectPtr<const APawn>(Pawn));
		FreezePawn(Pawn, false);
		PushInsideOwnZone(Pawn);
	}
	++HandoffsAborted;
	UE_LOG(LogHoeShardTopology, Warning, TEXT("[SHARD] Граница закрыта для %s: %s — откат в %s"),
		Track ? *Track->PlayerId : TEXT("?"), *Why, *LocalZone.Name.ToString());
	Toast(Pawn, HoeShard::ToastHandoff, FColor::Orange, FString::Printf(TEXT("[ШАРД] Граница закрыта (%s)"), *Why));
}

// ------------------------------------------------------------------ диагностика

int32 UHoeShardSubsystem::DebugPushAcrossBorder(int32 PlayerIndex)
{
	if (!bActive)
	{
		return 0;
	}
	const float H = UHoeShardSettings::Get().HandoffHysteresisCm;
	const FHoeShardZoneDef* Right = FindNeighbourZone(1.0f);
	const FHoeShardZoneDef* Left = FindNeighbourZone(-1.0f);
	if (!Right && !Left)
	{
		UE_LOG(LogHoeShardTopology, Warning, TEXT("[SHARD] У зоны %s нет соседей в Zones"), *LocalZone.Name.ToString());
		return 0;
	}
	int32 Pushed = 0;
	int32 Index = 0;
	for (TPair<TWeakObjectPtr<APlayerController>, FHoeShardPlayerTrack>& It : Players)
	{
		const int32 MyIndex = Index++;
		APawn* Pawn = It.Key.IsValid() ? It.Key->GetPawn() : nullptr;
		if (!Pawn || It.Value.bHandoffOut || It.Value.bClaimInFlight || (PlayerIndex >= 0 && PlayerIndex != MyIndex))
		{
			continue;
		}
		FVector Loc = Pawn->GetActorLocation();
		Loc.X = Right ? LocalZone.MaxX + H + 300.0f : LocalZone.MinX - H - 300.0f;
		Pawn->TeleportTo(Loc + FVector(0.0f, 0.0f, 50.0f), Pawn->GetActorRotation(), false, false);
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(Pawn, TEXT("ShardDebugPush"));
		It.Value.ArrivedAt = -1000.0;
		It.Value.LastAttemptAt = -1000.0;
		++Pushed;
	}
	return Pushed;
}

void UHoeShardSubsystem::PingPongTick()
{
	const int32 Pushed = DebugPushAcrossBorder(-1);
	if (Pushed > 0)
	{
		UE_LOG(LogHoeShardTopology, Log, TEXT("[SHARD] Пинг-понг: %d игроков переброшены за границу %s"), Pushed, *LocalZone.Name.ToString());
	}
}

FString UHoeShardSubsystem::BuildStatusReport() const
{
	FString Out = FString::Printf(TEXT("[SHARD] Зона %s (%s) X ∈ [%.0f; %.0f) · %s:%d · метасервер %s %s · владелец региона: %s\n"),
		*LocalZone.Name.ToString(), *InstanceId, LocalZone.MinX, LocalZone.MaxX, *AdvertiseHost, AdvertisePort, *MetaServerUrl,
		bMetaServerOnline ? TEXT("на связи") : TEXT("НЕДОСТУПЕН"), IsRegionAuthority(GetWorld()) ? TEXT("да") : TEXT("нет"));
	Out += FString::Printf(TEXT("[SHARD] Игроков %d (пик %d, Iris-порог %d) · handoff out %d · in %d (ср. %d мс) · abort %d · claim-fail %d\n"),
		CountPlayers(), PeakPlayers, UHoeShardSettings::Get().IrisReviewClientThreshold, HandoffsOut, HandoffsIn,
		HandoffsIn > 0 ? ArrivalLatencySumMs / HandoffsIn : 0, HandoffsAborted, ClaimsFailed);
	Out += FString::Printf(TEXT("[SHARD] Кампания шарда: %lld (%s) · батч seq %lld%s"),
		ShardCampaignTotal, ShardCampaignByZone.IsEmpty() ? TEXT("—") : *ShardCampaignByZone, ReportSeq,
		InFlightReportBody.IsEmpty() ? TEXT("") : TEXT(" (ретрай в очереди)"));
	for (const TPair<TWeakObjectPtr<APlayerController>, FHoeShardPlayerTrack>& It : Players)
	{
		const APawn* Pawn = It.Value.Pawn.Get();
		Out += FString::Printf(TEXT("\n[SHARD]   %s: X=%.0f%s%s"), *It.Value.PlayerId, Pawn ? Pawn->GetActorLocation().X : 0.0,
			It.Value.bHandoffOut ? TEXT(" · уходит") : TEXT(""), It.Value.bClaimInFlight ? TEXT(" · claim…") : TEXT(""));
	}
	return Out;
}
