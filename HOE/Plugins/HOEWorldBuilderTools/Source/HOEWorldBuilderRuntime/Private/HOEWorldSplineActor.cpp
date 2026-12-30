#include "HOEWorldSplineActor.h"

#include "Components/SplineComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInterface.h"

namespace
{
    const FName GeneratedTag(TEXT("HOEBuilderGenerated"));
    constexpr int32 HardPieceLimit = 10000;
}

AHOEWorldSplineActor::AHOEWorldSplineActor()
{
    PrimaryActorTick.bCanEverTick = false;
    bReplicates = false;
    PathSpline = CreateDefaultSubobject<USplineComponent>(TEXT("PathSpline"));
    SetRootComponent(PathSpline);
    PathSpline->SetMobility(EComponentMobility::Static);
}

void AHOEWorldSplineActor::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    Generate();
}

FTransform AHOEWorldSplineActor::SampleRoute(float DistanceCm) const
{
    if (!PathSpline) return GetActorTransform();
    return PathSpline->GetTransformAtDistanceAlongSpline(
        FMath::Clamp(DistanceCm, 0.f, PathSpline->GetSplineLength()),
        ESplineCoordinateSpace::World, false);
}

void AHOEWorldSplineActor::RebuildSpline()
{
#if WITH_EDITOR
    Modify();
#endif
    Generate();
}

void AHOEWorldSplineActor::ClearGenerated()
{
    TArray<UActorComponent*> Existing;
    GetComponents(Existing);
    for (UActorComponent* Component : Existing)
    {
        if (IsValid(Component) && Component->ComponentHasTag(GeneratedTag))
        {
            Component->DestroyComponent();
        }
    }
    GeneratedPieces = 0;
}

