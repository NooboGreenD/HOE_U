#if WITH_DEV_AUTOMATION_TESTS
#include "World/HoeQuarryHoist.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Craft/HoeRawMaterials.h"
#include "Engine/World.h"
#include "GameFramework/DefaultPawn.h"
#include "GameFramework/PlayerState.h"
#include "Misc/AutomationTest.h"
#include "Character/HoeCharacter.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Settings/HoeCombatSettings.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Containers/Ticker.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHoeQuarryTest, "HOE.W04.Quarry",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FHoeQuarryTest::RunTest(const FString&)
{
    UWorld* W = UWorld::CreateWorld(EWorldType::EditorPreview, false);
    if (!TestNotNull(TEXT("Transient world"), W)) return false;
    auto Worker = [W](int32 Id)
    {
        auto* P = W->SpawnActor<ADefaultPawn>(FVector(100*Id,0,0), FRotator::ZeroRotator);
        auto* PS = W->SpawnActor<APlayerState>();
        PS->SetPlayerId(Id);
        P->SetPlayerState(PS);
        NewObject<UHoeInventoryComponent>(P)->RegisterComponent();
        return P;
    };
    auto* A = Worker(1);
    auto* B = Worker(2);
    auto* Bag = B->FindComponentByClass<UHoeInventoryComponent>();
    auto* Lift = W->SpawnActor<AHoeQuarryHoist>();
    auto* Lever = W->SpawnActor<AHoeQuarryControl>();
    Lever->Hoist = Lift;
    Lever->bUpper = true;
    const FName Lean(TEXT("ZasevyeLeanOre")), Ready(TEXT("AditOre"));
    const auto* Raw = FHoeRawMaterials::Find(Lean);
    TestTrue(TEXT("Lean price"), Raw && Raw->PriceWheels == 3);
    FHoeItemStack Old;
    Old.Id = Ready;
    Old.Count = 9;
    Bag->RestoreSnapshot({Old}, NAME_None, nullptr);
    TestFalse(TEXT("No input"), Bag->TryQuarryTransaction(true));
    Lift->Start(EHoePitCycle::Landing);
    Lift->Operate(A,false,true,0);
    const double Reload = Lift->Trip.NextLoad;
    auto Deliver = [Lift]()
    {
        for (int32 I=0; I<3; ++I)
        {
            Lift->Trip.Began -= 100;
            Lift->Tick(0);
        }
        Lift->Start(EHoePitCycle::Raising);
        Lift->Trip.Began -= 100;
        Lift->Tick(0);
    };
    Deliver();
    TestTrue(TEXT("Owner"), Lift->CanClaim(A));
    TestEqual(TEXT("75 from arrival"), Lift->Trip.PublicAt - Lift->Trip.Began, 75.);
    A->SetPlayerState(nullptr);
    const uint32 Ticket = Lift->Revision();
    Lift->Trip.PublicAt = Lift->Clock() + 0.001;
    Lever->Request(B,Ticket,0);
    TestEqual(TEXT("Disconnected owner, still reserved"), Bag->CountOf(Lean), 0);
    Lift->Trip.PublicAt = Lift->Clock();
    Lever->Request(B,Ticket,0);
    Lever->Request(B,Ticket,0);
    TestEqual(TEXT("Single load at deadline"), Bag->CountOf(Lean), 4);
    TestEqual(TEXT("No direct ready ore"), Bag->CountOf(Ready), 9);
    TestEqual(TEXT("Reload unchanged"), Lift->Trip.NextLoad, Reload);
    TestTrue(TEXT("No descent"), Lift->Trip.Phase == EHoePitCycle::Rim && !Lift->Trip.bFull);
    auto* Sorter = W->SpawnActor<AHoeQuarrySorter>();
    Sorter->Request(B,0,0);
    Sorter->Request(B,0,0);
    TestEqual(TEXT("Lean consumed"), Bag->CountOf(Lean), 0);
    TestEqual(TEXT("Old stack plus two"), Bag->CountOf(Ready), 11);
    auto* C = Worker(3);
    Lift->Trip.NextLoad = 0;
    Lift->Start(EHoePitCycle::Landing);
    Lift->Operate(B,false,true,1);
    Lift->Operate(C,false,true,2);
    Deliver();
    TestTrue(TEXT("Consenting crew"), Lift->CanClaim(B) && Lift->CanClaim(C));
    Lever->Request(B,Ticket,0);
    TestTrue(TEXT("Previous ticket rejected"), Lift->Trip.bFull);
    W->DestroyWorld(false);
    return true;
}

