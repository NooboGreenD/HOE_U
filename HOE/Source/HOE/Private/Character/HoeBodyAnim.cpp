#include "Character/HoeBodyAnim.h"

#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "Character/HoeBodyComponent.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeHealthComponent.h"
#include "Components/HoeHookComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Interaction/HoeBench.h"
#include "Train/HoeDriverSeat.h"
#include "HOERailVehiclePrototype.h"
#include "Transport/HoeMount.h"

namespace
{
	constexpr int32 BlendCount = static_cast<int32>(EHoeBodyClip::RifleAim);
	constexpr float WalkClipSpeed = 300.0f;
	constexpr float JogClipSpeed = 600.0f;
	constexpr float JogFromSpeed = 330.0f;

	/** Вперёд, вправо, вверх от точки под ногами. Манекен стоит лицом на +Y, правая рука на -X. */
	FVector BodyPoint(double Forward, double Right, double Up)
	{
		return FVector(-Right, Forward, Up);
	}

	/** Куда пришла кисть и куда смотрит оружие. */
	struct FHoeHandKey
	{
		FVector Hand = BodyPoint(20, 26, 100);
		FVector Axis = FVector::UpVector;
		FVector Edge = BodyPoint(1, 0, 0);
		/** Поворот корпуса вправо, градусы. */
		float Twist = 0.0f;
		/** Сколько сантиметров по древку до левой кисти; 0: левая рука свободна. */
		float Left = 0.0f;
		/** 0: рука живёт по клипу ходьбы. */
		float Weight = 1.0f;
	};

	enum class EHoeKey : uint8 { Ready, LightWind, LightHit, HeavyWind, HeavyHit, Block };

	FHoeHandKey MakeHandKey(FVector Hand, FVector Axis, FVector Edge, float Twist, float Left, float Weight = 1.0f)
	{
		FHoeHandKey Out;
		Out.Hand = Hand;
		Out.Axis = Axis.GetSafeNormal();
		Out.Edge = Edge.GetSafeNormal();
		Out.Twist = Twist;
		Out.Left = Left;
		Out.Weight = Weight;
		return Out;
	}

	FHoeHandKey GetHandKey(EHoeWeaponClass Weapon, EHoeKey Which)
	{
		const FVector Fwd = BodyPoint(1, 0, 0);
		switch (Weapon)
		{
			case EHoeWeaponClass::HeavyTwoHander:
				switch (Which)
				{
					case EHoeKey::LightWind: return MakeHandKey(BodyPoint(4, 36, 146), BodyPoint(-0.5, 0.5, 0.7), BodyPoint(0.5, 0.2, 0.6), 38, -34);
					case EHoeKey::LightHit:  return MakeHandKey(BodyPoint(48, -10, 100), BodyPoint(0.7, -0.7, -0.1), BodyPoint(0.4, -0.7, -0.2), -38, -30);
					case EHoeKey::HeavyWind: return MakeHandKey(BodyPoint(6, 10, 178), BodyPoint(-0.9, 0.15, 0.35), BodyPoint(0.3, 0, 0.9), 10, -28);
					case EHoeKey::HeavyHit:  return MakeHandKey(BodyPoint(50, 4, 86), BodyPoint(0.86, -0.05, -0.45), BodyPoint(0.4, 0, -0.9), -8, -26);
					case EHoeKey::Block:     return MakeHandKey(BodyPoint(40, 24, 132), BodyPoint(0.05, 0.97, 0.2), BodyPoint(0.9, 0, 0.2), 0, -42);
					default:                 return MakeHandKey(BodyPoint(32, 18, 112), BodyPoint(0.15, 0.50, 0.82), Fwd, 8, -34);
				}

			case EHoeWeaponClass::Polearm:
				switch (Which)
				{
					case EHoeKey::LightWind: return MakeHandKey(BodyPoint(-16, 28, 108), BodyPoint(0.97, -0.22, 0.06), BodyPoint(0, 0, -1), 26, 52);
					case EHoeKey::LightHit:  return MakeHandKey(BodyPoint(40, 14, 120), BodyPoint(0.98, -0.12, 0.02), BodyPoint(0, 0, -1), -22, 22);
					case EHoeKey::HeavyWind: return MakeHandKey(BodyPoint(10, 36, 120), BodyPoint(0.15, 0.95, 0.25), BodyPoint(1, 0, 0), 46, -34);
					case EHoeKey::HeavyHit:  return MakeHandKey(BodyPoint(42, -4, 104), BodyPoint(0.55, -0.83, 0.0), BodyPoint(0.8, 0.5, 0), -42, -34);
					case EHoeKey::Block:     return MakeHandKey(BodyPoint(36, 22, 124), BodyPoint(0.1, -0.95, 0.3), Fwd, 0, 44);
					default:                 return MakeHandKey(BodyPoint(6, 25, 98), BodyPoint(0.80, -0.30, 0.52), BodyPoint(0.5, 0, -0.8), 14, 44);
				}

			case EHoeWeaponClass::Staff:
				switch (Which)
				{
					case EHoeKey::LightWind: return MakeHandKey(BodyPoint(4, 32, 144), BodyPoint(-0.45, 0.25, 0.85), Fwd, 28, 0);
					case EHoeKey::LightHit:  return MakeHandKey(BodyPoint(50, 2, 108), BodyPoint(0.85, -0.30, 0.35), BodyPoint(0.3, -0.4, -0.9), -28, 0);
					case EHoeKey::HeavyWind: return MakeHandKey(BodyPoint(22, 18, 160), BodyPoint(0.05, 0.05, 1), Fwd, 8, -30);
					case EHoeKey::HeavyHit:  return MakeHandKey(BodyPoint(44, 12, 110), BodyPoint(0.22, 0, 0.97), Fwd, -6, -26);
					case EHoeKey::Block:     return MakeHandKey(BodyPoint(38, 22, 128), BodyPoint(0.1, -0.85, 0.5), Fwd, 0, 40);
					default:                 return MakeHandKey(BodyPoint(26, 30, 108), BodyPoint(0.10, 0.06, 1), Fwd, 4, 0);
				}

			case EHoeWeaponClass::Unarmed:
				switch (Which)
				{
					case EHoeKey::LightWind: return MakeHandKey(BodyPoint(8, 24, 124), BodyPoint(0.2, -0.3, 0.9), Fwd, 24, 0);
					case EHoeKey::LightHit:  return MakeHandKey(BodyPoint(60, 4, 140), BodyPoint(0.0, -0.9, 0.4), Fwd, -26, 0);
					case EHoeKey::HeavyWind: return MakeHandKey(BodyPoint(-6, 34, 108), BodyPoint(0.2, -0.3, 0.9), Fwd, 42, 0);
					case EHoeKey::HeavyHit:  return MakeHandKey(BodyPoint(56, -6, 148), BodyPoint(0.0, -0.9, 0.4), Fwd, -40, 0);
					case EHoeKey::Block:     return MakeHandKey(BodyPoint(32, 10, 146), BodyPoint(-0.2, -0.3, 0.95), Fwd, 0, 0);
					default:                 return MakeHandKey(BodyPoint(14, 26, 98), FVector::UpVector, Fwd, 0, 0, 0.0f);
				}

			default:
				switch (Which)
				{
					case EHoeKey::LightWind: return MakeHandKey(BodyPoint(2, 36, 154), BodyPoint(-0.5, 0.35, 0.75), BodyPoint(0.7, 0.2, 0.6), 30, 0);
					case EHoeKey::LightHit:  return MakeHandKey(BodyPoint(46, -20, 100), BodyPoint(0.55, -0.80, -0.2), BodyPoint(0.3, -0.8, -0.5), -34, 0);
					case EHoeKey::HeavyWind: return MakeHandKey(BodyPoint(0, 16, 180), BodyPoint(-0.85, 0.1, 0.45), BodyPoint(0.4, 0, 0.9), 14, 0);
					case EHoeKey::HeavyHit:  return MakeHandKey(BodyPoint(54, 2, 88), BodyPoint(0.82, -0.05, -0.50), BodyPoint(-0.4, 0, -0.9), -14, 0);
					case EHoeKey::Block:     return MakeHandKey(BodyPoint(36, 18, 128), BodyPoint(0.15, -0.88, 0.45), BodyPoint(0.8, 0.2, 0.4), 0, 0);
					default:                 return MakeHandKey(BodyPoint(26, 27, 102), BodyPoint(0.62, -0.12, 0.76), BodyPoint(0.75, 0, -0.6), 6, 0, 0.9f);
				}
		}
	}

