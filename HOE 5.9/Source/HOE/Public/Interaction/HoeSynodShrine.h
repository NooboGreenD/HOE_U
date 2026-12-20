#pragma once

#include "CoreMinimal.h"
#include "Interaction/HoeInteractable.h"
#include "HoeSynodShrine.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Походная молельня-капище Латунного Синода у Осколка (docs/02 §6.2, docs/04 §7, спринт 20 — F3.2).
 * [E]: Обряд Искупления — снимает глубокий Тлен (-35), сворачивает «Путь Эхо»,
 * гасит штраф Кровяных и «дрожь поражения» за подать Синоду (20 колёс + 1 латунь, либо в епитимью).
 */
UCLASS()
class HOE_API AHoeSynodShrine : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeSynodShrine();

	virtual void Interact(APawn* Interactor) override;

protected:
	virtual void ApplyGreyboxPalette() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Shrine")
	TObjectPtr<UStaticMeshComponent> PedestalMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Shrine")
	TObjectPtr<UStaticMeshComponent> BlackPillarMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Shrine")
	TObjectPtr<UStaticMeshComponent> BrassHaloMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Shrine")
	TObjectPtr<UPointLightComponent> ShrineLampLight;
};
