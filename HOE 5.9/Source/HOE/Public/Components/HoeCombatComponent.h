#pragma once

#include "Components/ActorComponent.h"
#include "Engine/NetSerialization.h"
#include "HoeCombatComponent.generated.h"

class UHoeHealthComponent;
class UHoeInventoryComponent;
class UHoeMasteryComponent;
class UHoeResonanceToolComponent;
class UHoeStaminaComponent;
class UHoeTaintComponent;

/** Приёмы боя. Какой из них сейчас, решает оружие в руках (docs/04 §2.2, docs/42 §3). */
UENUM(BlueprintType)
enum class EHoeWeaponClass : uint8
{
	SwordAndShield  UMETA(DisplayName = "Меч"),
	Polearm         UMETA(DisplayName = "Древковое"),
	HeavyTwoHander  UMETA(DisplayName = "Двуручное"),
	SteamRifle      UMETA(DisplayName = "Пар-винтовка"),
	ResonatorBlade  UMETA(DisplayName = "Клинок"),
	Staff           UMETA(DisplayName = "Посох"),
	Unarmed         UMETA(DisplayName = "Кулаки")
};

/** Состояния боевой машины (docs/10 §3 — окна анимации). */
UENUM(BlueprintType)
enum class EHoeCombatState : uint8
{
	Idle,       /**< свободно */
	WindUp,     /**< замах (отменяется финтом через Блок F или Рывок Ctrl) */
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
 * Non-target сервер-авторитетная боевая компонента (docs/04 §2, docs/10).
 * Приём боя задаёт надетое оружие, [Tab] берёт запасное. Слабые точки головы ×1.5, финт отмены замаха,
 * баллистика и перезарядка 4.5 с пар-винтовки Синода, связка с «Памятью щита».
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoeCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeCombatComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Combat")
	FHoeOnParryWindowOpened OnParryWindowOpened;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Combat")
	FHoeOnParryResult OnParryResult;

	UPROPERTY(BlueprintAssignable, Category = "HOE|Combat")
	FHoeOnAttackPerformed OnAttackPerformed;

