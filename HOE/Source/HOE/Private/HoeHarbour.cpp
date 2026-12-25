#include "HoeHarbour.h"
#include "Engine/StaticMeshActor.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Camera/CameraTypes.h"
#include "InputKeyEventArgs.h"
#include "World/HoeSeaVolume.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "Engine/Level.h"
#include "TimerManager.h"
#include "Components/CapsuleComponent.h"
#include "Security/HoeAntiCheatSubsystem.h"

AHoeHarbour::AHoeHarbour()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup=TG_PostPhysics;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Basin")));
}

void AHoeHarbour::BeginPlay()
{
    Super::BeginPlay();
    if (GetNetMode()!=NM_Standalone) return;
    for (TActorIterator<AHoeSeaVolume> It(GetWorld());It;++It) { Sea=*It; break; }
    // Collect before registration, which may spawn persistent hulls.
    TArray<AStaticMeshActor*> Found;
    for (TActorIterator<AStaticMeshActor> It(GetWorld());It;++It) Found.Add(*It);
    for (auto* Boat:Found) RegisterSkiff(Boat);
    FWorldDelegates::LevelAddedToWorld.AddUObject(this,&AHoeHarbour::LevelLoaded);
    SpawnHandle=GetWorld()->AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this,&AHoeHarbour::ActorSpawned));
}

void AHoeHarbour::LevelLoaded(ULevel* Level,UWorld* World)
{
    if (!Level || World!=GetWorld() || Level==World->PersistentLevel) return;
    for (AActor* A:Level->Actors) RegisterSkiff(Cast<AStaticMeshActor>(A));
}

void AHoeHarbour::ActorSpawned(AActor* Actor)
{
    if (auto* Water=Cast<AHoeSeaVolume>(Actor)) Sea=Water;
    if (auto* Boat=Cast<AStaticMeshActor>(Actor))
    {
        // A runtime spawner may assign its mesh just after SpawnActor.
        GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,
            [this,Weak=TWeakObjectPtr<AStaticMeshActor>(Boat)](){RegisterSkiff(Weak.Get());}));
    }
}

void AHoeHarbour::RegisterSkiff(AStaticMeshActor* Boat)
{
    if (!IsValid(Boat) || Boat->GetWorld()!=GetWorld() || Skiffs.Contains(Boat)) return;
    auto* C=Boat->GetStaticMeshComponent();
    UStaticMesh* Mesh=C?C->GetStaticMesh():nullptr;
    if (!Mesh || (!Boat->ActorHasTag(TEXT("HoeSkiff")) && !Mesh->GetName().StartsWith(TEXT("SM_W06_SteamSkiff")))) return;
    // A placed hull must survive unloading the cell where it was launched.
    if (Boat->GetLevel()!=GetWorld()->PersistentLevel)
    {
        const FString Id=Boat->GetPathName();
        auto& Saved=StreamedBoats.FindOrAdd(Id);
        if (!Saved.IsValid())
        {
            FActorSpawnParameters Params;
            Params.OverrideLevel=GetWorld()->PersistentLevel;
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* Copy=GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Boat->GetActorTransform(),Params);
            if (!Copy) return;
            auto* Body=Copy->GetStaticMeshComponent();
            Body->SetMobility(EComponentMobility::Movable);
            Body->SetStaticMesh(Mesh);
            for (int32 I=0;I<C->GetNumMaterials();++I) Body->SetMaterial(I,C->GetMaterial(I));
            Copy->Tags.AddUnique(TEXT("HoeSkiff"));
            Saved=Copy;
            RegisterSkiff(Copy);
        }
        Boat->SetActorHiddenInGame(true);
        Boat->SetActorEnableCollision(false);
        return;
    }
    C->SetMobility(EComponentMobility::Movable);
    C->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Boat->SetActorEnableCollision(true);
    Skiffs.Add(Boat);
    FreightKg.SetNumZeroed(Skiffs.Num());
}

