#include "Story/HoeStoryComponent.h"

#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Enemy/HoeWalkerEnemy.h"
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
	constexpr double ClearingRadiusCm = 9000.0;
	constexpr double DepotRadiusCm = 12000.0;
	constexpr int32 BrassNeeded = 4;
	const FName RivetId(TEXT("BrassRivets"));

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
		else if (IsAboard() && Step != EHoeStoryStep::Arrive)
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
	AHoeSickbed* Bed = IsAboard() ? AHoeSickbed::Find(GetWorld()) : nullptr;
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

		case EHoeStoryStep::Brass:
			return Bag.CountOf(FHoeCraftLibrary::BrassId()) >= BrassNeeded;

		default:
			return false;
	}
}

void UHoeStoryComponent::Reward(int32 Wheels, const TCHAR* From)
{
	const AHoeCharacter* Character = GetCharacter();
	Character->Economy->AddWheels(Wheels, From);
	Character->Factions->AddRep(UHoeFactionComponent::EternalTrainFactionId, 2);
	AHoeCharacter::NotifyActorToast(GetOwner(), 231, 8.0f, FColor::Yellow, FString::Printf(TEXT("%s: %d колёс"), From, Wheels));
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
		Reward(AdvanceWheels, TEXT("Аванс Дара Межевого"));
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
	else if (Who == HoeStory::Efim && Step == EHoeStoryStep::Efim && Op == "Steam")
	{
		SetStep(EHoeStoryStep::Valve);
	}
	else if (Who == HoeStory::Efim && Step == EHoeStoryStep::Errand && Op == "Brass")
	{
		SetStep(EHoeStoryStep::Brass);
	}
	else if (Who == HoeStory::Efim && Step == EHoeStoryStep::Deliver && Op == "Rivet")
	{
		if (Bag.TryConsume(RivetId, 1))
		{
			Reward(15, TEXT("За работу от Ефима"));
			SetStep(EHoeStoryStep::Walker);
		}
		else
		{
			// Заклёпку успели продать или пустить в дело.
			SetStep(EHoeStoryStep::Rivet);
		}
	}
}

void UHoeStoryComponent::NoteVent()
{
	if (Step == EHoeStoryStep::Valve)
	{
		SetStep(EHoeStoryStep::Errand);
	}
}

void UHoeStoryComponent::NoteCrafted(FName Id)
{
	if (Step == EHoeStoryStep::Rivet && Id == RivetId)
	{
		SetStep(EHoeStoryStep::Deliver);
	}
}

void UHoeStoryComponent::NoteKill(const AActor* Enemy)
{
	FVector2D Center;
	double Radius = 0.0;
	// Зачитывается ходок с просеки, а не любой встречный у станции.
	if (Step == EHoeStoryStep::Walker && Enemy && Enemy->IsA<AHoeWalkerEnemy>() && GetSearchArea(Center, Radius)
		&& FVector2D::Distance(Center, FVector2D(Enemy->GetActorLocation())) < Radius)
	{
		SetStep(EHoeStoryStep::Beacon);
	}
}

void UHoeStoryComponent::NoteSurvey(const FVector& Where)
{
	FVector2D Center;
	double Radius = 0.0;
	if (Step == EHoeStoryStep::Beacon && GetSearchArea(Center, Radius) && FVector2D::Distance(Center, FVector2D(Where)) < Radius)
	{
		Reward(40, TEXT("Перевод от Дара за промер"));
		SetStep(EHoeStoryStep::Surveyed);
		AHoeCharacter::NotifyActorToast(GetOwner(), 232, 12.0f, FColor::Cyan, TEXT("На вехе свежая насечка: тот же номер, что у вас на шве. Кто-то записал его здесь раньше вас"));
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
	const bool bClearing = Step == EHoeStoryStep::Walker || Step == EHoeStoryStep::Beacon;
	const bool bStation = Step == EHoeStoryStep::Map || Step == EHoeStoryStep::Arrive;
	const bool bDepot = Step >= EHoeStoryStep::Efim && Step <= EHoeStoryStep::Deliver;
	const AHoeStationHub* Home = bClearing || bStation || bDepot ? FindHome(GetWorld()) : nullptr;
	if (!Home)
	{
		return false;
	}
	OutCenter = FVector2D(bClearing ? Home->GetActorTransform().TransformPosition(HoeStory::Clearing) : Home->GetActorLocation());
	OutRadiusCm = bClearing ? ClearingRadiusCm : bDepot ? DepotRadiusCm : SearchRadiusCm;
	return true;
}

AHoeStoryPerson* UHoeStoryComponent::FindAwaited(double ReachCm) const
{
	const FName Who = Step == EHoeStoryStep::Wake || Step == EHoeStoryStep::Bundle ? HoeStory::Agra : Step == EHoeStoryStep::Cashier ? HoeStory::Dar
		: Step == EHoeStoryStep::Efim || Step == EHoeStoryStep::Errand || Step == EHoeStoryStep::Deliver ? HoeStory::Efim : FName();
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
	if (Step == EHoeStoryStep::Deliver && Id == RivetId)
	{
		return true;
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
