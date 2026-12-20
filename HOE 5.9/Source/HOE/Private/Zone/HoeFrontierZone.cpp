#include "Zone/HoeFrontierZone.h"

#include "Components/StaticMeshComponent.h"

AHoeFrontierZone::AHoeFrontierZone()
{
	ZoneName = TEXT("EmberFrontier");
	ZoneRadiusCm = 45000.0f;
	SecurityRule = EHoeZoneSecurityRule::FlaggedBorder;
	VisualMesh->SetHiddenInGame(true);
	VisualMesh->SetVisibility(false);
	bAlwaysRelevant = true;
}
