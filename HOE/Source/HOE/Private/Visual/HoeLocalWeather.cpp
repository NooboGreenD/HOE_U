// Client presentation only. The resonance director and server clock stay authoritative.
#include "Visual/HoeLocalWeather.h"
#include "World/HoeWorldClock.h"
#include "World/HoeDistrictMap.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/RotatingMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace HoeLocalWeather
{
	FState& Get(UWorld* World)
	{
		// PIE can have several clients, or a new world at the same address.
		static TMap<TWeakObjectPtr<UWorld>, FState> Views;
		if (FState* View = Views.Find(World))
		{
			return *View;
		}
		for (auto It = Views.CreateIterator(); It; ++It)
		{
			if (!It.Key().IsValid()) It.RemoveCurrent();
		}
		return Views.Add(World);
	}

	static EMode Forecast(double Days)
	{
		// Six fronts per world day. Rejoining a server does not reroll the weather.
		const int32 Slot = FMath::FloorToInt(Days * 6.0);
		FRandomStream Stream(Slot ^ 0x670912);
		const float N = Stream.FRand();
		const bool bDawn = Slot % 6 == 1;
		if (N < (bDawn ? .36f : .07f)) return EMode::Mist;
		if (N > .79f) return EMode::Rain;
		return N > .51f ? EMode::Cloud : EMode::Sun;
	}

	static float Lowland(const FVector& Eye)
	{
		// Distance to the mapped thalwegs. A marine cliff can be low but dry.
		struct FReach { int16 X, Y, EndX, EndY; };
		static constexpr FReach Reaches[] = {
#include "Visual/HoeVioletRivers.inl"
		};
		const FVector2D Place = FVector2D(Eye) * .01;
		double Square = 680. * 680.;
		for (const FReach& Reach : Reaches)
		{
			const FVector2D A(Reach.X, Reach.Y);
			const FVector2D AB = FVector2D(Reach.EndX, Reach.EndY) - A;
			const double T = FMath::Clamp(((Place - A) | AB) / FMath::Max(AB.SizeSquared(), 1.), 0., 1.);
			Square = FMath::Min(Square, (Place - A - T * AB).SizeSquared());
		}
		const float Floor = 1.f - FMath::SmoothStep(-1800.f, 5500.f, static_cast<float>(Eye.Z));
		return (1.f - FMath::SmoothStep(32.f, 680.f, float(FMath::Sqrt(Square)))) * (.41f + .59f * Floor);
	}

	static void CheckMills(FState& S, UWorld* World, const FVector& Eye)
	{
		if (FVector2D::DistSquared(FVector2D(Eye), FVector2D(-481250.,825300.)) > FMath::Square(133000.)) return;
		S.Drives.RemoveAll([](const TWeakObjectPtr<AActor>& Drive){return !Drive.IsValid();});
		if (S.Drives.Num() >= 4) return;
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			const bool bWheel = It->ActorHasTag(TEXT("W06.Wheel"));
			if (!bWheel && !It->ActorHasTag(TEXT("W06.Millstone"))) continue;
			S.Drives.AddUnique(*It);
			if (It->FindComponentByClass<URotatingMovementComponent>()) continue;
			URotatingMovementComponent* Drive = NewObject<URotatingMovementComponent>(*It, NAME_None, RF_Transient);
			// Overshot wheel, bevel drive to the horizontal runner.
			Drive->RotationRate = bWheel ? FRotator(-23.,0.,0.) : FRotator(0.,92.,0.);
			Drive->bRotationInLocalSpace = true;
			Drive->SetUpdatedComponent(It->GetRootComponent());
			Drive->RegisterComponent();
		}
	}

	static void Probe(FState& S, APlayerController* PC, const FVector& Eye)
	{
		UWorld* World = PC->GetWorld();
		const AHoeDistrictMap* Sheet = AHoeDistrictMap::Find(World, Eye);
		const int32 Index = Sheet ? Sheet->FindDistrict(Eye) : INDEX_NONE;
		S.bViolet = Sheet && Sheet->Districts.IsValidIndex(Index)
			&& Sheet->Districts[Index].Province == TEXT("Лиловая Прибрежь");
		S.Valley = S.bViolet ? Lowland(Eye) : 0.f;

		FCollisionQueryParams Params(SCENE_QUERY_STAT(HoeOpenSky), false, PC->GetPawn());
		FVector From = Eye;
		if (const APawn* Body = PC->GetPawn())
		{
			if (FVector::DistSquared(Body->GetActorLocation(), Eye) < 1600.*1600.)
				From = Body->GetActorLocation() + FVector(0.,0.,55.);
		}
		S.bRoof = World->LineTraceTestByChannel(From, From + FVector(0,0,3200), ECC_Visibility, Params);
		FHitResult Hit;
		S.bGround = !S.bRoof && World->LineTraceSingleByChannel(Hit, From, From - FVector(0,0,3200), ECC_Visibility, Params);
		if (S.bGround) S.Ground = Hit.ImpactPoint;
	}

	static void Particles(AActor* Owner, TWeakObjectPtr<UStaticMeshComponent>& Ref, const TCHAR* Key,
		const FVector& Eye, float Amount)
	{
		UStaticMeshComponent* Field = Ref.Get();
		if (Amount <= .005f)
		{
			if (Field) Field->SetVisibility(false);
			return;
		}
		if (!Field)
		{
			const FString Path = FString::Printf(TEXT("/Game/HOE/World/West/Violet/Air/SM_W06_%s.SM_W06_%s"), Key, Key);
			UStaticMesh* Asset = LoadObject<UStaticMesh>(nullptr, *Path);
			if (!Asset) return;
			Field = NewObject<UStaticMeshComponent>(Owner, NAME_None, RF_Transient);
			Field->SetMobility(EComponentMobility::Movable);
			Field->SetStaticMesh(Asset);
			Field->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Field->SetGenerateOverlapEvents(false);
			Field->SetCanEverAffectNavigation(false);
			Field->SetCastShadow(false);
			Field->SetReceivesDecals(false);
			Field->SetVisibleInRayTracing(false);
			Field->SetBoundsScale(4.f);
			Field->SetWorldLocation(Eye.GridSnap(3200.));
			Field->CreateDynamicMaterialInstance(0);
			Field->RegisterComponent();
			Ref = Field;
		}
		Field->SetWorldLocation(Eye.GridSnap(3200.));
		Field->SetVisibility(true);
		if (auto* Mat = Cast<UMaterialInstanceDynamic>(Field->GetMaterial(0)))
			Mat->SetScalarParameterValue(TEXT("Amount"), Amount);
	}

	static void GroundFilm(AActor* Owner, FState& S)
	{
		UDecalComponent* Film = S.Soil.Get();
		if (!S.bGround || S.Wet < .015f)
		{
			if (Film) Film->SetVisibility(false);
			return;
		}
		if (!Film)
		{
			UMaterialInterface* Asset = LoadObject<UMaterialInterface>(nullptr,
				TEXT("/Game/HOE/World/West/Violet/Air/M_W06_RainSoil.M_W06_RainSoil"));
			if (!Asset) return;
			Film = NewObject<UDecalComponent>(Owner, NAME_None, RF_Transient);
			Film->SetMobility(EComponentMobility::Movable);
			Film->DecalSize = FVector(400.,4200.,4200.);
			Film->SetWorldRotation(FRotator(-90.,0.,0.));
			Film->SetSortOrder(18);
			Film->SetDecalMaterial(Asset);
			Film->CreateDynamicMaterialInstance();
			Film->RegisterComponent();
			S.Soil = Film;
		}
		Film->SetVisibility(true);
		Film->SetWorldLocation(S.Ground);
		if (auto* Mat = Cast<UMaterialInstanceDynamic>(Film->GetDecalMaterial()))
		{
			Mat->SetScalarParameterValue(TEXT("GroundZ"), S.Ground.Z);
			Mat->SetScalarParameterValue(TEXT("Amount"), S.Wet);
		}
	}

	void Advance(AActor* Owner, APlayerController* PC, float Dt, float Fringe)
	{
		UWorld* World = Owner->GetWorld();
		if (!World->GetMapName().EndsWith(TEXT("Province_West"))) return;
		const AHoeWorldClock* Clock = AHoeWorldClock::Find(World);
		if (!Clock) return;
		FState& S = Get(World);
		const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
		S.ProbeIn -= Dt;
		S.MillCheckIn -= Dt;
		if (S.ProbeIn <= 0.f)
		{
			S.ProbeIn = .36f;
			Probe(S, PC, Eye);
		}
		if (S.MillCheckIn <= 0.f)
		{
			S.MillCheckIn = 3.5f;
			CheckMills(S, World, Eye);
		}
		S.Active = S.Mode == EMode::Auto ? Forecast(Clock->GetWorldDays()) : S.Mode;
		const bool bRain = S.Active == EMode::Rain;
		const bool bMist = S.Active == EMode::Mist;
		const float Change = 1.f - FMath::Exp(-Dt / (S.Mode == EMode::Auto ? 12.f : 1.15f));
		const float Breeze = 1.f - FMath::Exp(-Dt / 1.5f);
		const float Night = (Clock->GetHour() < 6. || Clock->GetHour() >= 20.) ? 1.f : 0.f;
		const float Haze = S.bViolet ? .0022f + S.Valley * (.005f + Night * .004f * FMath::Clamp(Fringe,0.f,1.f)) : 0.f;
		S.Spore = FMath::Lerp(S.Spore, S.bViolet ? .18f + .80f * S.Valley : 0.f, Breeze);
		S.Rain = FMath::Lerp(S.Rain, bRain ? 1.f : 0.f, Change);
		S.Cover = FMath::Lerp(S.Cover, bRain ? .91f : bMist ? .72f : S.Active == EMode::Cloud ? .51f : 0.f, Change);
		S.SunGain = 1.18f - .99f*S.Cover;
		S.Fog = FMath::Lerp(S.Fog, Haze + (bMist ? .042f : bRain ? .009f : 0.f), FMath::Max(Change,.4f*Breeze));
		S.Wet = FMath::Clamp(S.Wet + Dt*(S.Rain*.077f - (1.f-S.Rain)*(.004f+.009f*(1.f-S.Cover)*(1.f-Night))),0.f,1.f);
		Particles(Owner,S.Motes,TEXT("SporeCloud"),Eye,S.bRoof ? 0.f : S.Spore*(1.f-.7f*S.Rain));
		Particles(Owner,S.Drops,TEXT("RainVeil"),Eye,S.bRoof ? 0.f : S.Rain);
		GroundFilm(Owner,S);
	}

