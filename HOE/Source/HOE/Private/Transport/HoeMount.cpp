#include "Transport/HoeMount.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"
#include "Train/HoeTrainCar.h"
#include "Visual/HoeArtKit.h"
#include "Visual/HoeSmokeTrailComponent.h"
#include "Weather/HoeWeatherDirector.h"
#include "World/HoeBiomeMap.h"
#include "World/HoeFerry.h"

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

namespace
{
	constexpr float RideRadiusCm = 58.0f;
	constexpr float RideArmCm = 430.0f;
	/** Запас рывка: восемь секунд тратится, шестнадцать набирается. */
	constexpr float BoostSeconds = 8.0f;
	constexpr float RestSeconds = 16.0f;
	constexpr double StandHalfCm = 90.0;
	constexpr int32 MountToast = 431;

	const FHoeMountSpec MountSpecs[] = {
		{ TEXT("Horse"), TEXT("Верховая лошадь"), TEXT("Везде, кроме болот"), TEXT("В Тревогу идёт тише и без галопа, в Явь не пускает в седло."),
			25.0f, 1.3f, 520.0f, 900.0f, 150.0f, 80.0f, 103.0f, 10, 25, 600 },
		{ TEXT("Stag"), TEXT("Лесной латунник"), TEXT("Бор, тайга, снег"), TEXT("В Тревогу нервничает, но идёт. В Явь не пускает в седло."),
			30.0f, 1.3f, 600.0f, 950.0f, 165.0f, 90.0f, 106.0f, 15, 40, 900 },
		{ TEXT("Motor"), TEXT("Паромотоколяска"), TEXT("Дороги и тропы"), TEXT("Жильный дожим глохнет в Тревогу и Явь, остаётся чистый пар."),
			35.0f, 1.4f, 380.0f, 700.0f, 95.0f, 55.0f, 26.0f, 25, 70, 1800 } };
	static_assert(UE_ARRAY_COUNT(MountSpecs) == static_cast<int32>(EHoeMountKind::Count));

	/** Суставы из tools/ue-editor/transport_meshes.py. */
	struct FAnimalJoints
	{
		FVector Neck;
		FVector Tail;
		FVector Front;
		FVector Hind;
		double FrontUpper;
		double HindUpper;
	};
	const FAnimalJoints HorseJoints = { FVector(62, 0, 132), FVector(-82, 0, 137), FVector(48, 15, 106), FVector(-56, 16, 112), 54.0, 56.0 };
	const FAnimalJoints StagJoints = { FVector(56, 0, 136), FVector(-72, 0, 138), FVector(44, 13, 110), FVector(-50, 14, 116), 56.0, 58.0 };
	const FVector MotorFront(72, 66, 48);
	const FVector MotorRear(-104, 0, 38);
	const FVector MotorChimney(44, 0, 177);

	/** Вокруг этой высоты качается туловище на склоне. */
	double GetMountPivotZ(EHoeMountKind Kind)
	{
		return Kind == EHoeMountKind::Motor ? 45.0 : 112.0;
	}

	float GetGallop(float Speed)
	{
		return FMath::Clamp((Speed - 250.0f) / 550.0f, 0.0f, 1.0f);
	}

	bool SampleNature(const FVector& At, UHoeBiomeMap::FSample& Out)
	{
		for (const TCHAR* Name : { TEXT("West"), TEXT("East"), TEXT("Isles") })
		{
			const FString Path = FString::Printf(TEXT("/Game/HOE/World/West/BM_%s.BM_%s"), Name, Name);
			const UHoeBiomeMap* Map = LoadObject<UHoeBiomeMap>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (Map && Map->Sample(At.X, At.Y, Out))
			{
				return true;
			}
		}
		return false;
	}

	double GetMountClock(const UWorld* World)
	{
		const AGameStateBase* State = World ? World->GetGameState() : nullptr;
		return State ? State->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0;
	}

	/** В вагон и на паром с транспортом нельзя: багажных мест пока нет. */
	bool IsDeck(const AActor* Base)
	{
		return Base && (Base->IsA<AHoeTrainCar>() || Base->IsA<AHoeFerry>());
	}
}

// ---------------------------------------------------------------------------
// Ход персонажа
// ---------------------------------------------------------------------------
FVector UHoeMovement::ConsumeInputVector()
{
	const FVector Walk = Super::ConsumeInputVector();
	AHoeCharacter* Char = Cast<AHoeCharacter>(CharacterOwner);
	AHoeMount* Mount = Char ? Char->GetMount() : nullptr;
	return Mount && Char->IsLocallyControlled() ? Mount->Steer(Char->TakeRideInput(), GetWorld()->GetDeltaSeconds()) : Walk;
}

FRotator UHoeMovement::ComputeOrientToMovementRotation(const FRotator& CurrentRotation, float DeltaTime, FRotator& DeltaRotation) const
{
	// Задний ход: ускорение смотрит назад, а морда вперёд. Сервер видит то же ускорение, отдельный вызов не нужен.
	if ((Acceleration | CurrentRotation.Vector()) < 0.0)
	{
		return (-Acceleration).GetSafeNormal().Rotation();
	}
	return Super::ComputeOrientToMovementRotation(CurrentRotation, DeltaTime, DeltaRotation);
}

