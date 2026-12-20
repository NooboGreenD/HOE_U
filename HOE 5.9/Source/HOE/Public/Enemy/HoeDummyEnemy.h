#pragma once

#include "GameFramework/Character.h"
#include "HoeDummyEnemy.generated.h"

class AController;
class APawn;
class UHoeHealthComponent;
class UStaticMeshComponent;

/**
 * Манекен и базовый класс врагов/фауны (docs/10 §6, docs/12 §1-5).
 * Серый куб — серобокс-визуал из Engine BasicShapes (без бинарных ассетов).
 */
UCLASS()
class HOE_API AHoeDummyEnemy : public ACharacter
{
	GENERATED_BODY()

public:
	AHoeDummyEnemy();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	/** Куб заменён моделью набора (только там, где есть картинка). */
	bool bHasSilhouette = false;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "HOE")
	TObjectPtr<UHoeHealthComponent> Health;

	/** Модифицировать входящий урон до вычитания HP (напр. память рогов Оленя-латунника, гон/ярость фауны; сервер). */
	virtual float ModifyIncomingDamage(float RawDamage, AController* InstigatedBy, AActor* DamageCauser);

	/** Перехватить смертельный удар до гибели (напр. нокдаун Паломника-Эхо под обряд пощады, docs/12 §5; сервер). */
	virtual bool InterceptLethalBlow(APawn* AttackerPawn);

	/** Выдать экологический трофей/дроп бестиария охотнику при гибели (сервер). */
	virtual void GrantBestiaryDrops(APawn* KillerPawn);

	/** Реакция на толчок игрока [G] (сбивает память удара на рогах / замах). */
	virtual void OnShovedByPlayer(APawn* ShoverPawn);

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	virtual void HandleDied();
};
