#pragma once

#include "GameFramework/Actor.h"
#include "HoeZoneBot.generated.h"

class UStaticMeshComponent;

/**
 * Лёгкий бот-нагрузка (спринт 7): 100 штук для замеров сервера под зонным
 * handoff. Движение к игроку на сервере, репликация движения клиентам.
 */
UCLASS()
class HOE_API AHoeZoneBot : public AActor
{
	GENERATED_BODY()

public:
	AHoeZoneBot();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

private:
	void RegisterSelf();
	void UnregisterSelf();
};
