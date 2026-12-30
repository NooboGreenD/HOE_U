#include "HOERigidBridgeActor.h"
#include "Components/SceneComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "Materials/MaterialInterface.h"
namespace
{
const FName Generated(TEXT("HOERigidBridgeGenerated"));
constexpr float DeckThickness=25.f,GuardHeight=110.f,GuardWidth=20.f;
bool Good(const UStaticMesh* M)
{
    if(!IsValid(M))return false;
    const auto D=M->GetBoundingBox().GetSize();
    return !D.ContainsNaN()&&D.X>1.&&D.Y>1.&&D.Z>1.;
}
FTransform Sized(const UStaticMesh* M,FVector Center,FQuat Q,FVector Dim)
{
    const FBox B=M->GetBoundingBox();const FVector Scale=Dim/B.GetSize();
    return FTransform(Q,Center-Q.RotateVector(B.GetCenter()*Scale),Scale);
}
}
bool FHOERigidBridgeMath::Plan(FVector End,float MaxSpan,float Width,float Depth,FHOERigidBridgePlan& Out,FString& Error)
{
    Out=FHOERigidBridgePlan();Error.Reset();auto Fail=[&Error](const TCHAR* Msg){Error=Msg;return false;};
    if(End.ContainsNaN()||!FMath::IsFinite(MaxSpan)||!FMath::IsFinite(Width)||!FMath::IsFinite(Depth)||
        End.X<300.||End.X>12000.||FMath::Abs(End.Y)>.5||MaxSpan<300.f||MaxSpan>1200.f||
        Width<180.f||Width>800.f||Depth<150.f||Depth>3000.f)return Fail(TEXT("Bridge dimensions out of bounds; use a 3-120m straight horizontal span envelope."));
    const double Grade=100.*End.Z/End.X;
    if(FMath::Abs(Grade)>8.)return Fail(TEXT("Bridge grade exceeds prototype 8 percent limit."));
    const int32 Count=FMath::Max(1,FMath::CeilToInt((End.X-.05)/MaxSpan));
    const double Pitch=End.X/Count;
    if(Count>40||Pitch<200.||Pitch>MaxSpan+.05)return Fail(TEXT("Span plan too short or exceeds module budget."));
    Out.SpanCount=Count;Out.HorizontalLength=End.X;Out.SpanHorizontalCm=Pitch;
    Out.SpanSlopedCm=End.Size()/Count;Out.GradePercent=Grade;
    Out.FoundationZ=FMath::Min(0.,End.Z)-Depth;return true;
}
AHOERigidBridgeActor::AHOERigidBridgeActor()
{
    PrimaryActorTick.bCanEverTick=false;bReplicates=false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("BridgeRoot")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
}
void AHOERigidBridgeActor::OnConstruction(const FTransform& Transform){Super::OnConstruction(Transform);Generate();}
FVector AHOERigidBridgeActor::SampleDeck(float Alpha)const{return GetActorTransform().TransformPosition(EndLocal*FMath::Clamp(Alpha,0.f,1.f));}
void AHOERigidBridgeActor::RebuildBridge()
{
#if WITH_EDITOR
    Modify();
#endif
    Generate();
}
void AHOERigidBridgeActor::ClearGenerated()
{
    TArray<UActorComponent*> Existing;GetComponents(Existing);
    for(auto* C:Existing)if(IsValid(C)&&C->ComponentHasTag(Generated))C->DestroyComponent();
    SpanCount=PierCount=AbutmentCount=0;ActualSpanCm=0.f;
}
void AHOERigidBridgeActor::Generate()
{
    if(IsTemplate()||!GetWorld())return;ClearGenerated();GenerationStatus.Reset();
    FHOERigidBridgePlan P;
    if(!GetActorScale3D().Equals(FVector::OneVector,.001)||!GetActorUpVector().Equals(FVector::UpVector,.001))
    {GenerationStatus=TEXT("Use unit actor scale and level yaw.");return;}
    if(!FHOERigidBridgeMath::Plan(EndLocal,MaxSpanCm,DeckWidthCm,FoundationDepthCm,P,GenerationStatus))return;
    if(!Good(DeckMesh)||!Good(PierMesh)||!Good(AbutmentMesh)||!Good(ParapetMesh)||!Good(CollisionBoxMesh)||
       !CollisionBoxMesh->GetBodySetup()||CollisionBoxMesh->GetBodySetup()->AggGeom.GetElementCount()==0||
       (Style==EHOERigidBridgeStyle::StoneArch&&!Good(SpanMesh)))
    {GenerationStatus=TEXT("Assign valid bridge kit meshes, a simple collision box, and an open arch mesh for stone style.");return;}
    const FQuat Q=FRotationMatrix::MakeFromXZ(EndLocal.GetSafeNormal(),FVector::UpVector).ToQuat();
    const FVector Up=Q.GetUpVector(),Side=Q.GetRightVector();
    auto Make=[this](UStaticMesh* M,UMaterialInterface* Material,FName Profile,bool bHide)
    {
        auto* C=NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
        C->CreationMethod=EComponentCreationMethod::UserConstructionScript;C->ComponentTags.Add(Generated);
        C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Static);C->SetStaticMesh(M);
        if(Material)C->SetMaterial(0,Material);C->SetCollisionProfileName(Profile);
        if(bHide){C->SetVisibility(false);C->SetHiddenInGame(true);C->SetCastShadow(false);}
        C->RegisterComponent();return C;
    };
    auto* Deck=Make(DeckMesh,DeckMaterial,TEXT("NoCollision"),false);
    auto* Pier=Make(PierMesh,StructureMaterial,TEXT("NoCollision"),false);
    auto* End=Make(AbutmentMesh,StructureMaterial,TEXT("NoCollision"),false);
    auto* Guard=Make(ParapetMesh,StructureMaterial,TEXT("NoCollision"),false);
    auto* Coll=Make(CollisionBoxMesh,nullptr,TEXT("BlockAll"),true);
    UHierarchicalInstancedStaticMeshComponent* Span=Good(SpanMesh)?Make(SpanMesh,StructureMaterial,TEXT("NoCollision"),false):nullptr;
    UHierarchicalInstancedStaticMeshComponent* Brace=Style!=EHOERigidBridgeStyle::StoneArch&&Good(BraceMesh)?Make(BraceMesh,StructureMaterial,TEXT("NoCollision"),false):nullptr;
    TArray<FTransform> Decks,Piers,Ends,Guards,Physics,Spans,Braces;
    const float TotalWidth=DeckWidthCm+2.f*GuardWidth;
    for(int32 I=0;I<P.SpanCount;++I)
    {
        const FVector A=EndLocal*(double(I)/P.SpanCount),B=EndLocal*(double(I+1)/P.SpanCount),Mid=(A+B)*.5;
        const FVector DeckCenter=Mid-Up*(DeckThickness*.5);
        Decks.Add(Sized(DeckMesh,DeckCenter,Q,{P.SpanSlopedCm,TotalWidth,DeckThickness}));
        Physics.Add(Sized(CollisionBoxMesh,DeckCenter,Q,{P.SpanSlopedCm+.2,TotalWidth,DeckThickness}));
        for(double Sign:{-1.,1.})
        {
            const FVector SideCenter=Mid+Side*(Sign*(DeckWidthCm*.5+GuardWidth*.5))+Up*(GuardHeight*.5);
            Guards.Add(Sized(ParapetMesh,SideCenter,Q,{P.SpanSlopedCm,GuardWidth,GuardHeight}));
            Physics.Add(Sized(CollisionBoxMesh,SideCenter,Q,{P.SpanSlopedCm+.2,GuardWidth,GuardHeight}));
        }
        // Visual arch/truss kept below deck; collision is independent and never fills the opening.
        if(Span)
        {
            const double Height=FMath::Clamp(FMath::Min(A.Z,B.Z)-P.FoundationZ-DeckThickness-20.,80.,300.);
            Spans.Add(Sized(SpanMesh,Mid-Up*(DeckThickness+Height*.5),Q,{P.SpanSlopedCm,TotalWidth,Height}));
        }
        else if(Brace)
        {
            for(double Sign:{-1.,1.})
            {
                FVector LowA=A+Side*(Sign*TotalWidth*.42),LowB=B+Side*(Sign*TotalWidth*.42);
                LowA.Z=LowB.Z=P.FoundationZ+40.;
                const FVector HighA=A+Side*(Sign*TotalWidth*.42)-FVector(0,0,DeckThickness+30.);
                const FVector HighB=B+Side*(Sign*TotalWidth*.42)-FVector(0,0,DeckThickness+30.);
                for(const auto& Pair:{TPair<FVector,FVector>(LowA,HighB),TPair<FVector,FVector>(LowB,HighA)})
                {
                    const FVector D=Pair.Value-Pair.Key;
                    Braces.Add(Sized(BraceMesh,(Pair.Value+Pair.Key)*.5,D.ToOrientationQuat(),{D.Size(),18.,18.}));
                }
            }
        }
    }
    for(int32 I=0;I<=P.SpanCount;++I)
    {
        const FVector A=EndLocal*(double(I)/P.SpanCount);
        const bool bEnd=I==0||I==P.SpanCount;
        const double Height=A.Z-P.FoundationZ-DeckThickness;
        const double Thickness=bEnd?FMath::Min(160.,P.SpanHorizontalCm*.25):FMath::Min(110.,P.SpanHorizontalCm*.20);
        const FVector Center(A.X,A.Y,P.FoundationZ+Height*.5);
        const FVector Dim(Thickness,TotalWidth,Height);
        (bEnd?Ends:Piers).Add(Sized(bEnd?AbutmentMesh:PierMesh,Center,FQuat::Identity,Dim));
        Physics.Add(Sized(CollisionBoxMesh,Center,FQuat::Identity,Dim));
    }
    Deck->AddInstances(Decks,false,false,true);Pier->AddInstances(Piers,false,false,true);End->AddInstances(Ends,false,false,true);
    Guard->AddInstances(Guards,false,false,true);Coll->AddInstances(Physics,false,false,true);
    if(Span)Span->AddInstances(Spans,false,false,true);if(Brace)Brace->AddInstances(Braces,false,false,true);
    SpanCount=P.SpanCount;PierCount=Piers.Num();AbutmentCount=Ends.Num();ActualSpanCm=P.SpanHorizontalCm;
    GenerationStatus=FString::Printf(TEXT("Preview: %d spans, %d piers, %d abutments, grade %.2f%%; manual foundation datum, independent static deck/guard/support collision."),SpanCount,PierCount,AbutmentCount,P.GradePercent);
}