	FQuat WeaponRotation(const FVector& Axis, const FVector& Edge)
	{
		return FRotationMatrix::MakeFromZY(Axis, Edge).ToQuat();
	}

	/** Кисть идёт дугой вокруг плеча, а не сквозь грудь. */
	FHoeHandKey MixHandKeys(const FHoeHandKey& A, const FHoeHandKey& B, float T)
	{
		const FVector Shoulder = BodyPoint(-2.6, 19, 143.6);
		const FVector FromA = A.Hand - Shoulder;
		const FVector FromB = B.Hand - Shoulder;
		FHoeHandKey Out;
		const FQuat Arc = FQuat::Slerp(FQuat::Identity, FQuat::FindBetween(FromA, FromB), T);
		Out.Hand = Shoulder + Arc.RotateVector(FromA.GetSafeNormal()) * FMath::Lerp(FromA.Size(), FromB.Size(), static_cast<double>(T));
		const FQuat Turn = FQuat::Slerp(WeaponRotation(A.Axis, A.Edge), WeaponRotation(B.Axis, B.Edge), T);
		Out.Axis = Turn.GetAxisZ();
		Out.Edge = Turn.GetAxisY();
		Out.Twist = FMath::Lerp(A.Twist, B.Twist, T);
		// Левая кисть не скользит через ладонь правой: с другой стороны древка она берётся заново.
		Out.Left = A.Left * B.Left < 0.0f ? B.Left : FMath::Lerp(A.Left, B.Left, T);
		Out.Weight = FMath::Lerp(A.Weight, B.Weight, T);
		return Out;
	}

	const TCHAR* const HoeBoneNames[19] = {
		TEXT("pelvis"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05"), TEXT("neck_01"), TEXT("head"),
		TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"), TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"),
		TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"), TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l") };
}

struct FHoeBodyProxy : public FAnimInstanceProxy
{
	/** Порядок как в HoeBoneNames. */
	enum EHoeBone
	{
		Pelvis, Spine2, Spine3, Spine4, Spine5, Neck, Head,
		UpperArmR, LowerArmR, HandR, UpperArmL, LowerArmL, HandL,
		ThighR, CalfR, FootR, ThighL, CalfL, FootL, BoneCount
	};
	static_assert(BoneCount == UE_ARRAY_COUNT(HoeBoneNames));