void AHoeHarbour::Board(ACharacter* Player, int32 Index)
{
    auto* PC = Cast<APlayerController>(Player->GetController());
    if (!PC || Active!=INDEX_NONE || !Skiffs.IsValidIndex(Index) || !IsValid(Skiffs[Index])) return;
    Rider=Player;
    Helm=PC;
    Departure=Player->GetActorLocation();
    Active=Index;
    Waterline=Sea.IsValid()?Sea->SurfaceZ():Skiffs[Index]->GetActorLocation().Z;
    Speed=0;
    Player->DisableInput(PC);
    Player->GetCharacterMovement()->StopMovementImmediately();
    Player->GetCharacterMovement()->DisableMovement();
    Player->SetActorEnableCollision(false);
    Player->AttachToActor(Skiffs[Index],FAttachmentTransformRules::SnapToTargetNotIncludingScale);
    if (Player->GetAttachParentActor()!=Skiffs[Index]) { Leave(Departure); return; }
    Player->SetActorRelativeLocation(FVector(-64,0,96));
    UHoeAntiCheatSubsystem::NotifyLegalTeleport(Player,TEXT("W06 skiff embark"));
    PC->SetViewTarget(this);
}

void AHoeHarbour::Leave(const FVector& Point)
{
    if (Rider.IsValid())
    {
        Rider->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
        Rider->SetActorLocation(Point,false,nullptr,ETeleportType::TeleportPhysics);
        Rider->SetActorEnableCollision(true);
        Rider->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        UHoeAntiCheatSubsystem::NotifyLegalTeleport(Rider.Get(),TEXT("W06 skiff landing"));
        if (Helm.IsValid())
        {
            Rider->EnableInput(Helm.Get());
            Helm->SetViewTarget(Rider.Get());
        }
    }
    Active=INDEX_NONE;
    Rider.Reset();
    Helm.Reset();
}

void AHoeHarbour::EndPlay(const EEndPlayReason::Type Reason)
{
    FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
    if (SpawnHandle.IsValid()) GetWorld()->RemoveOnActorSpawnedHandler(SpawnHandle);
    if (Active!=INDEX_NONE) Leave(Departure);
    Super::EndPlay(Reason);
}

void AHoeHarbour::CalcCamera(float Dt,FMinimalViewInfo& View)
{
    if (!Skiffs.IsValidIndex(Active) || !IsValid(Skiffs[Active])) return Super::CalcCamera(Dt,View);
    const auto* Hull=Skiffs[Active].Get();
    View.Location=Hull->GetActorLocation()-Hull->GetActorForwardVector()*970+FVector(0,0,720);
    View.Rotation=FRotator(-29,Hull->GetActorRotation().Yaw,0);
    View.FOV=82;
}

bool AHoeHarbour::Clear(const FVector& Start,const FVector& Point,const FRotator& Yaw,double TurnPadding) const
{
    const auto* Hull=Skiffs[Active].Get();
    const FVector Scale=Hull->GetActorScale3D().GetAbs();
    const double L=317.*Scale.X+TurnPadding, B=108.*Scale.Y+TurnPadding;
    const FVector Forward=Yaw.Vector();
    if (Sea.IsValid() && !Sea->FitsHull((Start+Point)*.5,Forward,L+FVector::Dist2D(Start,Point)*.5,B)) return false;
    // Legacy moored props can have no query collision at all.
    for (const auto& Ship:Ships)
    {
        if (!IsValid(Ship)) continue;
        const auto* Component=Ship->GetStaticMeshComponent();
        if (Component->IsQueryCollisionEnabled() && Component->GetCollisionResponseToChannel(ECC_Visibility)==ECR_Block) continue;
        const auto Bounds=Component->CalcBounds(FTransform::Identity);
        const auto& T=Ship->GetActorTransform();
        const FVector Local=T.InverseTransformPosition(Point)-Bounds.Origin;
        const FVector Right=FVector::CrossProduct(FVector::UpVector,Forward);
        const FVector Extent=Bounds.BoxExtent+T.InverseTransformVector(Forward).GetAbs()*L+T.InverseTransformVector(Right).GetAbs()*B;
        if (FMath::Abs(Local.X)<Extent.X && FMath::Abs(Local.Y)<Extent.Y) return false;
    }
    FCollisionQueryParams Query(SCENE_QUERY_STAT(SkiffCourse),true,Hull);
    if (Rider.IsValid()) Query.AddIgnoredActor(Rider.Get());
    // Sweep from keel through the stack, including the arc swept by the ends in turns.
    const FVector Offset(0,0,66*Scale.Z);
    const FCollisionShape Shape=FCollisionShape::MakeBox(FVector(L,B,113*Scale.Z));
    FHitResult Hit;
    if (GetWorld()->SweepSingleByChannel(Hit,Start+Offset,Point+Offset,Yaw.Quaternion(),ECC_Visibility,Shape,Query))
    {
        return false;
    }
    return true;
}

