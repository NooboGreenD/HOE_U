#pragma once

#include "Zone/HoeZoneVolume.h"
#include "HoeFrontierZone.generated.h"

/** Фронтир Капища Углей: закон пограничья, бой по флагу (docs/06 §3.14). Границу не рисует. */
UCLASS()
class HOE_API AHoeFrontierZone : public AHoeZoneVolume
{
	GENERATED_BODY()

public:
	AHoeFrontierZone();
};