	UFUNCTION(BlueprintPure, Category = "HOE|Combat") EHoeCombatState GetState() const { return State; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") EHoeWeaponClass GetWeaponClass() const { return EquippedWeapon; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") int32 GetRifleAmmo() const { return RifleAmmo; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") int32 GetMaxRifleAmmo() const;
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsRifleReloading() const { return bRifleReloading; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsBlocking() const { return State == EHoeCombatState::Blocking; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsInParryWindow() const { return State == EHoeCombatState::Parrying; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsInvulnerable() const { return bInvulnerable; }

	static const TCHAR* GetWeaponDisplayName(EHoeWeaponClass Weapon);

	/** Для анимации: тяжёлый ли удар и сколько секунд длится текущее состояние. */
	bool IsHeavyAttack() const { return bHeavyAttack; }
	float GetStateSeconds() const { return StateSeconds; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Взять в руки запасное оружие [Tab]. */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void CycleWeaponClass();

	/** Руки держат другую вещь: взять её приём боя (сервер). Зовёт инвентарь. */
	void RefreshWeapon();

	/** Лёгкий удар / выстрел пар-винтовки (ЛКМ). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryLightAttack();

	/** Тяжёлый удар / перезарядка пар-винтовки (ПКМ). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryHeavyAttack();

	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void PressBlock();

	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void ReleaseBlock();

	/** Попытка парирования (-5 стамины; окно 0.15 с). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryParry();

	/** Уклонение-рывок (-22 стамины; i-frames 0.2 с; в замахе работает как финт). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryDodge(const FVector& Direction);

	/** Толчок/пинок (-18 стамины; фатален у обрыва — docs/10 §5). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void TryShove(const FVector& Direction);

	/** Входящая атака по владельцу (учитывает i-frames, «Память щита», парирование и конус блока). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Combat")
	void NotifyIncomingHit(const FVector& FromDirection, float Damage);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	bool IsServerPath() const;
	bool IsOwnerAlive() const;

	UFUNCTION()
	void OnRep_EquippedWeapon();

	UFUNCTION(Server, Reliable) void ServerLightAttack(FVector AimOrigin, FVector_NetQuantizeNormal AimDir);
	UFUNCTION(Server, Reliable) void ServerHeavyAttack();
	UFUNCTION(Server, Reliable) void ServerPressBlock();
	UFUNCTION(Server, Reliable) void ServerReleaseBlock();
	UFUNCTION(Server, Reliable) void ServerParry();
	UFUNCTION(Server, Reliable) void ServerDodge(FVector_NetQuantizeNormal Direction);
	UFUNCTION(Server, Reliable) void ServerShove(FVector_NetQuantizeNormal Direction);
	UFUNCTION(Client, Unreliable) void ClientParryFeedback();
	UFUNCTION(Client, Unreliable) void ClientHitStop(float Seconds);

	void ExecuteLightAttackAuth(const FVector& AimOrigin, const FVector& AimDir);
	void FireSteamRifle(const FVector& AimOrigin, const FVector& AimDir);
	void StartRifleReload();
	void FinishRifleReload();

	float GetWeaponWindUpMultiplier() const;
	float GetWeaponRangeMultiplier() const;
	float GetWeaponRadiusMultiplier() const;
	float GetWeaponDamageMultiplier() const;
	float GetWeaponBlockHalfAngleDeg() const;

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
	/** Тяжёлый удар посоха: волна Резонанса веером перед собой, отбрасывает и бьёт. */
	void PerformStaffWave(float Damage);
	/** Множитель живой жилы в оружии: сильнее в Тревогу и Явь. */
	float GetResonanceMultiplier() const;
	void SetState(EHoeCombatState NewState, float Seconds = 0.0f);
	bool SpendStamina(float Amount);
	/** Удар дошёл до тела: доспех снимает свою долю и изнашивается. */
	void TakeArmouredDamage(float Damage);
	void ApplyHitStop(bool bHeavy);
	void ScreenMsg(int32 Key, const FColor& Color, const FString& Text);
	void GatherAimRay(FVector& OutOrigin, FVector& OutDir) const;

	TWeakObjectPtr<APawn> OwnerPawn;
	TWeakObjectPtr<UHoeStaminaComponent> Stamina;
	TWeakObjectPtr<UHoeHealthComponent> Health;
	TWeakObjectPtr<UHoeTaintComponent> Taint;
	TWeakObjectPtr<UHoeInventoryComponent> Inventory;
	TWeakObjectPtr<UHoeResonanceToolComponent> ResonanceTools;
	TWeakObjectPtr<UHoeMasteryComponent> Mastery;

	UPROPERTY(ReplicatedUsing = OnRep_EquippedWeapon)
	EHoeWeaponClass EquippedWeapon = EHoeWeaponClass::SwordAndShield;

	UPROPERTY(Replicated)
	int32 RifleAmmo = 2;

	UPROPERTY(Replicated)
	bool bRifleReloading = false;

	static constexpr float RifleReloadSeconds = 4.5f;

	/** Состояние видят все: по нему двигается тело. */
	UPROPERTY(Replicated)
	EHoeCombatState State = EHoeCombatState::Idle;

	UPROPERTY(Replicated)
	bool bHeavyAttack = false;

	UPROPERTY(Replicated)
	float StateSeconds = 0.0f;

	bool bInvulnerable = false;
	bool bBlockHeld = false;
	FVector CachedAimOrigin = FVector::ZeroVector;
	FVector CachedAimDir = FVector::ForwardVector;
	double HitStopEndTimeReal = 0.0;
	FTimerHandle StateTimerHandle;
	FTimerHandle ReloadTimerHandle;
};
