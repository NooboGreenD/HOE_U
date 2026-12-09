#include "Components/HoeHookComponent.h"

#include "Character/HoeCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/ShapeComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/RootMotionSource.h"
#include "GameFramework/Volume.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "Security/HoeAntiCheatSubsystem.h"

namespace
{
	/** Трос долетает до опоры, только потом тянет. */
	constexpr float HookFlySeconds = 0.12f;
	constexpr float HookPullSpeed = 1700.0f;
	constexpr float HookClimbSpeed = 520.0f;
	/** До какой высоты над зацепом ищется край, на который можно встать. */
	constexpr double HookLedgeReach = 230.0;
	const FName HookMoveName(TEXT("HoeHook"));
}

UHoeHookComponent::UHoeHookComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	// После движения и позы: иначе трос отстаёт от руки на кадр.
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
	SetIsReplicatedByDefault(true);
}

void UHoeHookComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UHoeHookComponent, Line);
}

void UHoeHookComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	SetComponentTickEnabled(false);
	Super::EndPlay(EndPlayReason);
}

ACharacter* UHoeHookComponent::GetCharacter() const
{
	return Cast<ACharacter>(GetOwner());
}

bool UHoeHookComponent::MovesBody() const
{
	const ACharacter* Character = GetCharacter();
	return Character && (Character->HasAuthority() || Character->IsLocallyControlled());
}

FVector UHoeHookComponent::ToWorld(const FVector& Local) const
{
	return Line.Surface ? Line.Surface->GetComponentTransform().TransformPosition(Local) : Local;
}

// ---------------------------------------------------------------------------
// Выбор опоры
// ---------------------------------------------------------------------------
bool UHoeHookComponent::IsRoomFor(const FVector& Center) const
{
	const UCapsuleComponent* Capsule = GetCharacter()->GetCapsuleComponent();
	const FCollisionQueryParams Params(TEXT("HoeHookRoom"), false, GetOwner());
	return !GetWorld()->OverlapBlockingTestByChannel(Center, FQuat::Identity, ECC_Pawn,
		FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius() * 0.85f, Capsule->GetScaledCapsuleHalfHeight() * 0.95f), Params);
}

bool UHoeHookComponent::IsWayClear(const FVector& From, const FVector& To) const
{
	const UCapsuleComponent* Capsule = GetCharacter()->GetCapsuleComponent();
	const FCollisionQueryParams Params(TEXT("HoeHookWay"), false, GetOwner());
	// Приподнято на ладонь: пол под ногами дорогу не закрывает.
	const FVector Lift(0.0, 0.0, 12.0);
	return !GetWorld()->SweepTestByChannel(From + Lift, To + Lift, FQuat::Identity, ECC_Pawn,
		FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius() * 0.8f, Capsule->GetScaledCapsuleHalfHeight() * 0.9f), Params);
}

FHoeHookAim UHoeHookComponent::FindHold(const FVector& ViewOrigin, const FVector& ViewDir) const
{
	FHoeHookAim Aim;
	const ACharacter* Character = GetCharacter();
	const UWorld* World = GetWorld();
	if (!Character || !World)
	{
		return Aim;
	}
	const FVector Dir = ViewDir.GetSafeNormal();
	const FVector Here = Character->GetActorLocation();
	// Луч начинается рядом с телом: то, что стоит между камерой и спиной, не цель.
	const FVector Start = ViewOrigin + Dir * FMath::Max(0.0, FVector::DotProduct(Here - ViewOrigin, Dir) + 40.0);
	const FVector End = Start + Dir * RangeCm;

	FCollisionQueryParams Params(TEXT("HoeHook"), false, Character);
	const auto Trace = [World, &Params, &Start, &End](float Radius, FHitResult& Out)
	{
		// Два канала: часть построек не видна лучу зрения, часть вещей не держит человека, а крюк берёт и те, и другие.
		bool bFound = false;
		for (const ECollisionChannel Channel : { ECC_Pawn, ECC_Visibility })
		{
			FCollisionQueryParams Local = Params;
			for (int32 Try = 0; Try < 6; ++Try)
			{
				FHitResult Hit;
				const bool bHit = Radius > 0.0f ? World->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, Channel, FCollisionShape::MakeSphere(Radius), Local)
					: World->LineTraceSingleByChannel(Hit, Start, End, Channel, Local);
				if (!bHit)
				{
					break;
				}
				// Невидимые зоны предметов и границы объёмов.
				const bool bZone = Hit.GetComponent() && Hit.GetComponent()->IsA<UShapeComponent>() && !(Hit.GetActor() && Hit.GetActor()->IsA<APawn>());
				if (bZone || Hit.bStartPenetrating || (Hit.GetActor() && Hit.GetActor()->IsA<AVolume>()))
				{
					Local.AddIgnoredComponent(Hit.GetComponent());
					continue;
				}
				if (!bFound || Hit.Distance < Out.Distance)
				{
					Out = Hit;
					bFound = true;
				}
				break;
			}
		}
		return bFound;
	};

	FHitResult Hit;
	bool bHit = Trace(0.0f, Hit);
	// Враг рядом с лучом важнее стены за ним; мимо тонкого столба крюк промахнуться не должен.
	FHitResult Wide;
	const bool bWide = Trace(34.0f, Wide);
	if (bWide && (!bHit || (Wide.GetActor() && Wide.GetActor()->IsA<APawn>())))
	{
		Hit = Wide;
		bHit = true;
	}
	if (!bHit)
	{
		return Aim;
	}
	Aim.Actor = Hit.GetActor();
	Aim.Surface = Hit.GetComponent();
	Aim.Point = Hit.ImpactPoint;
	Aim.Normal = Hit.ImpactNormal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	if (FVector::DistSquared(Aim.Point, Here) > FMath::Square(RangeCm + 80.0f))
	{
		return FHoeHookAim();
	}
	PlanPath(Aim);
	return Aim;
}

