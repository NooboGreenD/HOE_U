#pragma once

#include "Components/ActorComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "HoeBodyComponent.generated.h"

class USkeletalMesh;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * Внешность персонажа (docs/42 §5): тело, надетые доспехи, оружие в руках и за спиной, вживлённые импланты.
 * Модели строит tools/ue-editor/build_character_gear.py. На dedicated-сервере ничего не создаётся.
 */
UCLASS(ClassGroup = (HOE))
class HOE_API UHoeBodyComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeBodyComponent();

	/** Создать тело. Повторный вызов ничего не делает. */
	void Build();

	/** Привести внешность к тому, что надето, вживлено и сколько Тлена. */
	void Refresh();

	/** Сидящий убирает оружие за спину. */
	void SetHandsFree(bool bFree);

	/** Все видимые части: для портрета в окне инвентаря. */
	void GetParts(TArray<UPrimitiveComponent*>& OutParts) const;

	static constexpr int32 GradeLooks = 6;
	/** Отделка вещи по качеству: 0..4, уникальная 5. */
	static int32 GetGradeLook(const FHoeItemDef& Def);

private:
	USkeletalMeshComponent* GetBody() const;
	void Wear(int32 Slot, const FString& Name, int32 Grade);
	void Hold(int32 Slot, const FHoeItemDef* Def, bool bInHand);
	static void Paint(class UMeshComponent* Mesh, int32 Grade);

	/** Голова, торс, руки, ноги, затем импланты по гнёздам тела. */
	static constexpr int32 ArmourSlots = 4;
	static constexpr int32 ImplantSlots = FHoeCraftLibrary::TotalBodySlots;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Skinned;

	/** Основное, запасное, щит. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Held;

	UPROPERTY(Transient)
	TObjectPtr<class UMaterialInstanceDynamic> Skin;

	bool bHandsFree = false;
};
