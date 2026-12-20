#pragma once

#include "World/HoeVessel.h"
#include "HoeAirship.generated.h"

class AHoeAirMast;
class UHoeSmokeTrailComponent;
class UPointLightComponent;

/** Стоянка лайнера в служебных сутках. */
USTRUCT(BlueprintType)
struct FHoeAirCall
{
	GENERATED_BODY()

	/** Код мачты, AHoeAirMast::Code. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	FName Mast;

	/** Минуты мира от 06:00. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	float FromMinute = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	float ToMinute = 0.0f;
};

/**
 * Рейсовый дирижабль Воздушного бюро (docs/22 §3.5, docs/44). Путь и расписание считает tools/world/airways.py.
 * Круг линии занимает служебные сутки, от рассвета до рассвета; второй лайнер линии идёт тем же путём на полсуток позже.
 * В нелётный одиннадцатый день Мельницы все стоят у мачт. Билет годен, пока пассажир не сошёл.
 */
UCLASS()
class HOE_API AHoeAirship : public AHoeVessel
{
	GENERATED_BODY()

public:
	AHoeAirship();

	virtual void Tick(float DeltaSeconds) override;
	virtual FString GetBoardText() const override;

	static constexpr int32 TicketWheels = 60;
	static FName TicketId() { return TEXT("AirTicket"); }

	struct FDeparture
	{
		double WorldDays = 0.0;
		FName To;
	};
	/** Ближайшие отходы от этой мачты, по одному на направление. */
	void AddDepartures(FName Mast, double WorldDays, TArray<FDeparture>& Out) const;

	/** Код мачты, у которой стоит; None в полёте. */
	UFUNCTION(BlueprintPure, Category = "HOE|Air")
	FName GetDockedAt() const { return Calls.IsValidIndex(Docked) ? Calls[Docked].Mast : FName(); }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	FString ShipName;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	FString LineTitle;

	/** 0 или 1: второй на полсуток позже. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	int32 ShipIndex = 0;

	/** X, Y, Z и курс без скачков через 360 на каждую минуту служебных суток, 1441 штука. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	TArray<FVector4> Keys;

	/** По порядку. Первая и последняя: одна стоянка, разрезанная рассветом. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	TArray<FHoeAirCall> Calls;

protected:
	virtual void BeginPlay() override;
	virtual bool Holds(const FVector& Local) const override;

private:
	double GetMinute(double WorldDays) const;
	int32 FindCall(double Minute) const;
	FTransform PoseAt(double Minute) const;
	void ShowDock();
	// Только сервер.
	void Depart(FName From);
	void Arrive();
	void WatchPassengers();
	void PutOff(ACharacter& Char, FName At, const FColor& Color, const FString& Text) const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Hull;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Propeller;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Gate;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Plank;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TArray<TObjectPtr<UPointLightComponent>> Lamps;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UHoeSmokeTrailComponent>> Smoke;

	/** Чей билет погашен. */
	TSet<TWeakObjectPtr<ACharacter>> Paid;

	int32 Docked = INDEX_NONE;
	float WatchIn = 0.0f;
	bool bPlaced = false;
	double PropAngle = 0.0;
};