void UHoeHookComponent::PlanPath(FHoeHookAim& Aim) const
{
	const ACharacter* Character = GetCharacter();
	const UWorld* World = GetWorld();
	const FVector Here = Character->GetActorLocation();
	const double Half = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const double Radius = Character->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const double Walkable = Character->GetCharacterMovement()->GetWalkableFloorZ();
	const FCollisionQueryParams Params(TEXT("HoeHookLedge"), false, Character);

	if (const APawn* Body = Cast<APawn>(Aim.Actor.Get()))
	{
		Aim.Hold = EHoeHookHold::Body;
		const FVector Back = (Here - Body->GetActorLocation()).GetSafeNormal2D();
		Aim.Path.Add(Body->GetActorLocation() + Back * (Body->GetSimpleCollisionRadius() + Radius + 60.0));
		return;
	}
	if (Aim.Normal.Z >= Walkable)
	{
		Aim.Hold = EHoeHookHold::Floor;
		const FVector Stand = Aim.Point + FVector(0.0, 0.0, Half + 6.0);
		// На крышу снизу: сначала выше края, потом на него.
		const FVector Above(Here.X, Here.Y, Stand.Z + 40.0);
		if (!IsWayClear(Here, Stand) && Above.Z > Here.Z && IsWayClear(Here, Above) && IsWayClear(Above, Stand))
		{
			Aim.Path.Add(Above);
		}
		Aim.Path.Add(Stand);
		return;
	}

	const FVector Out = Aim.Normal.GetSafeNormal2D();
	if (!Out.IsNearlyZero())
	{
		// Край над зацепом. Две глубины: у свеса крыши и у толстой стены он разный.
		for (const double Depth : { 30.0, 65.0 })
		{
			const FVector Top = Aim.Point - Out * Depth + FVector(0.0, 0.0, HookLedgeReach);
			FHitResult Floor;
			if (!World->LineTraceSingleByChannel(Floor, Top, Top - FVector(0.0, 0.0, HookLedgeReach + 10.0), ECC_Pawn, Params) || Floor.bStartPenetrating || Floor.ImpactNormal.Z < Walkable)
			{
				continue;
			}
			const FVector Stand = Floor.ImpactPoint + FVector(0.0, 0.0, Half + 6.0);
			const FVector Edge = FVector(Aim.Point.X, Aim.Point.Y, Stand.Z + 8.0) + Out * (Radius + 12.0);
			if (IsRoomFor(Stand) && IsRoomFor(Edge))
			{
				Aim.Hold = EHoeHookHold::Ledge;
				Aim.Path.Add(Edge);
				Aim.Path.Add(Stand);
				return;
			}
		}
	}

	// Повиснуть: рука у зацепа, тело ниже. У самой земли тело не уходит в пол.
	Aim.Hold = EHoeHookHold::Wall;
	FVector Hang = Aim.Point + Aim.Normal * (Radius + 8.0) - FVector(0.0, 0.0, Aim.Normal.Z < -0.7 ? Half : 62.0);
	FHitResult Ground;
	if (World->LineTraceSingleByChannel(Ground, Hang + FVector(0.0, 0.0, 60.0), Hang - FVector(0.0, 0.0, Half + 6.0), ECC_Pawn, Params) && !Ground.bStartPenetrating)
	{
		Hang.Z = Ground.ImpactPoint.Z + Half + 6.0;
	}
	Aim.Path.Add(Hang);
}

