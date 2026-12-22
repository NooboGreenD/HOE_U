#include "Interaction/HoeInteractable.h"
#include "Craft/HoeCraftLibrary.h"
#include "Interaction/HoeInteractableRegistry.h"
#include "Interaction/HoeResourceNode.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoePaletteHelper.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeInteract, Log, All);

namespace
{
	/** Бюджет активных интерактивов на зону (docs/06 §6). */
	constexpr int32 MaxActiveInteractables = 24;

	// Props on tables and seats behind walls shouldn't steal the interaction prompt.
	bool WithinFurnitureReach(const AHoeInteractable& Target, const FVector& From)
	{
		const bool bPickup = Target.ActorHasTag(TEXT("LooseBrass"));
		if (!bPickup && !Target.ActorHasTag(TEXT("RoomSeat")))
		{
			return true;
		}
		const FVector Point = Target.GetActorLocation();
		const double Dz = From.Z - Point.Z;
		if (FVector::DistSquared2D(From, Point) > FMath::Square(bPickup ? 152.0 : 168.0)
			|| (bPickup ? FMath::Abs(Dz) > 85.0 : (Dz < 20.0 || Dz > 170.0)))
		{
			return false;
		}
		FCollisionQueryParams Params(SCENE_QUERY_STAT(HoeFurnitureReach), true, &Target);
		const FVector Eye = From + FVector(0, 0, 50);
		const FVector Aim = Point + FVector(0, 0, bPickup ? 12 : 98);
		// PCG volumes are WorldStatic too. Only a visibility blocker occludes the furniture.
		return Target.GetWorld() && !Target.GetWorld()->LineTraceTestByChannel(Eye, Aim, ECC_Visibility, Params);
	}
}

// --- AHoeInteractable -------------------------------------------------------

AHoeInteractable::AHoeInteractable()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AHoeInteractable::BeginPlay()
{
	Super::BeginPlay();
	RegisterInWorld();
	if (ActorHasTag(TEXT("LooseBrass")))
	{
		return; // Authored tabletop mesh, not a full-size ore deposit.
	}
	ApplyGreyboxPalette();
	FHoeArtKit::DressInteractable(this);
}

void AHoeInteractable::ApplyGreyboxPalette()
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || InteractableTag == TEXT("ManifestationSite"))
	{
		return;
	}

	TInlineComponentArray<UStaticMeshComponent*> Meshes(this);
	for (UStaticMeshComponent* Mesh : Meshes)
	{
		if (!Mesh)
		{
			continue;
		}

		const FString CompName = Mesh->GetName();
		EHoePaletteSwatch Swatch = EHoePaletteSwatch::WornBrass;

		if (const AHoeResourceNode* Node = Cast<AHoeResourceNode>(this))
		{
			Swatch = (Node->GetResourceId() == FHoeCraftLibrary::VeinId())
				? EHoePaletteSwatch::ColdVeinPulse
				: EHoePaletteSwatch::WornBrass;
		}
		else if (InteractableTag == TEXT("ContractBoard"))
		{
			Swatch = EHoePaletteSwatch::WornBrass;
		}
		else if (InteractableTag == TEXT("CraftBench"))
		{
			Swatch = CompName.Contains(TEXT("Anvil"))
				? EHoePaletteSwatch::RailSteel
				: EHoePaletteSwatch::KilnBrick;
		}
		else if (InteractableTag == TEXT("AuctionKiosk"))
		{
			Swatch = CompName.Contains(TEXT("Board"))
				? EHoePaletteSwatch::WornBrass
				: EHoePaletteSwatch::TarredTimber;
		}
		else if (InteractableTag == TEXT("GuildChest"))
		{
			Swatch = CompName.Contains(TEXT("Lid"))
				? EHoePaletteSwatch::WornBrass
				: EHoePaletteSwatch::TarredTimber;
		}
		else if (InteractableTag == TEXT("TelegraphPost"))
		{
			Swatch = CompName.Contains(TEXT("Crossbar"))
				? EHoePaletteSwatch::BrassPatina
				: (CompName.Contains(TEXT("Pole")) ? EHoePaletteSwatch::TarredTimber : EHoePaletteSwatch::WornBrass);
		}
		else if (InteractableTag == TEXT("SurveyBeacon"))
		{
			if (CompName.Contains(TEXT("Ring")))
			{
				Swatch = EHoePaletteSwatch::ColdVeinPulse;
			}
			else if (CompName.Contains(TEXT("Spire")))
			{
				Swatch = EHoePaletteSwatch::WornBrass;
			}
			else
			{
				Swatch = EHoePaletteSwatch::Fieldstone;
			}
		}
		else if (InteractableTag == TEXT("StationSignal"))
		{
			Swatch = CompName.Contains(TEXT("Arm"))
				? EHoePaletteSwatch::AshwoodLarchFoliage
				: EHoePaletteSwatch::RailSteel;
		}
		else if (InteractableTag == TEXT("TavernCounter"))
		{
			Swatch = EHoePaletteSwatch::TarredTimber;
		}
		else if (InteractableTag == TEXT("InfirmaryTable"))
		{
			Swatch = EHoePaletteSwatch::BrassPatina;
		}
		else if (InteractableTag == TEXT("TrainControlLever"))
		{
			Swatch = CompName.Contains(TEXT("Column"))
				? EHoePaletteSwatch::WornBrass
				: EHoePaletteSwatch::RailSteel;
		}
		else if (InteractableTag == TEXT("SteamBarrel"))
		{
			Swatch = EHoePaletteSwatch::KilnBrick;
		}
		else if (InteractableTag == TEXT("SteamVent"))
		{
			Swatch = EHoePaletteSwatch::BrassPatina;
		}

		FHoePaletteHelper::ApplySwatch(Mesh, Swatch);
	}
}

