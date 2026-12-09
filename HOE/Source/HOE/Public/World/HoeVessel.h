#pragma once

#include "GameFramework/Actor.h"
#include "HoeVessel.generated.h"

class ACharacter;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * Судно, по которому ходят на ходу: паром (AHoeFerry) и дирижабль-лайнер (AHoeAirship).
 * Место судна считается только от времени мира, по сети оно не идёт. Пассажиров судно переносит само, вместе с собой.
 */
UCLASS(Abstract)
class HOE_API AHoeVessel : public AActor
{
	GENERATED_BODY()

public:
	AHoeVessel();

	/** Судно, на борту которого персонаж; nullptr, если он не на судне. */
	static AHoeVessel* FindUnder(const AActor* Character);

	/** Модель SM_Kit_*, на которой стоят: её грузит и выделенный сервер, поэтому не через FHoeArtKit. */
	static UStaticMesh* LoadKit(const FString& Name);

	bool IsAboard(const FVector& Location) const { return Holds(GetActorTransform().InverseTransformPosition(Location)); }
	float GetSpeedCm() const { return SpeedCm; }
	/** На таком ходу прыжок и рывок запрещены: в полёте палуба уходит из-под ног. */
	bool IsFast() const { return SpeedCm > 1000.0f; }
	/** Строка для пассажира: куда идёт и сколько осталось. */
	virtual FString GetBoardText() const { return FString(); }

protected:
	/** Точка в осях судна внутри палуб. */
	virtual bool Holds(const FVector& Local) const { return false; }

	UStaticMeshComponent* MakePart(const FName Name, const FVector& At, double Yaw = 0.0);
	/** Встать на новое место вместе с пассажирами. bCarry: ложь при первой расстановке. */
	void MoveTo(const FTransform& New, bool bCarry, float DeltaSeconds);
	TArray<ACharacter*> GetPlayers() const;
	/** Только сервер. */
	void SpawnBench(const FVector& At, double Yaw);
	/** Только сервер: поставить на ноги в этом месте. */
	static void Place(ACharacter& Char, const FVector& Feet, const TCHAR* Reason);

private:
	void Carry(const FTransform& Old, const FTransform& New);

	float SpeedCm = 0.0f;
};
