#pragma once

#include "Components/ActorComponent.h"
#include "HoeHookComponent.generated.h"

class ACharacter;
class UPrimitiveComponent;
class UStaticMeshComponent;

/** За что взялся крюк: от этого зависит, чем кончится рывок. */
UENUM()
enum class EHoeHookHold : uint8
{
	None,
	/** Ровное место: встать на него. */
	Floor,
	/** Край крыши, карниза или вагона: подтянуться и встать наверх. */
	Ledge,
	/** Стена, ствол, столб, потолок: повиснуть. */
	Wall,
	/** Враг или другой персонаж: рывок вплотную. */
	Body
};

/** Куда попал прицел крюка. */
struct FHoeHookAim
{
	EHoeHookHold Hold = EHoeHookHold::None;
	TWeakObjectPtr<AActor> Actor;
	TWeakObjectPtr<UPrimitiveComponent> Surface;
	FVector Point = FVector::ZeroVector;
	FVector Normal = FVector::UpVector;
	/** Точки середины тела по пути, в мире. */
	TArray<FVector, TInlineAllocator<3>> Path;
};

/** Натянутый крюк. Точки лежат в системе поверхности: поезд и паром увозят их с собой. */
USTRUCT()
struct FHoeHookLine
{
	GENERATED_BODY()

	UPROPERTY() EHoeHookHold Hold = EHoeHookHold::None;
	UPROPERTY() uint8 Serial = 0;
	UPROPERTY() TObjectPtr<UPrimitiveComponent> Surface;
	UPROPERTY() FVector Point = FVector::ZeroVector;
	UPROPERTY() FVector Normal = FVector::UpVector;
	UPROPERTY() TArray<FVector> Path;
};

/**
 * Крюк инструмента «Тяга» (docs/04 §2.4, docs/15, docs/42 §8): цепляется за всё, что держит человека.
 * Цель выбирает сервер. Тело ведут сервер и владелец одинаково, остальные видят трос.
 */
UCLASS(ClassGroup = (HOE))
class HOE_API UHoeHookComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeHookComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Найти опору по лучу взгляда. Годится и для подсказки у прицела. */
	FHoeHookAim FindHold(const FVector& ViewOrigin, const FVector& ViewDir) const;

	/** Сервер: натянуть трос к найденной опоре. */
	void Fire(const FHoeHookAim& Aim);

	/** Отпустить трос. С толчком: спрыгнуть вверх и прочь от стены. */
	void RequestRelease();

	bool IsActive() const { return Line.Hold != EHoeHookHold::None; }
	bool IsHanging() const { return bHanging; }
	FVector GetPoint() const { return ToWorld(Line.Point); }

	static constexpr float RangeCm = 1850.0f;
	static constexpr float HangSeconds = 5.0f;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnRep_Line();

	UFUNCTION(Server, Reliable)
	void ServerRelease();

	ACharacter* GetCharacter() const;
	/** Сервер и владелец двигают тело сами, остальным его положение присылают. */
	bool MovesBody() const;
	FVector ToWorld(const FVector& Local) const;
	bool IsRoomFor(const FVector& Center) const;
	bool IsWayClear(const FVector& From, const FVector& To) const;
	void PlanPath(FHoeHookAim& Aim) const;
	void Begin();
	void StartLeg(int32 Index);
	void MoveBody(float DeltaTime);
	void StopBody(const FVector& Velocity);
	void Release(bool bPush);
	void DrawLine(bool bShow);

	UPROPERTY(ReplicatedUsing = OnRep_Line)
	FHoeHookLine Line;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Rope;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Claw;

	/** Номер натяжения, которое уже обработано здесь: пришедшее по сети повторно не начинается. */
	uint8 SeenSerial = 0;
	int32 Leg = INDEX_NONE;
	bool bHanging = false;
	float LineTime = 0.0f;
	float LegTime = 0.0f;
	float LegLength = 0.0f;
	uint16 MoveId = 0;
	FVector LastPoint = FVector::ZeroVector;
	FVector Carry = FVector::ZeroVector;
};