bool AHoeHarbour::SwimExit(FVector& Point) const
{
    if (!Rider.IsValid()) return false;
    const auto* Hull=Skiffs[Active].Get();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(SkiffExit),true,Hull);
    Query.AddIgnoredActor(Rider.Get());
    const FCollisionShape Capsule=Rider->GetCapsuleComponent()->GetCollisionShape();
    FVector Start=Hull->GetActorLocation();
    Start.Z=Waterline-32.;
    for (double Sign : {1.,-1.})
    {
        Point=Start+Hull->GetActorRightVector()*(Sign*(110.*FMath::Abs(Hull->GetActorScale3D().Y)+100.));
        if ((!Sea.IsValid() || Sea->ContainsWater(Point)) && !GetWorld()->SweepTestByChannel(Start,Point,FQuat::Identity,ECC_Pawn,Capsule,Query)) return true;
    }
    return false;
}

void AHoeHarbour::Sail(float Dt,float Power,float Rudder)
{
    auto* Hull=Skiffs[Active].Get();
    const float Load=FreightKg.IsValidIndex(Active)?FMath::Clamp(FreightKg[Active]/600.f,0.f,1.f):0.f;
    for (float Left=FMath::Min(Dt,.4f);Left>0.f;)
    {
        const float Step=FMath::Min(Left,.04f);
        Left-=Step;
        Speed=FMath::FInterpConstantTo(Speed,Power*(Power<0?300:690)*(1-.25f*Load),Step,260-90*Load);
        const double Turn=Rudder*Step*(68-25*Load);
        const FRotator Yaw(0,Hull->GetActorRotation().Yaw+Turn,0);
        const FVector Start=Hull->GetActorLocation();
        FVector Next=Start+Yaw.Vector()*Speed*Step;
        Next.Z=Waterline-14*Load+3*FMath::Sin(GetWorld()->GetTimeSeconds()*1.8);
        const double Padding=FMath::DegreesToRadians(FMath::Abs(Turn))*340.*Hull->GetActorScale3D().GetAbsMax();
        if (!Clear(Start,Next,Yaw,Padding))
        {
            // End at contact rather than a full simulation step away. Never
            // rotate into an obstruction when a combined move is rejected.
            if (FVector::DistSquared2D(Start,Next)>1.)
            {
                double Low=0.,High=1.;
                for (int32 I=0;I<8;++I)
                {
                    const double T=(Low+High)*.5;
                    const FRotator Partial(0,Hull->GetActorRotation().Yaw+T*Turn,0);
                    if (Clear(Start,FMath::Lerp(Start,Next,T),Partial,Padding*T)) Low=T;
                    else High=T;
                }
                if (Low>0.)
                    Hull->SetActorLocationAndRotation(FMath::Lerp(Start,Next,Low),FRotator(0,Hull->GetActorRotation().Yaw+Low*Turn,0));
            }
            Speed=0;
            return;
        }
        Hull->SetActorLocationAndRotation(Next,Yaw);
    }
}

