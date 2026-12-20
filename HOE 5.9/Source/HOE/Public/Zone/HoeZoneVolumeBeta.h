#pragma once

#include "Zone/HoeZoneVolume.h"
#include "HoeZoneVolumeBeta.generated.h"

/** Вторая зона тестовой пары (имя в CDO — без отложенного спавна). */
UCLASS()
class HOE_API AHoeZoneVolumeBeta : public AHoeZoneVolume
{
	GENERATED_BODY()

public:
	AHoeZoneVolumeBeta();
};
