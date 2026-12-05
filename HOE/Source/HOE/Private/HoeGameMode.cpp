#include "HoeGameMode.h"
#include "Character/HoeCharacter.h"

AHoeGameMode::AHoeGameMode()
{
	DefaultPawnClass = AHoeCharacter::StaticClass();
}