// ---------------------------------------------------------------------------
AHoeMount::AHoeMount()
{
	InteractableTag = TEXT("Mount");
	bReplicates = true;
	SetReplicatingMovement(true);
	PrimaryActorTick.bCanEverTick = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Pivot = CreateDefaultSubobject<USceneComponent>(TEXT("Pivot"));
	Pivot->SetupAttachment(RootComponent);

	// Стоящий транспорт нельзя пройти насквозь, но камеру он не толкает.
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetupAttachment(RootComponent);
	Box->SetRelativeLocation(FVector(-5.0, 0.0, 80.0));
	Box->SetBoxExtent(FVector(95.0, 34.0, 76.0));
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Box->CanCharacterStepUpOn = ECB_No;
	Box->SetCanEverAffectNavigation(false);
}

void AHoeMount::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AHoeMount, Kind);
	DOREPLIFETIME(AHoeMount, Rider);
	DOREPLIFETIME(AHoeMount, Renter);
	DOREPLIFETIME(AHoeMount, ExpireAt);
	DOREPLIFETIME(AHoeMount, Deposit);
}

const FHoeMountSpec& AHoeMount::GetSpec(EHoeMountKind InKind)
{
	return MountSpecs[FMath::Min(static_cast<int32>(InKind), static_cast<int32>(EHoeMountKind::Count) - 1)];
}

EHoeMountKind AHoeMount::FindKind(const FString& Code)
{
	for (int32 Index = 0; Index < static_cast<int32>(EHoeMountKind::Count); ++Index)
	{
		if (Code == MountSpecs[Index].Code)
		{
			return static_cast<EHoeMountKind>(Index);
		}
	}
	return EHoeMountKind::Count;
}

AHoeMount* AHoeMount::FindRented(const AHoeCharacter* InRenter)
{
	if (InRenter && InRenter->GetWorld())
	{
		for (TActorIterator<AHoeMount> It(InRenter->GetWorld()); It; ++It)
		{
			if (It->Renter == InRenter && !It->IsActorBeingDestroyed())
			{
				return *It;
			}
		}
	}
	return nullptr;
}

AHoeMount* AHoeMount::SpawnRented(AHoeCharacter& InRenter, EHoeMountKind InKind, float Seconds, int32 InDeposit, const FTransform* Place)
{
	const FTransform At = Place ? *Place : FTransform(FRotator(0.0, InRenter.GetActorRotation().Yaw, 0.0),
		InRenter.GetActorLocation() - FVector(0.0, 0.0, StandHalfCm) - InRenter.GetActorRightVector() * 230.0);
	// Владелец нужен сети: своего транспорта клиент не теряет и за краем видимости.
	AHoeMount* Mount = InRenter.GetWorld()->SpawnActorDeferred<AHoeMount>(StaticClass(), At, &InRenter, &InRenter, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Mount)
	{
		Mount->SetFlags(RF_Transient);
		Mount->Kind = InKind;
		Mount->Renter = &InRenter;
		Mount->Deposit = InDeposit;
		Mount->ExpireAt = GetMountClock(InRenter.GetWorld()) + Seconds;
		Mount->bPlaced = Place != nullptr;
		Mount->FinishSpawning(At);
	}
	return Mount;
}

void AHoeMount::BeginPlay()
{
	Super::BeginPlay();
	LastGround = GetActorLocation();
	LastGroundYaw = static_cast<float>(GetActorRotation().Yaw);
	LastYaw = LastGroundYaw;
	// Чтобы стоящие рядом лошади не дышали в такт.
	Idle = FMath::FRandRange(0.0f, 20.0f);
	BuildModel();
}

void AHoeMount::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed && IsValid(Rider))
	{
		AHoeCharacter* Was = Rider;
		Rider = nullptr;
		Unseat(*Was);
	}
	Super::EndPlay(EndPlayReason);
}

void AHoeMount::OnRep_Kind()
{
	if (HasActorBegunPlay())
	{
		BuildModel();
	}
}

