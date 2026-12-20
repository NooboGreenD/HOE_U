#pragma once

#include "CoreMinimal.h"
#include "Math/RandomStream.h"
#include "Subsystems/WorldSubsystem.h"
#include "HoeLoadClientSubsystem.generated.h"

/**
 * Автопилот безголового клиента нагрузки для шард-теста 1–3k CCU (Спринт 31 / F4.6, docs/16 §7.4).
 *
 * Без него безголовый клиент (`-game -nullrhi`) стоит на месте: сервер почти не получает ServerMove,
 * и тест занижает входящий трафик и стоимость симуляции движения. С `-HoeLoadClient` клиент блуждает
 * как живой игрок: случайное направление каждые 3–7 с, редкие прыжки, возврат к точке появления,
 * если ушёл дальше радиуса. Движение — обычный AddMovementInput, поэтому анти-чит (Спринт 29) его не трогает.
 *
 * - Только Game-мир (не PIE) и только сетевой клиент (NM_Client); на сервере и в редакторе не создаётся.
 * - Командная строка: -HoeLoadClient (включить), -HoeLoadRadius=2500 (см, радиус блуждания вокруг появления),
 *   -HoeLoadIdlePct=20 (доля «стоящих» отрезков, 0–90).
 * - После handoff (Спринт 30) клиент грузит новый мир; подсистема создаётся заново и продолжает.
 */
UCLASS()
class HOE_API UHoeLoadClientSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	void PickNextLeg(const FVector& PawnLocation);

	bool bActive = false;
	bool bAnchorSet = false;
	bool bIdleLeg = false;
	bool bJumpHeld = false;
	FVector Anchor = FVector::ZeroVector;
	FVector LegDirection = FVector::ForwardVector;
	double LegEndsAt = 0.0;
	double NextJumpAt = 0.0;
	double JumpReleaseAt = 0.0;
	float RadiusCm = 2500.0f;
	int32 IdlePct = 20;
	FRandomStream Rng;
};
