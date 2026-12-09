#include "Story/HoeStoryComponent.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Settings/HoeCombatSettings.h"
#include "Story/HoeStoryPerson.h"
#include "Train/HoeStationHub.h"
#include "Train/HoeTrainCar.h"
#include "World/HoeDistrictMap.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeStory, Log, All);

namespace
{
	constexpr float PollSeconds = 0.5f;
	/** Столько ждём поезд после входа в мир. */
	constexpr double TrainWaitSeconds = 15.0;
	constexpr double SearchRadiusCm = 60000.0;
	constexpr int32 AdvanceWheels = 30;
	const TCHAR* const HomeStation = TEXT("Бор-Пассаж");
	const FName FirstImplants[] = { TEXT("ImplGrip"), TEXT("ImplLegSpring"), TEXT("ImplEyeAmber") };
	const TCHAR* const BundleItems[] = { TEXT("CarverJacket"), TEXT("TrackBoots"), TEXT("BaronSabre"), TEXT("EmpireRifle"), TEXT("BoilerShield") };

	FName GetCommonId(FName Pattern)
	{
		const FHoeItemDef* Def = FHoeCraftLibrary::FindGrade(Pattern, EHoeItemGrade::Samovar);
		return Def ? Def->Id : Pattern;
	}

	bool HasMapSheet(const UWorld* World)
	{
		for (TActorIterator<AHoeDistrictMap> It(World); It; ++It)
		{
			if (It->HasMap())
			{
				return true;
			}
		}
		return false;
	}

	FAutoConsoleCommandWithWorldAndArgs CmdStory(TEXT("hoe.Story"), TEXT("Начать стартовую историю заново, вещи и деньги остаются: hoe.Story"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
			AHoeCharacter* Character = Controller ? Cast<AHoeCharacter>(Controller->GetPawn()) : nullptr;
			if (Character && Character->HasAuthority())
			{
				Character->Story->StartNew();
			}
		}), ECVF_Cheat);
}

UHoeStoryComponent::UHoeStoryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeStoryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UHoeStoryComponent, Step, COND_OwnerOnly);
}

AHoeCharacter* UHoeStoryComponent::GetCharacter() const
{
	return Cast<AHoeCharacter>(GetOwner());
}

FString UHoeStoryComponent::GetStepCode() const
{
	// Профиль, записанный до того, как нашёлся поезд, всё ещё профиль новичка.
	return HoeStory::GetInfo(bFresh ? EHoeStoryStep::Wake : Step).Code;
}

void UHoeStoryComponent::RestoreCode(const FString& Code)
{
	Step = EHoeStoryStep::None;
	for (int32 Index = 1; Index < static_cast<int32>(EHoeStoryStep::Count); ++Index)
	{
		if (Code == HoeStory::GetInfo(static_cast<EHoeStoryStep>(Index)).Code)
		{
			Step = static_cast<EHoeStoryStep>(Index);
		}
	}
}

void UHoeStoryComponent::StartNew()
{
	if (!GetOwner()->HasAuthority())
	{
		return;
	}
	Step = EHoeStoryStep::None;
	bFresh = true;
	WaitUntil = GetWorld()->GetTimeSeconds() + TrainWaitSeconds;
	GetWorld()->GetTimerManager().SetTimer(PollTimer, this, &UHoeStoryComponent::WaitForTrain, 0.2f, true, 0.0f);
}

void UHoeStoryComponent::Resume()
{
	if (GetOwner()->HasAuthority() && IsRunning())
	{
		WaitUntil = GetWorld()->GetTimeSeconds() + TrainWaitSeconds;
		GetWorld()->GetTimerManager().SetTimer(PollTimer, this, &UHoeStoryComponent::WaitForTrain, 0.2f, true, 0.0f);
	}
}

void UHoeStoryComponent::WaitForTrain()
{
	AHoeCharacter* Character = GetCharacter();
	const bool bPlayer = Character && Cast<APlayerController>(Character->GetController());
	if (bPlayer && AHoeSickbed::Find(GetWorld()))
	{
		GetWorld()->GetTimerManager().ClearTimer(PollTimer);
		if (bFresh)
		{
			bFresh = false;
			SetStep(EHoeStoryStep::Wake);
			WakeAtAgra();
		}
		else if (Step < EHoeStoryStep::Arrive)
		{
			WakeAtAgra();
		}
		GetWorld()->GetTimerManager().SetTimer(PollTimer, this, &UHoeStoryComponent::Poll, PollSeconds, true);
	}
	else if (GetWorld()->GetTimeSeconds() > WaitUntil)
	{
		GetWorld()->GetTimerManager().ClearTimer(PollTimer);
		UE_LOG(LogHoeStory, Log, TEXT("[HOE] История: на карте нет лазарета Состава"));
		if (Character && (bFresh || Step <= EHoeStoryStep::Bundle))
		{
			// Без лазарета одеться не у кого.
			Character->Inventory->GiveStarterKit();
		}
		bFresh = false;
	}
}