void AHoeMount::BuildModel()
{
	if (GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->DestroyComponent();
	}
	Parts.Reset();
	const FVector Down(0.0, 0.0, GetMountPivotZ(Kind));
	Pivot->SetRelativeLocation(Down);
	const auto Add = [this](const FString& Name, USceneComponent* Parent, const FVector& At)
	{
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this, NAME_None, RF_Transient);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(FHoeArtKit::Load(GetWorld(), TEXT("SM_Kit_") + Name));
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetCanEverAffectNavigation(false);
		Part->SetupAttachment(Parent);
		Part->SetRelativeLocation(At);
		Part->RegisterComponent();
		Parts.Add(Part);
		return Part;
	};
	const FString Code = GetSpec().Code;
	Add(Code + TEXT("Body"), Pivot, -Down);
	if (IsAnimal())
	{
		const FAnimalJoints& J = Kind == EHoeMountKind::Stag ? StagJoints : HorseJoints;
		Add(Code + TEXT("Head"), Pivot, J.Neck - Down);
		Add(Code + TEXT("Tail"), Pivot, J.Tail - Down);
		// Левая передняя, правая передняя, левая задняя, правая задняя.
		for (int32 Leg = 0; Leg < 4; ++Leg)
		{
			const bool bFront = Leg < 2;
			const FVector Side(1.0, Leg % 2 == 0 ? -1.0 : 1.0, 1.0);
			UStaticMeshComponent* Upper = Add(Code + (bFront ? TEXT("LegF") : TEXT("LegH")), Pivot, (bFront ? J.Front : J.Hind) * Side - Down);
			Add(Code + (bFront ? TEXT("LegFLow") : TEXT("LegHLow")), Upper, FVector(0.0, 0.0, -(bFront ? J.FrontUpper : J.HindUpper)));
		}
		return;
	}
	Add(TEXT("MotorWheelF"), Pivot, MotorFront * FVector(1.0, -1.0, 1.0) - Down);
	Add(TEXT("MotorWheelF"), Pivot, MotorFront - Down);
	Add(TEXT("MotorWheelR"), Pivot, MotorRear - Down);
	if (!Smoke)
	{
		Smoke = NewObject<UHoeSmokeTrailComponent>(this, NAME_None, RF_Transient);
		Smoke->SetupAttachment(Pivot);
		Smoke->SetRelativeLocation(MotorChimney - Down);
		Smoke->SetPuffScale(0.2f);
		Smoke->RegisterComponent();
	}
}

// ---------------------------------------------------------------------------
// Посадка
// ---------------------------------------------------------------------------
FString AHoeMount::GetPromptText() const
{
	const APlayerController* Player = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (Rider && Rider == Pawn)
	{
		return TEXT("Спешиться");
	}
	if (Renter != Pawn)
	{
		return TEXT("Чужой транспорт");
	}
	if (IsAnimal() && Weather == static_cast<uint8>(EHoeResonanceState::Manifest))
	{
		return TEXT("Явь: зверь не пускает в седло");
	}
	return IsAnimal() ? TEXT("Сесть в седло") : TEXT("Сесть за рычаги");
}

bool AHoeMount::CanInteract(const APawn* Interactor) const
{
	if (!Super::CanInteract(Interactor) || !Interactor)
	{
		return false;
	}
	// Чужой и испуганный отвечают отказом в Interact, чтобы подсказка объяснила причину.
	return Rider ? Rider == Interactor : !Interactor->GetAttachParentActor();
}

void AHoeMount::Interact(APawn* Interactor)
{
	Super::Interact(Interactor);
	AHoeCharacter* Char = HasAuthority() ? Cast<AHoeCharacter>(Interactor) : nullptr;
	if (!Char || !CanInteract(Char))
	{
		return;
	}
	if (Rider == Char)
	{
		Release();
		return;
	}
	SenseWorld();
	if (Renter != Char)
	{
		AHoeCharacter::NotifyActorToast(Char, MountToast, 3.0f, FColor::Orange, TEXT("Этот транспорт арендован не вами"));
	}
	else if (IsAnimal() && Weather == static_cast<uint8>(EHoeResonanceState::Manifest))
	{
		AHoeCharacter::NotifyActorToast(Char, MountToast, 4.0f, FColor::Orange, TEXT("Зверь напуган Явью, ждите Покоя"));
	}
	else if (Char->Health->IsAlive() && !Char->GetMount() && !IsDeck(APawn::GetMovementBaseActor(Char)))
	{
		Rider = Char;
		Seat(*Char);
		ForceNetUpdate();
	}
}

void AHoeMount::OnRep_Rider(AHoeCharacter* Old)
{
	if (IsValid(Old) && Old != Rider)
	{
		Unseat(*Old);
	}
	if (Rider && Rider != Old)
	{
		Seat(*Rider);
	}
}

void AHoeMount::Seat(AHoeCharacter& Char)
{
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	UCharacterMovementComponent* Move = Char.GetCharacterMovement();
	Move->StopMovementImmediately();
	if (HasAuthority())
	{
		Char.SetActorLocationAndRotation(GetActorLocation() + FVector(0.0, 0.0, StandHalfCm + 3.0), FRotator(0.0, GetActorRotation().Yaw, 0.0), false, nullptr, ETeleportType::TeleportPhysics);
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(&Char, TEXT("Mount"));
		Char.Combat->ReleaseBlock();
	}
	AttachToComponent(Char.GetMesh(), FAttachmentTransformRules::SnapToTargetNotIncludingScale);

	Char.GetCapsuleComponent()->SetCapsuleRadius(RideRadiusCm);
	Char.bUseControllerRotationYaw = false;
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.0, 400.0, 0.0);
	Move->MaxAcceleration = GetSpec().Acceleration;
	Move->BrakingDecelerationWalking = GetSpec().Braking;
	Move->bUseSeparateBrakingFriction = true;
	Move->BrakingFriction = 0.0f;
	Char.CameraBoom->TargetArmLength = RideArmCm;
	// Штанга начинается над седлом: у стены камера не уходит под брюхо.
	Char.CameraBoom->TargetOffset = FVector(0.0, 0.0, Kind == EHoeMountKind::Motor ? 70.0 : 110.0);
	Char.SetMount(this);
	Char.ApplyCameraAimState();
	Wind = 1.0f;
	bWinded = false;
	bBoosting = false;
	SenseWorld();
	LastYaw = static_cast<float>(Char.GetActorRotation().Yaw);
	Animate(0.0f);
}

