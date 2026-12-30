#include "HOERailTurnoutVisual.h"
#include "HOEStandardRailTurnout.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HOERailRouteNetwork.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/PointLightComponent.h"
#include "Math/RotationMatrix.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

FTransform FHOERailTurnoutPartPose::Sample(float Alpha) const
{
    Alpha=FMath::Clamp(Alpha,0.f,1.f);
    return FTransform(FQuat::Slerp(StraightRotation.Quaternion(),DivergingRotation.Quaternion(),Alpha).GetNormalized(),
                      FMath::Lerp(StraightLocation,DivergingLocation,Alpha));
}
AHOERailTurnoutVisual::AHOERailTurnoutVisual()
{
    PrimaryActorTick.bCanEverTick=true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("TurnoutRoot")));
    auto Part=[this](FName Name)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);
        C->SetupAttachment(GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        return C;
    };
    Fixed=Part(TEXT("Fixed"));BladeStraight=Part(TEXT("BladeStraight"));BladeBranch=Part(TEXT("BladeBranch"));
    Crossing=Part(TEXT("Crossing"));Lever=Part(TEXT("Lever"));Stretcher=Part(TEXT("Stretcher"));
    ClassicFrog=Part(TEXT("ClassicFrog"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> FrogAsset(TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/TurnoutPreview/SM_Forgebox_TurnoutPreview_ClassicFrog.SM_Forgebox_TurnoutPreview_ClassicFrog"));
    if(FrogAsset.Succeeded())ClassicFrog->SetStaticMesh(FrogAsset.Object);
    ClassicFrog->SetVisibility(false);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> PostMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> DarkSignalMetal(TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Materials/M_StdRail_BlackIron.M_StdRail_BlackIron"));
    for(int32 I=0;I<3;++I)
    {
        auto* Post=Part(FName(*FString::Printf(TEXT("ProtectionPost%d"),I)));if(PostMesh.Succeeded())Post->SetStaticMesh(PostMesh.Object);if(DarkSignalMetal.Succeeded())Post->SetMaterial(0,DarkSignalMetal.Object);Post->SetVisibility(false);ProtectionPosts.Add(Post);
        auto* Sign=CreateDefaultSubobject<UTextRenderComponent>(FName(*FString::Printf(TEXT("ProtectionSign%d"),I)));Sign->SetupAttachment(GetRootComponent());
        Sign->SetMobility(EComponentMobility::Movable);Sign->SetHorizontalAlignment(EHTA_Center);Sign->SetVerticalAlignment(EVRTA_TextCenter);
        Sign->SetCollisionEnabled(ECollisionEnabled::NoCollision);Sign->SetVisibility(false);ProtectionSigns.Add(Sign);
        auto* Board=Part(FName(*FString::Printf(TEXT("ProtectionBoard%d"),I)));if(PostMesh.Succeeded())Board->SetStaticMesh(PostMesh.Object);if(DarkSignalMetal.Succeeded())Board->SetMaterial(0,DarkSignalMetal.Object);Board->SetVisibility(false);ProtectionBoards.Add(Board);
        auto* Lens=CreateDefaultSubobject<UTextRenderComponent>(FName(*FString::Printf(TEXT("ProtectionLens%d"),I)));Lens->SetupAttachment(GetRootComponent());Lens->SetMobility(EComponentMobility::Movable);Lens->SetHorizontalAlignment(EHTA_Center);Lens->SetVerticalAlignment(EVRTA_TextCenter);Lens->SetText(FText::FromString(TEXT("O")));Lens->SetVisibility(false);Lens->SetCollisionEnabled(ECollisionEnabled::NoCollision);ProtectionLenses.Add(Lens);
        auto* Light=CreateDefaultSubobject<UPointLightComponent>(FName(*FString::Printf(TEXT("ProtectionLight%d"),I)));Light->SetupAttachment(GetRootComponent());Light->SetMobility(EComponentMobility::Movable);Light->SetIntensity(30.f);Light->SetAttenuationRadius(100.f);Light->SetCastShadows(false);Light->SetVisibility(false);ProtectionLights.Add(Light);
    }
    LastProtectionLabels.SetNum(3);
#if WITH_EDITOR
    SetIsSpatiallyLoaded(false);
#endif
}
bool AHOERailTurnoutVisual::HasValidBinding() const
{
    if(!IsValid(RouteNetwork)||StraightBranch==DivergingBranch||StraightBranch.IsNone()||DivergingBranch.IsNone())return false;
    if(RouteNetwork->bStandardGauge)
    {
        const auto* Standard=Cast<AHOEStandardRailTurnout>(this);
        if(!Standard||!Standard->IsMeasuredKitAligned())return false;
    }
    else if(IsA<AHOEStandardRailTurnout>())return false;
    const auto* J=RouteNetwork->Graph.FindJunction(JunctionNode);
    return J&&J->bRequiresActuator&&J->Branches.Num()==2&&J->Branches.Contains(StraightBranch)&&J->Branches.Contains(DivergingBranch);
}
bool AHOERailTurnoutVisual::RequestSwitch(bool bDiverging)
{
    if(!HasAuthority()||!HasActorBegunPlay()||!HasValidBinding()||!Fixed->GetStaticMesh()||
       !BladeStraight->GetStaticMesh()||!BladeBranch->GetStaticMesh()||!Crossing->GetStaticMesh()||
       !Lever->GetStaticMesh()||!Stretcher->GetStaticMesh())return false;
    return RouteNetwork->BeginSwitchTransition(JunctionNode,bDiverging?DivergingBranch:StraightBranch,ThrowSeconds);
}
void AHOERailTurnoutVisual::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);ApplyAlpha(PreviewAlpha);RefreshProtectionSignals(true);
}
void AHOERailTurnoutVisual::RefreshPreview(){if(GetWorld()&&!GetWorld()->IsGameWorld()){ApplyAlpha(PreviewAlpha);RefreshProtectionSignals(true);}}
void AHOERailTurnoutVisual::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if(!HasValidBinding()){RefreshProtectionSignals(false);return;}
    RefreshProtectionSignals(false);
    const auto* S=RouteNetwork->SwitchStates.FindByPredicate([this](const FHOERailSwitchState& V){return V.Node==JunctionNode;});
    if(!S)return;
    const float Start=S->SelectedBranch==DivergingBranch?1.f:0.f;
    float Alpha=Start;
    if(S->bSwitchMoving&&S->TransitionDurationSeconds>0.f)
    {
        const float End=S->PendingBranch==DivergingBranch?1.f:0.f;
        const float Time=FMath::Clamp(float((RouteNetwork->RailTimeSeconds()-S->TransitionStartSeconds)/S->TransitionDurationSeconds),0.f,1.f);
        // Smooth mechanical throw; the authoritative graph stays blocked until the end.
        Alpha=FMath::Lerp(Start,End,Time*Time*(3.f-2.f*Time));
    }
    if(!FMath::IsNearlyEqual(Alpha,VisualAlpha,1.e-5f))ApplyAlpha(Alpha);
}
void AHOERailTurnoutVisual::ApplyAlpha(float Alpha)
{
    VisualAlpha=FMath::Clamp(Alpha,0.f,1.f);
    const bool bClassic=ClassicFrog&&ClassicFrog->GetStaticMesh()&&!IsA<AHOEStandardRailTurnout>()&&RouteNetwork&&!RouteNetwork->bStandardGauge;
    if(ClassicFrog)ClassicFrog->SetVisibility(bClassic); if(Crossing)Crossing->SetVisibility(!bClassic);
    BladeStraight->SetRelativeTransform(BladeStraightPose.Sample(VisualAlpha));
    BladeBranch->SetRelativeTransform(BladeBranchPose.Sample(VisualAlpha));
    Crossing->SetRelativeTransform(CrossingPose.Sample(VisualAlpha));
    Lever->SetRelativeTransform(LeverPose.Sample(VisualAlpha));
    Stretcher->SetRelativeTransform(StretcherPose.Sample(VisualAlpha));
}

