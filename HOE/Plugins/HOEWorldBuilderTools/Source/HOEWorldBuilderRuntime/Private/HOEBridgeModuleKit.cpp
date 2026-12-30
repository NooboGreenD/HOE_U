#include "HOEBridgeModuleKit.h"
#include "Components/SceneComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
namespace
{
const FName Generated(TEXT("HOEBridgeKitGenerated"));
bool Good(const UStaticMesh* M)
{
    if(!IsValid(M))return false;
    const FVector D=M->GetBoundingBox().GetSize();
    return !D.ContainsNaN()&&D.X>.1&&D.Y>.1&&D.Z>.1;
}
bool Unit(const FTransform& T)
{
    return !T.ContainsNaN()&&T.GetScale3D().Equals(FVector::OneVector,.0001)&&T.GetRotation().IsNormalized()&&T.GetLocation().GetAbsMax()<10000.;
}
bool RoleValid(EHOEBridgeKitAnchor R){return uint8(R)<=uint8(EHOEBridgeKitAnchor::End);}
}
bool FHOEBridgeKitMath::Plan(FVector End,float Pitch,int32& Count,FString& Error)
{
    Count=0;Error.Reset();
    if(End.ContainsNaN()||!FMath::IsFinite(Pitch)||Pitch<200.f||Pitch>1200.f||
       End.X<Pitch-.5||End.X>24000.||FMath::Abs(End.Y)>.5||FMath::Abs(End.Z)>.5)
    {Error=TEXT("Exact kit: select level endpoints and valid fixed module length.");return false;}
    const int32 N=FMath::RoundToInt(End.X/Pitch);
    if(N<1||N>20||FMath::Abs(End.X-N*double(Pitch))>.5)
    {Error=TEXT("Exact kit: endpoint distance must be a whole number of spans (within 0.5cm), max 20. Use flexible preview for other dimensions.");return false;}
    Count=N;return true;
}
bool FHOEBridgeKitMath::ValidateStraightSamples(const TArray<FVector>& Samples,double Length,float Pitch,int32& Count,FString& Error)
{
    Count=0;Error.Reset();
    if(Samples.Num()<2||Samples.Num()>4096||!FMath::IsFinite(Length)||!Samples[0].Equals(FVector::ZeroVector,.05))
    {Error=TEXT("Invalid exact bridge reference spline samples.");return false;}
    if(!Plan(Samples.Last(),Pitch,Count,Error))return false;
    if(FMath::Abs(Length-Count*double(Pitch))>.5)
    {Count=0;Error=TEXT("Reference spline length differs from fixed straight bridge pitch.");return false;}
    double Prev=-.5;
    for(const auto& P:Samples)
    {
        if(P.ContainsNaN()||FMath::Abs(P.Y)>.5||FMath::Abs(P.Z)>.5||P.X<Prev-.05||P.X<-.5||P.X>Count*double(Pitch)+.5)
        {Count=0;Error=TEXT("Exact kit needs a level straight reference spline, without curves or backtracking.");return false;}
        Prev=P.X;
    }
    return true;
}
TArray<double> FHOEBridgeKitMath::Anchors(EHOEBridgeKitAnchor R,int32 Count,double Pitch)
{
    TArray<double> A;
    if(Count<1||Count>20||!RoleValid(R)||!FMath::IsFinite(Pitch)||Pitch<=0.)return A;
    switch(R)
    {
        case EHOEBridgeKitAnchor::SpanCenter:for(int32 I=0;I<Count;++I)A.Add((I+.5)*Pitch);break;
        case EHOEBridgeKitAnchor::InteriorBoundary:for(int32 I=1;I<Count;++I)A.Add(I*Pitch);break;
        case EHOEBridgeKitAnchor::AllBoundaries:for(int32 I=0;I<=Count;++I)A.Add(I*Pitch);break;
        case EHOEBridgeKitAnchor::Start:A.Add(0.);break;
        case EHOEBridgeKitAnchor::End:A.Add(Count*Pitch);break;
    }
    return A;
}
bool UHOEBridgeModuleKit::ValidateKit(FString& Error)const
{
    Error.Reset();auto Fail=[&Error](const TCHAR* Msg){Error=Msg;return false;};
    if(!FMath::IsFinite(SpanLengthCm)||SpanLengthCm<200.f||SpanLengthCm>1200.f||
       !FMath::IsFinite(ClearWidthCm)||ClearWidthCm<90.f||ClearWidthCm>1200.f||
       !FMath::IsFinite(FoundationDepthCm)||FoundationDepthCm<100.f||FoundationDepthCm>3000.f||
       VisualParts.IsEmpty()||VisualParts.Num()>128||CollisionParts.IsEmpty()||CollisionParts.Num()>128||
       !Good(CollisionBoxMesh)||!CollisionBoxMesh->GetBodySetup()||CollisionBoxMesh->GetBodySetup()->AggGeom.GetElementCount()==0)
        return Fail(TEXT("Invalid exact kit dimensions, part counts or simple collision mesh."));
    bool bSpan=false,bSpanCollision=false;
    for(const auto& P:VisualParts)
    {
        if(!RoleValid(P.Anchor)||!Good(P.Mesh)||!Unit(P.LocalTransform))return Fail(TEXT("Invalid visual part or non-unit scale."));
        bSpan|=P.Anchor==EHOEBridgeKitAnchor::SpanCenter;
    }
    for(const auto& P:CollisionParts)
    {
        if(!RoleValid(P.Anchor)||!Unit(P.LocalTransform)||P.SizeCm.ContainsNaN()||P.SizeCm.GetMin()<=.1||P.SizeCm.GetAbsMax()>10000.)
            return Fail(TEXT("Invalid simple collision recipe."));
        bSpanCollision|=P.Anchor==EHOEBridgeKitAnchor::SpanCenter;
    }
    return (bSpan&&bSpanCollision)||Fail(TEXT("Kit needs both span visual and span collision parts."));
}
AHOEBridgeKitActor::AHOEBridgeKitActor()
{
    PrimaryActorTick.bCanEverTick=false;bReplicates=false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("BridgeKitRoot")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
}
void AHOEBridgeKitActor::OnConstruction(const FTransform& T){Super::OnConstruction(T);Generate();}
FVector AHOEBridgeKitActor::SampleDeck(float Alpha)const
{
    int32 N=0;FString E;
    if(!IsValid(Kit)||!FHOEBridgeKitMath::Plan(EndLocal,Kit->SpanLengthCm,N,E))return GetActorLocation();
    return GetActorTransform().TransformPosition({N*double(Kit->SpanLengthCm)*FMath::Clamp(Alpha,0.f,1.f),0,0});
}
void AHOEBridgeKitActor::RebuildBridge()
{
#if WITH_EDITOR
    Modify();
#endif
    Generate();
}
void AHOEBridgeKitActor::ClearGenerated()
{
    TArray<UActorComponent*> Existing;GetComponents(Existing);
    for(auto* C:Existing)if(IsValid(C)&&C->ComponentHasTag(Generated))C->DestroyComponent();
    SpanCount=VisualPartCount=CollisionBoxCount=0;
}
void AHOEBridgeKitActor::Generate()
{
    if(IsTemplate()||!GetWorld())return;ClearGenerated();GenerationStatus.Reset();
    if(!GetActorScale3D().Equals(FVector::OneVector,.001)||!GetActorUpVector().Equals(FVector::UpVector,.001))
    {GenerationStatus=TEXT("Use unit actor scale and level yaw.");return;}
    if(!IsValid(Kit)){GenerationStatus=TEXT("Assign an exact modular bridge kit.");return;}
    int32 N=0;
    if(!Kit->ValidateKit(GenerationStatus)||!FHOEBridgeKitMath::Plan(EndLocal,Kit->SpanLengthCm,N,GenerationStatus))return;
    TMap<UStaticMesh*,TArray<FTransform>> Visual;TArray<FTransform> Physics;int32 VisualCount=0;
    for(const auto& Part:Kit->VisualParts)
    {
        for(double X:FHOEBridgeKitMath::Anchors(Part.Anchor,N,Kit->SpanLengthCm))
        {
            FTransform T=Part.LocalTransform;T.AddToTranslation({X,0,0});Visual.FindOrAdd(Part.Mesh).Add(T);++VisualCount;
        }
    }
    const FBox B=Kit->CollisionBoxMesh->GetBoundingBox();
    for(const auto& Part:Kit->CollisionParts)
    {
        for(double X:FHOEBridgeKitMath::Anchors(Part.Anchor,N,Kit->SpanLengthCm))
        {
            const FQuat Q=Part.LocalTransform.GetRotation();const FVector Scale=Part.SizeCm/B.GetSize();
            Physics.Add(FTransform(Q,Part.LocalTransform.GetLocation()+FVector(X,0,0)-Q.RotateVector(B.GetCenter()*Scale),Scale));
        }
    }
    if(VisualCount>3000||Physics.Num()>3000){GenerationStatus=TEXT("Kit instance budget exceeded.");return;}
    auto Make=[this](UStaticMesh* Mesh,bool bHideVisual)
    {
        auto* C=NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
        C->CreationMethod=EComponentCreationMethod::UserConstructionScript;C->ComponentTags.Add(Generated);
        C->SetupAttachment(GetRootComponent());C->SetMobility(EComponentMobility::Static);C->SetStaticMesh(Mesh);
        C->SetCollisionProfileName(bHideVisual?TEXT("BlockAll"):TEXT("NoCollision"));
        if(bHideVisual){C->SetVisibility(false);C->SetHiddenInGame(true);C->SetCastShadow(false);}
        C->RegisterComponent();return C;
    };
    for(auto& Pair:Visual)Make(Pair.Key,false)->AddInstances(Pair.Value,false,false,true);
    Make(Kit->CollisionBoxMesh,true)->AddInstances(Physics,false,false,true);
    SpanCount=N;VisualPartCount=VisualCount;CollisionBoxCount=Physics.Num();
    GenerationStatus=FString::Printf(TEXT("Exact kit: %d x %.1fm, %d visual parts at unit scale, %d collision boxes; fixed width %.1fm, foundation datum %.1fm below deck."),N,Kit->SpanLengthCm*.01f,VisualCount,CollisionBoxCount,Kit->ClearWidthCm*.01f,Kit->FoundationDepthCm*.01f);
}