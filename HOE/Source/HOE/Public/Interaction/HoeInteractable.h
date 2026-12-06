#pragma once

#include "GameFramework/Actor.h"
#include "HoeInteractable.generated.h"

class APawn;
class UHoeInteractableRegistry;

/**
 * Базовый интерактив (столп П6, docs/04 §3): «всё, что выглядит рабочим — работает».
 * Сервер-авторитетная модель заложена: состояния интерактивов предназначены
 * для репликации (дормантные в реестре — docs/05 §4); прототип — standalone.
 * Автоматически регистрируется в UHoeInteractableRegistry своего мира.
 */
UCLASS(Abstract)
class HOE_API AHoeInteractable : public AActor
{
	GENERATED_BODY()

public:
	AHoeInteractable();

	/** Может ли актор взаимодействовать прямо сейчас (реализация в cpp — одно определение). */
	UFUNCTION(BlueprintPure, Category = "HOE|Interaction")
	virtual bool CanInteract(const APawn* Interactor) const;

	/** Публичный доступ к состоянию (bActive protected — реестр читает через геттер). */
	bool IsActive() const { return bActive; }

	/** Действие взаимодействия (контекстное кольцо — docs/04 §1). */
	UFUNCTION(BlueprintCallable, Category = "HOE|Interaction")
	virtual void Interact(APawn* Interactor);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Назначить каноническую 3-слойную палитру мешам интерактива (docs/03 §2, docs/13 §3.4, спринт 16). */
	virtual void ApplyGreyboxPalette();

	/** Интерактив активно работает (вентиль открыт, бочка целая...). */
	UPROPERTY(EditDefaultsOnly, Category = "HOE|Interaction")
	bool bActive = true;

	/** Диегетическая подсказка прототипа. */
	UPROPERTY(EditDefaultsOnly, Category = "HOE|Interaction")
	FName InteractableTag = NAME_None;

private:
	void RegisterInWorld();
	void UnregisterFromWorld();
};
