#pragma once

#include "CoreMinimal.h"
#include "Zone/HoeZoneVolume.h"
#include "HoeSeamRiftZone.generated.h"

class UStaticMeshComponent;

/**
 * Эндгейм Риск-зона «Шов» (docs/02 §5, docs/04 §10, спринт 21 — F3.3).
 * Внутри радиуса (11 м в полевом макете):
 * - принудительное PvP для всех резонаторов (SeamFullLoot);
 * - при гибели падает полный тюк AHoeLootSatchel (кроме имплантов и 1 защищённого «Узла»);
 * - страховка Жестянщиков честно НЕ действует;
 * - добыча живой Жилы ×3, но дыхание разлома накладывает +1 Тлена каждые 8 с.
 */
UCLASS()
class HOE_API AHoeSeamRiftZone : public AHoeZoneVolume
{
	GENERATED_BODY()

public:
	AHoeSeamRiftZone();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void SeamPulseTick();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Seam")
	TObjectPtr<UStaticMeshComponent> RiftRingMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Seam")
	TObjectPtr<UStaticMeshComponent> MonolithAMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Seam")
	TObjectPtr<UStaticMeshComponent> MonolithBMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Seam")
	TObjectPtr<UStaticMeshComponent> CoreVeinSpireMesh;

	FTimerHandle SeamPulseTimerHandle;
};
