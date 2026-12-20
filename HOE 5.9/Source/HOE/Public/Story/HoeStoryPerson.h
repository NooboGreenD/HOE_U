#pragma once

#include "Interaction/HoeBench.h"
#include "Interaction/HoeInteractable.h"
#include "HoeStoryPerson.generated.h"

class AHoeCharacter;
class AHoeStationHub;
class UCapsuleComponent;
class USkeletalMeshComponent;

/** Житель Вечного Состава, с которым говорят (docs/11 §5). Начало актора в середине тела, лицом на +X. */
UCLASS()
class HOE_API AHoeStoryPerson : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeStoryPerson();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Сервер, сразу после появления. */
	void SetWho(FName InWho);
	FName GetWho() const { return Who; }

	/** «Жестянщица Агра». */
	FString GetTitle() const;

	/** Выполнить ответ игрока (сервер). */
	void Serve(AHoeCharacter& Character, FName Op);

	/** Повернуться к собеседнику. Только на его экране: говорить могут сразу несколько игроков. */
	void FaceTo(const FVector& Where);

	/** Ефим, его клапан, кучи лома и ходок на просеке (сервер). */
	static void PopulateStation(AHoeStationHub& Station);

	static constexpr double HalfHeightCm = 90.0;
	static constexpr double TalkReachCm = 450.0;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnRep_Who();

	void Dress();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Story")
	TObjectPtr<UCapsuleComponent> Capsule;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Story")
	TObjectPtr<USkeletalMeshComponent> BodyMesh;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Clothes;

	UPROPERTY(ReplicatedUsing = OnRep_Who)
	FName Who;
};

/** Край операционного стола, где новичок приходит в себя. Сам туда не садится никто, E только поднимает. */
UCLASS()
class HOE_API AHoeSickbed : public AHoeBench
{
	GENERATED_BODY()

public:
	AHoeSickbed();

	virtual bool CanInteract(const APawn* Interactor) const override;

	/** Усадить (сервер). false: все места заняты. */
	bool Admit(AHoeCharacter& Patient);

	static AHoeSickbed* Find(const UWorld* World);
};