void AHoeMount::Unseat(AHoeCharacter& Char)
{
	const AHoeCharacter* Plain = GetDefault<AHoeCharacter>(Char.GetClass());
	const UCharacterMovementComponent* PlainMove = Plain->GetCharacterMovement();
	const FVector Feet = Char.GetActorLocation() - FVector(0.0, 0.0, StandHalfCm);
	const FRotator Facing(0.0, Char.GetActorRotation().Yaw, 0.0);

	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	Char.SetMount(nullptr);
	Char.GetCapsuleComponent()->SetCapsuleRadius(Plain->GetCapsuleComponent()->GetUnscaledCapsuleRadius());
	Char.GetMesh()->SetRelativeLocation(Plain->GetMesh()->GetRelativeLocation());
	Char.CacheInitialMeshOffset(Plain->GetMesh()->GetRelativeLocation(), Plain->GetMesh()->GetRelativeRotation());
	Char.bUseControllerRotationYaw = Plain->bUseControllerRotationYaw;
	Char.CameraBoom->TargetArmLength = Plain->CameraBoom->TargetArmLength;
	Char.CameraBoom->TargetOffset = Plain->CameraBoom->TargetOffset;
	ShowToRider(Char, true);
	UCharacterMovementComponent* Move = Char.GetCharacterMovement();
	Move->bOrientRotationToMovement = PlainMove->bOrientRotationToMovement;
	Move->RotationRate = PlainMove->RotationRate;
	Move->MaxAcceleration = PlainMove->MaxAcceleration;
	Move->BrakingDecelerationWalking = PlainMove->BrakingDecelerationWalking;
	Move->bUseSeparateBrakingFriction = PlainMove->bUseSeparateBrakingFriction;
	Move->BrakingFriction = PlainMove->BrakingFriction;
	Move->StopMovementImmediately();
	Char.ApplyCameraAimState();

	SetActorLocationAndRotation(Feet, Facing);
	if (HasAuthority() && Char.Health->IsAlive())
	{
		// Сходят налево; если там стена, то на другую сторону, назад или вперёд.
		for (const FVector& Step : { FVector(0.0, -95.0, 0.0), FVector(0.0, 95.0, 0.0), FVector(-170.0, 0.0, 0.0), FVector(170.0, 0.0, 0.0) })
		{
			FVector Place = Feet + Facing.RotateVector(Step);
			double Z = 0.0;
			if (FindGround(Place, Z) && FMath::Abs(Z - Feet.Z) < 120.0)
			{
				Place.Z = Z;
				if (IsFree(Place, &Char))
				{
					Char.SetActorLocation(Place + FVector(0.0, 0.0, StandHalfCm + 3.0), false, nullptr, ETeleportType::TeleportPhysics);
					break;
				}
			}
		}
		UHoeAntiCheatSubsystem::NotifyLegalTeleport(&Char, TEXT("Mount"));
	}
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Age = 0.0f;
}

void AHoeMount::Release()
{
	AHoeCharacter* Was = Rider;
	Rider = nullptr;
	if (IsValid(Was))
	{
		Unseat(*Was);
		double Z = 0.0;
		if (FindGround(GetActorLocation(), Z))
		{
			SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, Z));
		}
	}
	ForceNetUpdate();
}

void AHoeMount::Throw(const FString& Why)
{
	AHoeCharacter* Was = Rider;
	Release();
	AHoeCharacter::NotifyActorToast(Was, MountToast, 5.0f, FColor::Orange, Why);
}

bool AHoeMount::FindGround(const FVector& At, double& OutZ) const
{
	FCollisionQueryParams Query(TEXT("HoeMountGround"), false, this);
	Query.AddIgnoredActor(Rider.Get());
	Query.AddIgnoredActor(Renter.Get());
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, At + FVector(0.0, 0.0, 130.0), At - FVector(0.0, 0.0, 500.0), ECC_Pawn, Query) || Hit.bStartPenetrating)
	{
		return false;
	}
	OutZ = Hit.ImpactPoint.Z;
	return true;
}

