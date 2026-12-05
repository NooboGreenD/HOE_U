#pragma once

#include "GameFramework/HUD.h"
#include "HoeHUD.generated.h"

class UHoeCombatComponent;
class UHoeHealthComponent;
class UHoeStaminaComponent;

/**
 * Прототипный HUD (спринт 5): бары HP/стамины, состояние FSM, прицел.
 * Рисуется локально на каждом клиенте из реплицированных значений — сеть-совместим.
 */
UCLASS()
class HOE_API AHoeHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	void DrawBar(float X, float Y, float Width, float Height, float Ratio, const FLinearColor& Fill, const FLinearColor& Background);
};
