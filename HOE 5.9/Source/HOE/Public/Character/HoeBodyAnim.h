#pragma once

#include "Animation/AnimInstance.h"
#include "HoeBodyAnim.generated.h"

class UAnimSequence;

/** Клипы манекена, из которых складывается поза. */
enum class EHoeBodyClip : uint8
{
	Idle,
	/** Восемь направлений шага, затем восемь бега: вперёд и дальше по часовой стрелке через 45 градусов. */
	WalkFirst,
	JogFirst = WalkFirst + 8,
	Jump = JogFirst + 8,
	Fall,
	Dash,
	Death,
	/** Клипы ниже в общую смесь не входят. */
	RifleAim,
	RifleLow,
	RifleReload,
	Hit,
	Count
};

/**
 * Анимация тела без графа (docs/42 §5). Ноги и корпус: клипы манекена по скорости и направлению.
 * Руки с оружием: ключевые позы кисти на каждое состояние боя и двухкостная ИК. Посадка: сгиб ног кодом.
 * Всё берётся из реплицируемых данных, поэтому чужие персонажи двигаются так же.
 */
UCLASS(Transient)
class HOE_API UHoeBodyAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeInitializeAnimation() override;

	const UAnimSequence* GetClip(int32 Index) const { return Clips.IsValidIndex(Index) ? Clips[Index].Get() : nullptr; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> Clips;
};