void AHOERailTurnoutVisual::RefreshProtectionSignals(bool bReposition)
{
    const auto* J=IsValid(RouteNetwork)?RouteNetwork->Graph.FindJunction(JunctionNode):nullptr;
    if(!J||ProtectionSigns.Num()!=3||ProtectionPosts.Num()!=3||J->Branches.Num()!=2)return;
    const FHOERailSwitchState* State=RouteNetwork->SwitchStates.FindByPredicate([this](const FHOERailSwitchState& V){return V.Node==JunctionNode;});
    const bool bPreview=GetWorld()&&!GetWorld()->IsGameWorld();
    const FName Selected=bPreview?(PreviewAlpha>.5f?DivergingBranch:StraightBranch):(State?State->SelectedBranch:NAME_None);
    const bool bClear=bPreview||(State&&!State->bSwitchMoving&&!State->bActuatorUnavailable&&HasValidBinding());
    const FName Ids[]={J->Stem,StraightBranch,DivergingBranch};FVector Points[3],Out[3];
    for(int32 I=0;I<3;++I)
    {
        const auto* S=RouteNetwork->Graph.FindSegment(Ids[I]);if(!S||!S->IsEndpoint(JunctionNode))return;
        const bool bStart=S->StartNode==JunctionNode;const float Dist=FMath::Clamp(J->ProtectionDistanceCm,0.f,S->Length());
        const auto T=S->Sample(bStart?Dist:S->Length()-Dist);Points[I]=T.GetLocation();Out[I]=T.GetRotation().GetForwardVector()*(bStart?1.:-1.);
    }
    const bool bStd=RouteNetwork->bStandardGauge;const double Width=bStd?270.:180.,Height=bStd?250.:170.;
    const FVector Inbound=-Out[0];const double SideSign=FVector::DotProduct(Points[2]-Points[1],FVector::CrossProduct(FVector::UpVector,Inbound));
    for(int32 I=0;I<3;++I)
    {
        auto* Sign=ProtectionSigns[I].Get();auto* Post=ProtectionPosts[I].Get();if(!Sign||!Post)continue;
        if(bReposition||!Sign->IsVisible())
        {
            const FVector Side=FVector::CrossProduct(FVector::UpVector,Out[I]).GetSafeNormal();
            // Locate on the side farther from neighboring approach lines (esp. parallel sidings).
            auto Clearance=[&](const FVector& P){double D=TNumericLimits<double>::Max();for(int32 K=0;K<3;++K)if(K!=I)if(const auto* S=RouteNetwork->Graph.FindSegment(Ids[K]))for(const auto& Sample:S->Samples)D=FMath::Min(D,FVector::DistSquared2D(P,Sample.Position));return D;};
            FVector P=Points[I]+Side*Width;if(Clearance(Points[I]-Side*Width)>Clearance(P))P=Points[I]-Side*Width;
            // Old authored native subobjects can retain the original default cube
            // material/glyph. Reapply the same visual defaults on reposition only.
            if(auto* Dark=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Materials/M_StdRail_BlackIron.M_StdRail_BlackIron")))
            {
                Post->SetMaterial(0,Dark);
                if(ProtectionBoards.IsValidIndex(I)&&ProtectionBoards[I])ProtectionBoards[I]->SetMaterial(0,Dark);
            }
            const double Ground=Points[I].Z-(bStd?28.:15.5);P.Z=Ground;
            const FRotator Facing=FRotationMatrix::MakeFromXZ(Out[I],FVector::UpVector).Rotator();
            Post->SetWorldLocation(P+FVector(0,0,Height*.5));Post->SetWorldRotation(Facing);Post->SetWorldScale3D(FVector(.09,.09,Height/100.));Post->SetVisibility(true);
            Sign->SetWorldLocation(P+FVector(0,0,Height)+Out[I]*9.);Sign->SetWorldRotation(Facing);Sign->SetWorldSize(bStd?28.f:20.f);Sign->SetVisibility(true);
            if(ProtectionBoards.IsValidIndex(I)&&ProtectionBoards[I]){auto* C=ProtectionBoards[I].Get();C->SetWorldLocation(P+FVector(0,0,Height+8.));C->SetWorldRotation(Facing);C->SetWorldScale3D(FVector(.08,bStd?.92:.65,bStd?1.12:.82));C->SetVisibility(true);}
            if(ProtectionLenses.IsValidIndex(I)&&ProtectionLenses[I]){auto* C=ProtectionLenses[I].Get();C->SetWorldLocation(P+FVector(0,0,Height+(bStd?40.:29.))+Out[I]*10.);C->SetWorldRotation(Facing);C->SetText(FText::FromString(TEXT("O")));C->SetWorldSize(bStd?36.f:27.f);C->SetVisibility(true);}
            if(ProtectionLights.IsValidIndex(I)&&ProtectionLights[I]){auto* C=ProtectionLights[I].Get();C->SetWorldLocation(P+FVector(0,0,Height+(bStd?40.:29.))+Out[I]*15.);C->SetIntensity(30.f);C->SetAttenuationRadius(100.f);C->SetVisibility(true);}
        }
        const bool bAllowed=bClear&&(I==0||Ids[I]==Selected);
        const TCHAR* Arrow=I==0?(Selected==DivergingBranch?(SideSign>=0?TEXT("> "):TEXT("< ")):TEXT("^ ")):TEXT("^ ");
        const FString Label=FString::Printf(TEXT("%s%s\n%.0fm"),Arrow,bAllowed?TEXT("GO"):TEXT("STOP"),J->ProtectionDistanceCm*.01f);
        if(LastProtectionLabels[I]!=Label){LastProtectionLabels[I]=Label;const FColor Color=bAllowed?FColor(25,145,160):FColor(210,30,30);Sign->SetText(FText::FromString(Label));Sign->SetTextRenderColor(Color);if(ProtectionLenses.IsValidIndex(I)&&ProtectionLenses[I])ProtectionLenses[I]->SetTextRenderColor(Color);if(ProtectionLights.IsValidIndex(I)&&ProtectionLights[I])ProtectionLights[I]->SetLightColor(FLinearColor(Color)); }
    }
}FName AHOERailTurnoutVisual::GetLeverStatus()const
{
    if(!HasValidBinding())return TEXT("Fault");
    const auto* S=RouteNetwork->SwitchStates.FindByPredicate([this](const FHOERailSwitchState& V){return V.Node==JunctionNode;});
    if(!S||S->bActuatorUnavailable)return TEXT("Fault");
    if(S->bSwitchMoving)return TEXT("Moving");
    if(S->OccupiedConsists>0)return TEXT("Occupied");
    return TEXT("Ready");
}bool AHOERailTurnoutVisual::CanUseLever(ACharacter* Player)const
{
    if(!IsValid(Player)||Player->GetWorld()!=GetWorld()||Player->GetAttachParentActor()||!Player->GetController()||
      !Player->GetCharacterMovement()||!Player->GetCharacterMovement()->IsMovingOnGround()||!HasValidBinding()||!Lever||
      FVector::Dist(Player->GetActorLocation(),Lever->GetComponentLocation())>210.)return false;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HOENarrowRailLever),false,this);Q.AddIgnoredActor(Player);
    FHitResult Hit;return !GetWorld()->LineTraceSingleByChannel(Hit,Player->GetActorLocation(),Lever->GetComponentLocation(),ECC_Visibility,Q);
}
AHOERailTurnoutVisual* AHOERailTurnoutVisual::FindNearbyLever(ACharacter* Player)
{
    if(!IsValid(Player)||!Player->GetWorld())return nullptr;
    AHOERailTurnoutVisual* Best=nullptr;double Distance=TNumericLimits<double>::Max();
    for(TActorIterator<AHOERailTurnoutVisual> It(Player->GetWorld());It;++It)
        if(It->CanUseLever(Player))
        {
            const double D=FVector::DistSquared(Player->GetActorLocation(),It->Lever->GetComponentLocation());
            if(D<Distance){Distance=D;Best=*It;}
        }
    return Best;
}
bool AHOERailTurnoutVisual::RequestPlayerSwitch(ACharacter* Player)
{
    if(!HasAuthority()||!CanUseLever(Player))return false;
    for(const auto& State:RouteNetwork->SwitchStates)
        if(State.Node==JunctionNode)
        {
            if(State.bSwitchMoving||State.OccupiedConsists>0)return false;
            return RequestSwitch(State.SelectedBranch!=DivergingBranch);
        }
    return false;
}