void AHoeHarbour::Tick(float Dt)
{
    Super::Tick(Dt);
    APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if (Active!=INDEX_NONE && (!Rider.IsValid() || !IsValid(Skiffs[Active]) || !PC || PC!=Helm.Get() || PC->GetPawn()!=Rider.Get()))
    {
        Leave(Departure);
        return;
    }
    ACharacter* Player=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
    if (!Player || !PC->IsLocalController() || GetNetMode()!=NM_Standalone) return;
    const bool Use=PC->WasInputKeyJustPressed(EKeys::I) || PC->WasInputKeyJustPressed(EKeys::E);
    const auto Hint=[](const FString& S){if (GEngine) GEngine->AddOnScreenDebugMessage(60061,.45f,FColor(252,214,129),S);};
    if (Active==INDEX_NONE)
    {
        const FVector Here=Player->GetActorLocation();
        auto* Movement=Player->GetCharacterMovement();
        const bool Swimming=Movement->IsSwimming();
        for (int32 I=0;I<Skiffs.Num();++I)
        {
            if (!IsValid(Skiffs[I])) continue;
            const FVector Hull=Skiffs[I]->GetActorLocation();
            const FVector Local=Skiffs[I]->GetActorTransform().InverseTransformPosition(Here);
            const bool Alongside=FMath::Abs(Local.X)<475 && FMath::Abs(Local.Y)<545 && FMath::Abs(Local.Z)<380;
            bool OnPier=false;
            for (const FVector& Landing: Landings)
                if (FVector::Dist(Here,Landing)<1080 && FVector::Dist2D(Hull,Landing)<1450) OnPier=true;
            if (Alongside || OnPier)
            {
                Hint(TEXT("E / I  •  Сесть в лодку"));
                if (Use) Board(Player,I);
                return;
            }
        }
        if (Swimming)
        {
            for (const FVector& Landing: Landings)
            {
                if (FVector::Dist(Here,Landing)>1330) continue;
                Hint(TEXT("E / I  •  Подняться на причал"));
                if (Use)
                {
                    Movement->StopMovementImmediately();
                    if (Player->TeleportTo(Landing,Player->GetActorRotation()))
                        UHoeAntiCheatSubsystem::NotifyLegalTeleport(Player,TEXT("W06 pier ladder"));
                }
                return;
            }
        }
        return;
    }
    auto Axis=[PC](FKey A,FKey B){return float(PC->IsInputKeyDown(A))-float(PC->IsInputKeyDown(B));};
    Sail(Dt,Axis(EKeys::W,EKeys::S),Axis(EKeys::D,EKeys::A));
    for (const auto& Landing: Landings)
    {
        if (FVector::Dist2D(Skiffs[Active]->GetActorLocation(),Landing)>1450 || FMath::Abs(Speed)>60) continue;
        Hint(TEXT("E / I  •  Выйти на причал     W/S  •  Ход     A/D  •  Руль"));
        if (Use) Leave(Landing);
        return;
    }
    if (FMath::Abs(Speed)<30)
    {
        // A walkable quay or low bank needs no authored landing marker.
        const auto* Boat=Skiffs[Active].Get();
        const FVector Origin=Boat->GetActorLocation();
        const FVector Size=Boat->GetActorScale3D().GetAbs();
        const FVector Side=Boat->GetActorRightVector()*(110.*Size.Y+147.);
        const FVector End=Boat->GetActorForwardVector()*(318.*Size.X+184.);
        FCollisionQueryParams Query(SCENE_QUERY_STAT(SkiffLanding),true,Boat);
        Query.AddIgnoredActor(Player);
        const auto Shape=Player->GetCapsuleComponent()->GetCollisionShape();
        for (const FVector& Offset : {Side,-Side,-End,End})
        {
            const FVector Target=Origin+Offset;
            FHitResult Ground;
            if (!GetWorld()->LineTraceSingleByChannel(Ground,Target+FVector(0,0,355),Target,ECC_Pawn,Query)
                || Ground.ImpactPoint.Z<Waterline+5 || Ground.ImpactNormal.Z<.8 || !Ground.GetComponent()
                || Ground.GetComponent()->Mobility==EComponentMobility::Movable) continue;
            const FVector Foot=Ground.ImpactPoint+FVector(0,0,Shape.GetCapsuleHalfHeight()+4.);
            if (GetWorld()->SweepTestByChannel(FVector(Origin.X,Origin.Y,Foot.Z),Foot,FQuat::Identity,ECC_Pawn,Shape,Query)) continue;
            Hint(TEXT("E / I  •  Сойти на берег     W/S  •  Ход     A/D  •  Руль"));
            if (Use) Leave(Foot);
            return;
        }
        FVector Exit;
        if (SwimExit(Exit))
        {
            Hint(TEXT("E / I  •  Спуститься в воду     W/S  •  Ход     A/D  •  Руль"));
            if (Use)
            {
                Leave(Exit);
                Player->GetCharacterMovement()->SetMovementMode(Sea.IsValid()?MOVE_Swimming:MOVE_Falling);
            }
            return;
        }
    }
    Hint(TEXT("W/S  •  Ход     A/D  •  Руль     Для высадки остановитесь"));
}