	explicit FHoeBodyProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance)
	{
		FMemory::Memzero(Weights);
		Weights[0] = 1.0f;
	}

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	void UpdateLegs(const AHoeCharacter& Character, float DeltaSeconds, bool bAlive, bool bDodging);
	void UpdateHands(const AHoeCharacter& Character, float DeltaSeconds);

	void FindBones(const FBoneContainer& Bones);
	static FTransform InBody(const FCompactPose& Pose, FCompactPoseBoneIndex Bone);
	static void SetRotation(FCompactPose& Pose, FCompactPoseBoneIndex Bone, const FQuat& Wanted);
	static void Turn(FCompactPose& Pose, FCompactPoseBoneIndex Bone, const FQuat& Delta);
	static void Aim(FCompactPose& Pose, FCompactPoseBoneIndex Bone, FCompactPoseBoneIndex Child, const FVector& Direction, float Alpha);
	void ReachFor(FCompactPose& Pose, EHoeBone Upper, EHoeBone Lower, EHoeBone Hand, const FTransform& Target, const FVector& Pole, float Alpha) const;
	void Sit(FCompactPose& Pose) const;
	void HoldWeapon(FCompactPose& Pose) const;
	bool Sample(FPoseContext& Into, EHoeBodyClip Clip, float Time, bool bLoop) const;

	const UHoeBodyAnim* Owner = nullptr;
	float Weights[BlendCount];
	float Times[BlendCount] = {};
	float Phase = 0.0f;
	float IdleTime = 0.0f;
	float AirTime = 0.0f;
	float DashYaw = 0.0f;
	FVector2D Velocity = FVector2D::ZeroVector;

	EHoeWeaponClass Weapon = EHoeWeaponClass::Unarmed;
	EHoeCombatState State = EHoeCombatState::Idle;
	bool bShield = false;
	float StateTime = 0.0f;
	float StateLength = 0.1f;
	FHoeHandKey From;
	FHoeHandKey To;
	FHoeHandKey Now;
	float ShieldUp = 0.0f;
	float RifleAlpha = 0.0f;
	float AimAlpha = 0.0f;
	float ReloadAlpha = 0.0f;
	float ReloadTime = 0.0f;
	float Kick = 0.0f;
	float Pitch = 0.0f;
	float SitAlpha = 0.0f;
	enum class ESaddle : uint8 { Bench, Astride, Levers };
	ESaddle Saddle = ESaddle::Bench;
	float HitTime = 10.0f;
	float LastHealth = -1.0f;
	float ArmsFree = 0.0f;
	float HookAlpha = 0.0f;
	/** От плеч к зацепу, в осях тела. */
	FVector HookDir = FVector::UpVector;

	uint16 BonesSerial = MAX_uint16;
	FCompactPoseBoneIndex Bone[BoneCount] = {
		FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE),
		FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE),
		FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE),
		FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE),
		FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) };
	bool bBonesFound = false;
	TArray<uint8> Part;
	FTransform RefSpine;

	enum EPart : uint8 { Legs = 0, Upper = 1, FingersR = 2, FingersL = 4 };
};

// ---------------------------------------------------------------------------
// Игровой поток: что делает персонаж
// ---------------------------------------------------------------------------
void FHoeBodyProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	Owner = Cast<UHoeBodyAnim>(Instance);
	const AHoeCharacter* Character = Instance ? Cast<AHoeCharacter>(Instance->GetOwningActor()) : nullptr;
	if (!Character || !Character->Combat || !Character->Health)
	{
		return;
	}
	const bool bAlive = Character->Health->IsAlive();
	const float Health = Character->Health->GetCurrent();
	HitTime = bAlive && LastHealth >= 0.0f && Health < LastHealth - 1.0f ? 0.0f : HitTime + DeltaSeconds;
	LastHealth = Health;

	const AHoeMount* Mount = bAlive ? Character->GetMount() : nullptr;
	if (Mount)
	{
		Saddle = Mount->IsAnimal() ? ESaddle::Astride : ESaddle::Levers;
	}
	else if (AHOERailVehiclePrototype::FindDriverVehicle(Character))
	{
		Saddle = ESaddle::Levers;
	}
	else if (SitAlpha <= 0.0f)
	{
		Saddle = ESaddle::Bench;
	}
	const bool bSitting = bAlive && (Mount || AHoeBench::FindUnder(Character) || AHoeDriverSeat::FindUnder(Character) || AHOERailVehiclePrototype::FindDriverVehicle(Character) || AHOERailWagonPrototype::FindPassengerVehicle(Character));
	SitAlpha = FMath::FInterpConstantTo(SitAlpha, bSitting ? 1.0f : 0.0f, DeltaSeconds, 4.0f);
	if (Character->Body)
	{
		Character->Body->SetHandsFree(bSitting);
	}
	const bool bHooked = bAlive && Character->Hook->IsActive();
	HookAlpha = FMath::FInterpConstantTo(HookAlpha, bHooked ? 1.0f : 0.0f, DeltaSeconds, 9.0f);
	if (bHooked)
	{
		const FVector Local = Character->GetMesh()->GetComponentTransform().InverseTransformPosition(Character->Hook->GetPoint());
		HookDir = (Local - BodyPoint(0.0, -18.0, 143.0)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	}
	UpdateLegs(*Character, DeltaSeconds, bAlive, Character->Combat->GetState() == EHoeCombatState::Dodging);
	UpdateHands(*Character, DeltaSeconds);
	ArmsFree = bAlive ? FMath::FInterpConstantTo(ArmsFree, bSitting ? 1.0f : 0.0f, DeltaSeconds, 5.0f) : 1.0f;
}

