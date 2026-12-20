#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeTicketOffice.generated.h"

class UMaterialInterface;
class UStaticMeshComponent;

/** Station ticket desk with a continent map; selecting a destination never moves the story train. */
UCLASS()
class HOE_API AHoeTicketOffice : public AHoeInteractable
{
	GENERATED_BODY()
public:
	AHoeTicketOffice();

	UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category = "HOE|TicketOffice")
	FString StationTitle;

	UFUNCTION(BlueprintPure, Category = "HOE|TicketOffice")
	FString GetPromptText() const;

protected:
	virtual void ApplyGreyboxPalette() override;

private:
	UPROPERTY(VisibleAnywhere, Category = "HOE|TicketOffice")
	TObjectPtr<UStaticMeshComponent> Booth;

	UPROPERTY(VisibleAnywhere, Category = "HOE|TicketOffice")
	TObjectPtr<UStaticMeshComponent> Board;

	UPROPERTY(VisibleAnywhere, Category = "HOE|TicketOffice")
	TObjectPtr<UStaticMeshComponent> MapSheet;

	UPROPERTY(EditAnywhere, Category = "HOE|TicketOffice")
	TObjectPtr<UMaterialInterface> MapMaterial;
};