void AHoeInteractable::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	UnregisterFromWorld();
	Super::EndPlay(EndPlayReason);
}

void AHoeInteractable::RegisterInWorld()
{
	UWorld* World = GetWorld();
	if (World)
	{
		if (UHoeInteractableRegistry* Registry = World->GetSubsystem<UHoeInteractableRegistry>())
		{
			Registry->Register(this);
		}
	}
}

void AHoeInteractable::UnregisterFromWorld()
{
	UWorld* World = GetWorld();
	if (World)
	{
		if (UHoeInteractableRegistry* Registry = World->GetSubsystem<UHoeInteractableRegistry>())
		{
			Registry->Unregister(this);
		}
	}
}

bool AHoeInteractable::CanInteract(const APawn* Interactor) const
{
	return bActive && !IsPendingKillPending() && (!Interactor || WithinFurnitureReach(*this, Interactor->GetActorLocation()));
}

void AHoeInteractable::Interact(APawn* Interactor)
{
	UE_LOG(LogHoeInteract, Log, TEXT("[HOE] Interact: %s <- %s"), *GetNameSafe(this), *GetNameSafe(Interactor));
}

// --- UHoeInteractableRegistry ----------------------------------------------

void UHoeInteractableRegistry::Register(AHoeInteractable* Interactable)
{
	if (!Interactable)
	{
		return;
	}

	Entries.Add(Interactable);

	const int32 Active = GetActiveCount();
	if (Active > MaxActiveInteractables)
	{
		UE_LOG(LogHoeInteract, Warning, TEXT("[HOE] Бюджет интерактивов превышен: %d > %d (docs/06 §6)"), Active, MaxActiveInteractables);
	}
	else
	{
		UE_LOG(LogHoeInteract, Log, TEXT("[HOE] Интерактив зарегистрирован: %s (%d/%d)"), *GetNameSafe(Interactable), Active, MaxActiveInteractables);
	}
}

void UHoeInteractableRegistry::Unregister(AHoeInteractable* Interactable)
{
	Entries.RemoveAll([Interactable](const TWeakObjectPtr<AHoeInteractable>& Entry)
	{
		return !Entry.IsValid() || Entry.Get() == Interactable;
	});
}

AHoeInteractable* UHoeInteractableRegistry::FindNearest(const FVector& From, float MaxDistanceCm) const
{
	AHoeInteractable* Best = nullptr;
	float BestDistSq = FMath::Square(MaxDistanceCm);

	for (const TWeakObjectPtr<AHoeInteractable>& Entry : Entries)
	{
		AHoeInteractable* Interactable = Entry.Get();
		if (!Interactable || !Interactable->IsActive())
		{
			continue;
		}

		const float DistSq = FVector::DistSquared(From, Interactable->GetActorLocation());
		if (DistSq < BestDistSq && WithinFurnitureReach(*Interactable, From))
		{
			BestDistSq = DistSq;
			Best = Interactable;
		}
	}

	return Best;
}

TArray<AHoeInteractable*> UHoeInteractableRegistry::GetAllActive() const
{
	TArray<AHoeInteractable*> Result;
	for (const TWeakObjectPtr<AHoeInteractable>& Entry : Entries)
	{
		if (AHoeInteractable* Interactable = Entry.Get())
		{
			if (Interactable->IsActive())
			{
				Result.Add(Interactable);
			}
		}
	}
	return Result;
}

int32 UHoeInteractableRegistry::GetActiveCount() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AHoeInteractable>& Entry : Entries)
	{
		if (Entry.IsValid())
		{
			++Count;
		}
	}
	return Count;
}
