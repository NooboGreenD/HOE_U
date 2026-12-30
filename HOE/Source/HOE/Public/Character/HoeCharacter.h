#pragma once

#include "Audio/HoeAudioCatalogAsset.h"
#include "Economy/HoeEconomyTypes.h"
#include "GameFramework/Character.h"
#include "HoeCharacter.generated.h"

class UEnhancedInputComponent;
class USpringArmComponent;
class UCameraComponent;
class UStaticMeshComponent;
class AHoeInteractable;
class AHOERailVehiclePrototype;
class AHOERailWagonPrototype;
class AHOERailTurnoutVisual;
class AHOERailTurntablePrototype;
class UHoeCombatComponent;
class UHoeInventoryComponent;
class UHoeMasteryComponent;
class UHoePvpTerritoryComponent;
class UHoeResonanceToolComponent;
class UHoeTaintComponent;
class UHoeHealthComponent;
class UHoeFactionComponent;
class UHoeSocialEconomyComponent;
class UHoeVwsCompartmentComponent;
class UHoeMetricsLogger;
class UHoeStaminaComponent;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/** Локальное уведомление HUD конкретного игрока (рисуется на его Canvas, не дублируется в других окнах PIE). */
struct FHoeHudToast
{
	int32 Key = 0;
	FString Text;
	FLinearColor Color = FLinearColor::White;
	double ExpireRealTime = 0.0;
};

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
	explicit AHoeCharacter(const FObjectInitializer& ObjectInitializer);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Camera")
	TObjectPtr<UCameraComponent> FollowCamera;

	/** Тело, доспехи, оружие и импланты на виду (docs/42 §5). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Body")
	TObjectPtr<class UHoeBodyComponent> Body;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Combat")
	TObjectPtr<UHoeStaminaComponent> Stamina;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Combat")
	TObjectPtr<UHoeCombatComponent> Combat;

	/** Четыре физических Резонанс-инструмента на шкале перегрева (спринт 19, F3.1 — docs/04 §2.4). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Combat")
	TObjectPtr<UHoeResonanceToolComponent> ResonanceTools;

	UPROPERTY(VisibleAnywhere, Category = "HOE")
	TObjectPtr<class UHoeHookComponent> Hook;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Health")
	TObjectPtr<UHoeHealthComponent> Health;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Metrics")
	TObjectPtr<UHoeMetricsLogger> Metrics;

	/** Репутация фракций (спринт 10, docs/04 §3: 25 ступеней). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Factions")
	TObjectPtr<UHoeFactionComponent> Factions;

	/** Инвентарь крафта (спринт 8): ресурсы + предметы, реплицируется. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	TObjectPtr<UHoeInventoryComponent> Inventory;

	/** Тлен-шкала (спринт 8): влияет на билд. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Craft")
	TObjectPtr<UHoeTaintComponent> Taint;

	/** MMO-экономика слайса (спринт 13, эпик E7): колёсы, цех и почта-телеграф. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Economy")
	TObjectPtr<UHoeSocialEconomyComponent> Economy;

	/** Горизонтальное мастерство (спринт 20, F3.2): 12 промыслов × 100 тиров и 3 слота техник. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Progression")
	TObjectPtr<UHoeMasteryComponent> Mastery;

	/** Территориальный закон PvP, Риск-зона «Шов» и Страхование экспедиций (спринт 21, F3.3). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|PvP")
	TObjectPtr<UHoePvpTerritoryComponent> PvpTerritory;

	/** Личное купе резонатора на «Вечном Составе» — отделка, сейф-рундук и 4 трофея (спринт 24, F3.6 — VWS). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|VWS")
	TObjectPtr<UHoeVwsCompartmentComponent> VwsCompartment;

	/** Стартовая история и обучение (docs/45). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE|Story")
	TObjectPtr<class UHoeStoryComponent> Story;

	/** Спринт 29 / F4.4: любой легальный импульс сообщает анти-читу окно повышенного порога скорости. */
	virtual void LaunchCharacter(FVector LaunchVelocity, bool bXYOverride, bool bZOverride) override;
	/** В кресле машиниста пробел даёт свисток. */
	virtual void Jump() override;

	/** Камера машиниста; nullptr: обычная. */
	void ApplyDriverView(const class AHoeDriverSeat* Seat);

    // Independent narrow-gauge input; RPCs run on the possessed character, not an unowned locomotive.
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailInteract(AHOERailVehiclePrototype* Target);
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailNotch(int32 Delta);
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailAux(uint8 Action);
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailPassenger(AHOERailWagonPrototype* Wagon,uint8 Action);
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailCouple(AHOERailVehiclePrototype* Lead,AHOERailWagonPrototype* Wagon,bool bDetach);
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailSwitch(AHOERailTurnoutVisual* Lever);
    UFUNCTION(BlueprintCallable,Category="HOE|NarrowRail") void NarrowRailTable(AHOERailTurntablePrototype* Table,int32 Index);
    FString NarrowRailKeyLabel(int32 Action)const;

	/** На чём персонаж едет; nullptr: пешком. Ставит сам AHoeMount на обеих сторонах. */
	class AHoeMount* GetMount() const { return Mount; }
	void SetMount(AHoeMount* InMount) { Mount = InMount; }
	/** Ввод седока за кадр: X вперёд, Y вправо. */
	FVector2D TakeRideInput()
	{
		const FVector2D Taken = RideInput;
		RideInput = FVector2D::ZeroVector;
		return Taken;
	}

	UFUNCTION(BlueprintPure, Category = "HOE|Movement") bool IsSprinting() const { return bSprinting; }
	UFUNCTION(BlueprintPure, Category = "HOE|Combat") bool IsRifleAiming() const { return bRifleAiming; }

	/** Фидбек крафта/прошивки на экран конкретного игрока (работает и в сетевом PIE на 2+ окна). */
	UFUNCTION(Client, Reliable)
	void ClientNotifyCraftMessage(const FString& Message, FColor Color);

	UFUNCTION(Exec)
	void GuildCreate(const FString& GuildTitle);

	UFUNCTION(Server, Reliable)
	void ServerGuildCreate(const FString& GuildTitle);

	/** Фидбек киосков MMO-экономики (аукцион, цех, почта-телеграф). */
	UFUNCTION(Client, Reliable)
	void ClientNotifyEconomyMessage(const FString& Message, FColor Color);

	/** Универсальная отправка персонального тоста в Canvas-HUD конкретного игрока (изолировано между окнами PIE). */
	UFUNCTION(Client, Reliable)
	void ClientPushHudToast(int32 Key, float DurationSeconds, FColor Color, const FString& Message);

	/** Аудио-тактильный отклик клиента (спринт 18): пространственный/2D звук + комфортный импульс камеры. */
	UFUNCTION(Client, Unreliable)
	void ClientPlayTactileAndSound(EHoeSoundCue Cue, EHoeTactileImpulse Impulse, FVector WorldLocation, bool bSpatial3D, float Intensity);

	void ApplyLocalTactileImpulse(EHoeTactileImpulse Impulse, float Intensity);

	static void NotifyActorToast(AActor* TargetActor, int32 Key, float DurationSeconds, FColor Color, const FString& Message);
	void PushLocalHudToast(int32 Key, float DurationSeconds, FColor Color, const FString& Message);
	void GatherActiveHudToasts(TArray<FHoeHudToast>& OutToasts);

	/** Сообщение мира (поезд, погода) в ленту игрока за этим экраном; на выделенном сервере ничего не делает. */
	static void PushLocalPlayerToast(const UWorld* World, int32 Key, float DurationSeconds, FColor Color, const FString& Message);

	/**
	 * Кнопка окна у стойки (docs/40): выбор и действие приходят серверу одним вызовом.
	 * Id: чертёж, контракт или вещь; Number: номер лота. Если выбранного уже нет, сервер ничего не делает.
	 */
	UFUNCTION(Server, Reliable)
	void ServerUseStand(AHoeInteractable* Target, EHoeEconomyOpMode Mode, FName Id, int32 Number);

	/** Сдать припасы в сезонную кампанию (то же, что Enter). */
	void RequestSeasonSupply();

	/** Обновить внешность: надетое, импланты, Тлен. */
	void RefreshBodyVisuals();

	/** Камера и скорость хода по прицелу, спринту и весу экипировки. */
	void ApplyCameraAimState();

	/** Волна посоха видна всем. */
	UFUNCTION(NetMulticast, Unreliable)
	void MulticastStaffWave(float Reach);

	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

