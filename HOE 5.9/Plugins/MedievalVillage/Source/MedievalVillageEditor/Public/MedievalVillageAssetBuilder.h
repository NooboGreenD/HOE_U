#pragma once

#include "CoreMinimal.h"

/** Creates missing project assets; upgrades only missing parameters in the standard graph. */
class MEDIEVALVILLAGEEDITOR_API FMedievalVillageAssetBuilder
{
public:
    static bool CreateAssets(bool bVerbose = true);
    static bool HasProjectAssets();
};