bool AHoeMount::IsFree(const FVector& Feet, const AActor* Ignore) const
{
	FCollisionQueryParams Query(TEXT("HoeMountFree"), false, this);
	Query.AddIgnoredActor(Ignore);
	return !GetWorld()->OverlapBlockingTestByChannel(Feet + FVector(0.0, 0.0, StandHalfCm + 12.0), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(36.0f, 84.0f), Query);
}

// ---------------------------------------------------------------------------
// Ход
// ---------------------------------------------------------------------------
bool AHoeMount::CanBoost() const
{
	// Лесной латунник в Тревогу седока не подводит, остальные теряют рывок.
	const bool bCalm = Weather == static_cast<uint8>(EHoeResonanceState::Calm);
	const bool bAlarm = Weather == static_cast<uint8>(EHoeResonanceState::Alarm);
	return !bWinded && (bCalm || (bAlarm && Kind == EHoeMountKind::Stag));
}

float AHoeMount::GetMaxSpeedCm() const
{
	return GetSpec().Kmh * CmPerKmh * GroundFactor * WeatherFactor * (bBoosting ? GetSpec().Boost : 1.0f);
}

float AHoeMount::GetKmh() const
{
	return Rider ? static_cast<float>(Rider->GetVelocity().Size2D()) / CmPerKmh : 0.0f;
}

float AHoeMount::GetSecondsLeft() const
{
	return FMath::Max(0.0f, static_cast<float>(ExpireAt - GetMountClock(GetWorld())));
}

void AHoeMount::AddRentSeconds(float Seconds)
{
	ExpireAt += Seconds;
	Warned = 0;
	ForceNetUpdate();
}

FString AHoeMount::GetTroubleText() const
{
	if (bWinded)
	{
		return IsAnimal() ? TEXT("Зверю надо отдышаться") : TEXT("Жильная банка набирает силу");
	}
	if (!CanBoost())
	{
		return IsAnimal() ? TEXT("Зверь боится Тревоги, галопа нет") : TEXT("Жила молчит, едем на чистом пару");
	}
	if (GroundFactor < 0.9f)
	{
		return IsAnimal() ? TEXT("Не его земля, ход тише") : TEXT("Без дороги ход тише");
	}
	return FString();
}

FVector AHoeMount::Steer(const FVector2D& Input, float DeltaSeconds)
{
	if (!Rider)
	{
		return FVector::ZeroVector;
	}
	const FRotator Facing(0.0, Rider->GetActorRotation().Yaw, 0.0);
	const double Speed = Rider->GetVelocity() | Facing.Vector();
	const FHoeMountSpec& Spec = GetSpec();
	double Rate = FMath::Lerp<double>(Spec.TurnSlow, Spec.TurnFast, FMath::Clamp(FMath::Abs(Speed) / (Spec.Kmh * CmPerKmh), 0.0, 1.0));
	if (!IsAnimal())
	{
		// Колёса на месте не поворачивают.
		Rate *= FMath::Clamp(FMath::Abs(Speed) / 180.0, 0.0, 1.0);
	}
	const bool bBack = Input.X < -0.1 && Speed < 60.0;
	double Turn = 0.0;
	if (FMath::Abs(Input.Y) > 0.1)
	{
		Turn = Input.Y * Rate * DeltaSeconds * (bBack ? -1.0 : 1.0);
		if (AController* Player = Rider->GetController())
		{
			Player->SetControlRotation(Player->GetControlRotation() + FRotator(0.0, Turn, 0.0));
		}
	}
	else if (Input.X > 0.1)
	{
		const double Wanted = FRotator::NormalizeAxis(Rider->GetControlRotation().Yaw - Facing.Yaw);
		Turn = FMath::Clamp(Wanted, -Rate * DeltaSeconds, Rate * DeltaSeconds);
	}
	const FVector Along = FRotator(0.0, Facing.Yaw + Turn, 0.0).Vector();
	if (bBack)
	{
		return -Along * 0.2;
	}
	if (Input.X > 0.1)
	{
		return Along * Input.X;
	}
	// Поворот без хода: зверь переступает. S на ходу только тормозит.
	const bool bTurnOnly = Input.X > -0.1 && FMath::Abs(Input.Y) > 0.1 && (IsAnimal() || Speed > 60.0);
	return bTurnOnly ? Along * 0.06 : FVector::ZeroVector;
}

void AHoeMount::SenseWorld()
{
	const FVector At = GetActorLocation();
	const AHoeWeatherDirector* Director = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(GetWorld(), AHoeWeatherDirector::StaticClass()));
	const EHoeResonanceState State = Director ? Director->GetStateAt(At) : EHoeResonanceState::Calm;
	Weather = static_cast<uint8>(State);
	WeatherFactor = State != EHoeResonanceState::Calm && Kind == EHoeMountKind::Horse ? 0.85f : 1.0f;

	GroundFactor = 1.0f;
	UHoeBiomeMap::FSample Here;
	if (!SampleNature(At, Here))
	{
		return;
	}
	// Числа биомов из tools/world/west.py: 0 бор, 1 вереск, 2 грибная низина, 3 луг, 4 тайга, 5 снег, 6 дюны, 7 буки, 9 марши Поморья.
	constexpr float RoadCm = 450.0f;
	const bool bRoad = Here.ClearCm < RoadCm;
	const bool bWet = Here.Biome == 2 || Here.Biome == 9;
	switch (Kind)
	{
		case EHoeMountKind::Horse:
			GroundFactor = bWet && !bRoad ? 0.6f : 1.0f;
			break;
		case EHoeMountKind::Stag:
			GroundFactor = bWet || Here.Biome == 1 || Here.Biome == 3 || Here.Biome == 6 ? 0.8f : 1.0f;
			break;
		default:
			GroundFactor = bRoad ? 1.0f : bWet ? 0.45f : Here.Forest > 0.6f ? 0.55f : 0.7f;
			break;
	}
}