void FHoeBodyProxy::UpdateLegs(const AHoeCharacter& Character, float DeltaSeconds, bool bAlive, bool bDodging)
{
	const UCharacterMovementComponent* Move = Character.GetCharacterMovement();
	const FVector Local = Character.GetActorRotation().UnrotateVector(Move->Velocity);
	Velocity = FMath::Vector2DInterpTo(Velocity, FVector2D(Local.X, Local.Y), DeltaSeconds, 14.0f);
	const float Speed = static_cast<float>(Velocity.Size());
	const bool bAir = Move->IsFalling() || Move->IsFlying();
	AirTime = bAir ? AirTime + DeltaSeconds : 0.0f;
	IdleTime += DeltaSeconds;

	int32 Wanted = static_cast<int32>(EHoeBodyClip::Idle);
	if (!bAlive)
	{
		Wanted = static_cast<int32>(EHoeBodyClip::Death);
	}
	else if (bDodging)
	{
		Wanted = static_cast<int32>(EHoeBodyClip::Dash);
	}
	else if (bAir && AirTime > 0.08f && SitAlpha < 0.5f)
	{
		Wanted = static_cast<int32>(AirTime < 0.4f && Move->Velocity.Z > 40.0f ? EHoeBodyClip::Jump : EHoeBodyClip::Fall);
	}
	else if (Speed > 25.0f && SitAlpha < 0.5f)
	{
		const bool bJog = Speed > JogFromSpeed;
		const int32 Direction = (FMath::RoundToInt32(FMath::RadiansToDegrees(FMath::Atan2(Velocity.Y, Velocity.X)) / 45.0) + 8) % 8;
		Wanted = static_cast<int32>(bJog ? EHoeBodyClip::JogFirst : EHoeBodyClip::WalkFirst) + Direction;
	}

	if (Weights[Wanted] <= 0.0f)
	{
		Times[Wanted] = Wanted == static_cast<int32>(EHoeBodyClip::Dash) ? 0.12f : 0.0f;
	}
	const bool bFast = Wanted == static_cast<int32>(EHoeBodyClip::Dash) || Wanted == static_cast<int32>(EHoeBodyClip::Jump);
	const float Step = DeltaSeconds * (bFast ? 12.0f : 6.0f);
	float Sum = 0.0f;
	for (int32 Index = 0; Index < BlendCount; ++Index)
	{
		Weights[Index] = FMath::Clamp(Weights[Index] + (Index == Wanted ? Step : -Step), 0.0f, 1.0f);
		Sum += Weights[Index];
		Times[Index] += DeltaSeconds;
	}
	if (Sum <= 0.0f)
	{
		Weights[Wanted] = 1.0f;
	}

	if (bDodging && State != EHoeCombatState::Dodging)
	{
		// Рывок вбок разворачивает тело, рывок назад остаётся лицом к врагу.
		const float Angle = FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(Local.Y), static_cast<float>(Local.X)));
		DashYaw = FMath::Abs(Angle) > 100.0f ? 0.0f : FMath::Clamp(Angle, -80.0f, 80.0f);
	}

	// Фаза шага общая: при смене направления нога не прыгает.
	const bool bJogNow = Speed > JogFromSpeed;
	const UAnimSequence* Stride = Owner ? Owner->GetClip(static_cast<int32>(bJogNow ? EHoeBodyClip::JogFirst : EHoeBodyClip::WalkFirst)) : nullptr;
	if (Stride)
	{
		Phase = FMath::Frac(Phase + DeltaSeconds * (Speed / (bJogNow ? JogClipSpeed : WalkClipSpeed)) / FMath::Max(0.1f, Stride->GetPlayLength()));
	}
}

