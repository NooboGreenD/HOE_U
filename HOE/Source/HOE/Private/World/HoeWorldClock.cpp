#include "World/HoeWorldClock.h"
#include "Character/HoeCharacter.h"
#include "Settings/HoeCombatSettings.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "HAL/IConsoleManager.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "HOEStandardRailVehicles.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeClock, Log, All);

namespace
{
	constexpr double AlarmFromHour = 23.0;
	constexpr double AlarmToHour = 3.0;
	constexpr double TideFromHour = 18.0;

	double GetDaySeconds()
	{
		return FMath::Max(1.0, static_cast<double>(UHoeCombatSettings::Get().DayLengthMinutes)) * 60.0;
	}

	int32 GetMillDay(double WorldDays)
	{
		return static_cast<int32>(FMath::FloorToInt64(WorldDays) % AHoeWorldClock::DaysInMill) + 1;
	}

	FString FormatHour(double WorldDays)
	{
		const int32 Minutes = FMath::FloorToInt32(FMath::Frac(WorldDays) * 24.0 * 60.0 + 1.0e-4);
		return FString::Printf(TEXT("%02d:%02d"), Minutes / 60 % 24, Minutes % 60);
	}

	void RunOnClock(const TArray<FString>& Args, UWorld* World, TFunctionRef<void(AHoeWorldClock&, double)> Action)
	{
		AHoeWorldClock* Clock = AHoeWorldClock::Find(World);
		if (Clock && Clock->HasAuthority() && Args.Num() > 0)
		{
			Action(*Clock, FCString::Atod(*Args[0]));
			UE_LOG(LogHoeClock, Log, TEXT("[HOE] Часы мира: %s, %s"), *Clock->FormatTime(), *Clock->FormatDate());
		}
	}

	FAutoConsoleCommandWithWorldAndArgs CmdTime(TEXT("hoe.Time"), TEXT("Час суток мира: hoe.Time 21.5"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunOnClock(Args, World, [](AHoeWorldClock& Clock, double Value)
			{
				Clock.SetWorldDays(FMath::FloorToDouble(Clock.GetWorldDays()) + FMath::Clamp(Value, 0.0, 23.999) / 24.0);
			});
		}), ECVF_Cheat);

	FAutoConsoleCommandWithWorldAndArgs CmdDay(TEXT("hoe.Day"), TEXT("День Мельницы от 1 до 11, вечером 11-го прилив: hoe.Day 11"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunOnClock(Args, World, [](AHoeWorldClock& Clock, double Value)
			{
				const double Now = Clock.GetWorldDays();
				Clock.SetWorldDays(Now + FMath::Clamp(FMath::RoundToInt32(Value), 1, AHoeWorldClock::DaysInMill) - GetMillDay(Now));
			});
		}), ECVF_Cheat);

	FAutoConsoleCommandWithWorldAndArgs CmdSpeed(TEXT("hoe.TimeSpeed"), TEXT("Ход часов мира, 1 = обычный: hoe.TimeSpeed 60"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			RunOnClock(Args, World, [](AHoeWorldClock& Clock, double Value) { Clock.SetSpeed(Value); });
		}), ECVF_Cheat);
}

AHoeWorldClock::AHoeWorldClock()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeWorldClock::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeWorldClock, AnchorDays);
	DOREPLIFETIME(AHoeWorldClock, AnchorSeconds);
	DOREPLIFETIME(AHoeWorldClock, DaysPerSecond);
}

AHoeWorldClock* AHoeWorldClock::Find(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<AHoeWorldClock> It(World); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}

AHoeWorldClock* AHoeWorldClock::GetOrSpawn(UWorld* World)
{
	AHoeWorldClock* Clock = Find(World);
	if (!Clock && World && World->GetNetMode() != NM_Client)
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Clock = World->SpawnActor<AHoeWorldClock>(Params);
	}
	return Clock;
}

void AHoeWorldClock::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		const double Since = (FDateTime::UtcNow() - FDateTime(2026, 12, 1)).GetTotalSeconds();
		double Days = FMath::Max(0.0, Since / GetDaySeconds());
		const float StartHour = UHoeCombatSettings::Get().StartHour;
		if (StartHour >= 0.0f)
		{
			Days = FMath::FloorToDouble(Days) + FMath::Min(static_cast<double>(StartHour), 23.999) / 24.0;
		}
		DaysPerSecond = 1.0 / GetDaySeconds();
		SetWorldDays(Days);
		UE_LOG(LogHoeClock, Log, TEXT("[HOE] Часы мира: %s, %s. %s"), *FormatTime(), *FormatDate(), *FormatForecast());
	}
	if (HasAuthority())GetWorldTimerManager().SetTimer(RailLampTimer,this,&AHoeWorldClock::UpdateStandardRailHeadlamps,1.0f,true);
	if (GetNetMode() != NM_DedicatedServer)
	{
		GetWorldTimerManager().SetTimer(PartTimer, this, &AHoeWorldClock::WatchDayPart, 1.0f, true);
	}
}

void AHoeWorldClock::UpdateStandardRailHeadlamps()
{
    if(!HasAuthority()||!GetWorld())return;
    const double Hour=GetHour();
    for(TActorIterator<AHOEStandardRailVehicle> It(GetWorld());It;++It)It->UpdateHeadlampFromWorldHour(Hour);
}
double AHoeWorldClock::GetServerSeconds() const
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GameState = World ? World->GetGameState() : nullptr;
	return GameState ? GameState->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0;
}

double AHoeWorldClock::GetWorldDays() const
{
	return FMath::Max(0.0, AnchorDays + (GetServerSeconds() - AnchorSeconds) * DaysPerSecond);
}

