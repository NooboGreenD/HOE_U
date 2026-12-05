#include "Components/HoeHealthComponent.h"
#include "Settings/HoeCombatSettings.h"

#include "Engine/DamageEvents.h"
#include "GameFramework/Controller.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeHealth, Log, All);

UHoeHealthComponent::UHoeHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UHoeHealthComponent::BeginPlay()
{
	Super::BeginPlay();

	// NB: GetOwner() не const — OnTakeAnyDamage это мутабельный sparse-delegate владельца.
	AActor* OwnerActor = GetOwner();
	if (OwnerActor)
	{
		OwnerActor->OnTakeAnyDamage.AddDynamic(this, &UHoeHealthComponent::HandleAnyDamage);
	}

	Max = UHoeCombatSettings::Get().HealthMax;
	Current = Max;
	Broadcast();
}

void UHoeHealthComponent::HandleAnyDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser)
{
	if (bDead || Damage <= 0.0f)
	{
		return;
	}

	Current = FMath::Clamp(Current - Damage, 0.0f, Max);
	Broadcast();

	if (Current <= 0.0f)
	{
		bDead = true;
		UE_LOG(LogHoeHealth, Log, TEXT("[HOE] %s погиб (источник: %s)"), *GetNameSafe(DamagedActor), *GetNameSafe(DamageCauser));
		OnDied.Broadcast();
	}
	else
	{
		UE_LOG(LogHoeHealth, Log, TEXT("[HOE] %s: HP %.0f/%.0f (-%.0f)"), *GetNameSafe(DamagedActor), Current, Max, Damage);
	}
}

void UHoeHealthComponent::ResetHealth()
{
	bDead = false;
	Current = Max;
	Broadcast();
}

void UHoeHealthComponent::Broadcast()
{
	OnHealthChanged.Broadcast(Current, Max);
}