void AHoeMount::StandNearRenter()
{
	const FRotator Facing(0.0, Renter->GetActorRotation().Yaw, 0.0);
	const FVector Feet = Renter->GetActorLocation() - FVector(0.0, 0.0, StandHalfCm);
	for (const double Angle : { -90.0, 90.0, 180.0, 0.0, -135.0, 135.0, -45.0, 45.0 })
	{
		FVector Place = Feet + FRotator(0.0, Facing.Yaw + Angle, 0.0).Vector() * 230.0;
		double Z = 0.0;
		if (FindGround(Place, Z) && FMath::Abs(Z - Feet.Z) < 150.0)
		{
			Place.Z = Z;
			if (IsFree(Place, Renter) && IsFree(Place + Facing.Vector() * 70.0, Renter) && IsFree(Place - Facing.Vector() * 70.0, Renter))
			{
				SetActorLocationAndRotation(Place, Facing);
				LastGround = Place;
				bPlaced = true;
				Age = 0.0f;
				return;
			}
		}
	}
}

void AHoeMount::TickServer()
{
	if (!IsValid(Renter))
	{
		Destroy();
		return;
	}
	if (!bPlaced && !Rider && Age > 1.5f && Renter->GetCharacterMovement()->IsMovingOnGround() && !IsDeck(APawn::GetMovementBaseActor(Renter)))
	{
		StandNearRenter();
	}
	const float Left = GetSecondsLeft();
	if (Left <= 0.0f)
	{
		AHoeCharacter::NotifyActorToast(Renter, MountToast, 8.0f, FColor::Orange, FString::Printf(TEXT("%s: срок проката вышел, двор забрал своё. Залог остался двору."), GetSpec().Title));
		Destroy();
		return;
	}
	const int32 Stage = Left < 60.0f ? 2 : Left < 300.0f ? 1 : 0;
	if (Stage > Warned)
	{
		Warned = Stage;
		AHoeCharacter::NotifyActorToast(Renter, MountToast, 8.0f, FColor::Orange,
			FString::Printf(TEXT("До конца проката %s. Продлите или верните транспорт на любом дворе."), Stage == 2 ? TEXT("минута") : TEXT("пять минут")));
	}
	if (!Rider)
	{
		return;
	}
	if (!IsValid(Rider) || !Rider->Health->IsAlive())
	{
		Release();
	}
	else if (IsDeck(APawn::GetMovementBaseActor(Rider)))
	{
		const FVector Stay = LastGround;
		const FRotator Facing(0.0, LastGroundYaw, 0.0);
		AHoeCharacter* Was = Rider;
		const FVector Deck = Was->GetActorLocation();
		Throw(TEXT("С транспортом сюда нельзя, он ждёт вас на земле"));
		// Шаг в сторону мог бы вынести за борт.
		Was->SetActorLocation(Deck, false, nullptr, ETeleportType::TeleportPhysics);
		SetActorLocationAndRotation(Stay, Facing);
	}
	else if (IsAnimal() && Weather == static_cast<uint8>(EHoeResonanceState::Manifest))
	{
		Throw(TEXT("Явь: зверь сбросил вас и никого не подпускает"));
	}
	else if (Rider->GetCharacterMovement()->IsMovingOnGround())
	{
		LastGround = Rider->GetActorLocation() - FVector(0.0, 0.0, StandHalfCm);
		LastGroundYaw = static_cast<float>(Rider->GetActorRotation().Yaw);
	}
}