#if WITH_EDITOR
float AHoeHarbour::TestSkiffRun(int32 Index,float Seconds,float Power,float Rudder)
{
    if (GetWorld()->WorldType!=EWorldType::PIE || Active!=INDEX_NONE || !Skiffs.IsValidIndex(Index) || !IsValid(Skiffs[Index])) return -1;
    const FVector Origin=Skiffs[Index]->GetActorLocation();
    Active=Index;
    Speed=0;
    Waterline=Sea.IsValid()?Sea->SurfaceZ():Origin.Z;
    for (int32 J=0;J<FMath::Clamp(FMath::RoundToInt(Seconds*25.f),0,10000);++J)
    {
        Sail(.04f,Power,Rudder);
        if (Power!=0 && Speed==0) break;
    }
    Active=INDEX_NONE;
    Speed=0;
    return FVector::Dist2D(Origin,Skiffs[Index]->GetActorLocation());
}

void AHoeHarbour::TestPier(int32 Pier)
{
    if (GetWorld()->WorldType!=EWorldType::PIE || GetNetMode()!=NM_Standalone ||
        !Landings.IsValidIndex(Pier) || Active!=INDEX_NONE) return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    ACharacter* Player=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
    if (!Player) return;
    const FVector Waterward=(GetActorLocation()-Landings[Pier]).GetSafeNormal2D();
    const FVector Side=FVector::CrossProduct(Waterward,FVector::UpVector);
    const FVector Step=Landings[Pier]+Waterward*756.+Side*(Pier%2?580.:-580.)-FVector(0,0,128);
    Player->GetCharacterMovement()->StopMovementImmediately();
    Player->SetActorLocation(Step,false,nullptr,ETeleportType::TeleportPhysics);
    Player->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
    UHoeAntiCheatSubsystem::NotifyLegalTeleport(Player,TEXT("PIE W06 pier test"));
}

void AHoeHarbour::TestHelmKey(bool Pressed)
{
    if (GetWorld()->WorldType!=EWorldType::PIE) return;
    if (auto* PC=GetWorld()->GetFirstPlayerController())
        PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,EKeys::E,
            Pressed?IE_Pressed:IE_Released,FPlatformTime::Cycles64()));
}

int32 AHoeHarbour::TestHarbour()
{
    if (!GetWorld()->IsGameWorld() || Active!=INDEX_NONE) return -1;
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto* Player=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
    if (!Player || Landings.Num()>Skiffs.Num()) return -2;
    const FTransform Start=Player->GetActorTransform();
    int32 Passed=0;
    for(int32 I=0;I<Landings.Num();++I)
    {
        const FTransform T=Skiffs[I]->GetActorTransform();
        Board(Player,I);
        if(Active!=I) break;
        for(int32 J=0;J<30;++J) Sail(.033f,1,.25f);
        const bool Moved=FVector::Dist2D(T.GetLocation(),Skiffs[I]->GetActorLocation())>60 && Player->GetAttachParentActor()==Skiffs[I];
        Leave(Landings[I]);
        if(Moved && Player->GetActorEnableCollision() && FVector::Dist(Player->GetActorLocation(),Landings[I])<1) ++Passed;
        Skiffs[I]->SetActorTransform(T);
    }
    Player->SetActorTransform(Start);
    return Passed;
}
#endif
#include "World/HoeWestPassageTest.inl"
