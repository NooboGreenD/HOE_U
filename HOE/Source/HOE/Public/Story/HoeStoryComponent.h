#pragma once

#include "Components/ActorComponent.h"
#include "HoeStoryComponent.generated.h"

class AHoeCharacter;
class AHoeStoryPerson;

/** Шаги стартовой истории «Кто прошил?» (docs/45). Порядок менять можно: в профиль пишется код шага, а не номер. */
UENUM()
enum class EHoeStoryStep : uint8
{
	/** Истории нет: старый профиль или карта без лазарета. */
	None,
	// 1. «Проснулся, плати»
	Wake,
	Install,
	// 2. «Вещи под расписку»
	Bundle,
	Dress,
	// 3. «Человек без билета»
	Cashier,
	Contract,
	Map,
	Arrive,
	/** Первые три задания пройдены. С этого шага начнётся четвёртое. */
	Landed,
	Skipped,
	Count
};

struct FHoeStoryStepInfo
{
	const TCHAR* Code;
	const TCHAR* Quest;
	const TCHAR* Goal;
	const TCHAR* Hint;
};

struct FHoeTalkReply
{
	FString Text;
	/** Следующая реплика собеседника. Пусто: разговор окончен. */
	FName Next;
	/** Что выполнит сервер. Пусто: ничего. */
	FName Op;
};

struct FHoeTalkNode
{
	FString Text;
	TArray<FHoeTalkReply> Replies;
};

namespace HoeStory
{
	inline const FName Agra(TEXT("Agra"));
	inline const FName Dar(TEXT("Dar"));

	const FHoeStoryStepInfo& GetInfo(EHoeStoryStep Step);
	/** С какой реплики собеседник начинает разговор на этом шаге. */
	FName GetOpening(FName Who, EHoeStoryStep Step);
	const FHoeTalkNode* FindNode(FName Id);
}

/** Личный ход стартовой истории. Шаги меняет сервер, видит их только владелец. */
UCLASS(ClassGroup = (HOE))
class HOE_API UHoeStoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UHoeStoryComponent();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Начать историю, как только найдётся лазарет (сервер). Если его на карте нет, новичок получает обычный набор. */
	void StartNew();
	/** После загрузки профиля: незаконченное в поезде продолжается в поезде (сервер). */
	void Resume();
	/** Погибший во время обучения приходит в себя у Агры. false: обычное возрождение (сервер). */
	bool WakeAtAgra();

	UFUNCTION(BlueprintPure, Category = "HOE|Story")
	bool IsRunning() const { return Step > EHoeStoryStep::None && Step < EHoeStoryStep::Landed; }

	EHoeStoryStep GetStep() const { return Step; }

	UFUNCTION(BlueprintPure, Category = "HOE|Story")
	FString GetStepCode() const;
	void RestoreCode(const FString& Code);

	/** Ответ игрока в разговоре (сервер). */
	void Answer(FName Who, FName Op);
	/** Игрок открыл карту материка (его экран). */
	void NoteMapOpened();

	/** Район поиска для карт: центр и радиус, см. */
	bool GetSearchArea(FVector2D& OutCenter, double& OutRadiusCm) const;

	/** Собеседник, которого ждёт текущий шаг, если он ближе ReachCm: E достаётся ему, а не соседнему столу. */
	AHoeStoryPerson* FindAwaited(double ReachCm) const;

	/** Выданное для задания нельзя выбросить, пока оно не пригодилось. */
	bool KeepsItem(FName Id) const;

private:
	UFUNCTION(Server, Reliable)
	void ServerNoteMapOpened();

	void Poll();
	void WaitForTrain();
	void SetStep(EHoeStoryStep Next);
	bool IsStepDone() const;
	void Save() const;
	AHoeCharacter* GetCharacter() const;

	UPROPERTY(Replicated)
	EHoeStoryStep Step = EHoeStoryStep::None;

	FTimerHandle PollTimer;
	double WaitUntil = 0.0;
	bool bFresh = false;
};