void AHoeMount::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	SenseIn -= DeltaSeconds;
	if (SenseIn <= 0.0f)
	{
		SenseIn = Rider ? 0.3f : 2.0f;
		SenseWorld();
	}
	if (Rider)
	{
		// Скорость и запас считают обе стороны одинаково: сервер знает о Shift из ServerSetSprinting.
		bBoosting = Rider->IsSprinting() && CanBoost() && Rider->GetVelocity().SizeSquared2D() > FMath::Square(250.0);
		Wind = FMath::Clamp(Wind + DeltaSeconds * (bBoosting ? -1.0f / BoostSeconds : 1.0f / RestSeconds), 0.0f, 1.0f);
		bWinded = Wind <= 0.0f || (bWinded && Wind < 0.35f);
		UCharacterMovementComponent* Move = Rider->GetCharacterMovement();
		Move->MaxWalkSpeed = FMath::FInterpConstantTo(Move->MaxWalkSpeed, GetMaxSpeedCm(), DeltaSeconds, 500.0f);
	}
	if (HasAuthority())
	{
		TickServer();
	}
	if (!IsActorBeingDestroyed() && GetNetMode() != NM_DedicatedServer)
	{
		Animate(DeltaSeconds);
		if (Rider && Rider->IsLocallyControlled())
		{
			const USpringArmComponent* Boom = Rider->CameraBoom;
			const double Reach = FVector::Dist(Boom->GetSocketLocation(USpringArmComponent::SocketName), Boom->GetComponentLocation() + Boom->TargetOffset);
			ShowToRider(*Rider, Reach > (bShown ? 150.0 : 190.0));
		}
	}
}

void AHoeMount::ShowToRider(AHoeCharacter& Char, bool bShow)
{
	if (bShown == bShow)
	{
		return;
	}
	bShown = bShow;
	Char.ForEachComponent<UPrimitiveComponent>(true, [bShow](UPrimitiveComponent* Part) { Part->SetOwnerNoSee(!bShow); });
	for (UStaticMeshComponent* Part : Parts)
	{
		Part->SetVisibility(bShow);
	}
}

// ---------------------------------------------------------------------------
// Вид
// ---------------------------------------------------------------------------
void AHoeMount::Animate(float DeltaSeconds)
{
	if (Parts.Num() == 0)
	{
		return;
	}
	const bool bAir = Rider && Rider->GetCharacterMovement()->IsFalling();
	const FRotator Facing(0.0, Rider ? Rider->GetActorRotation().Yaw : GetActorRotation().Yaw, 0.0);
	const FVector Feet = Rider ? Rider->GetActorLocation() - FVector(0.0, 0.0, StandHalfCm) : GetActorLocation();
	const float Speed = Rider ? static_cast<float>(Rider->GetVelocity() | Facing.Vector()) : 0.0f;
	Idle += DeltaSeconds;

	// Наклон по земле под передними и задними ногами.
	if (Rider || Age < 3.0f)
	{
		const double Reach = IsAnimal() ? 52.0 : 88.0;
		double Ahead = 0.0;
		double Behind = 0.0;
		float Wanted = 0.0f;
		if (bAir)
		{
			Wanted = FMath::Clamp(static_cast<float>(Rider->GetVelocity().Z) * 0.04f, -16.0f, 16.0f);
		}
		else if (FindGround(Feet + Facing.Vector() * Reach, Ahead) && FindGround(Feet - Facing.Vector() * Reach, Behind))
		{
			Wanted = FMath::Clamp(static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(Ahead - Behind, Reach * 2.0))), -28.0f, 28.0f);
		}
		Pitch = DeltaSeconds > 0.0f ? FMath::FInterpTo(Pitch, Wanted, DeltaSeconds, 8.0f) : Wanted;
	}
	const float Yaw = static_cast<float>(Facing.Yaw);
	const float TurnRate = DeltaSeconds > 0.0f ? FRotator3f::NormalizeAxis(Yaw - LastYaw) / DeltaSeconds : 0.0f;
	LastYaw = Yaw;
	SteerYaw = FMath::FInterpTo(SteerYaw, FMath::Clamp(TurnRate * 0.45f * (Speed < -10.0f ? -1.0f : 1.0f), -28.0f, 28.0f), DeltaSeconds, 7.0f);

	float Bob = 0.0f;
	float Nod = 0.0f;
	if (IsAnimal())
	{
		const float Gallop = GetGallop(Speed);
		if (!bAir && FMath::Abs(Speed) > 12.0f)
		{
			Phase = FMath::Frac(Phase + Speed * DeltaSeconds / FMath::Lerp(130.0f, 360.0f, Gallop) + 1.0f);
		}
		const float Going = FMath::Clamp(FMath::Abs(Speed) / 120.0f, 0.0f, 1.0f);
		const float Wave = Phase * UE_TWO_PI;
		Bob = Going * FMath::Lerp(1.5f * FMath::Sin(Wave * 2.0f), 6.0f * FMath::Sin(Wave), Gallop);
		Nod = Going * FMath::Lerp(1.0f, 4.0f, Gallop) * FMath::Cos(Wave);
		AnimateLegs(Speed, DeltaSeconds);
	}
	else
	{
		Bob = FMath::Min(1.0f, FMath::Abs(Speed) / 500.0f) * 0.9f * FMath::Sin(Idle * 23.0f) + (Rider ? 0.25f * FMath::Sin(Idle * 47.0f) : 0.0f);
		Rolled += Speed * DeltaSeconds;
		const auto Spin = [this](double Radius) { return FQuat(FVector::RightVector, FMath::Fmod(Rolled / Radius, UE_DOUBLE_TWO_PI)); };
		const FQuat Steering(FVector::UpVector, FMath::DegreesToRadians(SteerYaw));
		Parts[1]->SetRelativeRotation(Steering * Spin(MotorFront.Z));
		Parts[2]->SetRelativeRotation(Steering * Spin(MotorFront.Z));
		Parts[3]->SetRelativeRotation(Spin(MotorRear.Z));
		if (Smoke)
		{
			Smoke->SetPower(Rider ? FMath::Clamp(FMath::Abs(Speed) / 1200.0f, 0.15f, 1.0f) : 0.0f);
		}
	}
	const float Lean = IsAnimal() ? FMath::Clamp(TurnRate * Speed / 12000.0f, -6.0f, 6.0f) : 0.0f;
	Pivot->SetRelativeLocationAndRotation(FVector(0.0, 0.0, GetMountPivotZ(Kind)), FRotator(Pitch + Nod, 0.0f, Lean));

	if (Rider)
	{
		// Транспорт висит на теле седока: тело поднято на посадку, транспорт опущен на столько же.
		const USkeletalMeshComponent* Plain = GetDefault<ACharacter>(Rider->GetClass())->GetMesh();
		const FVector At = Plain->GetRelativeLocation() + FVector(0.0, 0.0, GetSpec().RaiseCm + Bob);
		Rider->CacheInitialMeshOffset(At, Plain->GetRelativeRotation());
		if (Rider->GetLocalRole() != ROLE_SimulatedProxy)
		{
			Rider->GetMesh()->SetRelativeLocation(At);
		}
		SetActorRelativeLocation(FVector(0.0, 0.0, -StandHalfCm - Plain->GetRelativeLocation().Z - GetSpec().RaiseCm));
		SetActorRelativeRotation(Plain->GetRelativeRotation().GetInverse());
	}
}

