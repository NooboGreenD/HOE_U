#pragma once

#include "Components/SceneComponent.h"
#include "HoeSmokeTrailComponent.generated.h"

class UInstancedStaticMeshComponent;

/** Дым из трубы: клубы остаются в мире, растут, поднимаются и тают. Только рисуется, на сервере не работает. */
UCLASS()
class HOE_API UHoeSmokeTrailComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UHoeSmokeTrailComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** 0: еле дымит на стоянке, 1: полный ход. */
	void SetPower(float InPower) { Power = FMath::Clamp(InPower, 0.0f, 1.0f); }

	/** 1: паровоз. Маленькая труба дымит ниже и мельче. Задать до регистрации. */
	void SetPuffScale(float InScale) { PuffScale = InScale; }
	/** Свой цвет: пар белый. Задать до регистрации. */
	void SetTint(const FLinearColor& InTint) { Tint = InTint; }
	/** Закрытый клапан не дымит, выпущенные клубы тают сами. */
	void SetEmitting(bool bInEmitting) { bEmitting = bInEmitting; }

protected:
	virtual void BeginPlay() override;

private:
	struct FPuff
	{
		FVector Location = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		float Age = 0.0f;
		float Life = 0.0f;
		float Size = 1.0f;
		float Yaw = 0.0f;
	};

	static constexpr int32 MaxPuffs = 72;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Puffs;

	TArray<FPuff> Pool;
	int32 NextPuff = 0;
	float Power = 0.0f;
	float PuffScale = 1.0f;
	float EmitDebt = 0.0f;
	TOptional<FLinearColor> Tint;
	bool bEmitting = true;
};
