// Автопрогон стартовой истории (docs/45 §4): ведёт персонажа по всем шагам теми же серверными вызовами,
// что и живой игрок (разговор, E у стенда, действия с сумкой, удары), и пишет в лог время каждого шага.
// Только для разработки: в выпуск не входит.

#include "Story/HoeStoryComponent.h"

#if !UE_BUILD_SHIPPING

#include "Bestiary/HoeBellbirdPerch.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Contracts/HoeSurveyBeacon.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Interaction/HoeBench.h"
#include "Interaction/HoeContractBoard.h"
#include "Interaction/HoeCraftingBench.h"
#include "Interaction/HoeResourceNode.h"
#include "Interaction/HoeResourceNodeVein.h"
#include "Interaction/HoeSteamVent.h"
#include "Story/HoeStoryPerson.h"
#include "Train/HoeInfirmaryTable.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTrainCar.h"

#include "Engine/DamageEvents.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeAutoplay, Log, All);

namespace HoeStoryAutoplay
{
	constexpr float TickSeconds = 0.5f;
	/** Столько ждём один шаг, потом прогон считается проваленным. */
	constexpr double StepTimeoutSeconds = 60.0;
	/** Пауза после переноса: подгрузить ячейки мира и встать на землю. */
	constexpr double SettleSeconds = 2.5;

	struct FRun
	{
		TWeakObjectPtr<AHoeCharacter> Character;
		FName Choice = TEXT("SealTrain");
		bool bQuit = false;
		EHoeStoryStep Step = EHoeStoryStep::None;
		double StepStart = 0.0;
		double RunStart = 0.0;
		/** Когда можно действовать: перенос и повтор действия ждут. */
		double ActAfter = 0.0;
		bool bMoved = false;
		int32 Actions = 0;
		FTimerHandle Timer;
	};

	FRun Run;

	const AHoeStationHub* FindHome(const UWorld* World)
	{
		for (TActorIterator<AHoeStationHub> It(World); It; ++It)
		{
			if (It->StationTitle == HoeStory::HomeStation)
			{
				return *It;
			}
		}
		return nullptr;
	}

	AHoeStoryPerson* FindPerson(const UWorld* World, FName Who)
	{
		for (TActorIterator<AHoeStoryPerson> It(World); It; ++It)
		{
			if (It->GetWho() == Who)
			{
				return *It;
			}
		}
		return nullptr;
	}

	template <typename T, typename Pred>
	T* FindNearest(const UWorld* World, const FVector& Near, Pred&& Accept)
	{
		T* Best = nullptr;
		double BestDist = TNumericLimits<double>::Max();
		for (TActorIterator<T> It(World); It; ++It)
		{
			const double Dist = FVector::DistSquared(It->GetActorLocation(), Near);
			if (Accept(**It) && Dist < BestDist)
			{
				Best = *It;
				BestDist = Dist;
			}
		}
		return Best;
	}

	FVector HomePoint(const UWorld* World, const FVector& Local)
	{
		const AHoeStationHub* Home = FindHome(World);
		return Home ? Home->GetActorTransform().TransformPosition(Local) : FVector::ZeroVector;
	}

	/** Высота земли под точкой; false, если ячейка ещё не подгружена. */
	bool GroundAt(const UWorld* World, const FVector& At, const AActor* Ignore, FVector& OutGround)
	{
		FHitResult Hit;
		FCollisionQueryParams Params(TEXT("HoeAutoplayGround"), false, Ignore);
		if (World->LineTraceSingleByChannel(Hit, At + FVector(0.0, 0.0, 5000.0), At - FVector(0.0, 0.0, 5000.0), ECC_WorldStatic, Params))
		{
			OutGround = Hit.ImpactPoint;
			return true;
		}
		return false;
	}