void FHoeBodyProxy::UpdateHands(const AHoeCharacter& Character, float DeltaSeconds)
{
	const UHoeCombatComponent& Combat = *Character.Combat;
	const EHoeCombatState NewState = Combat.GetState();
	const bool bNewWeapon = Combat.GetWeaponClass() != Weapon;
	Weapon = Combat.GetWeaponClass();
	const bool bRifle = Weapon == EHoeWeaponClass::SteamRifle;
	bShield = Character.Inventory && Character.Inventory->GetShieldInHands() != nullptr;

	if (NewState != State || bNewWeapon)
	{
		const bool bHeavy = Combat.IsHeavyAttack();
		if (bRifle && NewState == EHoeCombatState::Active)
		{
			Kick = 1.0f;
		}
		From = Now;
		StateTime = 0.0f;
		StateLength = FMath::Max(0.06f, Combat.GetStateSeconds());
		switch (NewState)
		{
			case EHoeCombatState::WindUp:
				To = GetHandKey(Weapon, bHeavy ? EHoeKey::HeavyWind : EHoeKey::LightWind);
				break;
			case EHoeCombatState::Active:
				To = GetHandKey(Weapon, bHeavy ? EHoeKey::HeavyHit : EHoeKey::LightHit);
				break;
			case EHoeCombatState::Blocking:
			case EHoeCombatState::Parrying:
				// Блок держит щит, оружие остаётся наготове.
				To = GetHandKey(Weapon, bShield ? EHoeKey::Ready : EHoeKey::Block);
				StateLength = 0.1f;
				if (NewState == EHoeCombatState::Parrying)
				{
					To.Hand += BodyPoint(8, 0, 4);
				}
				break;
			case EHoeCombatState::Recovery:
				To = GetHandKey(Weapon, EHoeKey::Ready);
				break;
			default:
				To = GetHandKey(Weapon, EHoeKey::Ready);
				StateLength = 0.2f;
				break;
		}
		State = NewState;
	}
	StateTime += DeltaSeconds;
	const float T = FMath::Clamp(StateTime / StateLength, 0.0f, 1.0f);
	const float Ease = State == EHoeCombatState::WindUp ? FMath::InterpEaseOut(0.0f, 1.0f, T, 2.0f)
		: State == EHoeCombatState::Active ? T : FMath::InterpEaseInOut(0.0f, 1.0f, T, 2.0f);
	Now = MixHandKeys(From, To, Ease);

	const bool bGuard = State == EHoeCombatState::Blocking || State == EHoeCombatState::Parrying;
	ShieldUp = FMath::FInterpConstantTo(ShieldUp, bGuard ? 1.0f : 0.0f, DeltaSeconds, 9.0f);
	Kick = FMath::FInterpTo(Kick, 0.0f, DeltaSeconds, 9.0f);
	RifleAlpha = FMath::FInterpConstantTo(RifleAlpha, bRifle ? 1.0f : 0.0f, DeltaSeconds, 5.0f);
	AimAlpha = FMath::FInterpConstantTo(AimAlpha, Character.IsRifleAiming() || Kick > 0.2f ? 1.0f : 0.0f, DeltaSeconds, 6.0f);
	const bool bReloading = bRifle && Combat.IsRifleReloading();
	ReloadTime = bReloading ? ReloadTime + DeltaSeconds : 0.0f;
	ReloadAlpha = FMath::FInterpConstantTo(ReloadAlpha, bReloading ? 1.0f : 0.0f, DeltaSeconds, 5.0f);
	Pitch = FMath::FInterpTo(Pitch, FMath::Clamp(FRotator::NormalizeAxis(static_cast<float>(Character.GetBaseAimRotation().Pitch)), -60.0f, 60.0f), DeltaSeconds, 12.0f);
}

// ---------------------------------------------------------------------------
// Рабочий поток: поза
// ---------------------------------------------------------------------------
void FHoeBodyProxy::FindBones(const FBoneContainer& Bones)
{
	if (BonesSerial == Bones.GetSerialNumber() && Part.Num() == Bones.GetCompactPoseNumBones())
	{
		return;
	}
	BonesSerial = Bones.GetSerialNumber();
	bBonesFound = true;
	for (int32 Index = 0; Index < BoneCount; ++Index)
	{
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(HoeBoneNames[Index]);
		Bone[Index] = MeshIndex == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		bBonesFound &= Bone[Index].GetInt() != INDEX_NONE;
	}
	if (!bBonesFound)
	{
		return;
	}
	const int32 Spine1 = Bones.GetPoseBoneIndexForBoneName(TEXT("spine_01"));
	const FCompactPoseBoneIndex UpperRoot = Spine1 == INDEX_NONE ? Bone[Spine2] : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Spine1));
	Part.Init(Legs, Bones.GetCompactPoseNumBones());
	for (int32 Index = 1; Index < Part.Num(); ++Index)
	{
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(Index));
		Part[Index] = Parent.GetInt() == INDEX_NONE ? Legs : Part[Parent.GetInt()];
		if (Index == UpperRoot.GetInt())
		{
			Part[Index] = Upper;
		}
		if (Parent == Bone[HandR])
		{
			Part[Index] |= FingersR;
		}
		if (Parent == Bone[HandL])
		{
			Part[Index] |= FingersL;
		}
	}
	RefSpine = FTransform::Identity;
	for (FCompactPoseBoneIndex Index = Bone[Spine5]; Index.GetInt() != INDEX_NONE; Index = Bones.GetParentBoneIndex(Index))
	{
		RefSpine = RefSpine * Bones.GetRefPoseTransform(Index);
	}
}

FTransform FHoeBodyProxy::InBody(const FCompactPose& Pose, FCompactPoseBoneIndex Index)
{
	FTransform Out = Pose[Index];
	for (Index = Pose.GetParentBoneIndex(Index); Index.GetInt() != INDEX_NONE; Index = Pose.GetParentBoneIndex(Index))
	{
		Out = Out * Pose[Index];
	}
	return Out;
}

void FHoeBodyProxy::SetRotation(FCompactPose& Pose, FCompactPoseBoneIndex Index, const FQuat& Wanted)
{
	const FQuat Parent = InBody(Pose, Pose.GetParentBoneIndex(Index)).GetRotation();
	Pose[Index].SetRotation((Parent.Inverse() * Wanted).GetNormalized());
}

void FHoeBodyProxy::Turn(FCompactPose& Pose, FCompactPoseBoneIndex Index, const FQuat& Delta)
{
	SetRotation(Pose, Index, Delta * InBody(Pose, Index).GetRotation());
}

void FHoeBodyProxy::Aim(FCompactPose& Pose, FCompactPoseBoneIndex Index, FCompactPoseBoneIndex Child, const FVector& Direction, float Alpha)
{
	const FVector Along = InBody(Pose, Child).GetLocation() - InBody(Pose, Index).GetLocation();
	Turn(Pose, Index, FQuat::Slerp(FQuat::Identity, FQuat::FindBetween(Along, Direction), Alpha));
}