#if !UE_BUILD_SHIPPING && !UE_BUILD_TEST
	FString FState::Label() const
	{
		static const TCHAR* const Names[] = {TEXT("Авто"),TEXT("Ясно"),TEXT("Облачно"),TEXT("Дождь"),TEXT("Туман")};
		return Mode == EMode::Auto ? FString::Printf(TEXT("Авто · %s"),Names[int(Active)]) : FString(Names[int(Mode)]);
	}

	void FState::Input(APlayerController* PC, AHoeWorldClock* Clock)
	{
		const bool Shift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
		const bool Ctrl = PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::RightControl);
		const bool CanSetTime = Clock && Clock->HasAuthority();
		if (PC->WasInputKeyJustPressed(EKeys::F7))
		{
			if (bPanel && Shift)
			{
				if (CanSetTime)
				{
					SpeedIndex = (SpeedIndex + 1) % UE_ARRAY_COUNT(Rates);
					Clock->SetSpeed(Rates[SpeedIndex]);
				}
			}
			else bPanel = !bPanel;
		}
		if (!bPanel || !PC->WasInputKeyJustPressed(EKeys::F6)) return;
		if (Shift || Ctrl)
		{
			if (CanSetTime)
			{
				const double Hour = FMath::Fmod(Clock->GetHour() + (Shift ? 26. : 22.),24.);
				Clock->SetWorldDays(FMath::FloorToDouble(Clock->GetWorldDays()) + Hour / 24.);
			}
			return;
		}
		Mode = static_cast<EMode>((int(Mode)+1) % int(EMode::Count));
	}

	static FAutoConsoleCommandWithWorldAndArgs SkyCommand(TEXT("hoe.Sky"),
		TEXT("Local development preview: auto, sun, cloud, rain, mist, panel, status"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (!World || !World->IsGameWorld() || !World->GetMapName().EndsWith(TEXT("Province_West"))) return;
			FState& S = Get(World);
			static const TCHAR* const Tokens[] = {TEXT("auto"),TEXT("sun"),TEXT("cloud"),TEXT("rain"),TEXT("mist")};
			if (Args.Num())
			{
				for (int32 I=0; I<UE_ARRAY_COUNT(Tokens); ++I)
					if (Args[0] == Tokens[I]) S.Mode = static_cast<EMode>(I);
				if (Args[0] == TEXT("panel")) S.bPanel = !S.bPanel;
			}
			UE_LOG(LogTemp,Display,TEXT("SkyPreview %s W06=%d valley=%.3f spores=%.3f fog=%.4f rain=%.3f wet=%.3f roof=%d soil=%d panel=%d"),
				*S.Label(),S.bViolet,S.Valley,S.Spore,S.Fog,S.Rain,S.Wet,S.bRoof,S.bGround,S.bPanel);
		}));
#endif
}
