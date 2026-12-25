#include "HoeHarbour.h"
#if WITH_EDITOR
#include "World/HoeFerry.h"
#include "World/HoeWorldClock.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Misc/ScopeExit.h"

// For the disposable standalone PIE world created by test_w06_rooms.py only.
// Advance the actual ferry tick at every key and midpoint, including the two stop transitions.
int32 AHoeHarbour::TestWestPassage()
{
    UWorld* W=GetWorld();
    if (!W || W->WorldType!=EWorldType::PIE || GetNetMode()!=NM_Standalone) return -1;
    auto* Clock=AHoeWorldClock::Find(W);
    auto* PC=W->GetFirstPlayerController();
    auto* Passenger=PC?Cast<ACharacter>(PC->GetPawn()):nullptr;
    auto* Bag=Passenger?Passenger->FindComponentByClass<UHoeInventoryComponent>():nullptr;
    AHoeFerry* Ship=nullptr;
    for (TActorIterator<AHoeFerry> It(W);It;++It)
        if (It->Line==0 && It->ShipIndex==0) Ship=*It;
    if (!Ship || !Bag || !Clock || Ship->Landings.Num()!=2) return -2;
    const double Original=Clock->GetWorldDays();
    const FTransform Start=Passenger->GetActorTransform();
    const double Slot=AHoeFerry::GetSlotMinutes(0);
    const double DepartureDay=Ship->GetNextDeparture(EHoeFerryStop::West,Original);
    const double ReturnDay=Ship->GetNextDeparture(EHoeFerryStop::Isle,DepartureDay+.001);
    if (ReturnDay-DepartureDay<Ship->SailMinutes/1440.) return -3;
    Passenger->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
    ON_SCOPE_EXIT
    {
        Passenger->SetActorTransform(Start,false,nullptr,ETeleportType::TeleportPhysics);
        Clock->SetWorldDays(Original);
    };
    UStaticMeshComponent* Bridge=nullptr;
    TInlineComponentArray<UStaticMeshComponent*> Pieces(Ship);
    for(auto* Piece:Pieces) if (Piece->GetFName()==TEXT("Gangway")) Bridge=Piece;
    if (!Bridge) return -4;
    int32 Count=0;
    for(int32 Leg=0;Leg<2;++Leg)
    {
        const double Day=Leg?ReturnDay:DepartureDay;
        const auto From=Leg?EHoeFerryStop::Isle:EHoeFerryStop::West;
        const auto To=Leg?EHoeFerryStop::West:EHoeFerryStop::Isle;
        const auto& Keys=Leg?Ship->Westbound:Ship->Eastbound;
        if(Keys.Num()<2 || Ship->SailMinutes>=Slot) return -5;
        Clock->SetWorldDays(Day-1./1440.);
        Ship->Tick(.1f);
        if(Ship->GetStop()!=From || !Bridge->IsVisible()) return -6;
        const auto Fare=Leg?Ship->TransferId():Ship->TicketId();
        if (!Leg) Bag->AddItem(Fare,1);
        const int32 Tickets=Bag->CountOf(Fare);
        if(Tickets<1) return -7;
        const FVector Local(690,0,440);
        Passenger->SetActorLocation(Ship->GetActorTransform().TransformPosition(Local),false,nullptr,ETeleportType::TeleportPhysics);
        double Worst=0,Length=0;
        const int32 Last=2*(Keys.Num()-1);
        for(int32 K=0;K<=Last;++K)
        {
            const FVector Prev=Ship->GetActorLocation();
            Clock->SetWorldDays(Day+(K*Ship->KeyMinutes*.5+.000001)/1440.);
            Ship->Tick(1.f);
            if (K==0 && Bag->CountOf(Fare)!=Tickets-1) return -8;
            if(K<Last && (Ship->GetStop()!=EHoeFerryStop::AtSea || Bridge->IsVisible() ||
                Bridge->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)) return -9;
            const FVector Pos=Ship->GetActorLocation();
            Length+=FVector::Dist(Prev,Pos);
            if(K%2==0 && FVector::Dist2D(Pos,Keys[K/2])>1.) return -10;
            const FVector Actual=Ship->GetActorTransform().InverseTransformPosition(Passenger->GetActorLocation());
            Worst=FMath::Max(Worst,FVector::Dist(Local,Actual));
            if(Worst>1.) return -11;
            ++Count;
        }
        if(Ship->GetStop()!=To || !Bridge->IsVisible() ||
            Bridge->GetCollisionEnabled()==ECollisionEnabled::NoCollision) return -12;
        UE_LOG(LogTemp,Display,TEXT("W06_PASSAGE leg=%d samples=%d metres=%.2f drift_cm=%.5f transfer=%d"),Leg,Last+1,Length/100.,Worst,Bag->CountOf(Ship->TransferId()));
    }
    return Count;
}
#endif