void FHoeBodyProxy::ReachFor(FCompactPose& Pose, EHoeBone UpperBone, EHoeBone LowerBone, EHoeBone HandBone, const FTransform& Target, const FVector& Pole, float Alpha) const
{
	if (Alpha <= 0.0f)
	{
		return;
	}
	const FVector Shoulder = InBody(Pose, Bone[UpperBone]).GetLocation();
	const FVector Elbow = InBody(Pose, Bone[LowerBone]).GetLocation();
	const FTransform Wrist = InBody(Pose, Bone[HandBone]);
	const FVector Goal = FMath::Lerp(Wrist.GetLocation(), Target.GetLocation(), static_cast<double>(Alpha));
	const double A = FVector::Dist(Shoulder, Elbow);
	const double B = FVector::Dist(Elbow, Wrist.GetLocation());
	const FVector Line = Goal - Shoulder;
	const FVector Along = Line.GetSafeNormal();
	const double Reach = FMath::Clamp(Line.Size(), FMath::Abs(A - B) + 1.0, (A + B) * 0.995);
	// Локоть: сторона живой позы плавно уходит к заданной.
	const FVector Side = FMath::Lerp((Elbow - Shoulder).GetSafeNormal(), Pole, static_cast<double>(Alpha));
	const FVector Out = (Side - Along * FVector::DotProduct(Side, Along)).GetSafeNormal();
	const double X = (A * A - B * B + Reach * Reach) / (2.0 * Reach);
	const FVector NewElbow = Shoulder + Along * X + Out * FMath::Sqrt(FMath::Max(0.0, A * A - X * X));
	Aim(Pose, Bone[UpperBone], Bone[LowerBone], NewElbow - Shoulder, 1.0f);
	Aim(Pose, Bone[LowerBone], Bone[HandBone], Shoulder + Along * Reach - InBody(Pose, Bone[LowerBone]).GetLocation(), 1.0f);
	SetRotation(Pose, Bone[HandBone], FQuat::Slerp(Wrist.GetRotation(), Target.GetRotation(), Alpha));
}

void FHoeBodyProxy::Sit(FCompactPose& Pose) const
{
	const FQuat Feet[2] = { InBody(Pose, Bone[FootR]).GetRotation(), InBody(Pose, Bone[FootL]).GetRotation() };
	FTransform& Hips = Pose[Bone[Pelvis]];
	Hips.SetLocation(Hips.GetLocation() - FVector(0.0, 0.0, 35.0 * SitAlpha));
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const double Right = Side == 0 ? 1.0 : -1.0;
		// Верхом колени разведены по бокам, за рычагами ноги впереди на подножке.
		const bool bAstride = Saddle == ESaddle::Astride;
		const FVector Thigh = bAstride ? BodyPoint(0.62, 0.55 * Right, -0.55) : BodyPoint(0.97, 0.14 * Right, -0.06);
		const FVector Calf = bAstride ? BodyPoint(-0.12, 0.05 * Right, -1.0) : Saddle == ESaddle::Levers ? BodyPoint(0.55, 0.0, -0.83) : BodyPoint(0.10, 0.0, -1.0);
		const FVector Hand = bAstride ? BodyPoint(36.0, 8.0 * Right, 76.0) : Saddle == ESaddle::Levers ? BodyPoint(37.0, 21.0 * Right, 88.0) : BodyPoint(30.0, 15.0 * Right, 72.0);
		Aim(Pose, Bone[Side == 0 ? ThighR : ThighL], Bone[Side == 0 ? CalfR : CalfL], Thigh, SitAlpha);
		Aim(Pose, Bone[Side == 0 ? CalfR : CalfL], Bone[Side == 0 ? FootR : FootL], Calf, SitAlpha);
		SetRotation(Pose, Bone[Side == 0 ? FootR : FootL], FQuat::Slerp(InBody(Pose, Bone[Side == 0 ? FootR : FootL]).GetRotation(), Feet[Side], SitAlpha));
		// Ладони на коленях: пальцы вперёд, большой палец внутрь.
		const FVector Fingers = BodyPoint(0.9, -0.15 * Right, -0.4).GetSafeNormal();
		const FVector Thumb = BodyPoint(0.0, -Right, 0.1);
		const FQuat Palm = Side == 0
			? FRotationMatrix::MakeFromXZ(-Fingers, Thumb).ToQuat()
			: FRotationMatrix::MakeFromXZ(Fingers, -Thumb).ToQuat();
		ReachFor(Pose, Side == 0 ? UpperArmR : UpperArmL, Side == 0 ? LowerArmR : LowerArmL, Side == 0 ? HandR : HandL,
			FTransform(Palm, Hand), BodyPoint(-0.5, 0.6 * Right, -0.6).GetSafeNormal(), SitAlpha);
	}
}