// Opt-in three-process integration fixture, restricted to an empty local Entry map.
// Launch with -W04Probe -ExecCmds=HOE.W04.Probe and auto persistence disabled.
class FHoeQuarryNetProbe
{
public:
    static void Run()
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("W04Probe")) || GIsEditor ||
            UHoeCombatSettings::Get().bEnableAutoPersistence) return;
        const double End = FPlatformTime::Seconds()+180;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda(
            [End,Step=0,Next=0.,Ticket=0u,Old=0](float) mutable
        {
            if (FPlatformTime::Seconds()>End)
            {
                UE_LOG(LogTemp,Error,TEXT("W04Probe timeout step=%d"),Step);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            UWorld* W = nullptr;
            for (const FWorldContext& Context : GEngine->GetWorldContexts())
                if (Context.WorldType==EWorldType::Game && Context.World() &&
                    Context.World()->GetMapName()==TEXT("Entry")) W=Context.World();
            if (!W || !W->HasBegunPlay()) return true;
            const double Now = W->GetTimeSeconds();
            if (Now < Next) return true;
            AHoeQuarryHoist* Lift = nullptr;
            AHoeQuarryControl* Top = nullptr;
            AHoeQuarrySorter* Sort = nullptr;
            for (TActorIterator<AHoeQuarryHoist> It(W); It; ++It) Lift=*It;
            for (TActorIterator<AHoeQuarryControl> It(W); It; ++It)
                if (It->IsSorter()) Sort=Cast<AHoeQuarrySorter>(*It);
                else Top=*It;
            if (W->GetNetMode()==NM_DedicatedServer)
            {
                TArray<AHoeCharacter*> People;
                for (auto It=W->GetPlayerControllerIterator(); It; ++It)
                    if (auto* P=Cast<AHoeCharacter>(It->Get()->GetPawn())) People.Add(P);
                if (!Step && People.Num()==2 && People[0]->GetPlayerState() && People[1]->GetPlayerState())
                {
                    for (auto* Player : People)
                    {
                        Player->GetCharacterMovement()->StopMovementImmediately();
                        Player->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
                    }
                    const FVector Landing=People[1]->GetActorLocation();
                    Lift=W->SpawnActor<AHoeQuarryHoist>();
                    Top=W->SpawnActor<AHoeQuarryControl>(Landing,FRotator::ZeroRotator);
                    Top->SetReplicateMovement(true);
                    UE_LOG(LogTemp,Display,TEXT("W04Probe fixture landing %s"),*Landing.ToString());
                    Top->Hoist=Lift;
                    Top->bUpper=true;
                    Lift->Start(EHoePitCycle::Landing);
                    Lift->Operate(People[0],false,true,0);
                    UE_LOG(LogTemp,Display,TEXT("W04Probe started two clients"));
                    Step=1;
                }
                else if (Step==1 && Lift && Lift->Trip.bFull && Lift->Trip.Phase==EHoePitCycle::Landing)
                {
                    Lift->Start(EHoePitCycle::Raising);
                    UE_LOG(LogTemp,Display,TEXT("W04Probe raising"));
                    Step=2;
                }
                else if (Step==2 && Lift && Lift->Trip.PublicAt>0 && People.Num()==1)
                {
                    UE_LOG(LogTemp,Display,TEXT("W04Probe disconnect remaining=%.2f"),Lift->Trip.PublicAt-Lift->Clock());
                    Step=3;
                }
                else if (Step==3 && Lift && Lift->Trip.bFull && People.Num()==1 && Top && Top->GetDistanceTo(People[0])>200)
                {
                    Top->SetActorLocation(People[0]->GetActorLocation());
                    Top->ForceNetUpdate();
                }
                else if (Step==3 && Lift && !Lift->Trip.bFull && People.Num()==1 && Sort)
                {
                    UE_LOG(LogTemp,Display,TEXT("W04Probe paid after deadline=%.2f phase=%s"),
                        Lift->Clock()-Lift->Trip.PublicAt,*Lift->CycleName());
                    Sort->SetActorLocation(People[0]->GetActorLocation()+FVector(0,100,0));
                    Sort->ForceNetUpdate();
                    Step=4;
                }
                else if (Step==4 && People.IsEmpty())
                {
                    FPlatformMisc::RequestExit(false);
                    return false;
                }
                return true;
            }
            if (W->GetNetMode()!=NM_Client || !Lift || !Top || !Sort || !W->GetFirstPlayerController()) return true;
            auto* P=Cast<AHoeCharacter>(W->GetFirstPlayerController()->GetPawn());
            if (!P || !P->GetPlayerState()) return true;
            if (Step==0 && Lift->Trip.PublicAt==0 && Now>Next)
            {
                UE_LOG(LogTemp,Display,TEXT("W04Probe waiting phase=%s range=%.1f"),*Lift->CycleName(),P->GetDistanceTo(Top));
                Next=Now+1;
                return true;
            }
            auto* Bag=P->FindComponentByClass<UHoeInventoryComponent>();
            const int32 Count=Bag->CountOf(TEXT("ZasevyeLeanOre"));
            const double Left=Lift->Trip.PublicAt-Lift->Clock();
            if (!Step && Lift->Trip.PublicAt>0)
            {
                Old=Bag->CountOf(TEXT("AditOre"));
                Ticket=Lift->Revision();
                UE_LOG(LogTemp,Display,TEXT("W04Probe arrival remaining=%.2f owner=%d"),Left,Lift->CanClaim(P));
                Step=Lift->CanClaim(P) ? 9 : 1;
                Next=Now+2;
            }
            else if (Step==9)
            {
                FPlatformMisc::RequestExit(false);
                return false;
            }
            else if (Step==1 && Left<4 && Left>0)
            {
                P->ServerQuarry(Top,Ticket,++P->QuarrySerial,0);
                UE_LOG(LogTemp,Display,TEXT("W04Probe early request remaining=%.2f"),Left);
                Step=2;
            }
            else if (Step==2 && Left < -0.75)
            {
                UE_LOG(LogTemp,Display,TEXT("W04Probe before release lean=%d full=%d"),Count,Lift->Trip.bFull);
                P->ServerQuarry(Top,Ticket,++P->QuarrySerial,0);
                P->ServerQuarry(Top,Ticket,++P->QuarrySerial,0);
                Step=3;
            }
            else if (Step==3 && Count==4 && Sort->GetDistanceTo(P)<280)
            {
                UE_LOG(LogTemp,Display,TEXT("W04Probe lean=%d readyDelta=%d phase=%s"),Count,
                    Bag->CountOf(TEXT("AditOre"))-Old,*Lift->CycleName());
                P->ServerQuarry(Sort,0,++P->QuarrySerial,0);
                P->ServerQuarry(Sort,0,P->QuarrySerial,0);
                Next=Now+2;
                Step=4;
            }
            else if (Step==4)
            {
                UE_LOG(LogTemp,Display,TEXT("W04Probe sorted lean=%d readyDelta=%d"),Count,Bag->CountOf(TEXT("AditOre"))-Old);
                FPlatformMisc::RequestExit(false);
                return false;
            }
            return true;
        }),.2f);
    }
};
static FAutoConsoleCommand QuarryProbeCommand(TEXT("HOE.W04.Probe"),TEXT("Local W04 integration fixture"),
    FConsoleCommandDelegate::CreateStatic(&FHoeQuarryNetProbe::Run));
#endif