void AHoeMount::AnimateLegs(float Speed, float DeltaSeconds)
{
	const bool bAir = Rider && Rider->GetCharacterMovement()->IsFalling();
	const float Gallop = GetGallop(Speed);
	const float Going = FMath::Clamp(FMath::Abs(Speed) / 120.0f, 0.0f, 1.0f);
	const float Swing = FMath::Lerp(17.0f, 34.0f, Gallop) * Going;
	const float Bend = FMath::Lerp(34.0f, 68.0f, Gallop) * Going;
	const float Rate = DeltaSeconds > 0.0f ? FMath::Min(1.0f, DeltaSeconds * 22.0f) : 1.0f;
	// Шаг и рысь: ноги накрест. Галоп: задние почти вместе, за ними передние.
	static const float Trot[4] = { 0.0f, 0.5f, 0.5f, 0.0f };
	static const float Run[4] = { 0.45f, 0.58f, 0.0f, 0.12f };
	for (int32 Leg = 0; Leg < 4; ++Leg)
	{
		const float Wave = (Phase + FMath::Lerp(Trot[Leg], Run[Leg], Gallop)) * UE_TWO_PI;
		float Upper = Swing * FMath::Sin(Wave);
		float Lower = -Bend * FMath::Max(0.0f, FMath::Cos(Wave));
		if (bAir)
		{
			Upper = Leg < 2 ? 38.0f : -30.0f;
			Lower = Leg < 2 ? -75.0f : -20.0f;
		}
		// Ноги остаются отвесными, когда туловище стоит на склоне.
		UStaticMeshComponent* Top = Parts[3 + Leg * 2];
		UStaticMeshComponent* Low = Parts[4 + Leg * 2];
		Top->SetRelativeRotation(FQuat::Slerp(Top->GetRelativeRotation().Quaternion(), FRotator(Upper - Pitch, 0.0f, 0.0f).Quaternion(), Rate));
		Low->SetRelativeRotation(FQuat::Slerp(Low->GetRelativeRotation().Quaternion(), FRotator(Lower, 0.0f, 0.0f).Quaternion(), Rate));
	}
	// Голова кивает в такт, на месте зверь осматривается, в Тревогу вскидывает её.
	const bool bNervous = Weather != static_cast<uint8>(EHoeResonanceState::Calm);
	const float Beat = FMath::Sin(Phase * UE_TWO_PI * (Gallop > 0.5f ? 1.0f : 2.0f));
	const float Look = (1.0f - Going) * 14.0f * FMath::Sin(Idle * 0.43f) * FMath::Sin(Idle * 0.17f);
	const float HeadPitch = Beat * FMath::Lerp(2.5f, 6.0f, Gallop) * Going - Gallop * 10.0f + (1.0f - Going) * 2.0f * FMath::Sin(Idle * 0.9f)
		+ (bNervous ? 8.0f + 3.0f * FMath::Sin(Idle * 5.0f) : 0.0f);
	Parts[1]->SetRelativeRotation(FRotator(HeadPitch, Look + SteerYaw * 0.6f, 0.0f));
	Parts[2]->SetRelativeRotation(FRotator(-Gallop * 38.0f, 9.0f * FMath::Sin(Idle * (bNervous ? 4.0f : 1.7f)), 0.0f));
}
