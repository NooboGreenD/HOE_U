#include "HOERoadProfileActor.h"
#include "Components/PointLightComponent.h"
#include "HOEWorldSplineActor.h" // stable interval-counting helper only
#include "Components/SceneComponent.h"
#include "Components/SplineComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "LandscapeProxy.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"

namespace
{
bool Range(double V,double A,double B){return FMath::IsFinite(V)&&V>=A&&V<=B;}
UMaterialInterface* MaterialOr(UMaterialInterface* M,UMaterialInterface* Fallback=nullptr){return IsValid(M)?M:(IsValid(Fallback)?Fallback:UMaterial::GetDefaultMaterial(MD_Surface));}
void InstallRoad(UProceduralMeshComponent* Mesh,const TArray<FHOERoadMeshSection>& Strips,const TArray<UMaterialInterface*>& Materials,bool bCollision)
{
    Mesh->ClearAllMeshSections();Mesh->SetCollisionProfileName(bCollision?TEXT("BlockAll"):TEXT("NoCollision"));
    for(int32 I=0;I<Strips.Num();++I)
    {
        const auto& S=Strips[I];if(!S.Vertices.Num())continue;
        TArray<FProcMeshTangent> T;T.Reserve(S.Tangents.Num());for(const FVector& V:S.Tangents)T.Emplace(V,false);
        TArray<FVector2D> Empty;
        Mesh->CreateMeshSection_LinearColor(I,S.Vertices,S.Triangles,S.Normals,S.UV0,S.UV1,Empty,Empty,S.Colors,T,bCollision,false);
        Mesh->SetMaterial(I,Materials[I]);
    }
}
void InstallFence(UHierarchicalInstancedStaticMeshComponent* C,UStaticMesh* Mesh,const TArray<FHOERoadFenceInstance>& Plan,bool bCollision)
{
    C->ClearInstances();C->SetStaticMesh(Mesh);C->SetCollisionProfileName(bCollision?TEXT("BlockAll"):TEXT("NoCollision"));
    C->SetCanEverAffectNavigation(bCollision);if(!Mesh||!Plan.Num())return;
    TArray<FTransform> Transforms;Transforms.Reserve(Plan.Num());for(const auto& P:Plan)Transforms.Add(P.Transform);
    C->AddInstances(Transforms,false,false,bCollision);
}
}

