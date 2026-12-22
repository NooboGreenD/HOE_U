#include "Interaction/HoeResourceNode.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeManager.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeNode, Log, All);

AHoeResourceNode::AHoeResourceNode()
{
	PrimaryActorTick.bCanEverTick = false;
	InteractableTag = TEXT("ResourceNode");

	// Сеть: нода спавнится сервером.
	bReplicates = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(RootComponent);
	// NB: коллизия обязательна — свипа оружия бьёт по ECC_WorldDynamic (как у бочки);
	// без неё удары по ноде не ловятся вовсе.
	BodyMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	BodyMesh->SetCollisionObjectType(ECC_WorldDynamic);
	BodyMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	BodyMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	BodyMesh->SetRelativeScale3D(FVector(0.6f, 0.6f, 0.6f));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		BodyMesh->SetStaticMesh(CubeMesh.Object);
	}
}

void AHoeResourceNode::OnWeaponHit(APawn* InstigatorPawn)
{
	if (!HasAuthority() || Charges <= 0 || ActorHasTag(TEXT("LooseBrass")))
	{
		return;
	}

	// Спринт 29 / F4.4: частота и дистанция добычи на игрока (токен-бакет, docs/16 §5).
	if (!UHoeAntiCheatSubsystem::AdmitHarvest(InstigatorPawn, this))
	{
		return;
	}

	FullCharges = FMath::Max(FullCharges, Charges);
	--Charges;

	if (InstigatorPawn)
	{
		if (UHoeInventoryComponent* Inventory = InstigatorPawn->FindComponentByClass<UHoeInventoryComponent>())
		{
			// Множители Резонанс-погоды (docs/04 §8, эпик E6): Тревога -> жила ×1.5; Явь -> вся добыча ×3 (+1 Тлен за живую жилу).
			int32 YieldAmount = 1;
			FString WeatherSuffix;
			if (UWorld* World = GetWorld())
			{
				if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(
						UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
				{
					const EHoeResonanceState State = Weather->GetStateAt(GetActorLocation());
					if (State == EHoeResonanceState::Manifest)
					{
						YieldAmount = 3;
						WeatherSuffix = TEXT(" [Явь ×3]");
						if (ResourceId == FHoeCraftLibrary::VeinId())
						{
							if (UHoeTaintComponent* Taint = InstigatorPawn->FindComponentByClass<UHoeTaintComponent>())
							{
								Taint->AddTaint(1);
								WeatherSuffix += TEXT(" (+1 Тлен)");
							}
						}
					}
					else if (State == EHoeResonanceState::Alarm && ResourceId == FHoeCraftLibrary::VeinId())
					{
						if ((Charges % 2) == 0)
						{
							YieldAmount = 2;
							WeatherSuffix = TEXT(" [Тревога: жила ×1.5]");
						}
					}
				}
			}

			// Биомный множитель добычи (9 провинций релиза, docs/06 §2 — спринты 22–23).
			if (const UWorld* NodeWorld = GetWorld())
			{
				const FHoeBiomeProfile& BiomeProf = AHoeBiomeManager::FindActiveProfile(NodeWorld);
				const float BiomeYieldMult = (ResourceId == FHoeCraftLibrary::VeinId())
					? BiomeProf.VeinYieldMult
					: BiomeProf.BrassYieldMult;
				if (BiomeYieldMult > 1.01f)
				{
					YieldAmount = FMath::Max(YieldAmount, FMath::RoundToInt(static_cast<float>(YieldAmount) * BiomeYieldMult));
					WeatherSuffix += FString::Printf(TEXT(" [%s ×%.1f]"), *BiomeProf.BiomeTitle.ToString(), BiomeYieldMult);
				}
			}

			// Бонусы Риск-зоны «Шов» (жила ×3), Пограничного флага PvP (+20%) и техники «Печать старшины» (спринты 20–21).
			const UHoePvpTerritoryComponent* Pvp = InstigatorPawn->FindComponentByClass<UHoePvpTerritoryComponent>();
			UHoeMasteryComponent* Mastery = InstigatorPawn->FindComponentByClass<UHoeMasteryComponent>();
			if (Pvp && Pvp->IsInSeamFullLoot() && ResourceId == FHoeCraftLibrary::VeinId() && YieldAmount < 3)
			{
				YieldAmount = 3;
				WeatherSuffix += TEXT(" [Шов ×3]");
			}
			if (Pvp && Pvp->IsPvpFlagged() && ((Charges % 3) == 0))
			{
				++YieldAmount;
				WeatherSuffix += TEXT(" [Флаг +1]");
			}
			if (Charges == 0 && Mastery && Mastery->HasActiveTechnique(EHoeMasteryTechnique::FreeMarketSeal))
			{
				++YieldAmount;
				WeatherSuffix += TEXT(" [Печать +1]");
			}
			if (Mastery)
			{
				Mastery->GrantProfessionXp(
					ResourceId == FHoeCraftLibrary::VeinId() ? EHoeProfessionId::VeinCarver : EHoeProfessionId::GuildSteward,
					5);
			}

			Inventory->AddItem(ResourceId, YieldAmount);
			UE_LOG(LogHoeNode, Log, TEXT("[HOE] Нода %s: добыто +%d (осталось зарядов %d)"),
				*ResourceId.ToString(), YieldAmount, Charges);

			AHoeCharacter::NotifyActorToast(
				InstigatorPawn,
				154,
				1.8f,
				YieldAmount > 1 ? FColor::Cyan : FColor::Green,
				FString::Printf(TEXT("Добыто: %s +%d%s (осталось %d)"),
					*GetResourceDisplayName(), YieldAmount, *WeatherSuffix, Charges));
		}
	}

	if (Charges <= 0 && RefillSeconds > 0.0f)
	{
		bActive = false;
		SetActorHiddenInGame(true);
		SetActorEnableCollision(false);
		GetWorldTimerManager().SetTimer(RefillTimer, this, &AHoeResourceNode::Refill, RefillSeconds, false);
		AHoeCharacter::NotifyActorToast(InstigatorPawn, 154, 1.8f, FColor::Silver, TEXT("Куча разобрана, новую подвезут позже"));
	}
	else if (Charges <= 0)
	{
		bActive = false;
		SetLifeSpan(0.2f);
		UE_LOG(LogHoeNode, Log, TEXT("[HOE] Нода %s истощена"), *ResourceId.ToString());
		AHoeCharacter::NotifyActorToast(InstigatorPawn, 154, 1.8f, FColor::Silver, TEXT("Нода истощена"));
	}
}

void AHoeResourceNode::Interact(APawn* Interactor)
{
	if (ActorHasTag(TEXT("LooseBrass")))
	{
		if (!HasAuthority() || !Interactor || !CanInteract(Interactor))
		{
			return;
		}
		if (UHoeInventoryComponent* Bag = Interactor->FindComponentByClass<UHoeInventoryComponent>())
		{
			bActive = false;
			Bag->AddItem(FHoeCraftLibrary::BrassId(), 1);
			AHoeCharacter::NotifyActorToast(Interactor, 154, 1.8f, FColor::Silver, TEXT("Латунный лом +1"));
			Destroy();
		}
		return;
	}
	Super::Interact(Interactor);
	OnWeaponHit(Interactor);
}

void AHoeResourceNode::Refill()
{
	Charges = FMath::Max(1, FullCharges);
	bActive = true;
	SetActorHiddenInGame(false);
	SetActorEnableCollision(true);
}

FString AHoeResourceNode::GetResourceDisplayName() const
{
	return ResourceId == TEXT("VeinLiving") ? TEXT("Жила") : TEXT("Латунь");
}
