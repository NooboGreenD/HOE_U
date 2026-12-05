#pragma once

#include "Components/ActorComponent.h"
#include "Engine/NetSerialization.h"
#include "HoeCombatComponent.generated.h"

class UHoeHealthComponent;
class UHoeInventoryComponent;
class UHoeStaminaComponent;
class UHoeTaintComponent;

/** Состояния боевой машины (docs/10 §3 — окна анимации). */
UENUM(BlueprintType)
enum class EHoeCombatState : uint8
{
	Idle,       /**< свободно */
	WindUp,     /**< замах */
	Active,     /**< активные кадры удара (hit-детекция) */
	Recovery,   /**< возврат */
	Blocking,   /**< удержание блока */
	Parrying,   /**< окно парирования (0.15 с) */
	Dodging     /**< уклонение-рывок (i-frames 0.2 с) */
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FHoeOnParryWindowOpened);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FHoeOnParryResult, bool, bSuccess);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FHoeOnAttackPerformed, bool, bHeavy, int32, Hits);

/**
 * Non-target боевая компонента прототипа (docs/04 §2, docs/10).
 * Сервер-авторитет заложен в архитектуру: все окна и хиты — на владельце,
 * клиентская предикция подключается в спринте 4 (сетевой gate F1).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeCombatComponent();

	UPROPERTY(BlueprintAssignable, Category = "HOE|Combat")
	FHoeOnParryWindowOpened OnParryWindowOpened;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Combat")
	FHoeOnParryResult OnParryResult;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Combat")
	FHoeOnAttackPerformed OnAttackPerformed;

	UFUNCTION(BlueprintPure, Category = "HOE|Combat") EHoeCombatState GetState() const { return State; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsBlocking() const { return State == EHoeCombatState::Blocking; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsInParryWindow() const { return State == EHoeCombatState::Parrying; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsInvulnerable() const { return bInvulnerable; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Лёгкий удар (ЛКМ): WindUp 0.25 -> Active 0.10 -> Recovery 0.55. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryLightAttack();

	/** Тяжёлый удар (удержание ПКМ в прототипе — нажатие): WindUp 0.60 -> Active 0.15 -> Recovery 0.90. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryHeavyAttack();

	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void PressBlock();

	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void ReleaseBlock();

	/** Попытка парирования (-5 стамины; окно 0.15 с). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryParry();

	/** Уклонение-рывок (-22 стамины; i-frames 0.2 с). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryDodge(const FVector& Direction);

	/** Толчок/пинок (-18 стамины; фатален у обрыва — docs/10 §5). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryShove(const FVector& Direction);

	/**
	 * Входящая атака по владельцу (прототип: вызывается вручную из лога/теста).
	 * Учитывает i-frames, окно парирования и конус блока 120°.
	 */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void NotifyIncomingHit(const FVector& FromDirection, float Damage);

protected:
	virtual void BeginPlay() override;

private:
	// --- Сеть (спринт 4): сервер-авторитетный бой ---
	/** true на сервере/standalone: боевая FSM и урон живут только здесь. */
	bool IsServerPath() const;
	/** Владелец жив (без Health-компоненты считаем живым). */
	bool IsOwnerAlive() const;

	UFUNCTION(Server, Reliable) void ServerLightAttack();
	UFUNCTION(Server, Reliable) void ServerHeavyAttack();
	UFUNCTION(Server, Reliable) void ServerPressBlock();
	UFUNCTION(Server, Reliable) void ServerReleaseBlock();
	UFUNCTION(Server, Reliable) void ServerParry();
	UFUNCTION(Server, Reliable) void ServerDodge(FVector_NetQuantizeNormal Direction);
	UFUNCTION(Server, Reliable) void ServerShove(FVector_NetQuantizeNormal Direction);
	/** Ощущение парирования на клиенте владельца (в standalone — локально). */
	UFUNCTION(Client, Unreliable) void ClientParryFeedback();
	UFUNCTION(Client, Unreliable) void ClientHitStop(float Seconds);

	void EnterWindUp(bool bHeavy);
	void EnterActive();
	void EnterRecovery();
	void FinishToIdle();
	void EnterParry();
	void EndParry();
	void EnterDodge(const FVector& Direction);
	void EndInvulnerable();
	void EndDodge();
	void BreakBlock();
	void PerformHitSweep(float Damage);
	bool SpendStamina(float Amount);
	void ApplyHitStop(bool bHeavy);
	void ScreenMsg(int32 Key, const FColor& Color, const FString& Text);

	TWeakObjectPtr<APawn> OwnerPawn;
	TWeakObjectPtr<UHoeStaminaComponent> Stamina;
	TWeakObjectPtr<UHoeHealthComponent> Health;
	TWeakObjectPtr<UHoeTaintComponent> Taint;
	TWeakObjectPtr<UHoeInventoryComponent> Inventory;

	EHoeCombatState State = EHoeCombatState::Idle;
	bool bHeavyAttack = false;
	bool bInvulnerable = false;
	bool bBlockHeld = false;
	double HitStopEndTimeReal = 0.0;
	FTimerHandle StateTimerHandle;
};
