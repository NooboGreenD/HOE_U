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
	// 4. «Пар не ждёт». Код первого шага остался от профилей, где задания кончались на третьем.
	Efim,
	Valve,
	// 5. «Латунь под ногами»
	Errand,
	Brass,
	Rivet,
	Deliver,
	// 6. «Ходок на просеке»
	Walker,
	Beacon,
	// 7. «Птицы замолчали». Код первого шага остался от профилей, где задания кончались на шестом.
	Shrine,
	Greed,
	Escape,
	// 8. «Чужая печать»
	Seal,
	/** Стартовая история пройдена. */
	Done,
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
	inline const FName Efim(TEXT("Efim"));

	inline const TCHAR* const HomeStation = TEXT("Бор-Пассаж");
	/** Просека, где нашли игрока: от станции, см. Там стоит межевая веха. */
	inline const FVector Clearing(-22550.0, -6600.0, 400.0);
	/** Старое капище с живой жилой, за просекой: от станции, см. */
	inline const FVector Shrine(-26500.0, -3800.0, 400.0);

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
	bool IsRunning() const { return Step > EHoeStoryStep::None && Step < EHoeStoryStep::Done; }

	EHoeStoryStep GetStep() const { return Step; }

	UFUNCTION(BlueprintPure, Category = "HOE|Story")
	FString GetStepCode() const;
	void RestoreCode(const FString& Code);

	/** Ответ игрока в разговоре (сервер). */
	void Answer(FName Who, FName Op);
	/** Что игрок сделал в мире (сервер). */
	void NoteVent();
	void NoteCrafted(FName Id);
	void NoteKill(const AActor* Enemy);
	void NoteSurvey(const FVector& Where);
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
	void Reward(int32 Wheels, const TCHAR* From);
	/** Местная Тревога у капища: смолкают звонари, вокруг игрока встают ходоки (сервер). */
	void RaiseAlarm();
	void CalmAlarm();
	/** Обучение в поезде: до высадки игрок приходит в себя у Агры, потом у станции. */
	bool IsAboard() const { return Step > EHoeStoryStep::None && Step <= EHoeStoryStep::Arrive; }
	bool IsStepDone() const;
	void Save() const;
	AHoeCharacter* GetCharacter() const;

	UPROPERTY(Replicated)
	EHoeStoryStep Step = EHoeStoryStep::None;

	FTimerHandle PollTimer;
	FTimerHandle AlarmTimer;
	/** Ходоки этой Тревоги: видит их каждый, но подняты они ради одного игрока. */
	TArray<TWeakObjectPtr<AActor>> AlarmWalkers;
	double WaitUntil = 0.0;
	bool bFresh = false;
};
