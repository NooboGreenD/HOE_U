#include "Visual/HoeArtKit.h"
#include "World/HoePulseSled.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

UStaticMesh* FHoeArtKit::Load(const UWorld* World, const FString& ShortName)
{
	if (!World || World->GetNetMode() == NM_DedicatedServer)
	{
		return nullptr;
	}
	const FString Package = ShortName.StartsWith(TEXT("/")) ? ShortName : TEXT("/Game/HOE/Art/Kit/Meshes/") + ShortName;
	const FString Path = Package + TEXT(".") + FPaths::GetBaseFilename(Package);
	return LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
}

UStaticMeshComponent* FHoeArtKit::Dress(
	AActor* Owner,
	USceneComponent* Parent,
	const FString& ShortName,
	const FTransform& Offset,
	TConstArrayView<UStaticMeshComponent*> Hide)
{
	UStaticMesh* Mesh = (Owner && Parent) ? Load(Owner->GetWorld(), ShortName) : nullptr;
	if (!Mesh)
	{
		return nullptr;
	}

	UStaticMeshComponent* Visual = NewObject<UStaticMeshComponent>(Owner, NAME_None, RF_Transient);
	Visual->SetMobility(EComponentMobility::Movable);
	Visual->SetStaticMesh(Mesh);
	Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Visual->SetGenerateOverlapEvents(false);
	Visual->SetCanEverAffectNavigation(false);
	Visual->SetUsingAbsoluteScale(true);
	Visual->SetupAttachment(Parent);
	Visual->SetRelativeTransform(Offset);
	Visual->RegisterComponent();

	for (UStaticMeshComponent* Greybox : Hide)
	{
		if (Greybox)
		{
			Greybox->SetHiddenInGame(true);
		}
	}
	return Visual;
}

bool FHoeArtKit::SwapMesh(UStaticMeshComponent* Component, const FString& ShortName, const FTransform& RelativeTransform)
{
	UStaticMesh* Mesh = Component ? Load(Component->GetWorld(), ShortName) : nullptr;
	if (!Mesh)
	{
		return false;
	}
	Component->SetStaticMesh(Mesh);
	Component->SetRelativeTransform(RelativeTransform);
	return true;
}

void FHoeArtKit::SetSlotSwatch(UStaticMeshComponent* Component, FName Slot, TOptional<EHoePaletteSwatch> Swatch)
{
	const int32 Index = Component ? Component->GetMaterialIndex(Slot) : INDEX_NONE;
	if (Index != INDEX_NONE)
	{
		Component->SetMaterial(Index, Swatch.IsSet() ? FHoePaletteHelper::ResolveSwatchMaterial(Component->GetWorld(), Swatch.GetValue()) : nullptr);
	}
}