	/** Перенести игрока к цели и повернуть к ней лицом (камера смотрит туда же). */
	void MoveNear(AHoeCharacter& Character, const AActor& Target, double DistanceCm, double SideCm = 0.0)
	{
		const UWorld* World = Character.GetWorld();
		FVector Away = Character.GetActorLocation() - Target.GetActorLocation();
		Away.Z = 0.0;
		Away = Away.IsNearlyZero() ? Target.GetActorForwardVector() : Away.GetSafeNormal();
		FVector At = Target.GetActorLocation() + Away * DistanceCm + FVector::CrossProduct(Away, FVector::UpVector) * SideCm;
		FVector Ground;
		const bool bAboard = Target.GetAttachParentActor() && Target.GetAttachParentActor()->IsA<AHoeTrainCar>();
		if (!bAboard && GroundAt(World, At, &Character, Ground))
		{
			At = Ground;
		}
		At.Z += Character.GetDefaultHalfHeight() + 20.0;
		const FRotator Face = (Target.GetActorLocation() - At).Rotation();
		Character.GetCharacterMovement()->StopMovementImmediately();
		Character.TeleportTo(At, FRotator(0.0, Face.Yaw, 0.0), false, true);
		if (APlayerController* Player = Cast<APlayerController>(Character.GetController()))
		{
			Player->SetControlRotation(FRotator(-12.0, Face.Yaw, 0.0));
		}
	}

	void MoveToPoint(AHoeCharacter& Character, const FVector& Point)
	{
		FVector At = Point;
		FVector Ground;
		if (GroundAt(Character.GetWorld(), Point, &Character, Ground))
		{
			At = Ground;
		}
		At.Z += Character.GetDefaultHalfHeight() + 20.0;
		Character.GetCharacterMovement()->StopMovementImmediately();
		Character.TeleportTo(At, Character.GetActorRotation(), false, true);
	}

	void Say(AHoeCharacter& Character, FName Who, FName Op)
	{
		if (AHoeStoryPerson* Person = FindPerson(Character.GetWorld(), Who))
		{
			Character.ServerUseStand(Person, EHoeEconomyOpMode::Acquire, Op, 0);
		}
	}

	/** Действие с сумкой, как кнопка окна; отказ пишем в лог (тосты туда не попадают). */
	void ItemAction(AHoeCharacter& Character, EHoeItemAction Action, const FHoeItemRef& Ref, EHoeGearPlace Place = EHoeGearPlace::Count)
	{
		FString Reason;
		if (!Character.Inventory->CanDo(Action, Ref, Place, Reason))
		{
			UE_LOG(LogHoeAutoplay, Warning, TEXT("[AUTOPLAY] %s: отказ «%s», в сумке %d"), *Ref.Id.ToString(), *Reason, Character.Inventory->CountOf(Ref.Id));
		}
		Character.Inventory->RequestAction(Action, Ref, Place);
	}

	void Hit(AHoeCharacter& Character, AActor& Victim, float Damage)
	{
		Victim.TakeDamage(Damage, FDamageEvent(), Character.GetController(), &Character);
	}

