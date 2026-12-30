#include "HOERopeBridgeActor.h"
#include "Components/SceneComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Kismet/GameplayStatics.h"
#include "Camera/PlayerCameraManager.h"
#include "Math/RotationMatrix.h"

namespace
{
const FName Generated(TEXT("HOERopeBridgeGenerated"));
constexpr int32 Samples=256;
bool GoodMesh(UStaticMesh* Mesh)
{
    if(!IsValid(Mesh))return false;
    const FVector Size=Mesh->GetBoundingBox().GetSize();
    return !Size.ContainsNaN()&&Size.X>1.&&Size.Y>1.&&Size.Z>1.;
}
FTransform Sized(UStaticMesh* Mesh,const FVector& Center,const FQuat& Q,const FVector& Size)
{
    const FBox Bounds=Mesh->GetBoundingBox();
    const FVector Scale=Size/Bounds.GetSize();
    return FTransform(Q,Center-Q.RotateVector(Bounds.GetCenter()*Scale),Scale);
}
}
FVector FHOERopeBridgeMath::At(const FVector& End,float Sag,float T)
{
    T=FMath::Clamp(T,0.f,1.f);return T*End-FVector(0,0,4.f*Sag*T*(1.f-T));
}
FVector FHOERopeBridgeMath::Tangent(const FVector& End,float Sag,float T)
{
    return End+FVector(0,0,-4.f*Sag+8.f*Sag*FMath::Clamp(T,0.f,1.f));
}
bool FHOERopeBridgeMath::Plan(const FVector& End,float Sag,float TargetPitch,float Gap,FHOERopeBridgePlan& Out,FString& Error)
{
    Error.Reset();Out={};
    const double Span=FVector(End.X,End.Y,0).Length();
    if(End.ContainsNaN()||!FMath::IsFinite(Sag)||!FMath::IsFinite(TargetPitch)||!FMath::IsFinite(Gap)||
        Span<300.||Span>6000.||Sag<0.f||TargetPitch<20.f||TargetPitch>80.f||Gap<0.f||Gap>5.f)
    {Error=TEXT("Span 3-60m; valid sag, pitch 20-80cm, gap 0-5cm required.");return false;}
    if((FMath::Abs(End.Z)+4.*Sag)/Span>FMath::Tan(FMath::DegreesToRadians(35.)))
    {Error=TEXT("Bridge end slope exceeds 35 degrees; reduce sag or height difference.");return false;}
    Out.ArcTable.Reserve(Samples+1);Out.ArcTable.Add(0.f);
    FVector Previous=FVector::ZeroVector;
    for(int32 I=1;I<=Samples;++I)
    {
        const FVector P=At(End,Sag,float(I)/Samples);
        Out.ArcLength+=float(FVector::Dist(P,Previous));Out.ArcTable.Add(Out.ArcLength);Previous=P;
    }
    const int32 Count=FMath::CeilToInt(Out.ArcLength/TargetPitch);
    if(Count<2||Count>400){Error=TEXT("Bridge exceeds plank budget.");return false;}
    Out.Pitch=Out.ArcLength/Count;
    if(Out.Pitch-Gap<10.f){Error=TEXT("Plank length too short.");return false;}
    for(int32 I=0;I<Count;++I)Out.Centers.Add(AtDistance(Out,(I+.5f)*Out.Pitch));
    return true;
}
float FHOERopeBridgeMath::AtDistance(const FHOERopeBridgePlan& P,float Distance)
{
    if(P.ArcTable.Num()!=Samples+1||P.ArcLength<=0)return 0.f;
    Distance=FMath::Clamp(Distance,0.f,P.ArcLength);
    int32 Lo=0,Hi=Samples;
    while(Hi-Lo>1){const int32 Mid=(Lo+Hi)/2;if(P.ArcTable[Mid]<Distance)Lo=Mid;else Hi=Mid;}
    const float A=P.ArcTable[Lo],B=P.ArcTable[Hi];
    return (Lo+FMath::Clamp((Distance-A)/FMath::Max(.0001f,B-A),0.f,1.f))/Samples;
}
AHOERopeBridgeActor::AHOERopeBridgeActor()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("BridgeRoot")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
    PrimaryActorTick.bCanEverTick=true;PrimaryActorTick.bStartWithTickEnabled=false;PrimaryActorTick.TickInterval=.1f;
    SetReplicates(false);
}
FVector AHOERopeBridgeActor::SampleDeck(float Alpha)const{return GetActorTransform().TransformPosition(FHOERopeBridgeMath::At(EndLocal,SagCm,Alpha));}
void AHOERopeBridgeActor::OnConstruction(const FTransform& T){Super::OnConstruction(T);Generate();}
void AHOERopeBridgeActor::RebuildBridge()
{
#if WITH_EDITOR
    Modify();
#endif
    Generate();
}
void AHOERopeBridgeActor::ClearGenerated()
{
    TArray<UActorComponent*> Old;GetComponents(Old);
    for(UActorComponent* C:Old)if(IsValid(C)&&C->ComponentHasTag(Generated))C->DestroyComponent();
    Cables.Reset();PlankCount=0;RopeSegments=0;ArcLengthCm=0.f;bWasSwaying=false;
}
void AHOERopeBridgeActor::Generate()
{
    if(!GetWorld()||IsTemplate())return;
    ClearGenerated();FHOERopeBridgePlan P;
    if(!GetActorScale3D().Equals(FVector::OneVector,.001)||
        !FMath::IsFinite(DeckWidthCm)||DeckWidthCm<80.f||DeckWidthCm>300.f||
        !FMath::IsFinite(PlankThicknessCm)||PlankThicknessCm<5.f||PlankThicknessCm>20.f||
        !FMath::IsFinite(HandrailHeightCm)||HandrailHeightCm<75.f||HandrailHeightCm>130.f||
        !FMath::IsFinite(RopeDiameterCm)||RopeDiameterCm<2.f||RopeDiameterCm>12.f)
    {GenerationStatus=TEXT("Invalid bridge dimensions or non-unit actor scale.");return;}
    if(!FHOERopeBridgeMath::Plan(EndLocal,SagCm,TargetPlankPitchCm,PlankGapCm,P,GenerationStatus))return;
    if(!GoodMesh(PlankMesh)||!GoodMesh(PostMesh)||!GoodMesh(RopeMesh)||!GoodMesh(CollisionBoxMesh)||!CollisionBoxMesh->GetBodySetup()||CollisionBoxMesh->GetBodySetup()->AggGeom.GetElementCount()==0)
    {GenerationStatus=TEXT("Assign four valid meshes (plank, post, Z rope, simple collision box).");return;}
    const FVector Side=FVector::CrossProduct(FVector::UpVector,FVector(EndLocal.X,EndLocal.Y,0)).GetSafeNormal();
    if(bDetailedVisualKit&&(!GoodMesh(LashingMesh)||!GoodMesh(CrossTieMesh)||!GoodMesh(AnchorMesh)))
    {GenerationStatus=TEXT("Assign separate lashing, cross tie and anchor meshes for the detailed kit.");return;}
    const float RailSide=DeckWidthCm*.5f+(bDetailedVisualKit?14.f:6.f);
    const FVector Direction=FVector(EndLocal.X,EndLocal.Y,0).GetSafeNormal();
    const FQuat LevelOrientation=FRotationMatrix::MakeFromXZ(Direction,FVector::UpVector).ToQuat();
    auto HISM=[&](UStaticMesh* Mesh,UMaterialInterface* Material,FName Profile,bool bHidePreview)
    {
        auto* C=NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
        C->CreationMethod=EComponentCreationMethod::UserConstructionScript;C->ComponentTags.Add(Generated);
        C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Static);C->SetStaticMesh(Mesh);
        if(Material)C->SetMaterial(0,Material);
        C->SetCollisionProfileName(Profile);
        if(bHidePreview){C->SetVisibility(false);C->SetHiddenInGame(true);C->SetCastShadow(false);}
        C->RegisterComponent();return C;
    };
    auto* Deck=HISM(PlankMesh,WoodMaterial,TEXT("NoCollision"),false);
    auto* DeckCollision=HISM(CollisionBoxMesh,nullptr,TEXT("BlockAll"),true);
    auto* Posts=HISM(PostMesh,WoodMaterial,TEXT("NoCollision"),false);
    auto* PostCollision=HISM(CollisionBoxMesh,nullptr,TEXT("BlockAll"),true);
    auto* Hangers=bDetailedVisualKit?nullptr:HISM(RopeMesh,RopeMaterial,TEXT("NoCollision"),false);
    auto* Lashings=bDetailedVisualKit?HISM(LashingMesh,nullptr,TEXT("NoCollision"),false):nullptr;
    auto* Ties=bDetailedVisualKit?HISM(CrossTieMesh,nullptr,TEXT("NoCollision"),false):nullptr;
    auto* Anchors=bDetailedVisualKit?HISM(AnchorMesh,nullptr,TEXT("NoCollision"),false):nullptr;
    auto* AnchorCollision=bDetailedVisualKit?HISM(CollisionBoxMesh,nullptr,TEXT("BlockAll"),true):nullptr;
    TArray<FTransform> VisualPlanks,PhysicsPlanks,VisualPosts,PhysicsPosts,HangerTransforms,LashingParts,TieParts,AnchorParts,AnchorPhysics;
    for(float T:P.Centers)
    {
        const FQuat Q=FRotationMatrix::MakeFromXZ(FHOERopeBridgeMath::Tangent(EndLocal,SagCm,T),FVector::UpVector).ToQuat();
        const FVector Center=FHOERopeBridgeMath::At(EndLocal,SagCm,T)-Q.GetUpVector()*PlankThicknessCm*.5;
        const FVector Dim(P.Pitch-PlankGapCm,DeckWidthCm,PlankThicknessCm);
        VisualPlanks.Add(Sized(PlankMesh,Center,Q,Dim));
        // Collision spans the tiny visual gaps; no moving or per-frame collision recook.
        PhysicsPlanks.Add(Sized(CollisionBoxMesh,Center,Q,FVector(P.Pitch+1.f,DeckWidthCm,PlankThicknessCm)));
    }
    Deck->AddInstances(VisualPlanks,false,false,true);DeckCollision->AddInstances(PhysicsPlanks,false,false,true);
    const int32 HangerCount=FMath::Clamp(FMath::CeilToInt(P.ArcLength/120.f),2,64);
    if(bDetailedVisualKit)
    {
        for(int32 I=0;I<=HangerCount;++I)
        {
            const float T=FHOERopeBridgeMath::AtDistance(P,P.ArcLength*I/HangerCount);
            const FVector Surface=FHOERopeBridgeMath::At(EndLocal,SagCm,T);
            const FQuat Q=FRotationMatrix::MakeFromXZ(FHOERopeBridgeMath::Tangent(EndLocal,SagCm,T),FVector::UpVector).ToQuat();
            TieParts.Add(FTransform(Q,Surface-Q.GetUpVector()*(PlankThicknessCm+5.f),FVector(1.,DeckWidthCm/180.f,1.)));
            for(float Sign:{-1.f,1.f})
            {
                const FVector Base=Surface+Sign*RailSide*Side;
                const FVector Pos=Base+FVector(0,0,(HandrailHeightCm-10.f)*.5f);
                const FVector Dim(18,18,HandrailHeightCm+30.f);
                VisualPosts.Add(Sized(PostMesh,Pos,LevelOrientation,Dim));PhysicsPosts.Add(Sized(CollisionBoxMesh,Pos,LevelOrientation,Dim));
                // FBX Y is reflected; the authored lashing's tail points -Y in UE.
                const FQuat LQ=LevelOrientation*FQuat(FVector::UpVector,Sign>0.f?PI:0.f);
                for(float Z:{-10.f,HandrailHeightCm*.55f,HandrailHeightCm})
                    LashingParts.Add(FTransform(LQ,Base+FVector(0,0,Z),FVector::OneVector));
                if(I==0||I==HangerCount)
                {
                    const FVector Position=Base+Direction*(I==0?-51.f:51.f);
                    AnchorParts.Add(FTransform(LevelOrientation,Position,FVector::OneVector));
                    const FBox Bounds=AnchorMesh->GetBoundingBox();
                    AnchorPhysics.Add(Sized(CollisionBoxMesh,Position+LevelOrientation.RotateVector(Bounds.GetCenter()),LevelOrientation,Bounds.GetSize()));
                }
            }
        }
        Lashings->AddInstances(LashingParts,false,false,true);Ties->AddInstances(TieParts,false,false,true);
        Anchors->AddInstances(AnchorParts,false,false,true);AnchorCollision->AddInstances(AnchorPhysics,false,false,true);
    }
    else
    {
        for(float EndT:{0.f,1.f})for(float Sign:{-1.f,1.f})
        {
            const FVector Pos=FHOERopeBridgeMath::At(EndLocal,SagCm,EndT)+Sign*RailSide*Side+FVector(0,0,(HandrailHeightCm-10.f)*.5f);
            const FVector Dim(18,18,HandrailHeightCm+30.f);
            VisualPosts.Add(Sized(PostMesh,Pos,FQuat::Identity,Dim));
            PhysicsPosts.Add(Sized(CollisionBoxMesh,Pos,FQuat::Identity,Dim));
        }
        for(int32 I=1;I<HangerCount;++I)for(float Sign:{-1.f,1.f})
        {
            const float T=FHOERopeBridgeMath::AtDistance(P,P.ArcLength*I/HangerCount);
            const FVector Pos=FHOERopeBridgeMath::At(EndLocal,SagCm,T)+Sign*RailSide*Side+FVector(0,0,(HandrailHeightCm-10.f)*.5f);
            HangerTransforms.Add(Sized(RopeMesh,Pos,FQuat::Identity,FVector(RopeDiameterCm*.6f,RopeDiameterCm*.6f,HandrailHeightCm+10.f)));
        }
        Hangers->AddInstances(HangerTransforms,false,false,true);
    }
    Posts->AddInstances(VisualPosts,false,false,true);PostCollision->AddInstances(PhysicsPosts,false,false,true);
    const int32 Segments=FMath::Clamp(FMath::CeilToInt(P.ArcLength/250.f),2,32);
    const FVector RopeSize=RopeMesh->GetBoundingBox().GetSize();
    TArray<float> CableHeights={-10.f,HandrailHeightCm};
    if(bDetailedVisualKit)CableHeights.Insert(HandrailHeightCm*.55f,1);
    for(float Sign:{-1.f,1.f})for(float Height:CableHeights)
    {
        for(int32 I=0;I<Segments;++I)
        {
            const float T0=FHOERopeBridgeMath::AtDistance(P,P.ArcLength*I/Segments),T1=FHOERopeBridgeMath::AtDistance(P,P.ArcLength*(I+1)/Segments);
            auto* C=NewObject<USplineMeshComponent>(this);
            C->CreationMethod=EComponentCreationMethod::UserConstructionScript;C->ComponentTags.Add(Generated);
            C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(RopeMesh);
            if(RopeMaterial)C->SetMaterial(0,RopeMaterial);
            C->SetForwardAxis(ESplineMeshAxis::Z,false);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            const FVector2D Scale(RopeDiameterCm/RopeSize.X,RopeDiameterCm/RopeSize.Y);
            C->SetStartScale(Scale,false);C->SetEndScale(Scale,false);C->RegisterComponent();
            Cables.Add({C,T0,T1,Sign*RailSide,Height});
            if(FMath::IsNearlyEqual(Height,HandrailHeightCm))
            {
                const FVector Offset=Sign*RailSide*Side+FVector(0,0,Height);
                const FVector A=FHOERopeBridgeMath::At(EndLocal,SagCm,T0)+Offset,B=FHOERopeBridgeMath::At(EndLocal,SagCm,T1)+Offset;
                auto* Guard=NewObject<UBoxComponent>(this);
                Guard->CreationMethod=EComponentCreationMethod::UserConstructionScript;Guard->ComponentTags.Add(Generated);
                Guard->SetupAttachment(GetRootComponent());Guard->SetMobility(EComponentMobility::Static);
                Guard->SetBoxExtent(FVector(FVector::Dist(A,B)*.5+3.f,bDetailedVisualKit?14.f:8.f,10.f));Guard->SetRelativeLocation((A+B)*.5);
                Guard->SetRelativeRotation(FRotationMatrix::MakeFromXZ(B-A,FVector::UpVector).Rotator());
                Guard->SetCollisionProfileName(TEXT("BlockAll"));Guard->SetHiddenInGame(true);Guard->RegisterComponent();
            }
        }
    }
    PlankCount=VisualPlanks.Num();RopeSegments=Cables.Num();ArcLengthCm=P.ArcLength;
    UpdateRopes(0.f,0.f);
    GenerationStatus=FString::Printf(TEXT("%d planks, %d rope spans, %.2f m arc. Static collision, visual rope flex only."),PlankCount,RopeSegments,ArcLengthCm*.01f);
}
void AHOERopeBridgeActor::UpdateRopes(float Phase,float Amplitude)
{
    if(!FMath::IsFinite(Phase)||!FMath::IsFinite(Amplitude))return;
    const FVector Side=FVector::CrossProduct(FVector::UpVector,FVector(EndLocal.X,EndLocal.Y,0)).GetSafeNormal();
    auto Sway=[&](float T){return Amplitude*FMath::Sin(PI*T)*FMath::Sin(Phase+2.f*PI*T);};
    auto Derivative=[&](float T){return Amplitude*(PI*FMath::Cos(PI*T)*FMath::Sin(Phase+2.f*PI*T)+2.f*PI*FMath::Sin(PI*T)*FMath::Cos(Phase+2.f*PI*T));};
    for(const FCablePiece& Part:Cables)if(auto* C=Part.Mesh.Get())
    {
        const FVector Offset=Side*Part.Side+FVector(0,0,Part.Height);
        const FVector A=FHOERopeBridgeMath::At(EndLocal,SagCm,Part.T0)+Offset+Side*Sway(Part.T0);
        const FVector B=FHOERopeBridgeMath::At(EndLocal,SagCm,Part.T1)+Offset+Side*Sway(Part.T1);
        const float DT=Part.T1-Part.T0;
        C->SetStartAndEnd(A,(FHOERopeBridgeMath::Tangent(EndLocal,SagCm,Part.T0)+Side*Derivative(Part.T0))*DT,
                          B,(FHOERopeBridgeMath::Tangent(EndLocal,SagCm,Part.T1)+Side*Derivative(Part.T1))*DT,true);
    }
}
void AHOERopeBridgeActor::EvaluateRopeSway(float Phase){UpdateRopes(Phase,FMath::Clamp(RopeSwayCm,0.f,5.f));}
void AHOERopeBridgeActor::BeginPlay()
{
    Super::BeginPlay();
    // Construction components are restored by UE; rebuild only when the nonserialized visual cache is absent.
    if(Cables.IsEmpty()&&PlankCount>0)Generate();
    SetActorTickEnabled(GetNetMode()!=NM_DedicatedServer&&RopeSwayCm>0.f&&!Cables.IsEmpty());
}
void AHOERopeBridgeActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const auto* Camera=UGameplayStatics::GetPlayerCameraManager(this,0);
    const bool bNear=Camera&&FVector::DistSquared(Camera->GetCameraLocation(),SampleDeck(.5f))<FMath::Square(FMath::Clamp(VisualRangeCm,100.f,5000.f));
    if(bNear){EvaluateRopeSway(GetWorld()->GetTimeSeconds()*1.7f);bWasSwaying=true;}
    else if(bWasSwaying){UpdateRopes(0.f,0.f);bWasSwaying=false;}
}
