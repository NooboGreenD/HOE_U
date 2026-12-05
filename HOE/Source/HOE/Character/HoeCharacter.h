#pragma once

#include "GameFramework/Character.h"
#include "HoeCharacter.generated.h"

class UCameraComponent;
class UHoeCombatComponent;
class UHoeStaminaComponent;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/**
 * Игрок-резонатор (прототип, спринты 0-2).
 * Камера: 3PP овер-плечо 2.2 м, смещение 0.4 м, FOV 70 (docs/04 §1, решение D2).
 * Ввод собирается программно (IMC/IA в C++) — при переходе к вертикал-слайсу
 * переносится в IA_/IMC_ ассеты (docs/09 §7).
 */
UCLASS()
class HOE_API AHoeCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AHoeCharacter();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Camera")
	TObjectPtr<UCameraComponent> FollowCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Combat")
	TObjectPtr<UHoeStaminaComponent> Stamina;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Combat")
	TObjectPtr<UHoeCombatComponent> Combat;

	UFUNCTION(BlueprintPure, Category = "HOE|Movement") bool IsSprinting() const { return bSprinting; }

	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	// --- ввод (прототип: программные IA_/IMC_) ---
	TObjectPtr<UInputMappingContext> ProtoIMC;
	TObjectPtr<UInputAction> IA_MoveForward;
	TObjectPtr<UInputAction> IA_MoveRight;
	TObjectPtr<UInputAction> IA_LookYaw;
	TObjectPtr<UInputAction> IA_LookPitch;
	TObjectPtr<UInputAction> IA_AttackLight;
	TObjectPtr<UInputAction> IA_AttackHeavy;
	TObjectPtr<UInputAction> IA_Block;
	TObjectPtr<UInputAction> IA_Parry;
	TObjectPtr<UInputAction> IA_Dodge;
	TObjectPtr<UInputAction> IA_Sprint;
	TObjectPtr<UInputAction> IA_Jump;

	void EnsureProtoInputAssets();
	void SetupProtoBindings(UEnhancedInputComponent* EnhancedInputComponent);

	void OnMoveForward(const FInputActionValue& Value);
	void OnMoveRight(const FInputActionValue& Value);
	void OnLookYaw(const FInputActionValue& Value);
	void OnLookPitch(const FInputActionValue& Value);
	void OnAttackLight(const FInputActionValue& Value);
	void OnAttackHeavy(const FInputActionValue& Value);
	void OnBlockStart(const FInputActionValue& Value);
	void OnBlockStop(const FInputActionValue& Value);
	void OnParry(const FInputActionValue& Value);
	void OnDodge(const FInputActionValue& Value);
	void OnSprintStart(const FInputActionValue& Value);
	void OnSprintStop(const FInputActionValue& Value);

	// Скорости: шаг 1.6 / бег 4.2 / спринт 6.0 м/с (docs/04 §1).
	static constexpr float WalkSpeed = 420.0f;
	static constexpr float SprintSpeed = 600.0f;
	bool bSprinting = false;
};