bool UHoeStoryComponent::WakeAtAgra()
{
	AHoeCharacter* Character = GetCharacter();
	AHoeSickbed* Bed = IsRunning() ? AHoeSickbed::Find(GetWorld()) : nullptr;
	if (!Character || !Bed || !Bed->Admit(*Character))
	{
		return false;
	}
	if (APlayerController* Player = Cast<APlayerController>(Character->GetController()))
	{
		Player->ClientSetRotation(FRotator(-8.0, Bed->GetActorRotation().Yaw, 0.0));
		Player->ClientSetCameraFade(true, FColor::Black, FVector2D(1.0, 0.0), 3.0f);
	}
	return true;
}

void UHoeStoryComponent::Save() const
{
	UHoePersistenceSubsystem* Persistence = UHoeCombatSettings::Get().bEnableAutoPersistence ? GetWorld()->GetSubsystem<UHoePersistenceSubsystem>() : nullptr;
	if (Persistence)
	{
		Persistence->SaveCharacterSnapshot(GetCharacter(), TEXT("Story"));
	}
}

void UHoeStoryComponent::SetStep(EHoeStoryStep Next)
{
	const FString OldQuest = HoeStory::GetInfo(Step).Quest;
	const bool bWasRunning = IsRunning();
	Step = Next;
	UE_LOG(LogHoeStory, Log, TEXT("[HOE] История: шаг %s"), HoeStory::GetInfo(Step).Code);
	if (bWasRunning && Step != EHoeStoryStep::Skipped && OldQuest != HoeStory::GetInfo(Step).Quest)
	{
		AHoeCharacter::NotifyActorToast(GetOwner(), 230, 5.0f, FColor::Green, FString::Printf(TEXT("Выполнено: «%s»"), *OldQuest));
	}
	Save();
}

bool UHoeStoryComponent::IsStepDone() const
{
	const AHoeCharacter* Character = GetCharacter();
	const UHoeInventoryComponent& Bag = *Character->Inventory;
	switch (Step)
	{
		case EHoeStoryStep::Install:
			for (const FName Pattern : FirstImplants)
			{
				if (Bag.GetImplants().Contains(GetCommonId(Pattern)))
				{
					return true;
				}
			}
			return false;

		case EHoeStoryStep::Dress:
			return !Bag.GetGear(EHoeGearPlace::Chest).IsEmpty() && (!Bag.GetGear(EHoeGearPlace::Weapon).IsEmpty() || !Bag.GetGear(EHoeGearPlace::SpareWeapon).IsEmpty());

		case EHoeStoryStep::Contract:
			return !Character->Economy->GetActiveContractId().IsEmpty();

		case EHoeStoryStep::Map:
			// На карте без листа открывать нечего.
			return !HasMapSheet(GetWorld());

		case EHoeStoryStep::Arrive:
		{
			FVector2D Center;
			double Radius = 0.0;
			const AActor* Floor = APawn::GetMovementBaseActor(Character);
			// Вагон и всё, что в нём едет, ещё не станция.
			const bool bOnTrain = Floor && (Floor->IsA<AHoeTrainCar>() || (Floor->GetAttachParentActor() && Floor->GetAttachParentActor()->IsA<AHoeTrainCar>()));
			return Floor && !bOnTrain && !Character->GetAttachParentActor() && Character->GetCharacterMovement()->IsMovingOnGround()
				&& GetSearchArea(Center, Radius) && FVector2D::Distance(Center, FVector2D(Character->GetActorLocation())) < Radius;
		}

		default:
			return false;
	}
}

void UHoeStoryComponent::Poll()
{
	const AHoeCharacter* Character = GetCharacter();
	if (!IsRunning())
	{
		GetWorld()->GetTimerManager().ClearTimer(PollTimer);
		return;
	}
	if (!Character || !Character->Health->IsAlive() || !IsStepDone())
	{
		return;
	}
	if (Step == EHoeStoryStep::Arrive)
	{
		Character->Economy->AddWheels(AdvanceWheels, TEXT("Аванс Дара Межевого"));
		Character->Factions->AddRep(UHoeFactionComponent::EternalTrainFactionId, 2);
		AHoeCharacter::NotifyActorToast(GetOwner(), 231, 8.0f, FColor::Yellow, FString::Printf(TEXT("Аванс от Дара: %d колёс. Взятый контракт записан в дорожной книге"), AdvanceWheels));
	}
	SetStep(static_cast<EHoeStoryStep>(static_cast<uint8>(Step) + 1));
}

