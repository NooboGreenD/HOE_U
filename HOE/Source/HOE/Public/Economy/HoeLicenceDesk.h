#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeLicenceDesk.generated.h"

class UStaticMeshComponent;

/** Стол, где берут отметки на срез жилы (AHoeVeinCut): контора Синода продаёт настоящие, Резчики поддельные. E: пачка отметок. */
UCLASS()
class HOE_API AHoeLicenceDesk : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeLicenceDesk();

	virtual void Interact(APawn* Interactor) override;

	UFUNCTION(BlueprintPure, Category = "HOE|Economy")
	bool IsForger() const { return bForger; }

	static constexpr int32 StampsPerPack = 5;
	static constexpr int32 PriceWheels = 20;
	static constexpr int32 ForgedPriceWheels = 8;
	static constexpr int32 MaxStamps = 20;
	/** Ниже этой репутации Синод лицензий не продаёт. */
	static constexpr int32 MinSynodRep = -30;

protected:
	/** Стол Резчиков: поддельные отметки. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HOE|Economy")
	bool bForger = false;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|Economy")
	TObjectPtr<UStaticMeshComponent> DeskBody;
};