protected:
	virtual void BeginPlay() override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void BaseChange() override;

private:
	// --- ввод (прототип: программные IA_/IMC_; UPROPERTY = видимы GC) ---
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> ProtoIMC;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_MoveForward;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_MoveRight;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_LookYaw;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_LookPitch;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_AttackLight;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_AttackHeavy;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Block;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Parry;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Dodge;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Sprint;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Jump;

	/** Миграция ввода в ассеты: если задан (BP-наследник), используется вместо программного IMC. См. docs/QUICKSTART_INPUT_ASSETS.md. */
	UPROPERTY(EditDefaultsOnly, Category = "HOE|Input")
	TObjectPtr<UInputMappingContext> ImportedIMC;

	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnDummy;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnWalker;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnPressurer;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnShieldbearer;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnCrowd;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Interact;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_Shove;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugCycleState;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugGrantResources;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugAddTaint;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnNodeBrass;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnNodeVein;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnBotSwarm;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnZones;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnStress;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnContractBoard;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnStation;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleCraftCategory;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleCraftRecipe;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnBench;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnEconomyHub;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_ToggleEconomyMode;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleEconomySlot;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_TriggerManifestation;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnSurveyBeacon;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DeploySliceShowcase;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_ExportG2Report;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_FileBugMarker;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_SavePersistenceSnapshot;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_WipePersistenceProfile;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleBestiarySpecies;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_SpawnBestiarySpecies;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnBarricade;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleWeapon;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleResonanceTool;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_UseResonanceTool;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleMasteryCursor;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_ActivateMasterySlot;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_TogglePvpFlag;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_ToggleEchoPath;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_BuyExpeditionInsurance;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnSynodShrine;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnSeamRift;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnSupplyCaravan;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_CycleWorldBiome;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnGuardianBoss;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_SpawnOrUseVwsPavilion;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_SeasonCampaignSupply;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnCliff;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnFire;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnBarrel;
	UPROPERTY(Transient) TObjectPtr<UInputAction> IA_DebugSpawnVent;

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
	void OnDebugSpawnDummy(const FInputActionValue& Value);
	void OnDebugSpawnWalker(const FInputActionValue& Value);
	void OnDebugSpawnPressurer(const FInputActionValue& Value);
	void OnDebugSpawnShieldbearer(const FInputActionValue& Value);
	void OnDebugSpawnCrowd(const FInputActionValue& Value);
	void OnInteract(const FInputActionValue& Value);
	void OnShove(const FInputActionValue& Value);
	void OnDebugCycleState(const FInputActionValue& Value);
	void OnDebugGrantResources(const FInputActionValue& Value);
	void OnDebugAddTaint(const FInputActionValue& Value);
	void OnDebugSpawnNodeBrass(const FInputActionValue& Value);
	void OnDebugSpawnNodeVein(const FInputActionValue& Value);
	void OnDebugSpawnBotSwarm(const FInputActionValue& Value);
	void OnDebugSpawnZones(const FInputActionValue& Value);
	void OnDebugSpawnStress(const FInputActionValue& Value);
	void OnDebugSpawnContractBoard(const FInputActionValue& Value);
	void OnDebugSpawnStation(const FInputActionValue& Value);
	void OnCycleCraftCategory(const FInputActionValue& Value);
	void OnCycleCraftRecipe(const FInputActionValue& Value);
	void OnDebugSpawnBench(const FInputActionValue& Value);
	void ApplySelectedCraftRecipe();
	void OnDebugSpawnEconomyHub(const FInputActionValue& Value);
	void OnToggleEconomyMode(const FInputActionValue& Value);
	void OnCycleEconomySlot(const FInputActionValue& Value);
	void OnTriggerManifestation(const FInputActionValue& Value);
	void OnDebugSpawnSurveyBeacon(const FInputActionValue& Value);
	void OnDeploySliceShowcase(const FInputActionValue& Value);
	void OnExportG2Report(const FInputActionValue& Value);
	void OnFileBugMarker(const FInputActionValue& Value);
	void OnSavePersistenceSnapshot(const FInputActionValue& Value);
	void OnWipePersistenceProfile(const FInputActionValue& Value);
	void OnCycleBestiarySpecies(const FInputActionValue& Value);
	void OnSpawnBestiarySpecies(const FInputActionValue& Value);
	void OnDebugSpawnBarricade(const FInputActionValue& Value);
	void OnCycleWeapon(const FInputActionValue& Value);
	void OnCycleResonanceTool(const FInputActionValue& Value);
	void OnUseResonanceTool(const FInputActionValue& Value);
	void OnCycleMasteryCursor(const FInputActionValue& Value);
	void OnActivateMasterySlot(const FInputActionValue& Value);
	void OnTogglePvpFlag(const FInputActionValue& Value);
	void OnToggleEchoPath(const FInputActionValue& Value);
	void OnBuyExpeditionInsurance(const FInputActionValue& Value);
	void OnDebugSpawnSynodShrine(const FInputActionValue& Value);
	void OnDebugSpawnSeamRift(const FInputActionValue& Value);
	void OnDebugSpawnSupplyCaravan(const FInputActionValue& Value);
	void OnCycleWorldBiome(const FInputActionValue& Value);
	void OnDebugSpawnGuardianBoss(const FInputActionValue& Value);
	void OnSpawnOrUseVwsPavilion(const FInputActionValue& Value);
	void OnSeasonCampaignSupply(const FInputActionValue& Value);
	void OnDebugSpawnCliff(const FInputActionValue& Value);
	void OnDebugSpawnFire(const FInputActionValue& Value);
	void OnDebugSpawnBarrel(const FInputActionValue& Value);
	void OnDebugSpawnVent(const FInputActionValue& Value);

	// --- Сеть (спринт 4): сервер-авторитетные действия ---
	/** E: интеракт уходит серверу (взрывы/шлюзы живут там). */
	UFUNCTION(Server, Reliable)
	void ServerInteract(AHoeInteractable* Target);
    UFUNCTION(Server,Reliable) void ServerNarrowRailInteract(AHOERailVehiclePrototype* Target);
    UFUNCTION(Server,Reliable) void ServerNarrowRailNotch(int32 Delta);
    UFUNCTION(Server,Reliable) void ServerNarrowRailAux(uint8 Action);
    UFUNCTION(Server,Reliable) void ServerNarrowRailPassenger(AHOERailWagonPrototype* Wagon,uint8 Action);
    UFUNCTION(Server,Reliable) void ServerNarrowRailCouple(AHOERailVehiclePrototype* Lead,AHOERailWagonPrototype* Wagon,bool bDetach);
    UFUNCTION(Server,Reliable) void ServerNarrowRailSwitch(AHOERailTurnoutVisual* Lever);
    UFUNCTION(Server,Reliable) void ServerNarrowRailTable(AHOERailTurntablePrototype* Table,int32 Index);
    double NextNarrowRailNotchLocal=0.;

    UFUNCTION(Server, Reliable)
    void ServerQuarry(AHoeInteractable* Target, uint32 Revision, uint32 Serial, uint8 Mode);
    friend class FHoeQuarryNetProbe;
    uint32 QuarrySerial = 0;
    uint32 LastQuarrySerial = 0;
	/** Спринт 29 / F4.4: состояние спринта на сервере (CMC сервера и порог анти-чита знают о 600 см/с). */
	UFUNCTION(Server, Reliable)
	void ServerSetSprinting(bool bNewSprinting);
	/** Ручной цикл резонанс-погоды (клавиша 0). */
	UFUNCTION(Server, Reliable)
	void ServerCycleWeatherState();
	/** Debug: выдать ресурсы крафта (клавиша C). */
	UFUNCTION(Server, Reliable)
	void ServerDebugGrantResources();
	/** Debug: прибавить Тлен (клавиша X). */
	UFUNCTION(Server, Reliable)
	void ServerDebugAddTaint();
	/** Спавны 1-9: класс уходит серверу, реплицируется всем клиентам. */
	UFUNCTION(Server, Reliable)
	void ServerDebugSpawn(TSubclassOf<AActor> ActorClass, float ForwardOffsetCm, bool bFacePlayer);
	/** Спринт 11: серверный спавн станции «Бор-Пассаж» и 3-вагонного поезда с привязкой к земле (U). */
	UFUNCTION(Server, Reliable)
	void ServerDebugSpawnStation();
	/** Спринт 12: серверный выбор активного чертежа из каталога 60 предметов / 20 имплантов (Z/R). */
	UFUNCTION(Server, Reliable)
	void ServerSelectCraftRecipe(FName NewRecipeId);
	/** Спринт 13: спавн полевого ряда киосков MMO-экономики (Аукцион · Цех · Почта-телеграф, J). */
	UFUNCTION(Server, Reliable)
	void ServerDebugSpawnEconomyHub();
	/** Спринт 13: переключение режима киосков экономики Покупка/Выдача <-> Выставить/Вложить/Отправить (H). */
	UFUNCTION(Server, Reliable)
	void ServerToggleEconomyMode();
	/** Спринт 13: перелистывание выбранного лота аукциона и слота склада цеха (P). */
	UFUNCTION(Server, Reliable)
	void ServerCycleEconomySlot();
	/** Спринт 14 (E6): запуск/смена следующего из 6 публичных «Явлений» Резонанса (O). */
	UFUNCTION(Server, Reliable)
	void ServerTriggerManifestation();
	/** Спринт 14 (E3): спавн полевой межевой вехи разведки с привязкой к земле (L). */
	UFUNCTION(Server, Reliable)
	void ServerDebugSpawnSurveyBeacon();
	/** Спринт 15 (E8): развернуть полный полигон вертикал-слайса «Пепельный бор» в одно нажатие (,). */
	UFUNCTION(Server, Reliable)
	void ServerDeploySliceShowcase();
	/** Спринт 15 (E8): сформировать и сохранить JSON-отчёт KPI гейта G2 + показать сводку (.). */
	UFUNCTION(Server, Reliable)
	void ServerExportG2Report();
	/** Спринт 15 (E8): записать диагностическую баг-метку закрытого теста в bug_reports.jsonl (/). */
	UFUNCTION(Server, Reliable)
	void ServerFileBugMarker();
	/** Спринт 16 (Persistence): ручное сохранение снапшота персонажа и региона (;). */
	UFUNCTION(Server, Reliable)
	void ServerSavePersistenceSnapshot();
	/** Спринт 16 (Persistence): двухшаговый чистый сброс («вайп») профиля персонажа ('). */
	UFUNCTION(Server, Reliable)
	void ServerWipePersistenceProfile();
	/** Спринт 17 (Бестиарий): серверный спавн выбранного существа «Пепельного бора» ([). */
	UFUNCTION(Server, Reliable)
	void ServerSpawnBestiarySpecies(int32 SpeciesIndex);
	/** Спринт 18: серверный спавн предфрактурируемой баррикады бора с жильным тайником (\). */
	UFUNCTION(Server, Reliable)
	void ServerSpawnBarricade();
	/** Спринты 22–23 (F3.4/F3.5): переключение активной провинции из 9 биомов релиза (Insert). */
	UFUNCTION(Server, Reliable)
	void ServerCycleWorldBiome();
	/** Спринт 24 (F3.6): спавн полевого павильона VWS или быстрый доступ к личному купе (BackSpace). */
	UFUNCTION(Server, Reliable)
	void ServerSpawnOrUseVwsPavilion();
	/** Спринт 24 (F3.6): сводка Летописца и прямая поставка в кампанию S1 «Пепел» (Enter). */
	UFUNCTION(Server, Reliable)
	void ServerSeasonCampaignSupply();
	UFUNCTION()
	void HandleHealthChanged(float Current, float Max);

	void TickTactileCameraSpring();
	void GetDesiredCameraBase(FVector& OutOffset, float& OutFov) const;

	void SpawnDebugActorOrServer(TSubclassOf<AActor> ActorClass, float ForwardOffsetCm, bool bFacePlayer);
	void SpawnDebugActor(TSubclassOf<AActor> ActorClass, float ForwardOffsetCm, bool bFacePlayer);
	/** UFUNCTION обязателен: биндится через Health->OnDied.AddDynamic. */
	UFUNCTION()
	void HandleDied();
	void Respawn();

	UPROPERTY(Transient)
	TObjectPtr<AHoeMount> Mount;

	FVector2D RideInput = FVector2D::ZeroVector;

	FVector CachedSpawnLocation = FVector::ZeroVector;
	FTimerHandle RespawnTimerHandle;

	// Скорости: шаг 1.6 / бег 4.2 / спринт 6.0 м/с (docs/04 §1).
	static constexpr float WalkSpeed = 420.0f;
	static constexpr float SprintSpeed = 600.0f;
	bool bSprinting = false;
	bool bRifleAiming = false;
	bool bOnTrainDeck = false;
	int32 CurrentCraftCategoryIndex = 0;
	int32 CurrentCraftRecipeIndex = 0;
	int32 SelectedBestiarySpeciesIndex = 0;
	double LastWipeArmRealTime = -100.0;
	TArray<FHoeHudToast> LocalHudToasts;

	// --- Тактильная пружина камеры (спринт 18, docs/03 §10: 0 укачивания, 0 дрейфа) ---
	FTimerHandle TactileSpringTimerHandle;
	EHoeTactileImpulse ActiveTactileImpulse = EHoeTactileImpulse::None;
	float TactileElapsedSec = 0.0f;
	float TactileDurationSec = 0.25f;
	float TactileIntensity = 1.0f;
};
