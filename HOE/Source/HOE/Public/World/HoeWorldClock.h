#pragma once

#include "GameFramework/Actor.h"
#include "Weather/HoeWeatherDirector.h"
#include "HoeWorldClock.generated.h"

/** Часть суток: подпись под малой картой и сообщения о смене. */
UENUM(BlueprintType)
enum class EHoeDayPart : uint8
{
	Night,
	Dawn,
	Day,
	Dusk
};

/**
 * Часы и календарь мира (docs/06 §5, docs/02 §2).
 * Сутки идут 2 часа реального времени: день 06:00-20:00 = 70 минут, ночь = 50 минут. Неделя мира: Мельница, 11 дней.
 * Время считается от UTC, поэтому на всех серверах оно одно и идёт между запусками. Клиенты считают его сами от времени сервера.
 * По этим часам идут Резонанс (AHoeWeatherDirector) и небо (AHoeAshwoodAtmosphere).
 */
UCLASS()
class HOE_API AHoeWorldClock : public AActor
{
	GENERATED_BODY()

public:
	static constexpr double SunriseHour = 6.0;
	static constexpr double SunsetHour = 20.0;
	static constexpr int32 DaysInMill = 11;
	/** Год в 33 Мельницы [предложение, docs/08]. */
	static constexpr int32 MillsInYear = 33;
	static constexpr int32 FirstYear = 700;

	AHoeWorldClock();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static AHoeWorldClock* Find(const UWorld* World);
	/** Только сервер. */
	static AHoeWorldClock* GetOrSpawn(UWorld* World);

	/** Дни от начала 700 года, дробная часть: время суток. */
	double GetWorldDays() const;
	double GetHour() const { return GetHourOf(GetWorldDays()); }
	EHoeDayPart GetDayPart() const;
	/** Угол солнца на его круге: 0 восход, 180 закат, 270 середина ночи. */
	double GetSunAngle() const;

	/** Прилив Мельницы: с 18:00 одиннадцатого дня до 06:00, Резонанс на ступень выше. */
	static bool IsTideAt(double WorldDays);
	/** Одиннадцатый день, от рассвета до рассвета: нелётный (docs/22 §6). */
	static bool IsMillDayAt(double WorldDays);
	static EHoeResonanceState GetScheduledResonance(double WorldDays);

	FString FormatTime() const;
	FString FormatDate() const;
	/** Когда Резонанс сменится по расписанию и когда прилив Мельницы. */
	FString FormatForecast() const;
	static FString FormatTimeOf(double WorldDays);
	static const TCHAR* GetDayPartName(EHoeDayPart Part);

	/** Проверка и события (сервер): hoe.Time, hoe.Day, hoe.TimeSpeed. */
	void SetWorldDays(double NewDays);
	void SetSpeed(double NewSpeed);

protected:
	virtual void BeginPlay() override;

private:
	static double GetHourOf(double WorldDays) { return FMath::Frac(WorldDays) * 24.0; }
	double GetServerSeconds() const;
	void WatchDayPart();
    void UpdateStandardRailHeadlamps();

	UPROPERTY(Replicated)
	double AnchorDays = 0.0;

	UPROPERTY(Replicated)
	double AnchorSeconds = 0.0;

	UPROPERTY(Replicated)
	double DaysPerSecond = 0.0;

	EHoeDayPart ShownPart = EHoeDayPart::Day;
	bool bPartKnown = false;
	FTimerHandle PartTimer;
    FTimerHandle RailLampTimer;
};
