#include "HoeGameMode.h"
#include "Character/HoeCharacter.h"
#include "HoeHUD.h"

AHoeGameMode::AHoeGameMode()
{
	DefaultPawnClass = AHoeCharacter::StaticClass();
	HUDClass = AHoeHUD::StaticClass();
}
