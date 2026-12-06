#pragma once

#include "GameFramework/Actor.h"
#include "HoeTrainCar.generated.h"

class AHoeTrainSegment;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Отдельный вагон сегмента «Вечного Состава» (8.0 x 3.2 м, реализм масштаба docs/03 §1).
 * Роли: 0 = Вагон-касса и пост хода (+скотосбрасыватель), 1 = Вагон-таверна, 2 = Вагон-лазарет и цех.
 * Включён PrimaryActorTick + зависимость от AHoeTrainSegment, чтобы CMC гарантированно тикал после вагона.
 */
UCLASS()
class HOE_API AHoeTrainCar : public AActor
{
	GENERATED_BODY()

public:
	AHoeTrainCar();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaTime) override;

	void InitCarRole(int32 InRoleIndex);
	int32 GetCarRoleIndex() const { return CarRoleIndex; }

	void SetOwningSegment(AHoeTrainSegment* InSegment);
	AHoeTrainSegment* GetTrainSegment() const { return OwningSegment; }

	/** Переместить вагон по сплайну и выставить ComponentVelocity для бесшовной физики пешки. */
	void MoveCarAlongTrack(const FVector& WorldLoc, const FRotator& WorldRot, const FVector& WorldVelocity);

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_CarRoleIndex();

	UFUNCTION()
	void OnRep_OwningSegment();

	void ApplyCarRoleConfig();
	void RefreshTickDependency();

	UPROPERTY(ReplicatedUsing = OnRep_CarRoleIndex)
	int32 CarRoleIndex = 0;

	UPROPERTY(ReplicatedUsing = OnRep_OwningSegment)
	TObjectPtr<AHoeTrainSegment> OwningSegment;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> FloorMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> GangwayMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> CowcatcherMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> FarWallMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> DoorFrontWallMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> DoorRearWallMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> FrontGuardMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> RearGuardMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> RoofMesh;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> PostFL;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> PostFR;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> PostRL;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UStaticMeshComponent> PostRR;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Train")
	TObjectPtr<UPointLightComponent> CabinLantern;
};
