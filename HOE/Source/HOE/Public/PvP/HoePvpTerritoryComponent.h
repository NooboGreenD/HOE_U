#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Zone/HoeZoneVolume.h"
#include "HoePvpTerritoryComponent.generated.h"

class AHoeCharacter;

/**
 * Территориальный контур PvP, Риск-зоны «Шов», Кровяных тарифов и Страхования экспедиций
 * (docs/04 §4, §10, §13, спринт 21 — F3.3).
 */
UCLASS(ClassGroup = (HOE), meta = (BlueprintSpawnableComponent))
class HOE_API UHoePvpTerritoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	static constexpr int32 InsurancePolicyCostWheels = 15;

	UHoePvpTerritoryComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Переключить согласный Пограничный флаг PvP (+20% добычи и наград) [←] (клиент -> сервер). */
	void TogglePvpFlag();

	/** Оформить страховку экспедиции (15 колёс, вне Шва) и выбрать защищённый «Узел» для Шва [PageDown] (клиент -> сервер). */
	void BuyInsuranceOrSelectProtectedNode();

	/** Проверить допустимость урона от другого игрока (сервер; начисляет «кровяные» за агрессию в пограничье). */
	bool AllowIncomingPlayerDamage(AHoeCharacter* AttackerChar);

	/** Обработать последствия гибели резонатора: полис страховки / разрыв сумки / Full-Loot тюк в Шве + выплата кровяных охотнику (сервер). */
	void HandleOwnerDeathConsequences(const FVector& DeathLocation, AHoeCharacter* KillerPlayer);

	void AddBloodBounty(int32 ExtraWheels, const TCHAR* Reason);
	void ClearBloodBountyAndTremor();

	UFUNCTION(BlueprintPure, Category = "HOE|PvP")
	EHoeZoneSecurityRule GetCurrentSecurityRule() const { return CurrentSecurityRule; }

	UFUNCTION(BlueprintPure, Category = "HOE|PvP")
	bool IsPvpFlagged() const { return bPvpFlagged; }

	UFUNCTION(BlueprintPure, Category = "HOE|PvP")
	bool IsExpeditionInsured() const { return bExpeditionInsured; }

	UFUNCTION(BlueprintPure, Category = "HOE|PvP")
	bool IsInSeamFullLoot() const { return CurrentSecurityRule == EHoeZoneSecurityRule::SeamFullLoot; }

	UFUNCTION(BlueprintPure, Category = "HOE|PvP")
	int32 GetBloodBountyWheels() const { return BloodBountyWheels; }

	UFUNCTION(BlueprintPure, Category = "HOE|PvP")
	bool HasDefeatTremor() const { return DefeatTremorRemainingSec > 0.0f; }

	FName GetProtectedNodeItemId() const { return ProtectedNodeItemId; }
	FString BuildHudSummaryLine() const;

	static const TCHAR* GetSecurityRuleLabel(EHoeZoneSecurityRule Rule);

	// --- Снапшоты Persistence ---
	void RestoreSnapshot(bool bInFlagged, bool bInInsured, int32 InBounty, FName InProtectedId);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void TerritoryHeartbeatTick();

	UFUNCTION(Server, Reliable)
	void ServerTogglePvpFlag();

	UFUNCTION(Server, Reliable)
	void ServerBuyInsuranceOrSelectNode();

	UPROPERTY(Replicated)
	EHoeZoneSecurityRule CurrentSecurityRule = EHoeZoneSecurityRule::PatronagePvE;

	UPROPERTY(Replicated)
	bool bPvpFlagged = false;

	UPROPERTY(Replicated)
	bool bExpeditionInsured = false;

	UPROPERTY(Replicated)
	int32 BloodBountyWheels = 0;

	UPROPERTY(Replicated)
	float DefeatTremorRemainingSec = 0.0f;

	UPROPERTY(Replicated)
	FName ProtectedNodeItemId = NAME_None;

	FTimerHandle TerritoryTimerHandle;
};
