#pragma once

#include "CoreMinimal.h"
#include "Interaction/HoeInteractable.h"
#include "LiveOps/HoeSeasonTypes.h"
#include "HoeCampaignChronicleBoard.generated.h"

class APawn;
class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

/**
 * Диегетический «Стенд Летописца» (docs/11 §4.3 — сводки в вагоне-таверне и на перроне).
 *
 * Спринт 28 / F4.3: стенд — часть ядра и стоит в мире всегда (BorPassazh.umap, вагон-таверна, bootstrap).
 * Активный сезон (Game Feature-плагин) принимает через него прямые поставки и отдаёт хронику этапов;
 * в межсезонье стенд отвечает «контент-волна не активна». Класс остаётся /Script/HOE.HoeCampaignChronicleBoard,
 * поэтому уже размещённые в карте экземпляры не ломаются.
 */
UCLASS()
class HOE_API AHoeCampaignChronicleBoard : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeCampaignChronicleBoard();

	virtual void Interact(APawn* Interactor) override;

protected:
	virtual void ApplyGreyboxPalette() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<USphereComponent> InteractSphere;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> StandPostMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> BrassPlaqueMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UStaticMeshComponent> ShardGaugeCrystalMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Campaign")
	TObjectPtr<UPointLightComponent> ChronicleLamp;
};
