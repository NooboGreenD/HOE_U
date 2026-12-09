#include "Visual/HoeSmokeSource.h"

#include "Visual/HoeSmokeTrailComponent.h"

AHoeSmokeSource::AHoeSmokeSource()
{
	Smoke = CreateDefaultSubobject<UHoeSmokeTrailComponent>(TEXT("Smoke"));
	RootComponent = Smoke;
}

void AHoeSmokeSource::BeginPlay()
{
	Super::BeginPlay();
	Smoke->SetPower(Power);
}
