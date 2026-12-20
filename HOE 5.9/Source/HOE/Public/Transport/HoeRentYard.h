#pragma once

#include "Interaction/HoeInteractable.h"
#include "Transport/HoeMount.h"
#include "HoeRentYard.generated.h"

/** Прокатный двор у станции (docs/43): стойла с транспортом, стойка смотрителя и место выдачи. Начало актора у стойки. */
UCLASS()
class HOE_API AHoeRentYard : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeRentYard();

	/** Ближе этого к стойке транспорт принимают обратно. */
	static constexpr double ReturnReachCm = 3000.0;

	static const FName ReturnId;
	static const FName ExtendId;
	static const FName AbandonId;

	virtual void OnConstruction(const FTransform& Transform) override;

	/** Чего не хватает для услуги; пусто, если можно. Id: код транспорта или одна из трёх услуг выше. */
	FString GetBlocked(const AHoeCharacter& Client, FName Id) const;

	/** Сервер: выполнить услугу. */
	void Serve(AHoeCharacter& Client, FName Id);

	/** Что выдают на этой станции. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Transport")
	TArray<EHoeMountKind> Offers;

protected:
	virtual void ApplyGreyboxPalette() override {}

private:
	bool FindExit(FTransform& Out) const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Transport")
	TObjectPtr<UStaticMeshComponent> Yard;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Transport")
	TArray<TObjectPtr<UStaticMeshComponent>> Stalls;
};