// ---------------------------------------------------------------------------
// Натяжение
// ---------------------------------------------------------------------------
void UHoeHookComponent::Fire(const FHoeHookAim& Aim)
{
	if (!GetOwner()->HasAuthority() || Aim.Hold == EHoeHookHold::None || Aim.Path.Num() == 0)
	{
		return;
	}
	UPrimitiveComponent* Surface = Aim.Surface.Get();
	const FTransform Space = Surface ? Surface->GetComponentTransform() : FTransform::Identity;
	Line.Hold = Aim.Hold;
	Line.Surface = Surface;
	Line.Point = Space.InverseTransformPosition(Aim.Point);
	Line.Normal = Aim.Normal;
	Line.Path.Reset();
	for (const FVector& Place : Aim.Path)
	{
		Line.Path.Add(Space.InverseTransformPosition(Place));
	}
	++Line.Serial;
	Begin();
}

void UHoeHookComponent::OnRep_Line()
{
	if (!IsActive())
	{
		if (Leg != INDEX_NONE && MovesBody())
		{
			StopBody(Carry);
		}
		bHanging = false;
		Leg = INDEX_NONE;
	}
	else if (Line.Serial != SeenSerial)
	{
		Begin();
	}
}

void UHoeHookComponent::Begin()
{
	if (Leg != INDEX_NONE && MovesBody())
	{
		StopBody(FVector::ZeroVector);
	}
	SeenSerial = Line.Serial;
	Leg = INDEX_NONE;
	bHanging = false;
	LineTime = 0.0f;
	Carry = FVector::ZeroVector;
	LastPoint = GetPoint();
	SetComponentTickEnabled(true);
}

void UHoeHookComponent::StartLeg(int32 Index)
{
	ACharacter* Character = GetCharacter();
	UCharacterMovementComponent* Move = Character->GetCharacterMovement();
	Move->RemoveRootMotionSourceByID(MoveId);

	// Последний отрезок стены: держаться на месте, пока не отпустят.
	bHanging = Index >= Line.Path.Num();
	Leg = Index;
	const FVector Goal = ToWorld(Line.Path[FMath::Min(Index, Line.Path.Num() - 1)]);
	const float Speed = Line.Hold == EHoeHookHold::Ledge && Index == 1 ? HookClimbSpeed : HookPullSpeed;
	LegTime = 0.0f;
	LegLength = bHanging ? HangSeconds : FMath::Max(0.1f, static_cast<float>(FVector::Dist(Character->GetActorLocation(), Goal)) / Speed);

	TSharedPtr<FRootMotionSource_MoveToDynamicForce> Pull = MakeShared<FRootMotionSource_MoveToDynamicForce>();
	Pull->InstanceName = HookMoveName;
	Pull->AccumulateMode = ERootMotionAccumulateMode::Override;
	Pull->Priority = 500;
	Pull->StartLocation = bHanging ? Goal : Character->GetActorLocation();
	Pull->InitialTargetLocation = Goal;
	Pull->TargetLocation = Goal;
	// С запасом: отрезок кончает MoveBody, чтобы между отрезками не было кадра падения.
	Pull->Duration = LegLength;
	Pull->bRestrictSpeedToExpected = false;
	Pull->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::MaintainLastRootMotionVelocity;
	Move->SetMovementMode(MOVE_Flying);
	MoveId = Move->ApplyRootMotionSource(Pull);
}

void UHoeHookComponent::MoveBody(float DeltaTime)
{
	ACharacter* Character = GetCharacter();
	UCharacterMovementComponent* Move = Character->GetCharacterMovement();
	if (Character->HasAuthority())
	{
		// Окно продлевается, пока трос натянут: античит знает, что тело ведёт сервер.
		UHoeAntiCheatSubsystem::NotifyLegalLaunch(Character, FVector(HookPullSpeed + Carry.Size2D(), 0.0, 0.0), true);
		const UHoeHealthComponent* Health = Character->FindComponentByClass<UHoeHealthComponent>();
		if ((Health && !Health->IsAlive()) || Character->GetAttachParentActor())
		{
			Release(false);
			return;
		}
	}
	if (Leg == INDEX_NONE)
	{
		if (LineTime >= HookFlySeconds)
		{
			StartLeg(0);
		}
		return;
	}

	LegTime += DeltaTime;
	const FVector Goal = ToWorld(Line.Path[FMath::Min(Leg, Line.Path.Num() - 1)]);
	if (const TSharedPtr<FRootMotionSource> Source = Move->GetRootMotionSourceByID(MoveId))
	{
		FRootMotionSource_MoveToDynamicForce& Pull = static_cast<FRootMotionSource_MoveToDynamicForce&>(*Source);
		Pull.SetTargetLocation(Goal);
		if (bHanging)
		{
			Pull.StartLocation = Goal;
		}
	}
	const double Left = FVector::Dist(Character->GetActorLocation(), Goal);
	if (bHanging)
	{
		if (LegTime >= LegLength)
		{
			Release(false);
		}
		return;
	}
	if (LegTime < LegLength && Left > 12.0)
	{
		return;
	}
	// Дорогу закрыли: трос не тащит сквозь стену.
	if (Left > 120.0)
	{
		Release(false);
	}
	else if (Leg + 1 < Line.Path.Num() || Line.Hold == EHoeHookHold::Wall)
	{
		StartLeg(Leg + 1);
	}
	else
	{
		Release(false);
	}
}

