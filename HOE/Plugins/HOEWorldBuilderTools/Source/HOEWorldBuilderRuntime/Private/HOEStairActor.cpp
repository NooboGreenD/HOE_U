#include "HOEStairActor.h"
#include "Components/SceneComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "Materials/MaterialInterface.h"
namespace
{
const FName Generated(TEXT("HOEStairGenerated"));
constexpr float Slab=8.f,SideCap=20.f,CapHeight=20.f,HandrailHeight=105.f;
bool Good(const UStaticMesh* M)
{
    if(!IsValid(M))return false;
    const auto D=M->GetBoundingBox().GetSize();
    return !D.ContainsNaN()&&D.X>1.&&D.Y>1.&&D.Z>1.;
}
FTransform Sized(const UStaticMesh* M,FVector Center,FQuat Q,FVector Dim)
{
    const FBox B=M->GetBoundingBox();const FVector S=Dim/B.GetSize();
    return FTransform(Q,Center-Q.RotateVector(B.GetCenter()*S),S);
}
}
bool FHOEStairMath::Plan(FVector End,float MaxRiser,float Landing,int32 MaxFlight,float Width,FHOEStairPlan& Out,FString& Error)
{
    Out=FHOEStairPlan();Error.Reset();auto Fail=[&Error](const TCHAR* Msg){Error=Msg;return false;};
    if(End.ContainsNaN()||!FMath::IsFinite(MaxRiser)||!FMath::IsFinite(Landing)||!FMath::IsFinite(Width)||
        End.X<300.||End.X>10000.||FMath::Abs(End.Y)>.5||End.Z<30.||End.Z>1200.||
        MaxRiser<12.f||MaxRiser>20.f||Landing<90.f||Landing>200.f||MaxFlight<4||MaxFlight>16||Width<90.f||Width>600.f)
        return Fail(TEXT("Invalid stair envelope: select lower and higher markers, 3-100m run and 0.3-12m rise."));
    const int32 Steps=FMath::Max(1,FMath::CeilToInt((End.Z-.05)/MaxRiser));
    if(Steps>80)return Fail(TEXT("Too many steps; divide into separate stair runs."));
    const int32 Flights=FMath::DivideAndRoundUp(Steps,MaxFlight);
    const double Run=End.X-(Flights+1)*double(Landing);
    const double Depth=Run/Steps,Rise=End.Z/Steps;
    if(Depth<28.||Depth>100.||Rise>MaxRiser+.05||Rise<10.)
        return Fail(TEXT("Unsafe or impractical tread/riser: lengthen the run, change landing length or split the route."));
    Out.Steps=Steps;Out.Flights=Flights;Out.Riser=Rise;Out.Tread=Depth;
    double X=0.;int32 Done=0;
    auto Add=[&](double Length,double Height,bool bLanding)
    {Out.Tiles.Add({float(X),float(Length),float(Height),bLanding});X+=Length;};
    Add(Landing,0.,true);
    for(int32 F=0;F<Flights;++F)
    {
        const int32 Count=Steps/Flights+(F<Steps%Flights?1:0);
        for(int32 I=0;I<Count;++I){++Done;Add(Depth,Rise*Done,false);}
        Add(F==Flights-1?End.X-X:Landing,Rise*Done,true);
    }
    return Done==Steps;
}
float FHOEStairMath::HeightAt(const FHOEStairPlan& Plan,float X)
{
    if(Plan.Tiles.IsEmpty())return 0.f;
    for(const auto& T:Plan.Tiles)if(X<T.Start+T.Length-.0001f)return T.Height;
    return Plan.Tiles.Last().Height;
}
AHOEStairActor::AHOEStairActor()
{
    PrimaryActorTick.bCanEverTick=false;bReplicates=false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("StairRoot")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
}
void AHOEStairActor::OnConstruction(const FTransform& T){Super::OnConstruction(T);Generate();}
FVector AHOEStairActor::SampleSurface(float X)const
{
    FHOEStairPlan P;FString E;
    if(!FHOEStairMath::Plan(EndLocal,MaxRiserCm,LandingLengthCm,MaxStepsPerFlight,ClearWidthCm,P,E))return GetActorLocation();
    const float D=FMath::Clamp(X,0.f,float(EndLocal.X));
    return GetActorTransform().TransformPosition({D,0,FHOEStairMath::HeightAt(P,D)});
}
void AHOEStairActor::RebuildStair()
{
#if WITH_EDITOR
    Modify();
#endif
    Generate();
}
void AHOEStairActor::ClearGenerated()
{
    TArray<UActorComponent*> Existing;GetComponents(Existing);
    for(auto* C:Existing)if(IsValid(C)&&C->ComponentHasTag(Generated))C->DestroyComponent();
    StepCount=FlightCount=LandingCount=PostCount=RailCount=0;ActualRiserCm=ActualTreadCm=0.f;CurrentPlan=FHOEStairPlan();
}
void AHOEStairActor::Generate()
{
    if(IsTemplate()||!GetWorld())return;ClearGenerated();GenerationStatus.Reset();
    if(!GetActorScale3D().Equals(FVector::OneVector,.001)||!GetActorUpVector().Equals(FVector::UpVector,.001)||
       !FMath::IsFinite(FoundationDepthCm)||FoundationDepthCm<20.f||FoundationDepthCm>1000.f)
    {GenerationStatus=TEXT("Use unit actor scale, level yaw, and valid foundation depth.");return;}
    if(!FHOEStairMath::Plan(EndLocal,MaxRiserCm,LandingLengthCm,MaxStepsPerFlight,ClearWidthCm,CurrentPlan,GenerationStatus))return;
    if(!Good(TreadMesh)||!Good(BodyMesh)||!Good(CollisionBoxMesh)||!CollisionBoxMesh->GetBodySetup()||
        CollisionBoxMesh->GetBodySetup()->AggGeom.GetElementCount()==0||(bGuardSides&&(!Good(CapMesh)||!Good(PostMesh)||!Good(RailMesh))))
    {GenerationStatus=TEXT("Assign valid visual stair meshes and simple collision box.");return;}
    if(bDetailedVisualKit&&(!Good(LandingMesh)||!Good(RiserMesh)||
       (bGuardSides&&(!Good(LandingCapMesh)||!Good(TerminalMesh)||
        PostMesh->GetBoundingBox().GetSize().Y>SideCap+.05||TerminalMesh->GetBoundingBox().GetSize().Y>SideCap+.05))))
    {GenerationStatus=TEXT("Assign separate landing, riser, curb, terminal and rail meshes for the detailed kit; posts must fit the clear-width envelope.");return;}
    auto Make=[this](UStaticMesh* M,UMaterialInterface* Material,FName Profile,bool bHide)
    {
        auto* C=NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
        C->CreationMethod=EComponentCreationMethod::UserConstructionScript;C->ComponentTags.Add(Generated);
        C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Static);C->SetStaticMesh(M);
        if(Material)C->SetMaterial(0,Material);C->SetCollisionProfileName(Profile);
        if(bHide){C->SetVisibility(false);C->SetHiddenInGame(true);C->SetCastShadow(false);}
        C->RegisterComponent();return C;
    };
    auto* Treads=Make(TreadMesh,TreadMaterial,TEXT("NoCollision"),false);
    auto* Landings=bDetailedVisualKit?Make(LandingMesh,TreadMaterial,TEXT("NoCollision"),false):nullptr;
    auto* Risers=bDetailedVisualKit?Make(RiserMesh,TreadMaterial,TEXT("NoCollision"),false):nullptr;
    auto* Body=Make(BodyMesh,BodyMaterial,TEXT("NoCollision"),false);
    auto* Collision=Make(CollisionBoxMesh,nullptr,TEXT("BlockAll"),true);
    auto* Caps=bGuardSides?Make(CapMesh,BodyMaterial,TEXT("NoCollision"),false):nullptr;
    auto* LandingCaps=bGuardSides&&bDetailedVisualKit?Make(LandingCapMesh,nullptr,TEXT("NoCollision"),false):nullptr;
    auto* Posts=bGuardSides?Make(PostMesh,RailMaterial,TEXT("NoCollision"),false):nullptr;
    auto* Terminals=bGuardSides&&bDetailedVisualKit?Make(TerminalMesh,nullptr,TEXT("NoCollision"),false):nullptr;
    auto* Rails=bGuardSides?Make(RailMesh,RailMaterial,TEXT("NoCollision"),false):nullptr;
    TArray<FTransform> TreadParts,LandingParts,RiserParts,BodyParts,Physics,CapParts,LandingCapParts,PostParts,TerminalParts,RailParts;
    TArray<FVector> PostStations;
    const double Width=ClearWidthCm+(bGuardSides?2.*SideCap:0.);
    const double Base=-FoundationDepthCm;
    for(int32 I=0;I<CurrentPlan.Tiles.Num();++I)
    {
        const auto& T=CurrentPlan.Tiles[I];const double X=T.Start+T.Length*.5,Z=T.Height;
        const double RiserHeight=bDetailedVisualKit&&!T.bLanding?FMath::Max(1.,double(CurrentPlan.Riser)-Slab):0.;
        const double BodyHeight=Z-Slab-Base-RiserHeight;
        if(bDetailedVisualKit&&T.bLanding)
            LandingParts.Add(Sized(LandingMesh,{X,0,Z-Slab*.5},FQuat::Identity,{T.Length,Width,Slab}));
        else TreadParts.Add(Sized(TreadMesh,{X,0,Z-Slab*.5},FQuat::Identity,{T.Length,Width,Slab}));
        if(RiserHeight>0.)
            RiserParts.Add(Sized(RiserMesh,{X,0,Z-Slab-RiserHeight*.5},FQuat::Identity,{T.Length,Width,RiserHeight}));
        BodyParts.Add(Sized(BodyMesh,{X,0,Base+BodyHeight*.5},FQuat::Identity,{T.Length,Width,BodyHeight}));
        Physics.Add(Sized(CollisionBoxMesh,{X,0,Base+(Z-Base)*.5},FQuat::Identity,{T.Length+.05,Width,Z-Base}));
        if(bGuardSides)
        {
            for(double Sign:{-1.,1.})
            {
                const double Y=Sign*(ClearWidthCm*.5+SideCap*.5);
                if(bDetailedVisualKit&&T.bLanding)
                    LandingCapParts.Add(Sized(LandingCapMesh,{X,Y,Z+CapHeight*.5},FQuat::Identity,{T.Length,SideCap,CapHeight}));
                else CapParts.Add(Sized(CapMesh,{X,Y,Z+CapHeight*.5},FQuat::Identity,{T.Length,SideCap,CapHeight}));
                Physics.Add(Sized(CollisionBoxMesh,{X,Y,Z+HandrailHeight*.5},FQuat::Identity,{T.Length+.05,SideCap,HandrailHeight}));
            }
            if(T.bLanding||I%3==0)PostStations.Add({X,0,Z});
        }
    }
    if(bGuardSides)
    {
        PostStations.Insert(FVector::ZeroVector,0);PostStations.Add({EndLocal.X,0,EndLocal.Z});
        for(double Sign:{-1.,1.})
        {
            const double Y=Sign*(ClearWidthCm*.5+SideCap*.5);FVector Prev;bool bPrev=false;
            for(int32 I=0;I<PostStations.Num();++I)
            {
                const auto& S=PostStations[I];double RailX=S.X;
                if(bDetailedVisualKit&&(I==0||I==PostStations.Num()-1))
                    RailX+=I==0?TerminalMesh->GetBoundingBox().GetSize().X*.5:-TerminalMesh->GetBoundingBox().GetSize().X*.5;
                const FVector Top(RailX,Y,S.Z+HandrailHeight);
                if(bDetailedVisualKit&&(I==0||I==PostStations.Num()-1))
                {
                    const FVector Size=TerminalMesh->GetBoundingBox().GetSize();
                    // Keep the terminal foot entirely on the first/last landing.
                    const double X=S.X+(I==0?Size.X*.5:-Size.X*.5);
                    TerminalParts.Add(Sized(TerminalMesh,{X,Y,S.Z+CapHeight+Size.Z*.5},FQuat::Identity,Size));
                }
                else
                {
                    const FVector Size=PostMesh->GetBoundingBox().GetSize();
                    const double X=bDetailedVisualKit?Size.X:8.,YWidth=bDetailedVisualKit?Size.Y:8.;
                    PostParts.Add(Sized(PostMesh,{S.X,Y,S.Z+(CapHeight+HandrailHeight)*.5},FQuat::Identity,{X,YWidth,HandrailHeight-CapHeight}));
                }
                if(bPrev)
                {
                    const FVector D=Top-Prev;
                    const FVector Size=RailMesh->GetBoundingBox().GetSize();
                    RailParts.Add(Sized(RailMesh,(Top+Prev)*.5,D.ToOrientationQuat(),{D.Size(),bDetailedVisualKit?Size.Y:8.,bDetailedVisualKit?Size.Z:8.}));
                }
                Prev=Top;bPrev=true;
            }
        }
        Caps->AddInstances(CapParts,false,false,true);Posts->AddInstances(PostParts,false,false,true);Rails->AddInstances(RailParts,false,false,true);
        if(LandingCaps)LandingCaps->AddInstances(LandingCapParts,false,false,true);
        if(Terminals)Terminals->AddInstances(TerminalParts,false,false,true);
    }
    Treads->AddInstances(TreadParts,false,false,true);Body->AddInstances(BodyParts,false,false,true);Collision->AddInstances(Physics,false,false,true);
    if(Landings)Landings->AddInstances(LandingParts,false,false,true);
    if(Risers)Risers->AddInstances(RiserParts,false,false,true);
    StepCount=CurrentPlan.Steps;FlightCount=CurrentPlan.Flights;LandingCount=CurrentPlan.Flights+1;
    PostCount=PostParts.Num()+TerminalParts.Num();RailCount=RailParts.Num();ActualRiserCm=CurrentPlan.Riser;ActualTreadCm=CurrentPlan.Tread;
    GenerationStatus=FString::Printf(TEXT("Preview: %d steps / %d flights / %d landings; riser %.2fcm, tread %.2fcm; static collision, no terrain edit."),StepCount,FlightCount,LandingCount,ActualRiserCm,ActualTreadCm);
}