	/** Где стоят жители и вещи у станции: высота над землёй выдаёт тех, кто повис в воздухе или ушёл в склон. */
	void ReportPlaces(const UWorld* World)
	{
		const auto Report = [World](const AActor* Actor, const TCHAR* What)
		{
			if (!Actor)
			{
				UE_LOG(LogHoeAutoplay, Warning, TEXT("[AUTOPLAY] Место: %s не найдено"), What);
				return;
			}
			FVector Ground;
			const bool bGround = GroundAt(World, Actor->GetActorLocation(), Actor, Ground);
			const double Above = bGround ? Actor->GetActorLocation().Z - Ground.Z : 0.0;
			const AActor* Home = FindHome(World);
			UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] Место: %s в %.0f м от станции, над землёй %s"), What,
				Home ? FVector::Dist2D(Home->GetActorLocation(), Actor->GetActorLocation()) / 100.0 : -1.0,
				bGround ? *FString::Printf(TEXT("%.0f см"), Above) : TEXT("— (земля не подгружена)"));
		};
		const FVector Station = HomePoint(World, FVector::ZeroVector);
		Report(FindPerson(World, HoeStory::Efim), TEXT("Ефим"));
		Report(FindNearest<AHoeSteamVent>(World, Station, [](const AHoeSteamVent&) { return true; }), TEXT("клапан"));
		Report(FindNearest<AHoeResourceNode>(World, Station, [](const AHoeResourceNode& Node) { return Node.GetResourceId() == FHoeCraftLibrary::BrassId(); }), TEXT("куча лома"));
		Report(FindNearest<AHoeCraftingBench>(World, Station, [](const AHoeCraftingBench&) { return true; }), TEXT("ближний верстак"));
		Report(FindNearest<AHoeSurveyBeacon>(World, HomePoint(World, HoeStory::Clearing), [](const AHoeSurveyBeacon&) { return true; }), TEXT("межевая веха"));
		Report(FindNearest<AHoeResourceNodeVein>(World, HomePoint(World, HoeStory::Shrine), [](const AHoeResourceNodeVein&) { return true; }), TEXT("жила капища"));
		Report(FindNearest<AHoeBellbirdPerch>(World, HomePoint(World, HoeStory::Shrine), [](const AHoeBellbirdPerch&) { return true; }), TEXT("звонари капища"));
	}

	void Finish(UWorld* World, bool bPassed, const FString& Why)
	{
		World->GetTimerManager().ClearTimer(Run.Timer);
		UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] %s за %.0f с%s%s"), bPassed ? TEXT("ПРОЙДЕНО") : TEXT("ПРОВАЛ"),
			World->GetTimeSeconds() - Run.RunStart, Why.IsEmpty() ? TEXT("") : TEXT(": "), *Why);
		if (Run.bQuit)
		{
			// Последний кадр успевает записаться, потом выход.
			FTimerHandle Quit;
			World->GetTimerManager().SetTimer(Quit, FTimerDelegate::CreateLambda([]() { FPlatformMisc::RequestExit(false, TEXT("hoe.StoryAutoplay")); }), 3.0f, false);
		}
	}

	/** Перенос к месту шага (один раз за шаг). Возвращает цель, к которой повернулись, для кадра. */
	void MoveForStep(AHoeCharacter& Character, EHoeStoryStep Step)
	{
		UWorld* World = Character.GetWorld();
		const FVector Station = HomePoint(World, FVector::ZeroVector);
		switch (Step)
		{
			case EHoeStoryStep::Wake:
			case EHoeStoryStep::Bundle:
				if (AHoeBench* Bed = AHoeBench::FindUnder(&Character))
				{
					// Встать с койки: E, как у живого новичка.
					Bed->Interact(&Character);
				}
				if (const AHoeStoryPerson* Agra = FindPerson(World, HoeStory::Agra))
				{
					MoveNear(Character, *Agra, 160.0);
				}
				break;
			case EHoeStoryStep::Install:
				if (const AHoeInfirmaryTable* Table = FindNearest<AHoeInfirmaryTable>(World, Character.GetActorLocation(), [](const AHoeInfirmaryTable&) { return true; }))
				{
					MoveNear(Character, *Table, 120.0);
				}
				break;
			case EHoeStoryStep::Cashier:
			case EHoeStoryStep::Seal:
				if (const AHoeStoryPerson* Dar = FindPerson(World, HoeStory::Dar))
				{
					MoveNear(Character, *Dar, 160.0);
				}
				break;
			case EHoeStoryStep::Contract:
				if (const AHoeContractBoard* Board = FindNearest<AHoeContractBoard>(World, Character.GetActorLocation(), [](const AHoeContractBoard&) { return true; }))
				{
					MoveNear(Character, *Board, 140.0);
				}
				break;
			case EHoeStoryStep::Arrive:
				MoveToPoint(Character, HomePoint(World, FVector(0.0, -1200.0, 0.0)));
				break;
			default:
				break;
		}
		if (Step == EHoeStoryStep::Efim || Step == EHoeStoryStep::Errand || Step == EHoeStoryStep::Deliver)
		{
			if (const AHoeStoryPerson* Efim = FindPerson(World, HoeStory::Efim))
			{
				MoveNear(Character, *Efim, 200.0, 60.0);
			}
		}
		else if (Step == EHoeStoryStep::Valve)
		{
			if (const AHoeSteamVent* Vent = FindNearest<AHoeSteamVent>(World, Station, [](const AHoeSteamVent&) { return true; }))
			{
				MoveNear(Character, *Vent, 150.0);
			}
		}
		else if (Step == EHoeStoryStep::Brass)
		{
			if (const AHoeResourceNode* Heap = FindNearest<AHoeResourceNode>(World, Station, [](const AHoeResourceNode& Node) { return Node.IsActive() && Node.GetResourceId() == FHoeCraftLibrary::BrassId(); }))
			{
				MoveNear(Character, *Heap, 150.0);
			}
		}
		else if (Step == EHoeStoryStep::Rivet)
		{
			if (const AHoeCraftingBench* Bench = FindNearest<AHoeCraftingBench>(World, Station, [](const AHoeCraftingBench&) { return true; }))
			{
				MoveNear(Character, *Bench, 140.0);
			}
		}
		else if (Step == EHoeStoryStep::Walker)
		{
			MoveToPoint(Character, HomePoint(World, HoeStory::Clearing + FVector(-600.0, -400.0, 0.0)));
		}
		else if (Step == EHoeStoryStep::Beacon)
		{
			if (const AHoeSurveyBeacon* Beacon = FindNearest<AHoeSurveyBeacon>(World, HomePoint(World, HoeStory::Clearing), [](const AHoeSurveyBeacon&) { return true; }))
			{
				MoveNear(Character, *Beacon, 150.0);
			}
		}
		else if (Step == EHoeStoryStep::Shrine)
		{
			MoveToPoint(Character, HomePoint(World, HoeStory::Shrine + FVector(500.0, 300.0, 0.0)));
		}
		else if (Step == EHoeStoryStep::Greed)
		{
			if (const AHoeResourceNodeVein* Vein = FindNearest<AHoeResourceNodeVein>(World, HomePoint(World, HoeStory::Shrine), [](const AHoeResourceNodeVein& Node) { return Node.IsActive(); }))
			{
				MoveNear(Character, *Vein, 150.0);
			}
		}
		else if (Step == EHoeStoryStep::Escape)
		{
			// Кадр Тревоги делаем на месте, перенос на станцию идёт действием.
		}
	}

	/** Действие игрока на шаге. Повторяется, пока шаг не сменится. */
	void ActForStep(AHoeCharacter& Character, EHoeStoryStep Step)
	{
		UWorld* World = Character.GetWorld();
		UHoeInventoryComponent& Bag = *Character.Inventory;
		const FVector Station = HomePoint(World, FVector::ZeroVector);
		const auto Common = [](const TCHAR* Pattern)
		{
			const FHoeItemDef* Def = FHoeCraftLibrary::FindGrade(Pattern, EHoeItemGrade::Samovar);
			return Def ? Def->Id : FName(Pattern);
		};
		switch (Step)
		{
			case EHoeStoryStep::Wake:
				Say(Character, HoeStory::Agra, TEXT("ImplGrip"));
				break;
			case EHoeStoryStep::Install:
			{
				FHoeItemRef Ref;
				Ref.Store = EHoeItemStore::Bag;
				Ref.Id = Common(TEXT("ImplGrip"));
				ItemAction(Character, EHoeItemAction::Install, Ref);
				break;
			}
			case EHoeStoryStep::Bundle:
				Say(Character, HoeStory::Agra, TEXT("Bundle"));
				break;
			case EHoeStoryStep::Dress:
			{
				FHoeItemRef Jacket;
				Jacket.Store = EHoeItemStore::Bag;
				Jacket.Id = Common(TEXT("CarverJacket"));
				ItemAction(Character, EHoeItemAction::Equip, Jacket, EHoeGearPlace::Chest);
				FHoeItemRef Sabre;
				Sabre.Store = EHoeItemStore::Bag;
				Sabre.Id = Common(TEXT("BaronSabre"));
				ItemAction(Character, EHoeItemAction::Equip, Sabre, EHoeGearPlace::Weapon);
				break;
			}
			case EHoeStoryStep::Cashier:
				Say(Character, HoeStory::Dar, TEXT("Hired"));
				break;
			case EHoeStoryStep::Contract:
				if (AHoeContractBoard* Board = FindNearest<AHoeContractBoard>(World, Character.GetActorLocation(), [](const AHoeContractBoard&) { return true; }))
				{
					Board->Interact(&Character);
				}
				break;
			case EHoeStoryStep::Map:
				Character.Story->NoteMapOpened();
				break;
			case EHoeStoryStep::Arrive:
				// Шаг засчитает сам опрос истории, когда игрок встанет на землю у станции.
				break;
			case EHoeStoryStep::Efim:
				Say(Character, HoeStory::Efim, TEXT("Steam"));
				break;
			case EHoeStoryStep::Valve:
				if (AHoeSteamVent* Vent = FindNearest<AHoeSteamVent>(World, Station, [](const AHoeSteamVent&) { return true; }))
				{
					Vent->Interact(&Character);
				}
				break;
			case EHoeStoryStep::Errand:
				Say(Character, HoeStory::Efim, TEXT("Brass"));
				break;
			case EHoeStoryStep::Brass:
				if (AHoeResourceNode* Heap = FindNearest<AHoeResourceNode>(World, Character.GetActorLocation(), [](const AHoeResourceNode& Node) { return Node.IsActive() && Node.GetResourceId() == FHoeCraftLibrary::BrassId(); }))
				{
					if (FVector::Dist(Heap->GetActorLocation(), Character.GetActorLocation()) > 300.0)
					{
						MoveNear(Character, *Heap, 150.0);
					}
					Heap->Interact(&Character);
				}
				break;
			case EHoeStoryStep::Rivet:
				if (AHoeCraftingBench* Bench = FindNearest<AHoeCraftingBench>(World, Character.GetActorLocation(), [](const AHoeCraftingBench&) { return true; }))
				{
					Character.ServerUseStand(Bench, EHoeEconomyOpMode::Acquire, TEXT("BrassRivets"), 0);
					Bench->Interact(&Character);
				}
				break;
			case EHoeStoryStep::Deliver:
				Say(Character, HoeStory::Efim, TEXT("Rivet"));
				break;
			case EHoeStoryStep::Walker:
			{
				const FVector Clearing = HomePoint(World, HoeStory::Clearing);
				if (AHoeWalkerEnemy* Walker = FindNearest<AHoeWalkerEnemy>(World, Clearing, [&Clearing](const AHoeWalkerEnemy& Enemy) { return FVector::Dist2D(Enemy.GetActorLocation(), Clearing) < 9000.0; }))
				{
					MoveNear(Character, *Walker, 180.0);
					Hit(Character, *Walker, 40.0f);
				}
				else
				{
					UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] Ходока на просеке пока нет, ждём"));
				}
				break;
			}
			case EHoeStoryStep::Beacon:
				if (AHoeSurveyBeacon* Beacon = FindNearest<AHoeSurveyBeacon>(World, Character.GetActorLocation(), [](const AHoeSurveyBeacon&) { return true; }))
				{
					Beacon->Interact(&Character);
				}
				break;
			case EHoeStoryStep::Shrine:
				MoveToPoint(Character, HomePoint(World, HoeStory::Shrine + FVector(300.0, 200.0, 0.0)));
				break;
			case EHoeStoryStep::Greed:
				if (AHoeResourceNodeVein* Vein = FindNearest<AHoeResourceNodeVein>(World, Character.GetActorLocation(), [](const AHoeResourceNodeVein& Node) { return Node.IsActive(); }))
				{
					Vein->Interact(&Character);
				}
				break;
			case EHoeStoryStep::Escape:
			{
				int32 Walkers = 0;
				for (TActorIterator<AHoeWalkerEnemy> It(World); It; ++It)
				{
					Walkers += FVector::Dist(It->GetActorLocation(), Character.GetActorLocation()) < 3000.0 ? 1 : 0;
				}
				UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] Тревога: ходоков рядом %d, жилы в сумке %d, бежим на станцию"), Walkers, Bag.CountOf(FHoeCraftLibrary::VeinId()));
				MoveToPoint(Character, HomePoint(World, FVector(0.0, -1200.0, 0.0)));
				break;
			}
			case EHoeStoryStep::Seal:
				Say(Character, HoeStory::Dar, Run.Choice);
				break;
			default:
				break;
		}
	}

	void Tick(UWorld* World)
	{
		AHoeCharacter* Character = Run.Character.Get();
		if (!Character || !Character->Story)
		{
			Finish(World, false, TEXT("персонаж пропал"));
			return;
		}
		const double Now = World->GetTimeSeconds();
		const EHoeStoryStep Step = Character->Story->GetStep();
		if (Step != Run.Step)
		{
			if (Run.Step != EHoeStoryStep::None)
			{
				UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] Шаг %s пройден за %.1f с, действий %d"), HoeStory::GetInfo(Run.Step).Code, Now - Run.StepStart, Run.Actions);
			}
			Run.Step = Step;
			Run.StepStart = Now;
			Run.bMoved = false;
			Run.Actions = 0;
			Run.ActAfter = Now;
			if (Step == EHoeStoryStep::Shrine)
			{
				ReportPlaces(World);
			}
		}
		if (Step == EHoeStoryStep::Done)
		{
			ReportPlaces(World);
			Finish(World, true, FString());
			return;
		}
		if (!Character->Story->IsRunning())
		{
			Finish(World, false, FString::Printf(TEXT("история не идёт, шаг %s"), HoeStory::GetInfo(Step).Code));
			return;
		}
		if (Now - Run.StepStart > StepTimeoutSeconds)
		{
			Finish(World, false, FString::Printf(TEXT("шаг %s не засчитан за %.0f с"), HoeStory::GetInfo(Step).Code, StepTimeoutSeconds));
			return;
		}
		if (Now < Run.ActAfter || !Character->Health->IsAlive())
		{
			return;
		}
		if (!Run.bMoved)
		{
			MoveForStep(*Character, Step);
			Run.bMoved = true;
			Run.ActAfter = Now + SettleSeconds;
			return;
		}
		ActForStep(*Character, Step);
		++Run.Actions;
		if (Run.Actions % 10 == 0)
		{
			const AActor* Floor = APawn::GetMovementBaseActor(Character);
			UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] Шаг %s: действий %d, игрок в %s, опора %s, до станции %.0f м"), HoeStory::GetInfo(Step).Code, Run.Actions,
				*Character->GetActorLocation().ToCompactString(), *GetNameSafe(Floor), FVector::Dist2D(HomePoint(World, FVector::ZeroVector), Character->GetActorLocation()) / 100.0);
		}
		// Пар бьёт после паузы: от клапана отходим, как велит Ефим.
		Run.ActAfter = Now + (Step == EHoeStoryStep::Valve ? 4.0 : Step == EHoeStoryStep::Walker ? 0.8 : 1.5);
		if (Step == EHoeStoryStep::Valve)
		{
			Character->TeleportTo(Character->GetActorLocation() - Character->GetActorForwardVector() * 400.0, Character->GetActorRotation(), false, true);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs Command(TEXT("hoe.StoryAutoplay"),
		TEXT("Пройти стартовую историю автоматически: hoe.StoryAutoplay [SealSynod|SealKeep|SealTrain] [quit]. Нужен выключенный анти-чит."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
			AHoeCharacter* Character = Player ? Cast<AHoeCharacter>(Player->GetPawn()) : nullptr;
			if (!Character || !Character->HasAuthority())
			{
				UE_LOG(LogHoeAutoplay, Warning, TEXT("[AUTOPLAY] Нужен свой персонаж на сервере или в одиночной игре"));
				return;
			}
			Run = FRun();
			Run.Character = Character;
			for (const FString& Arg : Args)
			{
				Run.Choice = Arg.StartsWith(TEXT("Seal")) ? FName(*Arg) : Run.Choice;
				Run.bQuit |= Arg == TEXT("quit");
			}
			Run.bQuit |= FParse::Param(FCommandLine::Get(), TEXT("HoeStoryQuit"));
			Run.RunStart = World->GetTimeSeconds();
			if (!Character->Story->IsRunning())
			{
				Character->Story->StartNew();
			}
			UE_LOG(LogHoeAutoplay, Log, TEXT("[AUTOPLAY] Старт: выбор %s"), *Run.Choice.ToString());
			World->GetTimerManager().SetTimer(Run.Timer, FTimerDelegate::CreateLambda([World]() { Tick(World); }), TickSeconds, true);
		}), ECVF_Cheat);

	/** -HoeStoryAutoplay=SealTrain [-HoeStoryQuit]: запустить прогон, когда персонаж появится. */
	struct FLaunch
	{
		FLaunch()
		{
			FWorldDelegates::OnPostWorldInitialization.AddLambda([](UWorld* World, const UWorld::InitializationValues)
			{
				FString Args;
				if (!World || !World->IsGameWorld() || !FParse::Value(FCommandLine::Get(), TEXT("HoeStoryAutoplay="), Args, true))
				{
					return;
				}
				// Персонаж появляется не сразу: проверяем раз в 5 с, запускаем один раз.
				TSharedRef<FTimerHandle> Wait = MakeShared<FTimerHandle>();
				World->GetTimerManager().SetTimer(*Wait, FTimerDelegate::CreateLambda([World, Args, Wait]()
				{
					if (const APlayerController* Player = World->GetFirstPlayerController(); Player && Player->GetPawn())
					{
						World->GetTimerManager().ClearTimer(*Wait);
						// Кавычки командная строка режет, поэтому выход включает отдельный ключ.
						FString Line = TEXT("hoe.StoryAutoplay ") + Args;
						Line += FParse::Param(FCommandLine::Get(), TEXT("HoeStoryQuit")) ? TEXT(" quit") : TEXT("");
						GEngine->Exec(World, *Line);
					}
				}), 5.0f, true, 20.0f);
			});
		}
	};
	FLaunch Launch;
}

#endif