void UHoeHookComponent::StopBody(const FVector& Velocity)
{
	UCharacterMovementComponent* Move = GetCharacter()->GetCharacterMovement();
	Move->RemoveRootMotionSourceByID(MoveId);
	if (Move->MovementMode == MOVE_Flying)
	{
		Move->SetMovementMode(MOVE_Falling);
	}
	Move->Velocity = Velocity;
}

void UHoeHookComponent::Release(bool bPush)
{
	if (MovesBody() && Leg != INDEX_NONE)
	{
		StopBody(Carry + (bPush ? Line.Normal.GetSafeNormal2D() * 260.0 + FVector(0.0, 0.0, 520.0) : FVector::ZeroVector));
	}
	Leg = INDEX_NONE;
	bHanging = false;
	if (GetOwner()->HasAuthority())
	{
		Line.Hold = EHoeHookHold::None;
		Line.Surface = nullptr;
		Line.Path.Reset();
	}
}

void UHoeHookComponent::RequestRelease()
{
	if (!IsActive())
	{
		return;
	}
	if (!GetOwner()->HasAuthority())
	{
		Release(bHanging);
	}
	ServerRelease();
}

void UHoeHookComponent::ServerRelease_Implementation()
{
	if (IsActive())
	{
		Release(bHanging);
	}
}

void UHoeHookComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (IsActive())
	{
		LineTime += DeltaTime;
		const FVector Point = GetPoint();
		// Скорость поезда или парома: с ней тело и отпускают.
		Carry = DeltaTime > UE_KINDA_SMALL_NUMBER && Line.Hold != EHoeHookHold::Body ? (Point - LastPoint) / DeltaTime : FVector::ZeroVector;
		LastPoint = Point;
		// Владелец, уже отпустивший трос, ждёт подтверждения и заново не цепляется.
		if (MovesBody() && (GetOwner()->HasAuthority() || Leg != INDEX_NONE || LineTime < HookFlySeconds + 0.1f))
		{
			MoveBody(DeltaTime);
		}
	}
	DrawLine(IsActive());
	if (!IsActive())
	{
		SetComponentTickEnabled(false);
	}
}

void UHoeHookComponent::DrawLine(bool bShow)
{
	if (GetWorld()->GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	if (!Rope && bShow)
	{
		const auto Make = [this](const TCHAR* Mesh, const TCHAR* Material)
		{
			UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
			Part->SetupAttachment(GetOwner()->GetRootComponent());
			Part->SetUsingAbsoluteLocation(true);
			Part->SetUsingAbsoluteRotation(true);
			Part->SetUsingAbsoluteScale(true);
			Part->SetMobility(EComponentMobility::Movable);
			Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Part->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
			if (Material)
			{
				Part->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, Material));
			}
			Part->RegisterComponent();
			return Part;
		};
		Rope = Make(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), TEXT("/Game/HOE/Art/Character/Materials/MI_Gear_DarkSteel.MI_Gear_DarkSteel"));
		Claw = Make(TEXT("/Game/HOE/Art/Character/Weapons/SM_Gear_HookClaw.SM_Gear_HookClaw"), nullptr);
	}
	if (!Rope)
	{
		return;
	}
	Rope->SetVisibility(bShow);
	Claw->SetVisibility(bShow);
	if (!bShow)
	{
		return;
	}
	const FVector Hand = GetCharacter()->GetMesh()->GetSocketLocation(TEXT("HandGrip_L"));
	const FVector Tip = FMath::Lerp(Hand, GetPoint(), static_cast<double>(FMath::Min(1.0f, LineTime / HookFlySeconds)));
	const FVector Along = Tip - Hand;
	const FQuat Turn = FRotationMatrix::MakeFromZ(Along.IsNearlyZero() ? FVector::UpVector : Along).ToQuat();
	// Цилиндр движка: метр в высоту и в поперечнике, ноль в середине.
	Rope->SetWorldTransform(FTransform(Turn, (Hand + Tip) * 0.5, FVector(0.022, 0.022, FMath::Max(1.0, Along.Size()) * 0.01)));
	Claw->SetWorldTransform(FTransform(Turn, Tip));
}
