#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeFerry.generated.h"

class ACharacter;
class UHoeSmokeTrailComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/** Стоянки паромной линии с запада на восток. */
enum class EHoeFerryStop : int8
{
	AtSea = -1,
	West = 0,
	Isle = 1,
	East = 2
};

/**
 * Паром Поморской пароходной компании (ref-101, docs/06 §3.16.1, docs/41 §6.11).
 * Линий две: Полукружье - Таможенный остров и остров - Мглистая Пристань. На первой четыре судна, на второй два.
 * Судно отходит раз в GetSlotMinutes: SailMinutes в пути, остальное у причала. Западная линия длиннее, её рейс равен двум восточным,
 * поэтому к острову она всегда приходит вместе с восточным паромом. На острове пассажир пересаживается.
 * Место судна считается только от времени, поэтому сервер и клиенты ведут его сами, по сети оно не идёт.
 * Пассажиры ходят по палубам: паром переносит каждого вместе с собой. На борт пускают по билету (AHoeFerryStop).
 * Рейс, который по расписанию выходит в Явь, идёт без пассажиров: останься судно у причала, занял бы его место следующий паром.
 */
UCLASS()
class HOE_API AHoeFerry : public AActor
{
	GENERATED_BODY()

public:
	AHoeFerry();

	virtual void Tick(float DeltaSeconds) override;

	/** От отхода до отхода одного судна, минуты мира. Час мира идёт 5 минут. */
	static constexpr double GetSlotMinutes(int32 InLine) { return InLine == 0 ? 960.0 : 480.0; }
	static constexpr double KeyMinutes = 0.4;
	static constexpr int32 TicketWheels = 15;
	static FName TicketId() { return TEXT("FerryTicket"); }
	/** Талон на пересадку: его дают на острове тем, кто приплыл по билету. */
	static FName TransferId() { return TEXT("FerryTransfer"); }

	/** Паром, на борту которого персонаж; nullptr, если он не на пароме. */
	static AHoeFerry* FindUnder(const AActor* Character);

	/** Когда это судно в следующий раз отойдёт от причала, дни мира. */
	double GetNextDeparture(EHoeFerryStop From, double WorldDays) const;

	bool IsAboard(const FVector& Location) const;
	EHoeFerryStop GetStop() const { return Stop; }
	float GetSpeedCm() const { return SpeedCm; }
	/** На таком ходу прыжок и рывок запрещены: в полёте палуба уходит из-под ног. */
	bool IsFast() const { return SpeedCm > 1000.0f; }
	/** Строка для пассажира: куда идёт и сколько осталось. */
	FString GetBoardText() const;
	static const TCHAR* GetStopTitle(EHoeFerryStop Stop);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	FString ShipName = TEXT("Мгла");

	/** 0: Полукружье - остров, 1: остров - Мглистая Пристань. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry", meta = (ClampMin = "0", ClampMax = "1"))
	int32 Line = 0;

	/** Суда 0 и 1 отходят вместе с разных концов линии. Суда 2 и 3 так же, но посередине между их рейсами. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	int32 ShipIndex = 0;

	/** Путь на восток и на запад через каждые KeyMinutes от отхода: X, Y и курс в градусах без скачков через 360. Считает tools/world/east_settlements.py. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	TArray<FVector> Eastbound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	TArray<FVector> Westbound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	float SailMinutes = 360.0f;

	/** Место на причале у кассы: западный и восточный конец линии. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	TArray<FVector> Landings;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Ferry")
	TObjectPtr<UStaticMeshComponent> Hull;

protected:
	virtual void BeginPlay() override;

private:
	struct FState
	{
		bool bEast = true;
		/** Минуты от отхода. */
		double Minute = 0.0;
		EHoeFerryStop Stop = EHoeFerryStop::AtSea;
	};

	int64 GetSlot(double WorldDays) const;
	double GetSlotStart(int64 Slot) const;
	bool IsEmptyRun(int64 Slot) const;
	bool IsEastbound(int64 Slot) const { return (Slot + ShipIndex) % 2 == 0; }
	EHoeFerryStop GetEnd(bool bEastEnd) const { return static_cast<EHoeFerryStop>(Line + (bEastEnd ? 1 : 0)); }
	FVector GetLanding(EHoeFerryStop At) const;
	FState StateAt(double WorldDays) const;
	FTransform PoseAt(const FState& State) const;

	void Carry(const FTransform& Old, const FTransform& New);
	void ShowDock();
	TArray<ACharacter*> GetPlayers() const;
	// Только сервер.
	void SpawnBenches();
	void WatchPassengers();
	void Depart(EHoeFerryStop From, bool bEmptyRun);
	void Arrive();
	void PutAshore(ACharacter& Char, EHoeFerryStop At, const FColor& Color, const FString& Text) const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TObjectPtr<UStaticMeshComponent> Gangway;

	/** Калитки фальшборта: левая и правая. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TArray<TObjectPtr<UStaticMeshComponent>> Gates;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TArray<TObjectPtr<UPointLightComponent>> Lamps;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TArray<TObjectPtr<UHoeSmokeTrailComponent>> Smoke;

	/** Чей билет погашен на этот рейс; кто сошёл на причал, тот из списка выходит. */
	TSet<TWeakObjectPtr<ACharacter>> Paid;

	EHoeFerryStop Stop = EHoeFerryStop::AtSea;
	float SpeedCm = 0.0f;
	float WatchIn = 0.0f;
	bool bPlaced = false;
	double WheelAngle = 0.0;
};

/** Касса парома на причале: палубный билет за AHoeFerry::TicketWheels, в подсказке ближайшие рейсы. */
UCLASS()
class HOE_API AHoeFerryStop : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeFerryStop();

	virtual void Interact(APawn* Interactor) override;

	FString GetPromptText() const;

	/** Линия, как у AHoeFerry, и её конец. На острове у каждой линии свой причал и своя касса. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry", meta = (ClampMin = "0", ClampMax = "1"))
	int32 Line = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Ferry")
	bool bEastEnd = false;

private:
	FString GetTimes() const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TObjectPtr<UStaticMeshComponent> BoothBody;
};

/** Карта пролива у кассы: огоньки на листе стоят там, где сейчас паромы. E открывает её во весь экран. Лицом к +Y, начало на земле. */
UCLASS()
class HOE_API AHoeFerryMap : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeFerryMap();

	virtual bool CanInteract(const APawn* Interactor) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void BuildSheet();
	void UpdatePins();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Ferry")
	TObjectPtr<UStaticMeshComponent> Board;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Sheet;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Pins;

	FTimerHandle PinTimer;
};