void FHoeBodyProxy::HoldWeapon(FCompactPose& Pose) const
{
	const float Free = 1.0f - ArmsFree;
	const FTransform Chest = RefSpine.Inverse() * InBody(Pose, Bone[Spine5]);

	// Корпус: замах крутит, прицел наклоняет.
	const float Bend = FMath::Lerp(Pitch * 0.25f, Pitch * 0.9f, RifleAlpha * AimAlpha) + Kick * 5.0f;
	const float TwistNow = Now.Twist * (1.0f - RifleAlpha) * Free;
	const FQuat Delta = FQuat(FVector::UpVector, FMath::DegreesToRadians(TwistNow / 3.0f)) * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Bend * Free / 3.0f));
	for (const EHoeBone Index : { Spine2, Spine3, Spine4 })
	{
		Turn(Pose, Bone[Index], Delta);
	}
	Turn(Pose, Bone[Neck], FQuat(FVector::UpVector, FMath::DegreesToRadians(-TwistNow * 0.8f)) * FQuat(FVector::ForwardVector, FMath::DegreesToRadians((Pitch * 0.75f - Bend) * 0.8f * Free)));

	const float Hold = Now.Weight * (1.0f - RifleAlpha) * Free;
	// Ладонь манекена: те же сокеты HandGrip_R и HandGrip_L, к которым крепится оружие.
	const FTransform GripR(FQuat(0.0, 0.0, UE_DOUBLE_INV_SQRT_2, UE_DOUBLE_INV_SQRT_2), FVector(-7.01, 2.05, 0.0));
	const FTransform GripL(FQuat(-UE_DOUBLE_INV_SQRT_2, -UE_DOUBLE_INV_SQRT_2, 0.0, 0.0), FVector(7.52, -2.53, 0.0));
	if (Hold > 0.0f)
	{
		const FTransform Grip = FTransform(WeaponRotation(Now.Axis, Now.Edge), Now.Hand) * Chest;
		ReachFor(Pose, UpperArmR, LowerArmR, HandR, GripR.Inverse() * Grip, BodyPoint(-0.45, 0.55, -0.7).GetSafeNormal(), Hold);
	}

	if (Now.Left != 0.0f && Hold > 0.0f)
	{
		const FTransform Grip = GripR * InBody(Pose, Bone[HandR]);
		const FVector Axis = Grip.GetRotation().GetAxisZ();
		const FVector Place = Grip.GetLocation() + Axis * Now.Left;
		const FVector Fingers = Place - InBody(Pose, Bone[UpperArmL]).GetLocation();
		const FTransform Left(FRotationMatrix::MakeFromZY(Axis, Fingers).ToQuat(), Place);
		ReachFor(Pose, UpperArmL, LowerArmL, HandL, GripL.Inverse() * Left, BodyPoint(-0.35, -0.6, -0.7).GetSafeNormal(), Hold);
	}
	else if (bShield && Free > 0.0f)
	{
		const FVector Place = FMath::Lerp(BodyPoint(22, -30, 104), BodyPoint(40, -8, 128), static_cast<double>(ShieldUp));
		const FVector Face = FMath::Lerp(BodyPoint(0.75, -0.65, 0.0), BodyPoint(1.0, -0.08, 0.05), static_cast<double>(ShieldUp));
		const FTransform Grip = FTransform(FRotationMatrix::MakeFromZX(FVector::UpVector, Face).ToQuat(), Place) * Chest;
		ReachFor(Pose, UpperArmL, LowerArmL, HandL, GripL.Inverse() * Grip, BodyPoint(-0.3, -0.7, -0.6).GetSafeNormal(), Free * (1.0f - RifleAlpha));
	}
}

bool FHoeBodyProxy::Sample(FPoseContext& Into, EHoeBodyClip Clip, float Time, bool bLoop) const
{
	const UAnimSequence* Sequence = Owner ? Owner->GetClip(static_cast<int32>(Clip)) : nullptr;
	if (!Sequence)
	{
		return false;
	}
	const float Length = Sequence->GetPlayLength();
	FAnimationPoseData Data(Into);
	Sequence->GetAnimationPose(Data, FAnimExtractContext(bLoop ? FMath::Fmod(Time, Length) : FMath::Clamp(Time, 0.0f, Length), true));
	return true;
}