void FHoeArtKit::DressInteractable(AActor* Interactable)
{
	struct FKitRow
	{
		const TCHAR* ClassName;
		const TCHAR* Mesh;
		/** Высота пола относительно начала актора. */
		float FloorZ;
		/** Прячутся кубы, в имени которых есть одна из подстрок через запятую; пусто: все. */
		const TCHAR* HideParts;
	};
	static const FKitRow Rows[] =
	{
		{ TEXT("HoeCraftingBench"),          TEXT("SM_Kit_Workbench"),        0.0f,   TEXT("") },
		{ TEXT("HoeAuctionKiosk"),           TEXT("SM_Kit_AuctionKiosk"),     -48.0f, TEXT("") },
		{ TEXT("HoeGuildChest"),             TEXT("SM_Kit_GuildChest"),       -39.0f, TEXT("") },
		{ TEXT("HoeTelegraphPost"),          TEXT("SM_Kit_Telegraph"),        -48.0f, TEXT("") },
		{ TEXT("HoeContractBoard"),          TEXT("SM_Kit_ContractBoard"),    -54.0f, TEXT("") },
		{ TEXT("HoeTavernCounter"),          TEXT("SM_Kit_TavernCounter"),    -54.0f, TEXT("") },
		{ TEXT("HoeInfirmaryTable"),         TEXT("SM_Kit_InfirmaryTable"),   -54.0f, TEXT("") },
		{ TEXT("HoeTrainControlLever"),      TEXT("SM_Kit_ControlLever"),     -54.0f, TEXT("") },
		{ TEXT("HoeTrainMap"),               TEXT("SM_Kit_TrainMap"),         0.0f,   TEXT("") },
		{ TEXT("HoeRailSwitch"),             TEXT("SM_Kit_ControlLever"),     -54.0f, TEXT("") },
		{ TEXT("HoeStationSignal"),          TEXT("SM_Kit_StationSignal"),    -54.0f, TEXT("") },
		{ TEXT("HoeCampaignChronicleBoard"), TEXT("SM_Kit_ChronicleBoard"),   -65.0f, TEXT("") },
		{ TEXT("HoeSurveyBeacon"),           TEXT("SM_Kit_SurveyBeacon"),     0.0f,   TEXT("") },
		{ TEXT("HoeSynodShrine"),            TEXT("SM_Kit_SynodShrine"),      0.0f,   TEXT("") },
		{ TEXT("HoeEmberPillar"),            TEXT("SM_Kit_EmberPillar"),      0.0f,   TEXT("") },
		{ TEXT("HoeCandleStall"),            TEXT("SM_Kit_CandleStall"),      0.0f,   TEXT("") },
		{ TEXT("HoeLicenceDesk"),            TEXT("SM_Kit_LicenceDesk"),      0.0f,   TEXT("") },
		{ TEXT("HoeVeinCut"),                TEXT("SM_Kit_VeinCut"),          0.0f,   TEXT("") },
		{ TEXT("HoePulseSledStop"),          TEXT("SM_Kit_PulseSled"),        0.0f,   TEXT("") },
		{ TEXT("HoePulseSled"),              TEXT("SM_Kit_PulseSled"),        0.0f,   TEXT("") },
		{ TEXT("HoeCablewayStop"),           TEXT("SM_Kit_CableCabin"),       0.0f,   TEXT("") },
		{ TEXT("HoeFerryStop"),              TEXT("SM_Kit_FerryStop"),        0.0f,   TEXT("") },
		{ TEXT("HoeFerryMap"),               TEXT("SM_Kit_FerryMap"),         0.0f,   TEXT("") },
		{ TEXT("HoeSteamBarrel"),            TEXT("SM_Kit_SteamBarrel"),      -45.0f, TEXT("") },
		{ TEXT("HoeSteamVent"),              TEXT("SM_Kit_SteamVent"),        0.0f,   TEXT("") },
		{ TEXT("HoeResourceNode"),           TEXT("SM_Kit_ResourceNode"),     -30.0f, TEXT("") },
		{ TEXT("HoeResourceNodeVein"),       TEXT("SM_Kit_ResourceNodeVein"), -30.0f, TEXT("") },
		{ TEXT("HoeBellbirdPerch"),          TEXT("SM_Kit_BellbirdPost"),     0.0f,   TEXT("Post,PerchBar") },
		{ TEXT("HoeSupplyCaravan"),          TEXT("SM_Kit_SupplyCaravan"),    0.0f,   TEXT("WagonHull,SteamBoiler") },
		{ TEXT("HoeGuildPlatformAnvil"),     TEXT("SM_Kit_GuildAnvil"),       -48.0f, TEXT("AnvilBase,BrassPress") },
		{ TEXT("HoeLootSatchel"),            TEXT("SM_Kit_LootSatchel"),      0.0f,   TEXT("SatchelBag") },
	};

	if (!Interactable)
	{
		return;
	}
	FString ClassName = Interactable->GetClass()->GetName();
	if (const AHoePulseSledStop* Stop = Cast<AHoePulseSledStop>(Interactable); Stop && Stop->bCableway)
	{
		ClassName = TEXT("HoeCablewayStop");        // на канатке ждёт кабина
	}
	for (const FKitRow& Row : Rows)
	{
		if (ClassName != Row.ClassName)
		{
			continue;
		}
		TArray<FString> Wanted;
		FString(Row.HideParts).ParseIntoArray(Wanted, TEXT(","));
		TArray<UStaticMeshComponent*> Hide;
		TInlineComponentArray<UStaticMeshComponent*> Meshes(Interactable);
		for (UStaticMeshComponent* Mesh : Meshes)
		{
			if (Mesh && (Wanted.IsEmpty() || Wanted.ContainsByPredicate([Mesh](const FString& Part) { return Mesh->GetName().Contains(Part); })))
			{
				Hide.Add(Mesh);
			}
		}
		Dress(Interactable, Interactable->GetRootComponent(), Row.Mesh, FTransform(FVector(0.0f, 0.0f, Row.FloorZ)), Hide);
		return;
	}
}