void UHoeStoryComponent::Answer(FName Who, FName Op)
{
	AHoeCharacter* Character = GetCharacter();
	if (!Character || !GetOwner()->HasAuthority() || !IsRunning())
	{
		return;
	}
	UHoeInventoryComponent& Bag = *Character->Inventory;
	const auto GiveBundle = [&Bag]()
	{
		for (const TCHAR* Pattern : BundleItems)
		{
			Bag.AddItem(GetCommonId(Pattern), 1);
		}
	};
	if (Who == HoeStory::Agra && Op == "Skip")
	{
		// Не выданное раньше отдают сразу.
		if (Step == EHoeStoryStep::Wake)
		{
			Bag.AddItem(GetCommonId("ImplEyeAmber"), 1);
			Bag.AddItem(FHoeCraftLibrary::BrassId(), FMath::Max(1, UHoeCombatSettings::Get().InfirmaryBrassCost));
		}
		if (Step <= EHoeStoryStep::Bundle)
		{
			GiveBundle();
		}
		SetStep(EHoeStoryStep::Skipped);
		AHoeCharacter::NotifyActorToast(GetOwner(), 231, 6.0f, FColor::Yellow, TEXT("Обучение пропущено. Вещи в сумке, клавиша I"));
	}
	else if (Who == HoeStory::Agra && Step == EHoeStoryStep::Wake)
	{
		for (const FName Pattern : FirstImplants)
		{
			if (Op == Pattern)
			{
				Bag.AddItem(GetCommonId(Pattern), 1);
				Bag.AddItem(FHoeCraftLibrary::BrassId(), FMath::Max(1, UHoeCombatSettings::Get().InfirmaryBrassCost));
				SetStep(EHoeStoryStep::Install);
				return;
			}
		}
	}
	else if (Who == HoeStory::Agra && Step == EHoeStoryStep::Bundle && Op == "Bundle")
	{
		GiveBundle();
		SetStep(EHoeStoryStep::Dress);
	}
	else if (Who == HoeStory::Dar && Step == EHoeStoryStep::Cashier && Op == "Hired")
	{
		SetStep(EHoeStoryStep::Contract);
	}
}

void UHoeStoryComponent::NoteMapOpened()
{
	if (Step == EHoeStoryStep::Map)
	{
		ServerNoteMapOpened();
	}
}

void UHoeStoryComponent::ServerNoteMapOpened_Implementation()
{
	if (Step == EHoeStoryStep::Map)
	{
		SetStep(EHoeStoryStep::Arrive);
	}
}

bool UHoeStoryComponent::GetSearchArea(FVector2D& OutCenter, double& OutRadiusCm) const
{
	if (Step != EHoeStoryStep::Map && Step != EHoeStoryStep::Arrive)
	{
		return false;
	}
	for (TActorIterator<AHoeStationHub> It(GetWorld()); It; ++It)
	{
		if (It->StationTitle == HomeStation)
		{
			OutCenter = FVector2D(It->GetActorLocation());
			OutRadiusCm = SearchRadiusCm;
			return true;
		}
	}
	return false;
}

AHoeStoryPerson* UHoeStoryComponent::FindAwaited(double ReachCm) const
{
	const FName Who = Step == EHoeStoryStep::Wake || Step == EHoeStoryStep::Bundle ? HoeStory::Agra : Step == EHoeStoryStep::Cashier ? HoeStory::Dar : FName();
	if (!Who.IsNone())
	{
		for (TActorIterator<AHoeStoryPerson> It(GetWorld()); It; ++It)
		{
			if (It->GetWho() == Who && FVector::Dist(It->GetActorLocation(), GetOwner()->GetActorLocation()) < ReachCm)
			{
				return *It;
			}
		}
	}
	return nullptr;
}

bool UHoeStoryComponent::KeepsItem(FName Id) const
{
	if (Step == EHoeStoryStep::Install)
	{
		for (const FName Pattern : FirstImplants)
		{
			if (Id == GetCommonId(Pattern))
			{
				return true;
			}
		}
	}
	if (Step == EHoeStoryStep::Dress)
	{
		for (const TCHAR* Pattern : BundleItems)
		{
			if (Id == GetCommonId(Pattern))
			{
				return true;
			}
		}
	}
	return false;
}