void AHoeWorldClock::SetWorldDays(double NewDays)
{
	AnchorDays = FMath::Max(0.0, NewDays);
	AnchorSeconds = GetServerSeconds();
}

void AHoeWorldClock::SetSpeed(double NewSpeed)
{
	SetWorldDays(GetWorldDays());
	DaysPerSecond = FMath::Max(0.0, NewSpeed) / GetDaySeconds();
}

EHoeDayPart AHoeWorldClock::GetDayPart() const
{
	const double Hour = GetHour();
	return Hour < 5.0 || Hour >= 21.0 ? EHoeDayPart::Night : Hour < 8.0 ? EHoeDayPart::Dawn : Hour < 18.0 ? EHoeDayPart::Day : EHoeDayPart::Dusk;
}

double AHoeWorldClock::GetSunAngle() const
{
	const double Hour = GetHour();
	if (Hour >= SunriseHour && Hour < SunsetHour)
	{
		return 180.0 * (Hour - SunriseHour) / (SunsetHour - SunriseHour);
	}
	return 180.0 + 180.0 * FMath::Fmod(Hour - SunsetHour + 24.0, 24.0) / (24.0 - SunsetHour + SunriseHour);
}

bool AHoeWorldClock::IsMillDayAt(double WorldDays)
{
	// Ночь после одиннадцатого дня относится к нему, поэтому счёт идёт от восхода.
	const double FromSunrise = WorldDays - SunriseHour / 24.0;
	return FromSunrise >= 0.0 && GetMillDay(FromSunrise) == DaysInMill;
}

bool AHoeWorldClock::IsTideAt(double WorldDays)
{
	return IsMillDayAt(WorldDays) && GetHourOf(WorldDays - SunriseHour / 24.0) >= TideFromHour - SunriseHour;
}

EHoeResonanceState AHoeWorldClock::GetScheduledResonance(double WorldDays)
{
	const double Hour = GetHourOf(WorldDays);
	const int32 Step = (Hour >= AlarmFromHour || Hour < AlarmToHour ? 1 : 0) + (IsTideAt(WorldDays) ? 1 : 0);
	return static_cast<EHoeResonanceState>(Step);
}

FString AHoeWorldClock::FormatTimeOf(double WorldDays)
{
	return FormatHour(WorldDays);
}

FString AHoeWorldClock::FormatTime() const
{
	return FormatHour(GetWorldDays());
}

FString AHoeWorldClock::FormatDate() const
{
	const double Days = GetWorldDays();
	const int64 Mill = FMath::FloorToInt64(Days) / DaysInMill;
	return FString::Printf(TEXT("%d-й день %d-й Мельницы, %d л.П."), GetMillDay(Days), static_cast<int32>(Mill % MillsInYear) + 1,
		FirstYear + static_cast<int32>(Mill / MillsInYear));
}

FString AHoeWorldClock::FormatForecast() const
{
	const double Now = GetWorldDays();
	const EHoeResonanceState Current = GetScheduledResonance(Now);
	const int64 FirstHour = FMath::FloorToInt64(Now * 24.0) + 1;
	FString Next;
	FString Tide;
	if (IsTideAt(Now))
	{
		Tide = TEXT("идёт прилив Мельницы");
	}
	for (int64 Hour = FirstHour; Hour <= FirstHour + DaysInMill * 24 && (Next.IsEmpty() || Tide.IsEmpty()); ++Hour)
	{
		const double At = (Hour + 0.01) / 24.0;
		if (Next.IsEmpty() && GetScheduledResonance(At) != Current)
		{
			Next = FString::Printf(TEXT("%s с %s"), AHoeWeatherDirector::GetStateName(GetScheduledResonance(At)), *FormatHour(Hour / 24.0));
		}
		if (Tide.IsEmpty() && IsTideAt(At))
		{
			const int32 Away = static_cast<int32>(FMath::FloorToInt64(At) - FMath::FloorToInt64(Now));
			Tide = Away == 0 ? FString(TEXT("прилив Мельницы сегодня с 18:00")) : FString::Printf(TEXT("прилив Мельницы через %d дн."), Away);
		}
	}
	return Next + TEXT(", ") + Tide;
}

const TCHAR* AHoeWorldClock::GetDayPartName(EHoeDayPart Part)
{
	switch (Part)
	{
		case EHoeDayPart::Dawn: return TEXT("Утро");
		case EHoeDayPart::Day:  return TEXT("День");
		case EHoeDayPart::Dusk: return TEXT("Вечер");
		default:                return TEXT("Ночь");
	}
}

void AHoeWorldClock::WatchDayPart()
{
	if (DaysPerSecond <= 0.0)
	{
		return;
	}
	const EHoeDayPart Part = GetDayPart();
	if (bPartKnown && Part != ShownPart)
	{
		const TCHAR* Text = Part == EHoeDayPart::Dawn ? TEXT("Светает. Ночь позади")
			: Part == EHoeDayPart::Day ? TEXT("День: дороги спокойны до вечера")
			: Part == EHoeDayPart::Dusk ? (IsTideAt(GetWorldDays()) ? TEXT("Вечер. Мельница близко: прилив Резонанса до рассвета") : TEXT("Вечер: в окнах зажигают огни"))
			: TEXT("Ночь. В 23:00 начнётся Тревога");
		AHoeCharacter::PushLocalPlayerToast(GetWorld(), 152, 5.0f, Part == EHoeDayPart::Night ? FColor(150, 180, 230) : FColor(240, 190, 110), Text);
	}
	ShownPart = Part;
	bPartKnown = true;
}
