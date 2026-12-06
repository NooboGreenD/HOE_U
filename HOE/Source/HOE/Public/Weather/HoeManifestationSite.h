#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeManifestationSite.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/**
 * 6 канонических публичных «Явлений» Резонанса «Пепельного бора»
 * (спринт 14, эпик E6; docs/04 §8, docs/07 §3, docs/11 §3, docs/12 §4-5).
 */
UENUM(BlueprintType)
enum class EHoeManifestationType : uint8
{
	None        UMETA(DisplayName = "Нет активного Явления"),
	FogChime    UMETA(DisplayName = "Звон тумана"),
	ColonyStack UMETA(DisplayName = "Стог (колониальный шторм)"),
	CrownDrop   UMETA(DisplayName = "Капля Венца"),
	VeinRift    UMETA(DisplayName = "Излом жил"),
	ShardBreath UMETA(DisplayName = "Первый Вдох Осколка"),
	MirrorTide  UMETA(DisplayName = "Зеркальный прилив Капища")
};

/**
 * Мировой очаг публичного «Явления» Резонанса (спринт 14, эпик E6).
 * Сервер-авторитетный интерактивный актор без рейдовых босс-баров (П6):
 * меняет локальную среду (огонь, пар, рой, гравитационный купол Осколка, обряд пощады),
 * разрешается взаимодействием [E] или серией ударов оружием по ядру и награждает всех участников рядом.
 */
UCLASS()
class HOE_API AHoeManifestationSite : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeManifestationSite();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	void InitManifestation(EHoeManifestationType InType);

	UFUNCTION(BlueprintPure, Category = "HOE|Weather")
	EHoeManifestationType GetManifestationType() const { return ManifestationType; }

	UFUNCTION(BlueprintPure, Category = "HOE|Weather")
	bool IsResolved() const { return bResolved; }

	/** Радиус гравитационного купола «Первого Вдоха Осколка» (см). */
	static constexpr float ShardGravityRadiusCm = 1500.0f;

	static const TCHAR* GetTypeName(EHoeManifestationType Type);
	static const TCHAR* GetTypeLoreHint(EHoeManifestationType Type);

	virtual void Interact(APawn* Interactor) override;
	void OnWeaponHit(APawn* InstigatorPawn);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnRep_Manifestation();

	void UpdateVisualLayout();
	void SpawnManifestationEntourage();
	void ResolveSite(APawn* Resolver);
	void ExpireUnresolved();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Weather")
	TObjectPtr<UStaticMeshComponent> PedestalMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Weather")
	TObjectPtr<UStaticMeshComponent> CoreMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Weather")
	TObjectPtr<UStaticMeshComponent> CrownMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Weather")
	TObjectPtr<UPointLightComponent> SiteAccentLight;

	UPROPERTY(ReplicatedUsing = OnRep_Manifestation, EditAnywhere, Category = "HOE|Weather")
	EHoeManifestationType ManifestationType = EHoeManifestationType::FogChime;

	UPROPERTY(ReplicatedUsing = OnRep_Manifestation)
	bool bResolved = false;

	int32 CoreHitsRemaining = 3;
	bool bEntourageSpawned = false;
	FTimerHandle ExpireTimerHandle;
	FTimerHandle GravityRefreshTimerHandle;
};
