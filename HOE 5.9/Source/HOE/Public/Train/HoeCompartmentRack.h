#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/HoeInteractable.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "HoeCompartmentRack.generated.h"

class APawn;
class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

/**
 * Койка, кованый рундук и 4-слотовая трофейная полка личного купе резонатора на «Вечном Составе»
 * (VWS — Virtual Wagon Shards, docs/04 §11, спринт 24 / F3.6).
 * Размещается в Вагоне 3 «Вечного Состава» и в полевом павильоне VWS ([BackSpace]).
 */
UCLASS()
class HOE_API AHoeCompartmentRack : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeCompartmentRack();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Interact(APawn* Interactor) override;

protected:
	virtual void BeginPlay() override;
	virtual void ApplyGreyboxPalette() override;

private:
	UFUNCTION()
	void OnRep_VisualState();

	void RefreshCompartmentVisuals();

	UPROPERTY(ReplicatedUsing = OnRep_VisualState)
	EHoeCompartmentStyle DisplayedStyle = EHoeCompartmentStyle::AshwoodTimber;

	UPROPERTY(ReplicatedUsing = OnRep_VisualState)
	int32 DisplayedTrophyMask = 0;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<USphereComponent> InteractSphere;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> BerthFrameMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> SafeChestMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> TrophyShelfMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> TrophyRelic0Mesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> TrophyRelic1Mesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> TrophyRelic2Mesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> TrophyRelic3Mesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UPointLightComponent> BerthWarmLamp;
};

/**
 * Цеховой станок и стяг подворья на платформе «Вечного Состава» (VWS — docs/04 §10–11, спринт 24 / F3.6):
 * - учреждает или открывает цех игрока;
 * - в режиме [H] «Вклад» модернизирует цеховую платформу (Тир 1->3) и даёт +60 очков кампании S1 «Пепел»;
 * - в режиме [H] «Выдача» выдаёт прокатный паёк цеха (+Тир латуни раз в 45 с).
 */
UCLASS()
class HOE_API AHoeGuildPlatformAnvil : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeGuildPlatformAnvil();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Interact(APawn* Interactor) override;

protected:
	virtual void BeginPlay() override;
	virtual void ApplyGreyboxPalette() override;

private:
	UFUNCTION()
	void OnRep_PlatformTier();

	void RefreshAnvilVisuals();

	UPROPERTY(ReplicatedUsing = OnRep_PlatformTier)
	int32 DisplayedPlatformTier = 1;

	TMap<TWeakObjectPtr<APawn>, double> LastRationClaimServerTime;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<USphereComponent> InteractSphere;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> AnvilBaseMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> BrassPressMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> GuildBannerPoleMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> GuildBannerClothMesh;
};

/**
 * Автономный полевой павильон-купе и цеховая платформа «Вечного Состава» (спавн по [BackSpace]):
 * позволяет проверить кастомизацию купе, трофейную полку и модернизацию цеха в любой точке мира.
 */
UCLASS()
class HOE_API AHoeVwsPavilion : public AActor
{
	GENERATED_BODY()

public:
	AHoeVwsPavilion();

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> DeckFloorMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> StepMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> BackWallMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UStaticMeshComponent> RoofCanopyMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|VWS")
	TObjectPtr<UPointLightComponent> PavilionLantern;
};