void AHOEWorldSplineActor::Generate()
{
    if (!PathSpline || !GetWorld() || IsTemplate()) return;
    if(IsRailValidationEnabled()&&!bRebuildingLastValidRail)
    {
        FString Error;float Radius,Grade;
        if(!ValidateRailGeometry(Error,Radius,Grade))
        {
            // Explicit rebuild retains existing pieces. Editor reconstruction can strip UCS components:
            // restore the last valid visual using cached points, then put the user's invalid draft back unchanged.
            bool bHavePieces=false;TArray<UActorComponent*> Parts;GetComponents(Parts);
            for(const auto* Part:Parts)if(IsValid(Part)&&Part->ComponentHasTag(GeneratedTag)){bHavePieces=true;break;}
            if(!bHavePieces&&bGenerateGeometry&&LastValidRailPoints.Num()>1)
            {
                TArray<FSplinePoint> Draft;for(int32 I=0;I<PathSpline->GetNumberOfSplinePoints();++I)Draft.Add(PathSpline->GetSplinePointAt(I,ESplineCoordinateSpace::Local));
                const bool bDraftClosed=PathSpline->IsClosedLoop();const auto DraftLayers=SplineLayers;
                bRebuildingLastValidRail=true;
                PathSpline->ClearSplinePoints(false);PathSpline->AddPoints(LastValidRailPoints,false);PathSpline->SetClosedLoop(bLastValidRailClosed,true);
                SplineLayers=LastValidRailLayers;Generate();
                PathSpline->ClearSplinePoints(false);PathSpline->AddPoints(Draft,false);PathSpline->SetClosedLoop(bDraftClosed,true);
                SplineLayers=DraftLayers;bRebuildingLastValidRail=false;bHavePieces=GeneratedPieces>0;
            }
            if(!bHavePieces)GeneratedPieces=0;
            GenerationStatus=Error+(bHavePieces?TEXT(" Previous valid geometry retained; draft needs correction."):TEXT(" No geometry generated."));
            return;
        }
    }
    // Managed preview layers retain the configured inner gauge.
    if(Family==EHOEWorldSplineFamily::StandardRail&&!bRebuildingLastValidRail)
    {
        const float Half=(StandardGaugeCm+StandardRailHeadWidthCm)*.5f;
        for(auto& L:SplineLayers)
        {
            if(L.LayerRole==TEXT("StandardLeftRail")||L.LayerRole==TEXT("StandardRightRail"))
            {
                L.Offset.Y=L.LayerRole==TEXT("StandardLeftRail")?-Half:Half;
                L.Offset.Z=RailHeadOffsetCm-9.f;
                L.Scale.Y=StandardRailHeadWidthCm/100.f;
            }
            else if(L.LayerRole==TEXT("StandardArtLeftRail")||L.LayerRole==TEXT("StandardArtRightRail")||
                    L.LayerRole==TEXT("StandardArtLeftClip")||L.LayerRole==TEXT("StandardArtRightClip"))
            {
                const bool bLeft=L.LayerRole==TEXT("StandardArtLeftRail")||L.LayerRole==TEXT("StandardArtLeftClip");
                L.Offset.Y=bLeft?-Half:Half;L.Offset.Z=RailHeadOffsetCm-28.f;
                L.Scale.Y=StandardRailHeadWidthCm/7.f;
            }
            else if(L.LayerRole==TEXT("StandardArtSleeper"))L.Offset.Z=RailHeadOffsetCm-28.f;
            else if(L.LayerRole==TEXT("StandardSleepers"))L.Offset.Z=RailHeadOffsetCm-23.f;
        }
    }
    ClearGenerated();
    GenerationStatus.Reset();
    if (!bGenerateGeometry) { GenerationStatus=TEXT("Authoring master; geometry is generated in spatial sections."); return; }

    const float Length = PathSpline->GetSplineLength();
    if (Length < 1.f || PathSpline->GetNumberOfSplinePoints() < 2)
    {
        GenerationStatus = TEXT("At least two distinct spline points are required.");
        return;
    }
    const int32 Limit = FMath::Clamp(MaxGeneratedPieces, 1, HardPieceLimit);
    int64 ExpectedPieces = 0;
    for (const FHOESplineLayer& Layer : SplineLayers)
    {
        if (!Layer.Mesh) continue;
        const double Step = FMath::Max(10., double(Layer.SpacingCm));
        const double Raw = FHOESplineLayer::CountIntervals(Length, Step);
        if (!FMath::IsFinite(Raw) || Raw > Limit)
        {
            GenerationStatus = TEXT("Route exceeds the section piece budget; split it into smaller spatial sections.");
            return;
        }
        ExpectedPieces += Layer.Placement == EHOESplinePlacement::RepeatedMesh ? Layer.RepeatedCount(int32(Raw), PathSpline->IsClosedLoop()) : int64(Raw);
        if (ExpectedPieces > Limit)
        {
            GenerationStatus = TEXT("Route exceeds the section piece budget; split it into smaller spatial sections.");
            return;
        }
    }
    if (ExpectedPieces == 0)
    {
        GenerationStatus = TEXT("Assign at least one layer mesh.");
        return;
    }

    // Adjacent sections must not snap onto each other's generated geometry at their seams.
    FCollisionQueryParams RouteTraceParams(SCENE_QUERY_STAT(HOESplineTerrain), false, this);
    RouteTraceParams.AddIgnoredActor(this);
    if (!RouteId.IsNone())
    {
        for (TActorIterator<AHOEWorldSplineActor> It(GetWorld()); It; ++It)
        {
            if (It->RouteId == RouteId) RouteTraceParams.AddIgnoredActor(*It);
        }
    }

    auto LocationAt = [this, &RouteTraceParams](float Distance, const FHOESplineLayer& Layer)
    {
        const FTransform T = PathSpline->GetTransformAtDistanceAlongSpline(Distance, ESplineCoordinateSpace::Local, false);
        const FVector LocalPosition = T.TransformPosition(Layer.Offset);
        if (!Layer.bSnapLayerToTerrain) return LocalPosition;
        const FTransform& SplineTransform = PathSpline->GetComponentTransform();
        const FVector WorldPosition = SplineTransform.TransformPosition(LocalPosition);
        const double Reach = FMath::Clamp(double(Layer.TraceReachCm), 10., 100000.);
        FHitResult Hit;


        const FVector TraceStart = WorldPosition+FVector(0,0,Reach);
        const FVector TraceEnd = WorldPosition-FVector(0,0,Reach);
        if (!Layer.bLandscapeOnly)
        {
            if (GetWorld()->LineTraceSingleByChannel(Hit, TraceStart, TraceEnd, ECC_Visibility, RouteTraceParams) && Hit.bBlockingHit)
                return SplineTransform.InverseTransformPosition(Hit.ImpactPoint+FVector(0,0,Layer.GroundOffsetCm+Layer.Offset.Z));
        }
        else
        {
            // Single traces stop at blockers. Ignore encountered prop actors one at a time;
            // cap the number of attempts and fall back to the authored spline if no landscape exists.
            FCollisionQueryParams TerrainParams = RouteTraceParams;
            for (int32 Attempt=0; Attempt<32; ++Attempt)
            {
                if (!GetWorld()->LineTraceSingleByChannel(Hit, TraceStart, TraceEnd, ECC_Visibility, TerrainParams) || !Hit.bBlockingHit) break;
                AActor* HitActor = Hit.GetActor();
                if (!IsValid(HitActor)) break;
                if (HitActor->IsA<ALandscapeProxy>())
                    return SplineTransform.InverseTransformPosition(Hit.ImpactPoint+FVector(0,0,Layer.GroundOffsetCm+Layer.Offset.Z));
                TerrainParams.AddIgnoredActor(HitActor);
            }
        }
        return LocalPosition;
    };

    for (const FHOESplineLayer& Layer : SplineLayers)
    {
        if (!Layer.Mesh) continue;
        const float Step = FMath::Max(10.f, Layer.SpacingCm);
        const int32 Count = int32(FHOESplineLayer::CountIntervals(Length, Step));

        if (Layer.Placement == EHOESplinePlacement::RepeatedMesh)
        {
            UHierarchicalInstancedStaticMeshComponent* Instances = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
            Instances->CreationMethod = EComponentCreationMethod::UserConstructionScript;
            Instances->ComponentTags.Add(GeneratedTag);
            Instances->SetupAttachment(PathSpline);
            Instances->SetMobility(EComponentMobility::Static);
            Instances->SetStaticMesh(Layer.Mesh);
            if (Layer.MaterialOverride) Instances->SetMaterial(0,Layer.MaterialOverride);
            Instances->SetCollisionProfileName(Layer.CollisionProfile);
            Instances->RegisterComponent();
            const int32 Num = Layer.RepeatedCount(Count, PathSpline->IsClosedLoop());
            TArray<FTransform> Transforms;
            Transforms.Reserve(Num);
            for (int32 Index = 0; Index < Num; ++Index)
            {
                const float Distance = Layer.RepeatedDistance(Length, Count, Index);
                FTransform T = PathSpline->GetTransformAtDistanceAlongSpline(Distance, ESplineCoordinateSpace::Local, false);
                T.SetTranslation(LocationAt(Distance, Layer));
                T.ConcatenateRotation(Layer.RotationOffset.Quaternion());
                T.SetScale3D(Layer.Scale);
                Transforms.Add(T);
                ++GeneratedPieces;
            }
            Instances->AddInstances(Transforms,false,false,true);
        }
        else
        {
            for (int32 Index = 0; Index < Count; ++Index)
            {
                const float D0 = Length * float(Index) / float(Count);
                const float D1 = Length * float(Index + 1) / float(Count);
                const FVector Start = LocationAt(D0, Layer);
                const FVector End = LocationAt(D1, Layer);
                FVector T0 = PathSpline->GetDirectionAtDistanceAlongSpline(D0, ESplineCoordinateSpace::Local) * (D1-D0);
                FVector T1 = PathSpline->GetDirectionAtDistanceAlongSpline(D1, ESplineCoordinateSpace::Local) * (D1-D0);
                if (Layer.bSnapLayerToTerrain)
                {
                    const float Delta = FMath::Min(50.f, (D1-D0)*.25f);
                    auto TangentAt = [&](float D)
                    {
                        const FVector Before = LocationAt(FMath::Max(0.f,D-Delta),Layer);
                        const FVector After = LocationAt(FMath::Min(Length,D+Delta),Layer);
                        return (After-Before).GetSafeNormal()*(D1-D0);
                    };
                    const FVector GroundT0=TangentAt(D0);
                    const FVector GroundT1=TangentAt(D1);
                    if (!GroundT0.IsNearlyZero()) T0=GroundT0;
                    if (!GroundT1.IsNearlyZero()) T1=GroundT1;
                }
                USplineMeshComponent* Mesh = NewObject<USplineMeshComponent>(this);
                Mesh->CreationMethod = EComponentCreationMethod::UserConstructionScript;
                Mesh->ComponentTags.Add(GeneratedTag);
                Mesh->SetupAttachment(PathSpline);
                Mesh->SetMobility(EComponentMobility::Static);
                Mesh->SetStaticMesh(Layer.Mesh);
                if (Layer.MaterialOverride) Mesh->SetMaterial(0,Layer.MaterialOverride);
                Mesh->SetForwardAxis(Layer.ForwardAxis, false);
                const FVector2D CrossScale =
                    Layer.ForwardAxis == ESplineMeshAxis::X ? FVector2D(Layer.Scale.Y, Layer.Scale.Z) :
                    Layer.ForwardAxis == ESplineMeshAxis::Y ? FVector2D(Layer.Scale.X, Layer.Scale.Z) :
                    FVector2D(Layer.Scale.X, Layer.Scale.Y);
                Mesh->SetStartScale(CrossScale, false);
                Mesh->SetEndScale(CrossScale, false);
                Mesh->SetStartAndEnd(Start, T0, End, T1, false);
                Mesh->SetCollisionProfileName(Layer.CollisionProfile);
                Mesh->RegisterComponent();
                Mesh->UpdateMesh();
                ++GeneratedPieces;
            }
        }
    }
    GenerationStatus = FString::Printf(TEXT("%d generated pieces, %.1f m. No runtime tick."), GeneratedPieces, Length * .01f);
    if(IsRailValidationEnabled()&&!bRebuildingLastValidRail&&GeneratedPieces==ExpectedPieces)
    {
        LastValidRailPoints.Reset();for(int32 I=0;I<PathSpline->GetNumberOfSplinePoints();++I)LastValidRailPoints.Add(PathSpline->GetSplinePointAt(I,ESplineCoordinateSpace::Local));
        LastValidRailLayers=SplineLayers;bLastValidRailClosed=PathSpline->IsClosedLoop();
    }
}