bool FHoeBodyProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	FindBones(Bones);
	if (!bBonesFound)
	{
		return true;
	}

	FPoseContext Layer(Output);
	float Total = 0.0f;
	for (int32 Index = 0; Index < BlendCount; ++Index)
	{
		if (Weights[Index] <= 0.0f)
		{
			continue;
		}
		const EHoeBodyClip Clip = static_cast<EHoeBodyClip>(Index);
		const bool bStep = Clip >= EHoeBodyClip::WalkFirst && Clip < EHoeBodyClip::Jump;
		const UAnimSequence* Sequence = Owner ? Owner->GetClip(Index) : nullptr;
		const float Time = bStep && Sequence ? Phase * Sequence->GetPlayLength() : Clip == EHoeBodyClip::Idle ? IdleTime : Times[Index];
		Layer.ResetToRefPose();
		if (!Sample(Layer, Clip, Time, Clip == EHoeBodyClip::Idle || Clip == EHoeBodyClip::Fall))
		{
			continue;
		}
		Total += Weights[Index];
		const float Alpha = Weights[Index] / Total;
		for (const FCompactPoseBoneIndex BoneIndex : Output.Pose.ForEachBoneIndex())
		{
			if (Alpha >= 1.0f)
			{
				Output.Pose[BoneIndex] = Layer.Pose[BoneIndex];
			}
			else
			{
				Output.Pose[BoneIndex].BlendWith(Layer.Pose[BoneIndex], Alpha);
			}
		}
	}
	const float Dash = Weights[static_cast<int32>(EHoeBodyClip::Dash)];
	if (Dash > 0.0f && !FMath::IsNearlyZero(DashYaw))
	{
		Turn(Output.Pose, Bone[Pelvis], FQuat(FVector::UpVector, FMath::DegreesToRadians(DashYaw * Dash)));
	}

	const float Alive = 1.0f - Weights[static_cast<int32>(EHoeBodyClip::Death)];
	const bool bHolds = Weapon != EHoeWeaponClass::Unarmed;
	const auto Lay = [&Output, &Layer, this](uint8 Mask, float Alpha)
	{
		for (const FCompactPoseBoneIndex BoneIndex : Output.Pose.ForEachBoneIndex())
		{
			if (Part[BoneIndex.GetInt()] & Mask)
			{
				Output.Pose[BoneIndex].BlendWith(Layer.Pose[BoneIndex], Alpha);
			}
		}
	};
	// Пальцы сомкнуты на рукояти: берутся из стойки с винтовкой.
	Layer.ResetToRefPose();
	if (bHolds && Alive > 0.0f && Sample(Layer, EHoeBodyClip::RifleAim, 0.0f, true))
	{
		Lay(FingersR | (Now.Left != 0.0f || bShield ? FingersL : 0), Alive * (1.0f - ArmsFree));
	}
	const float Rifle = RifleAlpha * Alive * (1.0f - ArmsFree);
	if (Rifle > 0.0f)
	{
		Layer.ResetToRefPose();
		if (Sample(Layer, EHoeBodyClip::RifleLow, 0.0f, true))
		{
			Lay(Upper, Rifle);
		}
		Layer.ResetToRefPose();
		if (AimAlpha > 0.0f && Sample(Layer, EHoeBodyClip::RifleAim, IdleTime, true))
		{
			Lay(Upper, Rifle * AimAlpha);
		}
		Layer.ResetToRefPose();
		// Клип вдвое короче настоящей перезарядки: растянут.
		if (ReloadAlpha > 0.0f && Sample(Layer, EHoeBodyClip::RifleReload, ReloadTime * 0.5f, false))
		{
			Lay(Upper, Rifle * ReloadAlpha);
		}
	}
	if (Alive > 0.0f)
	{
		HoldWeapon(Output.Pose);
		if (HookAlpha > 0.0f)
		{
			// Левая рука тянется за тросом.
			const FVector Shoulder = InBody(Output.Pose, Bone[UpperArmL]).GetLocation();
			const FTransform Hand(InBody(Output.Pose, Bone[HandL]).GetRotation(), Shoulder + HookDir * 52.0);
			ReachFor(Output.Pose, UpperArmL, LowerArmL, HandL, Hand, BodyPoint(-0.2, -0.8, -0.5).GetSafeNormal(), HookAlpha);
		}
		if (SitAlpha > 0.0f)
		{
			Sit(Output.Pose);
		}
	}

	if (HitTime < 0.7f && Alive >= 1.0f)
	{
		FPoseContext Additive(Output, true);
		Additive.ResetToAdditiveIdentity();
		if (Sample(Additive, EHoeBodyClip::Hit, HitTime, false))
		{
			for (const FCompactPoseBoneIndex BoneIndex : Output.Pose.ForEachBoneIndex())
			{
				FTransform::BlendFromIdentityAndAccumulate(Output.Pose[BoneIndex], Additive.Pose[BoneIndex], ScalarRegister(0.8f));
			}
		}
	}
	Output.Pose.NormalizeRotations();
	return true;
}

// ---------------------------------------------------------------------------
void UHoeBodyAnim::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	if (Clips.Num() > 0)
	{
		return;
	}
	const FString Root = TEXT("/Game/Characters/Mannequins/Anims/");
	TArray<FString> Paths;
	Paths.Add(TEXT("Unarmed/MM_Idle"));
	const TCHAR* const Directions[] = { TEXT("Fwd"), TEXT("Fwd_Right"), TEXT("Right"), TEXT("Bwd_Right"), TEXT("Bwd"), TEXT("Bwd_Left"), TEXT("Left"), TEXT("Fwd_Left") };
	for (const TCHAR* Gait : { TEXT("Walk"), TEXT("Jog") })
	{
		for (const TCHAR* Direction : Directions)
		{
			Paths.Add(FString::Printf(TEXT("Unarmed/%s/MF_Unarmed_%s_%s"), Gait, Gait, Direction));
		}
	}
	Paths.Append({ TEXT("Unarmed/Jump/MM_Jump"), TEXT("Unarmed/Jump/MM_Fall_Loop"), TEXT("Unarmed/Jump/MM_Dash"), TEXT("Death/MM_Death_Front_01"),
		TEXT("Rifle/MF_Rifle_Idle_ADS"), TEXT("Rifle/Jog/MF_Rifle_Jog_Fwd"), TEXT("Rifle/MM_Rifle_Reload"), TEXT("Rifle/HitReact/MM_HitReact_Front_Lgt_01") });
	check(Paths.Num() == static_cast<int32>(EHoeBodyClip::Count));
	for (const FString& Path : Paths)
	{
		const FString Name = FPaths::GetCleanFilename(Path);
		Clips.Add(LoadObject<UAnimSequence>(nullptr, *(Root + Path + TEXT(".") + Name)));
	}
}

FAnimInstanceProxy* UHoeBodyAnim::CreateAnimInstanceProxy()
{
	return new FHoeBodyProxy(this);
}