AHOERoadProfileActor::AHOERoadProfileActor()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RoadRoot")));GetRootComponent()->SetMobility(EComponentMobility::Static);
    PathSpline=CreateDefaultSubobject<USplineComponent>(TEXT("RoadSpline"));PathSpline->SetupAttachment(GetRootComponent());PathSpline->SetMobility(EComponentMobility::Static);
    PathSpline->ClearSplinePoints(false);PathSpline->AddSplinePoint(FVector::ZeroVector,ESplineCoordinateSpace::Local,false);
    PathSpline->AddSplinePoint(FVector(1600,0,0),ESplineCoordinateSpace::Local,false);PathSpline->SetClosedLoop(false,false);PathSpline->UpdateSpline();
    RoadMesh=CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("RoadSurfaceAndShoulders"));RoadMesh->SetupAttachment(GetRootComponent());RoadMesh->SetMobility(EComponentMobility::Static);
    RoadMesh->SetCollisionProfileName(TEXT("BlockAll"));RoadMesh->SetGenerateOverlapEvents(false);RoadMesh->bUseComplexAsSimpleCollision=true;RoadMesh->bUseAsyncCooking=false;
    FencePosts=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("RoadFencePosts"));FencePosts->SetupAttachment(GetRootComponent());FencePosts->SetMobility(EComponentMobility::Static);FencePosts->SetGenerateOverlapEvents(false);FencePosts->SetCollisionProfileName(TEXT("NoCollision"));FencePosts->SetCanEverAffectNavigation(false);
    FencePanels=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("RoadFencePanels"));FencePanels->SetupAttachment(GetRootComponent());FencePanels->SetMobility(EComponentMobility::Static);FencePanels->SetGenerateOverlapEvents(false);FencePanels->SetCollisionProfileName(TEXT("NoCollision"));FencePanels->SetCanEverAffectNavigation(false);
    LampPosts=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("RoadLampPosts"));LampPosts->SetupAttachment(GetRootComponent());LampPosts->SetMobility(EComponentMobility::Static);LampPosts->SetGenerateOverlapEvents(false);LampPosts->SetCollisionProfileName(TEXT("NoCollision"));LampPosts->SetCanEverAffectNavigation(false);
    PrimaryActorTick.bCanEverTick=false;SetReplicates(false);bEnableAutoLODGeneration=false;
}
bool AHOERoadProfileActor::TraceLandscape(const FVector& World,double& GroundZ)const
{
    if(!GetWorld()||!Range(TraceReachCm,10.,100000.)||World.ContainsNaN())return false;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HOERoadLandscapeOnly),false,this);Q.AddIgnoredActor(this);
    const FVector From=World+FVector(0,0,TraceReachCm),To=World-FVector(0,0,TraceReachCm);
    // Same bounded Landscape-only blocker-skip convention as stable world spline; never use a prop as terrain.
    for(int32 I=0;I<32;++I)
    {
        FHitResult Hit;if(!GetWorld()->LineTraceSingleByChannel(Hit,From,To,ECC_Visibility,Q)||!Hit.bBlockingHit)return false;
        AActor* A=Hit.GetActor();if(!IsValid(A))return false;
        if(A->IsA<ALandscapeProxy>()){GroundZ=Hit.ImpactPoint.Z;return FMath::IsFinite(GroundZ);}
        Q.AddIgnoredActor(A);
    }
    return false;
}
bool AHOERoadProfileActor::BuildPlan(FHOERoadPlan& Plan,TArray<FHOERoadStation>& Stations,FString& Error,bool bIgnoreTerrainFit)const
{
    if(!FHOERoadProfileMath::ValidateProfile(Profile,Error))return false;
    if(Kind==EHOERoadProfileKind::Footpath&&Profile.bRoadLamps){Error=TEXT("Footpaths intentionally have no road lighting.");return false;}
    if(!IsValid(PathSpline)||PathSpline->IsClosedLoop()||PathSpline->GetNumberOfSplinePoints()<2||!GetActorScale3D().Equals(FVector::OneVector,.0001)||!PathSpline->GetComponentScale().Equals(FVector::OneVector,.0001)||!GetActorUpVector().Equals(FVector::UpVector,.0001))
    {Error=TEXT("Road requires an open upright unit-scale spline actor with >=2 points; adjust profile or spline point Y scale instead.");return false;}
    const float Total=PathSpline->GetSplineLength();const int32 Points=PathSpline->GetNumberOfSplinePoints();
    if(!Range(Total,100.,1.e7)||Points>FHOERoadProfileMath::MaxStations||!Range(TraceReachCm,10.,100000.)||!Range(GroundOffsetCm,-100.,500.))
    {Error=TEXT("Invalid road source length, count, trace range or terrain offset.");return false;}
    // Explicit rows are the authored geometry itself, not a Landscape snap: even the default authored survey must preserve them.
    const bool bExplicit=TerrainFit==EHOERoadTerrainFit::ExplicitAuthoredCrossSections;
    const EHOERoadTerrainFit Fit=(bIgnoreTerrainFit&&!bExplicit)?EHOERoadTerrainFit::AuthoredDatum:TerrainFit;
    const int32 ExplicitColumns=7+2*int32(Profile.LeftShoulderCm>0.f)+2*int32(Profile.RightShoulderCm>0.f);
    const int32 ExplicitCentre=3+2*int32(Profile.LeftShoulderCm>0.f);
    if(bExplicit)
    {
        if(!Profile.bNaturalSurface||AuthoredCrossSections.Num()!=Points)
        {Error=TEXT("Explicit cross sections need a dense natural profile and one top row per spline point.");return false;}
        for(int32 I=0;I<Points;++I)
        {
            const auto& Row=AuthoredCrossSections[I];
            TArray<double> Verified;
            if(!FHOERoadProfileMath::InterpolateExplicitCrossSection(Row,Row,ExplicitColumns,0.,Verified,Error))return false;
            const FVector Local=GetActorTransform().InverseTransformPosition(PathSpline->GetLocationAtSplinePoint(I,ESplineCoordinateSpace::World));
            if(!FMath::IsNearlyEqual(Verified[ExplicitCentre],Local.Z,.001))
            {Error=FString::Printf(TEXT("Explicit top row %d does not match spline point centre Z."),I);return false;}
        }
    }
    auto Add=[&](float D,int32 From,int32 To,double Alpha)->bool
    {
        auto& A=Stations.AddDefaulted_GetRef();A.DistanceCm=D;
        const FVector World=PathSpline->GetLocationAtDistanceAlongSpline(D,ESplineCoordinateSpace::World);
        A.Center=GetActorTransform().InverseTransformPosition(World);A.Forward=GetActorTransform().InverseTransformVectorNoScale(PathSpline->GetDirectionAtDistanceAlongSpline(D,ESplineCoordinateSpace::World));
        A.WidthScale=float(PathSpline->GetScaleAtDistanceAlongSpline(D).Y);
        if(bExplicit)
        {
            if(!FHOERoadProfileMath::InterpolateExplicitCrossSection(AuthoredCrossSections[From],AuthoredCrossSections[To],ExplicitColumns,Alpha,A.AuthoredTopZ,Error))return false;
            A.Center.Z=A.AuthoredTopZ[ExplicitCentre];
            return true;
        }
        if(Fit==EHOERoadTerrainFit::AuthoredDatum)return true;
        if(Profile.bNaturalSurface)
        {
            FVector H(A.Forward.X,A.Forward.Y,0.);if(H.SizeSquared()<1.e-8){Error=TEXT("Invalid natural road frame.");return false;}H.Normalize();
            const FVector Right=FVector::CrossProduct(FVector::UpVector,H);TArray<double> Offsets;FHOERoadProfileMath::NaturalOffsets(Profile,A.WidthScale,Offsets);
            for(double Across:Offsets)
            {
                const FVector Target=GetActorTransform().TransformPosition(A.Center+Across*Right);double Ground=0.;
                if(!TraceLandscape(Target,Ground)){Error=FString::Printf(TEXT("Missing Landscape natural cross sample at %.2fm / %.1fcm; previous geometry retained."),D*.01,Across);return false;}
                A.NaturalGroundZ.Add(GetActorTransform().InverseTransformPosition(FVector(Target.X,Target.Y,Ground)).Z);
                if(FMath::IsNearlyZero(Across,.001))A.Center.Z=A.NaturalGroundZ.Last()+Profile.NaturalClearanceCm+FHOERoadProfileMath::NaturalRelief(Profile,0.,.5*Profile.CarriagewayWidthCm*A.WidthScale);
            }
            return true;
        }
        double Z=0.;if(!TraceLandscape(World,Z)){Error=FString::Printf(TEXT("Missing Landscape center at %.2fm; fitted road not rebuilt."),D*.01);return false;}
        // Fit the lane-edge datum above the Landscape center; crown apex adds physical camber rise.
        const double CrownRise=.5*Profile.CarriagewayWidthCm*A.WidthScale*Profile.CrownCrossfallPct*.01;
        A.Center=GetActorTransform().InverseTransformPosition(FVector(World.X,World.Y,Z+GroundOffsetCm+CrownRise));
        if(Fit!=EHOERoadTerrainFit::LandscapeCenterAndShoulderEdges)return true;
        FVector H(A.Forward.X,A.Forward.Y,0.);if(H.SizeSquared()<1.e-8){Error=TEXT("Invalid road tangent for shoulder fit.");return false;}H.Normalize();
        const FVector Right=FVector::CrossProduct(FVector::UpVector,H);
        auto Side=[&](double Across,double& OutZ)
        {
            const FVector Target=GetActorTransform().TransformPosition(A.Center+Across*Right);double Ground=0.;
            if(!TraceLandscape(Target,Ground))return false;
            OutZ=GetActorTransform().InverseTransformPosition(FVector(Target.X,Target.Y,Ground+GroundOffsetCm)).Z;return true;
        };
        const double Half=.5*Profile.CarriagewayWidthCm*A.WidthScale;
        if(Profile.LeftShoulderCm>0.){A.bHasLeftShoulderDatum=Side(-Half-Profile.LeftShoulderCm*A.WidthScale,A.LeftShoulderDatumZ);if(!A.bHasLeftShoulderDatum){Error=FString::Printf(TEXT("Missing left Landscape shoulder at %.2fm."),D*.01);return false;}}
        if(Profile.RightShoulderCm>0.){A.bHasRightShoulderDatum=Side(Half+Profile.RightShoulderCm*A.WidthScale,A.RightShoulderDatumZ);if(!A.bHasRightShoulderDatum){Error=FString::Printf(TEXT("Missing right Landscape shoulder at %.2fm."),D*.01);return false;}}
        return true;
    };
    Stations.Reset();if(!Add(0.f,0,0,0.))return false;
    for(int32 I=1;I<Points;++I)
    {
        const float A=PathSpline->GetDistanceAlongSplineAtSplinePoint(I-1),B=(I==Points-1?Total:PathSpline->GetDistanceAlongSplineAtSplinePoint(I));
        const double Span=double(B)-double(A);if(!Range(Span,.05,1.e7)){Error=TEXT("Coincident road control points.");return false;}
        const double Wanted=FHOESplineLayer::CountIntervals(Span,Profile.SampleStepCm);
        if(!Range(Wanted,1.,FHOERoadProfileMath::MaxStations)||Stations.Num()+int32(Wanted)>FHOERoadProfileMath::MaxStations)
        {Error=TEXT("Road exceeds 2000 sampled intervals; increase step or use successive sources with cumulative datum.");return false;}
        const int32 Count=int32(Wanted);
        for(int32 J=1;J<=Count;++J)if(!Add(J==Count?B:A+float(Span*J/Count),I-1,I,double(J)/Count))return false;
    }
    FHOERoadPlan Candidate;
    if(!FHOERoadProfileMath::Build(Stations,Profile,Fit,UVOriginCm,Candidate,Error))return false;
    if(Profile.bFitRoadsideToLandscape&&!bIgnoreTerrainFit&&(Candidate.Posts.Num()||Candidate.Lamps.Num()))
    {
        if(Fit==EHOERoadTerrainFit::AuthoredDatum){Error=TEXT("Roadside Landscape support requires a fitted road.");return false;}
        auto FitBases=[&](TArray<FHOERoadFenceInstance>& Pieces,double HalfWidth)
        {
            for(auto& Piece:Pieces)
            {
                const FVector Local=Piece.Transform.GetLocation(),World=GetActorTransform().TransformPosition(Local);
                double MinZ=TNumericLimits<double>::Max(),MaxZ=-TNumericLimits<double>::Max();
                const FVector Samples[]={FVector::ZeroVector,FVector(-HalfWidth,-HalfWidth,0),FVector(-HalfWidth,HalfWidth,0),FVector(HalfWidth,-HalfWidth,0),FVector(HalfWidth,HalfWidth,0)};
                for(const FVector& Off:Samples)
                {
                    const FVector Q=GetActorTransform().TransformPosition(Piece.Transform.TransformPosition(Off));double Z=0.;
                    if(!TraceLandscape(Q,Z)){Error=FString::Printf(TEXT("Missing Landscape roadside footprint at %.2fm side %d."),Piece.DistanceCm*.01,Piece.Side);return false;}
                    MinZ=FMath::Min(MinZ,Z);MaxZ=FMath::Max(MaxZ,Z);
                }
                if(MaxZ-MinZ>8.){Error=TEXT("Roadside footprint too uneven; reposition or use smaller footing.");return false;}
                const FVector Ground=GetActorTransform().InverseTransformPosition(FVector(World.X,World.Y,MinZ-.5));
                if(FMath::Abs(Ground.Z-Local.Z)>100.){Error=TEXT("Roadside base differs over 1m from shoulder; select safe road alignment.");return false;}
                Piece.Transform.SetLocation(Ground);
            }
            return true;
        };
        if(!FitBases(Candidate.Posts,6.)||!FitBases(Candidate.Lamps,Profile.LampBaseHalfWidthCm))return false;
        for(auto& Panel:Candidate.Panels)
        {
            const auto* A=Candidate.Posts.FindByPredicate([&](const FHOERoadFenceInstance& P){return P.Side==Panel.Side&&P.DistanceCm==Panel.StartDistanceCm;});
            const auto* B=Candidate.Posts.FindByPredicate([&](const FHOERoadFenceInstance& P){return P.Side==Panel.Side&&P.DistanceCm==Panel.EndDistanceCm;});
            if(!A||!B){Error=TEXT("Missing fitted fence panel endpoint.");return false;}
            const FVector Delta=B->Transform.GetLocation()-A->Transform.GetLocation();const double Span=Delta.Length();
            if(!Range(Span,.05,Profile.FenceSpacingCm*4.)){Error=TEXT("Fitted panel span exceeds bound.");return false;}
            Panel.Transform=FTransform(Delta.Rotation(),A->Transform.GetLocation(),FVector(Span/Profile.FencePanelNativeLengthCm,1.,1.));
        }
    }
    Plan=MoveTemp(Candidate);return true;
}
void AHOERoadProfileActor::InstallRoadsideLights(AActor* Owner,USceneComponent* Root,TArray<TObjectPtr<UPointLightComponent>>& Lights,const TArray<FHOERoadFenceInstance>& Plan,const FHOERoadProfile& Profile)
{
    for(UPointLightComponent* C:Lights)if(IsValid(C))C->DestroyComponent();
    Lights.Reset();
    if(!Profile.bRoadLamps||!Profile.bLampLights)return;
    for(const auto& P:Plan)
    {
        auto* C=NewObject<UPointLightComponent>(Owner,NAME_None,RF_Transactional);
        if(!C)continue;
        Owner->AddInstanceComponent(C);C->SetupAttachment(Root);C->SetMobility(EComponentMobility::Movable);
        C->SetRelativeLocation(P.Transform.TransformPosition(Profile.LampEmitterLocalCm));
        C->SetIntensity(Profile.LampIntensity);C->SetLightColor(FLinearColor(1.f,.72f,.40f));C->SetAttenuationRadius(600.f);C->SetCastShadows(false);
        C->RegisterComponent();Lights.Add(C);
    }
}
bool AHOERoadProfileActor::Generate()
{
    if(IsTemplate()||!GetWorld()||!RoadMesh||!FencePosts||!FencePanels||!LampPosts)return false;
    FHOERoadPlan Plan;TArray<FHOERoadStation> S;FString Status;
    if(!BuildPlan(Plan,S,Status))
    {bLastBuildValid=false;GenerationStatus=Status+TEXT(" Last valid geometry retained.");return false;}
    if((Plan.Posts.Num()&&!IsValid(FencePostMesh))||(Plan.Panels.Num()&&!IsValid(FencePanelMesh)))
    {bLastBuildValid=false;GenerationStatus=TEXT("Assign fence post/panel meshes for enabled side fences. Last valid geometry retained.");return false;}
    if(Plan.Lamps.Num()&&!IsValid(RoadLampMesh)){bLastBuildValid=false;GenerationStatus=TEXT("Assign a measured profile lamp mesh; last valid geometry retained.");return false;}
    UMaterialInterface* Road=MaterialOr(CarriagewayMaterial);
    InstallRoad(RoadMesh,Plan.Strips,{Road,MaterialOr(LeftShoulderMaterial,Road),MaterialOr(RightShoulderMaterial,Road)},bRoadCollision);
    InstallFence(FencePosts,FencePostMesh,Plan.Posts,bFenceCollision);InstallFence(FencePanels,FencePanelMesh,Plan.Panels,bFenceCollision);
    InstallFence(LampPosts,RoadLampMesh,Plan.Lamps,false);InstallRoadsideLights(this,GetRootComponent(),LampLightComponents,Plan.Lamps,Profile);if(!LampPosts->IsVisible())for(UPointLightComponent* L:LampLightComponents)if(L)L->SetVisibility(false);
    bLastBuildValid=true;GenerationStatus=Status;LastValidSampleCount=Plan.SampleCount;LastValidLengthCm=float(Plan.LengthCm);
    LastValidMaxGradePct=Plan.MaxAbsGradePct;LastValidFencePosts=Plan.Posts.Num();LastValidFencePanels=Plan.Panels.Num();return true;
}
void AHOERoadProfileActor::OnConstruction(const FTransform& Transform){Super::OnConstruction(Transform);if(bRebuildOnConstruction)Generate();}
void AHOERoadProfileActor::RebuildRoad()
{
#if WITH_EDITOR
    Modify();if(RoadMesh)RoadMesh->Modify();if(FencePosts)FencePosts->Modify();if(FencePanels)FencePanels->Modify();if(LampPosts)LampPosts->Modify();for(UPointLightComponent* L:LampLightComponents)if(L)L->Modify();
#endif
    Generate();
}
bool AHOERoadProfileActor::ApplyProfile(EHOERoadProfileKind NewKind)
{
#if WITH_EDITOR
    Modify();if(RoadMesh)RoadMesh->Modify();if(FencePosts)FencePosts->Modify();if(FencePanels)FencePanels->Modify();if(LampPosts)LampPosts->Modify();for(UPointLightComponent* L:LampLightComponents)if(L)L->Modify();
#endif
    Kind=NewKind;Profile=FHOERoadProfile::ForKind(NewKind);return Generate();
}
bool AHOERoadProfileActor::ApplyNaturalRoadsidePreset()
{
    FHOERoadProfile Candidate=Profile;Candidate.bNaturalSurface=true;
    Candidate.bLeftFence=Candidate.bRightFence=Kind==EHOERoadProfileKind::CobbledIntercity;
    Candidate.bInterruptedFenceRuns=Candidate.bLeftFence;
    Candidate.FenceRunLengthCm=10000.f;Candidate.FenceRunGapCm=400.f;
    Candidate.bFitRoadsideToLandscape=TerrainFit!=EHOERoadTerrainFit::AuthoredDatum;
    Candidate.bRoadLamps=Kind!=EHOERoadProfileKind::Footpath;
    UStaticMesh* Lamp=nullptr;
    if(Candidate.bRoadLamps)
    {
        const TCHAR* Key=nullptr;float Y=0.,Z=0.;
        switch(Kind)
        {
        case EHOERoadProfileKind::CobbledIntercity:Key=TEXT("Cobbled");Y=54.f;Z=273.f;Candidate.LampIntervalCm=2500.f;Candidate.LampBaseHalfWidthCm=24.5f;Candidate.LampOutsetCm=65.f;break;
        case EHOERoadProfileKind::RuralGravel:Key=TEXT("Gravel");Y=34.f;Z=231.f;Candidate.LampIntervalCm=3000.f;Candidate.LampBaseHalfWidthCm=13.f;Candidate.LampOutsetCm=40.f;break;
        case EHOERoadProfileKind::DirtCartRoad:Key=TEXT("Dirt");Y=40.f;Z=157.f;Candidate.LampIntervalCm=3500.f;Candidate.LampBaseHalfWidthCm=12.5f;Candidate.LampOutsetCm=40.f;Candidate.NaturalRutDepthCm=1.5f;break;
        default:GenerationStatus=TEXT("Unsupported road roadside preset.");return false;
        }
        const FString Name=FString(TEXT("SM_Forgebox_RoadLamp_"))+Key;
        const FString Path=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps/")+Name+TEXT(".")+Name;
        Lamp=LoadObject<UStaticMesh>(nullptr,*Path);
        if(!Lamp){GenerationStatus=TEXT("Import and verify the corresponding road lamp art first; no settings changed.");return false;}
        const FBox Bounds=Lamp->GetBoundingBox();
        Candidate.bLampArmPositiveY=Bounds.Max.Y>-Bounds.Min.Y;
        Candidate.LampEmitterLocalCm=FVector(0.,Candidate.bLampArmPositiveY?Y:-Y,Z);
        if(!Bounds.IsInside(Candidate.LampEmitterLocalCm))
        {GenerationStatus=TEXT("Lamp emitter is outside measured art bounds; no settings changed.");return false;}
    }
    else Candidate.bLampLights=false;
    const auto Old=Profile;UStaticMesh* OldMesh=RoadLampMesh.Get();const bool OldValid=bLastBuildValid;
#if WITH_EDITOR
    Modify();if(RoadMesh)RoadMesh->Modify();if(FencePosts)FencePosts->Modify();if(FencePanels)FencePanels->Modify();if(LampPosts)LampPosts->Modify();
#endif
    Profile=Candidate;RoadLampMesh=Lamp;
    if(!Generate())
    {
        const FString Failure=GenerationStatus;Profile=Old;RoadLampMesh=OldMesh;bLastBuildValid=OldValid;GenerationStatus=Failure;return false;
    }
    return true;
}
FHOERoadTerrainSurvey AHOERoadProfileActor::SurveyRoad(bool bAuthored)const
{
    FHOERoadTerrainSurvey R;FHOERoadPlan Plan;TArray<FHOERoadStation> Rows;FString Error;
    if(!GetWorld()||!BuildPlan(Plan,Rows,Error,bAuthored)){R.Status=Error.IsEmpty()?TEXT("Invalid road survey world."):Error;return R;}
    const auto Read=[&](const FVector& P,float& Clearance)
    {
        double Z=0.;if(TraceLandscape(P,Z))
        {Clearance=float(P.Z-Z);++R.LandscapeHits;R.MaxCutCm=FMath::Max(R.MaxCutCm,-Clearance);R.MaxFillCm=FMath::Max(R.MaxFillCm,Clearance);return true;}
        ++R.MissingSamples;return false;
    };
    const FTransform T=GetActorTransform();R.Stations.Reserve(Rows.Num());
    for(int32 I=0;I<Rows.Num();++I)
    {
        auto& A=R.Stations.AddDefaulted_GetRef();A.DistanceCm=float(Plan.DistancesCm[I]);
        A.CrownPosition=T.TransformPosition(Plan.CrownCenters[I]);A.LeftOuterPosition=T.TransformPosition(Plan.LeftOuterEdges[I]);A.RightOuterPosition=T.TransformPosition(Plan.RightOuterEdges[I]);
        if(Read(A.CrownPosition,A.CrownClearanceCm))A.LandscapeMask|=1;
        if(Read(A.LeftOuterPosition,A.LeftClearanceCm))A.LandscapeMask|=2;
        if(Read(A.RightOuterPosition,A.RightClearanceCm))A.LandscapeMask|=4;
    }
    R.bValid=true;R.Status=FString::Printf(TEXT("Read-only road %s survey: %d landscape hits, %d missing, cut %.1fcm, fill %.1fcm. No sculpting."),bAuthored?TEXT("authored"):TEXT("fitted"),R.LandscapeHits,R.MissingSamples,R.MaxCutCm,R.MaxFillCm);return R;
}

