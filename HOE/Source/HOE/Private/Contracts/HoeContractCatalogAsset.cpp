#include "Contracts/HoeContractCatalogAsset.h"

void UHoeContractCatalogAsset::PopulateFromDefaultCatalog()
{
#if WITH_EDITOR
	Modify();
#endif
	FHoeContractLibrary::BuildDefaultCatalog(Contracts);
}
