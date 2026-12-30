#include "HOEStandardRailVehicles.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Net/UnrealNetwork.h"

namespace { constexpr uint8 StandardDoorActionBase=16; }
bool AHOEStandardRailWagon::GetDoorPoses(int32 I,FTransform& Open,FTransform& Closed,FVector& Target)const
{
    if(!StandardParts.IsValidIndex(I)||!StandardParts[I].Mesh)return false;
    const auto& P=StandardParts[I];const FString Name=P.Mesh->GetName();
    const bool bSlide=Name.Contains(TEXT("_CargoDoor_"))||Name.Contains(TEXT("_SlidingDoor_"));
    if(!bSlide&&!Name.Contains(TEXT("_Door_")))return false;
    Open=FTransform(FQuat::Identity,P.Pivot);Closed=Open;
    if(bSlide){Closed.SetLocation(FVector(0,P.Pivot.Y,P.Pivot.Z));Target=FVector(0,P.Pivot.Y,P.Pivot.Z+90);}
    else
    {
        // Imported local +Y reflection is already in the leaf geometry. Determine
        // actual inward-open axis from the mesh, then close toward the doorway center.
        const double Y=P.Mesh->GetBoundingBox().GetCenter().Y;
        if(FMath::Abs(Y)<10.||FMath::Abs(P.Pivot.X)<100.)return false;
        const double XSign=P.Pivot.X<0?1.:-1.;
        Closed.SetRotation(FQuat::FindBetweenNormals(FVector(0,FMath::Sign(Y),0),FVector(XSign,0,0)));
        Target=FVector(P.Pivot.X+XSign*45,P.Pivot.Y,P.Pivot.Z+90);
    }
    return true;
}
void AHOEStandardRailWagon::ApplyStandardDoors()
{
    for(int32 I=0;I<StandardComponents.Num();++I)
    {
        FTransform Open,Closed;FVector Target;if(!GetDoorPoses(I,Open,Closed,Target)||!StandardComponents[I])continue;
        const bool bOpen=StandardDoorStates.IsValidIndex(I)&&StandardDoorStates[I]!=0;
        StandardComponents[I]->SetRelativeTransform(bOpen?Open:Closed);
    }
}
void AHOEStandardRailWagon::OnRep_StandardDoors(){ApplyStandardDoors();}
bool AHOEStandardRailWagon::StandardDoorClear(int32 I)const
{
    FTransform Open,Closed;FVector Target;if(!GetDoorPoses(I,Open,Closed,Target)||!StandardComponents.IsValidIndex(I))return false;
    return DoorMeshSweepClear(StandardComponents[I],Open,Closed,GetActorTransform());
}
bool AHOEStandardRailWagon::FindAccessAction(ACharacter* Player,uint8& Action,FVector& Location)const
{
    if(!IsValid(Player)||Player->GetWorld()!=GetWorld()||!Player->GetController()||Player->GetAttachParentActor()||!Player->GetCharacterMovement()||!Player->GetCharacterMovement()->IsMovingOnGround()||!IsStationaryForAccess())return false;
    const FVector P=GetActorTransform().InverseTransformPosition(Player->GetActorLocation());double Best=TNumericLimits<double>::Max();int32 Index=INDEX_NONE;
    for(int32 I=0;I<StandardParts.Num();++I)
    {
        FTransform Open,Closed;FVector Target;if(!GetDoorPoses(I,Open,Closed,Target))continue;
        const FVector Delta=P-Target;
        if(FMath::Abs(Delta.X)>145.||FMath::Abs(Delta.Y)>135.||FMath::Abs(Delta.Z)>140.||FMath::Sign(P.Y)!=FMath::Sign(Target.Y))continue;
        const double D=Delta.SizeSquared();if(D<Best){Best=D;Index=I;Location=GetActorTransform().TransformPosition(Target);}
    }
    if(Index==INDEX_NONE)return false;Action=uint8(StandardDoorActionBase+Index);return true;
}
FString AHOEStandardRailWagon::AccessActionLabel(uint8 Action)const
{
    const int32 I=int32(Action)-StandardDoorActionBase;
    return StandardDoorStates.IsValidIndex(I)&&StandardDoorStates[I]?TEXT("\u0417\u0430\u043a\u0440\u044b\u0442\u044c \u0434\u0432\u0435\u0440\u044c"):TEXT("\u041e\u0442\u043a\u0440\u044b\u0442\u044c \u0434\u0432\u0435\u0440\u044c");
}
bool AHOEStandardRailWagon::RequestAccessAction(ACharacter* Player,uint8 Action)
{
    if(!HasAuthority()||Action<StandardDoorActionBase)return false;uint8 Allowed=0;FVector Location;
    if(!FindAccessAction(Player,Allowed,Location)||Allowed!=Action)return false;const int32 I=int32(Action)-StandardDoorActionBase;
    if(!StandardDoorStates.IsValidIndex(I)||!StandardDoorClear(I))return false;
    StandardDoorStates[I]=!StandardDoorStates[I];OnRep_StandardDoors();ForceNetUpdate();return true;
}
bool AHOEStandardRailWagon::CanSecureForTravel()const
{
    bool bHasDoors=false;
    for(int32 I=0;I<StandardParts.Num();++I)
    {
        FTransform Open,Closed;FVector Target;if(!GetDoorPoses(I,Open,Closed,Target))continue;bHasDoors=true;
        if(StandardDoorStates.IsValidIndex(I)&&StandardDoorStates[I]&&!StandardDoorClear(I))return false;
    }
    if(!bHasDoors)return true;
    // Until full-size seating/gangway gameplay exists, do not move a car while
    // a pedestrian occupies its interior, steps or roof. No ghost pushing.
    for(TActorIterator<ACharacter> It(GetWorld());It;++It)
    {
        const FVector P=GetActorTransform().InverseTransformPosition(It->GetActorLocation());
        if(FMath::Abs(P.X)<FMath::Max(-FrontLinkPivot.X,RearLinkPivot.X)&&FMath::Abs(P.Y)<185.&&P.Z>100.&&P.Z<560.)return false;
    }
    return true;
}
void AHOEStandardRailWagon::SecureForTravel()
{
    if(!HasAuthority())return;bool bChanged=false;
    for(auto& DoorState:StandardDoorStates)if(DoorState){DoorState=0;bChanged=true;}
    if(bChanged){OnRep_StandardDoors();ForceNetUpdate();}
}
void AHOEStandardRailWagon::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps)const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);DOREPLIFETIME(AHOEStandardRailWagon,StandardDoorStates);
}