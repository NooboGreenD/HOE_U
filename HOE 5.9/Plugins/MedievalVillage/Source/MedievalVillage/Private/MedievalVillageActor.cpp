#include "MedievalVillageActor.h"

#include "MedievalVillageLayout.h"
#include "MedievalVillageMesh.h"
#include "MedievalVillageParameters.h"
#include "MedievalVillageTerrain.h"
#include "Components/SplineComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "Misc/CoreMisc.h"
#include "StructUtils/PropertyBag.h"

#if WITH_EDITOR
#include "LandscapeInfo.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInterface.h"
#include "ScopedTransaction.h"
#include "UObject/UnrealType.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogMedievalVillage, Log, All);

namespace
{
    template <typename T>
    bool SetParameterIfPresent(UPCGGraphInstance* Graph, const FName Name, const T& Value)
    {
        if (!Graph || !Graph->GetUserParametersStruct() || !Graph->GetUserParametersStruct()->FindPropertyDescByName(Name))
        {
            return false;
        }

        const auto Current = Graph->GetGraphParameter<T>(Name);
        if (!Current.HasError() && Current.GetValue() == Value)
        {
            return true;
        }

        return Graph->SetGraphParameter(Name, Value) == EPropertyBagResult::Success;
    }

    template <typename TEnum>
    bool SetEnvironmentEnum(UPCGGraphInstance* Graph, const FName Name, TEnum Value)
    {
        if (!Graph || !Graph->GetUserParametersStruct() || !Graph->GetUserParametersStruct()->FindPropertyDescByName(Name)) return false;
        const auto Current = Graph->GetUserParametersStruct()->GetValueEnum<TEnum>(Name);
        if (!Current.HasError() && Current.GetValue() == Value) return true;
        return Graph->SetGraphParameter(Name, static_cast<uint64>(Value), StaticEnum<TEnum>()) == EPropertyBagResult::Success;
    }

    bool SetFormatParameter(UPCGGraphInstance* Graph, const FName Name, EVillageSettlementFormat Value)
    {
        if (!Graph || !Graph->GetUserParametersStruct() || !Graph->GetUserParametersStruct()->FindPropertyDescByName(Name)) return false;
        const auto Current = Graph->GetUserParametersStruct()->GetValueEnum<EVillageSettlementFormat>(Name);
        if (!Current.HasError() && Current.GetValue() == Value) return true;
        return Graph->SetGraphParameter(Name, static_cast<uint64>(Value), StaticEnum<EVillageSettlementFormat>()) == EPropertyBagResult::Success;
    }

    MedievalVillage::Layout::FSettings ActorSettings(const AMedievalVillageActor& Actor)
    {
        MedievalVillage::Layout::FSettings Out;
        Out.Format = static_cast<MedievalVillage::Layout::EFormat>(static_cast<uint8>(Actor.SettlementFormat));
        Out.HouseCount = Actor.HouseCount;
        Out.TreeCount = Actor.TreeCount;
        Out.Radius = Actor.VillageRadius;
        Out.HouseScale = Actor.HouseScale;
        Out.TreeScale = Actor.TreeScale;
        Out.TowerScale = Actor.TowerScale;
        Out.WellScale = Actor.WellScale;
        Out.FenceScale = Actor.FenceScale;
        Out.Seed = Actor.Seed;
        Out.bGround = Actor.bIncludeGround;
        Out.bRoads = Actor.bIncludeRoads;
        Out.bTower = Actor.bIncludeTower;
        Out.bWell = Actor.bIncludeWell;
        Out.bTrees = Actor.bIncludeTrees;
        Out.bFences = Actor.bIncludeFences;
        Out.bProps = Actor.bIncludeProps;
        Out.bDetails = Actor.bIncludeDetails;
        Out.bInteriors = Actor.bIncludeInteriors;
        Out.bStreetDetails = Actor.bIncludeStreetDetails;
        Out.SettlementDensity = Actor.SettlementDensity;
        Out.DetailDensity = Actor.DetailDensity;
        Out.bCourtyards = Actor.bIncludeCourtyards;
        Out.bStreetFurniture = Actor.bIncludeStreetFurniture;
        Out.bInteriorClutter = Actor.bIncludeInteriorClutter;
        Out.bRoofDetails = Actor.bIncludeRoofDetails;
        Out.bRoofMeshCustom = !Actor.RoofMesh.IsNull();
        Out.ArchitectureStyle = static_cast<MedievalVillage::Layout::EArchitectureStyle>(static_cast<uint8>(Actor.ArchitectureStyle));
        Out.bWallMeshCustom = !Actor.WallMesh.IsNull();
        Out.bHouseWhole = !Actor.HouseMesh.IsNull();
        Out.bTowerWhole = !Actor.TowerMesh.IsNull();
        Out.bWellWhole = !Actor.WellMesh.IsNull();
        Out.bTreeWhole = !Actor.TreeMesh.IsNull();
        Out.bFenceWhole = !Actor.FenceMesh.IsNull();
        Out.DistrictCount = Actor.DistrictCount;
        Out.CityFloors = Actor.CityFloors;
        Out.StreetWidth = Actor.StreetWidth;
        Out.LayoutJitter = Actor.LayoutJitter;
        Out.bCityWalls = Actor.bIncludeCityWalls;
        Out.bCityLandmarks = Actor.bIncludeCityLandmarks;
        Out.bWater = Actor.bIncludeWater;
        Out.bRail = Actor.bIncludeRail;
        Out.bVeins = Actor.bIncludeVeins;
        Out.bLandmarkWhole = !Actor.LandmarkMesh.IsNull();
        Out.bStationWhole = !Actor.StationMesh.IsNull();
        Out.bCraneWhole = !Actor.CraneMesh.IsNull();
        Out.bKilnWhole = !Actor.KilnMesh.IsNull();
        Out.bMastWhole = !Actor.MastMesh.IsNull();
        Out.bFireRedoubtWhole = !Actor.FireRedoubtMesh.IsNull();
        Out.bSpireWhole = !Actor.SpireMesh.IsNull();
        Out.bMillWhole = !Actor.MillMesh.IsNull();
        Out.bMineWhole = !Actor.MineMesh.IsNull();
        Out.bHospitalWhole = !Actor.HospitalMesh.IsNull();
        Out.bUseStreetSplines = Actor.bUseStreetSplines;
        Out.bUseStreetSpline2 = Actor.bUseStreetSpline2;
        Out.bUseStreetSpline3 = Actor.bUseStreetSpline3;
        Out.bUseStreamSpline = Actor.bUseStreamSpline;
        Out.bReplaceProceduralRoads = Actor.bReplaceProceduralRoads;
        Out.bReplaceProceduralWater = Actor.bReplaceProceduralWater;
        Out.bStreamBridges = Actor.bStreamBridges;
        Out.bHistoricalLayout = Actor.bHistoricalLayout;
        Out.bAlignHousesToStreets = Actor.bAlignHousesToStreets;
        Out.bRealisticHouseScale = Actor.bRealisticHouseScale;
        Out.bHideGroundOnLandscape = Actor.bHideGroundOnLandscape;
        Out.LandscapeMode = static_cast<MedievalVillage::Layout::ELandscapeMode>(static_cast<uint8>(Actor.LandscapeMode));
        Out.LandscapeOffset = Actor.LandscapeOffset;
        Out.LandscapeSampleStep = Actor.LandscapeSampleStep;
        Out.MaxSlopeDegrees = Actor.MaxSlopeDegrees;
        Out.SplineSampleStep = Actor.SplineSampleStep;
        Out.StreamWidth = Actor.StreamWidth;
        Out.StreamDepth = Actor.StreamDepth;
        Out.StreamBankWidth = Actor.StreamBankWidth;
        Out.HousePathClearance = Actor.HousePathClearance;
        Out.DeformationMode = static_cast<MedievalVillage::Layout::EDeformationMode>(static_cast<uint8>(Actor.DeformationMode));
        Out.DeformationBlendWidth = Actor.DeformationBlendWidth;
        Out.BuildingPadRadius = Actor.BuildingPadRadius;
        Out.FlattenHeightOffset = Actor.FlattenHeightOffset;
        Out.DistrictTypes[0] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType1));
        Out.DistrictTypes[1] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType2));
        Out.DistrictTypes[2] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType3));
        Out.DistrictTypes[3] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType4));
        Out.DistrictTypes[4] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType5));
        Out.DistrictTypes[5] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType6));
        Out.DistrictTypes[6] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType7));
        Out.DistrictTypes[7] = static_cast<MedievalVillage::Layout::EDistrictType>(static_cast<uint8>(Actor.DistrictType8));
        Out.DistrictHouseMeshes[0] = !Actor.DistrictHouseMesh1.IsNull();
        Out.DistrictHouseMeshes[1] = !Actor.DistrictHouseMesh2.IsNull();
        Out.DistrictHouseMeshes[2] = !Actor.DistrictHouseMesh3.IsNull();
        Out.DistrictHouseMeshes[3] = !Actor.DistrictHouseMesh4.IsNull();
        Out.DistrictHouseMeshes[4] = !Actor.DistrictHouseMesh5.IsNull();
        Out.DistrictHouseMeshes[5] = !Actor.DistrictHouseMesh6.IsNull();
        Out.DistrictHouseMeshes[6] = !Actor.DistrictHouseMesh7.IsNull();
        Out.DistrictHouseMeshes[7] = !Actor.DistrictHouseMesh8.IsNull();
        Out.HouseVariants[0] = !Actor.HouseVariantMesh1.IsNull();
        Out.HouseVariants[1] = !Actor.HouseVariantMesh2.IsNull();
        Out.HouseVariants[2] = !Actor.HouseVariantMesh3.IsNull();
        Out.HouseVariants[3] = !Actor.HouseVariantMesh4.IsNull();
        Out.bHouseFloorWhole = !Actor.HouseFloorMesh.IsNull();
        Out.bHouseRoofWhole = !Actor.HouseRoofMesh.IsNull();
        MedievalVillage::Mesh::ReadModules(Actor.CityWallMesh, Actor.WallMesh, Actor.RoadMesh, Out);

        return MedievalVillage::Layout::Sanitize(Out);
    }

    void ReadActorSplines(const AMedievalVillageActor& Actor, MedievalVillage::Layout::FSettings& Out)
    {
        const FTransform Transform = Actor.GetActorTransform();
        if (Out.bUseStreetSplines) Out.Streets.push_back(MedievalVillage::Terrain::ReadSpline(Actor.StreetSpline, Transform, Out.SplineSampleStep));
        if (Out.bUseStreetSpline2) Out.Streets.push_back(MedievalVillage::Terrain::ReadSpline(Actor.StreetSpline2, Transform, Out.SplineSampleStep));
        if (Out.bUseStreetSpline3) Out.Streets.push_back(MedievalVillage::Terrain::ReadSpline(Actor.StreetSpline3, Transform, Out.SplineSampleStep));
        if (Out.bUseStreamSpline) Out.Stream = MedievalVillage::Terrain::ReadSpline(Actor.StreamSpline, Transform, Out.SplineSampleStep);
    }

#if WITH_EDITOR
    ALandscape* CreateOwnLandscape(AMedievalVillageActor& Actor);
#endif

    ALandscape* ResolveActorLandscape(AMedievalVillageActor& Actor)
    {
        if (ALandscape* Explicit = Actor.LandscapeActor.LoadSynchronous()) return Explicit;
        TArray<TWeakObjectPtr<ALandscapeProxy>> Landscapes;
        MedievalVillage::Terrain::FindLandscapes(Actor.GetWorld(), Landscapes);
        TSet<ALandscape*> Unique;
        for (const TWeakObjectPtr<ALandscapeProxy>& Weak : Landscapes)
        {
            if (ALandscapeProxy* Proxy = Weak.Get())
            {
                if (ALandscape* Landscape = Proxy->GetLandscapeActor()) Unique.Add(Landscape);
                float Height = 0.0f;
                TArray<TWeakObjectPtr<ALandscapeProxy>> One; One.Add(Weak);
                if (MedievalVillage::Terrain::SampleLandscapeHeight(One, Actor.GetActorLocation(), Height)) return Proxy->GetLandscapeActor();
            }
        }
        if (Unique.Num() == 1) for (ALandscape* Landscape : Unique) return Landscape;
#if WITH_EDITOR
        // No ready Landscape: the opt-in spawns a flat city-sized base instead.
        if (Actor.bCreateOwnLandscape) return CreateOwnLandscape(Actor);
#endif
        return nullptr;
    }

    bool IsEditorWorld(const UWorld* World)
    {
#if WITH_EDITOR
        return World && World->WorldType == EWorldType::Editor;
#else
        return false;
#endif
    }

#if WITH_EDITOR
    ALandscape* CreateOwnLandscape(AMedievalVillageActor& Actor)
    {
        UWorld* World = Actor.GetWorld();
        if (!IsEditorWorld(World)) return nullptr;
        if (ALandscape* Existing = Actor.GeneratedLandscape.LoadSynchronous()) return Existing;
        const MedievalVillage::Layout::FSettings Settings = ActorSettings(Actor);
        // The base covers the ground disc: a 2.6 x radius square centred on the actor.
        const float Side = Settings.Radius * 2.6f;
        int32 Section = 63;
        int32 Components = FMath::CeilToInt(Side / (Section * 100.0f));
        while (Components > 20 && Section < 511)
        {
            Section = Section * 2 + 1;
            Components = FMath::CeilToInt(Side / (Section * 100.0f));
        }
        Components = FMath::Clamp(Components, 1, 20);
        const int32 SizeX = Components * Section + 1;
        const int32 SizeY = SizeX;
        // Flat base: the mid height value is zero local height.
        TArray<uint16> HeightData;
        HeightData.Init(32768, SizeX * SizeY);
        TMap<FGuid, TArray<uint16>> HeightDataPerLayers;
        HeightDataPerLayers.Add(FGuid(), MoveTemp(HeightData));
        TMap<FGuid, TArray<FLandscapeImportLayerInfo>> MaterialLayerDataPerLayers;
        MaterialLayerDataPerLayers.Add(FGuid(), TArray<FLandscapeImportLayerInfo>());
        FScopedTransaction Transaction(NSLOCTEXT("MedievalVillage", "CreateBaseLandscape", "Create Medieval Village base Landscape"));
        const float Covered = static_cast<float>(Components * Section) * 100.0f;
        const FVector Origin(Actor.GetActorLocation().X - Covered * 0.5f, Actor.GetActorLocation().Y - Covered * 0.5f, Actor.GetActorLocation().Z);
        ALandscape* Landscape = World->SpawnActor<ALandscape>(ALandscape::StaticClass(), FTransform(FRotator::ZeroRotator, Origin), FActorSpawnParameters());
        if (!Landscape) { Transaction.Cancel(); return nullptr; }
        // Edit layers stay enabled so Apply Landscape Deformation can write its own
        // layer; 5.7 dropped the bCanHaveLayersContent switch, every landscape has them.
        Landscape->LandscapeMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/MedievalVillage/Materials/M_VillageGround.M_VillageGround"));
        Landscape->SetActorLabel(FString::Printf(TEXT("%s Base Landscape"), *Actor.GetActorLabel()));
        // Import's edit-layer view lost its default argument: an empty view is what
        // the New Landscape editor button passes and it creates the default layer.
        Landscape->Import(FGuid::NewGuid(), 0, 0, SizeX - 1, SizeY - 1, 1, Section, HeightDataPerLayers, nullptr, MaterialLayerDataPerLayers, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>());
        Landscape->StaticLightingLOD = FMath::DivideAndRoundUp(FMath::CeilLogTwo((SizeX * SizeY) / (2048 * 2048) + 1), static_cast<uint32>(2));
        if (ULandscapeInfo* Info = Landscape->GetLandscapeInfo()) Info->UpdateLayerInfoMap(Landscape);
        Landscape->RegisterAllComponents();
        FPropertyChangedEvent MaterialPropertyChangedEvent(FindFieldChecked<FProperty>(Landscape->GetClass(), FName("LandscapeMaterial")));
        Landscape->PostEditChangeProperty(MaterialPropertyChangedEvent);
        Landscape->PostEditChange();
        Actor.GeneratedLandscape = Landscape;
        Actor.LandscapeActor = Landscape;
        UE_LOG(LogMedievalVillage, Log, TEXT("Created base Landscape (%d x %d quads) under %s."), SizeX, SizeY, *Actor.GetActorLabel());
        return Landscape;
    }
#endif
}

AMedievalVillageActor::AMedievalVillageActor()
{
    PrimaryActorTick.bCanEverTick = false;
    bRunConstructionScriptOnDrag = false;

    VillageBounds = CreateDefaultSubobject<UBoxComponent>(TEXT("VillageBounds"));
    RootComponent = VillageBounds;
    VillageBounds->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    VillageBounds->SetGenerateOverlapEvents(false);
    VillageBounds->SetMobility(EComponentMobility::Movable);
    VillageBounds->SetHiddenInGame(true);
    VillageBounds->ShapeColor = FColor(190, 115, 45);
    VillageBounds->bDrawOnlyIfSelected = true;
    VillageBounds->InitBoxExtent(FVector(2350.0f, 2350.0f, 850.0f));

    PCG = CreateDefaultSubobject<UPCGComponent>(TEXT("VillagePCG"));
    PCG->GenerationTrigger = EPCGComponentGenerationTrigger::GenerateOnDemand;
    PCG->Seed = Seed;
    PCG->bGenerateOnDropWhenTriggerOnDemand = false;
    PCG->bIsComponentPartitioned = false;
#if WITH_EDITORONLY_DATA
    PCG->bRegenerateInEditor = false;
#endif

    StreetSpline = CreateDefaultSubobject<USplineComponent>(TEXT("StreetSpline"));
    StreetSpline2 = CreateDefaultSubobject<USplineComponent>(TEXT("StreetSpline2"));
    StreetSpline3 = CreateDefaultSubobject<USplineComponent>(TEXT("StreetSpline3"));
    StreamSpline = CreateDefaultSubobject<USplineComponent>(TEXT("StreamSpline"));
    for (USplineComponent* Spline : {StreetSpline.Get(), StreetSpline2.Get(), StreetSpline3.Get(), StreamSpline.Get()})
    {
        Spline->SetupAttachment(VillageBounds);
        Spline->SetMobility(EComponentMobility::Movable);
        Spline->ClearSplinePoints(false);
#if WITH_EDITORONLY_DATA
        Spline->EditorUnselectedSplineSegmentColor = Spline == StreamSpline ? FLinearColor(0.08f, 0.65f, 0.85f) : FLinearColor(0.95f, 0.55f, 0.15f);
        Spline->EditorSelectedSplineSegmentColor = Spline == StreamSpline ? FLinearColor(0.20f, 0.85f, 1.0f) : FLinearColor(1.0f, 0.80f, 0.25f);
#endif
    }

    GraphAsset = TSoftObjectPtr<UPCGGraphInterface>(FSoftObjectPath(MedievalVillage::Parameters::GraphObject));
}

void AMedievalVillageActor::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);
    if (HasAnyFlags(RF_ClassDefaultObject))
    {
        return;
    }

    UpdateBounds();
    ConfigurePCG();
#if WITH_EDITOR
    BindSplineDelegates();
#endif
    if (bAutoGenerate && bGenerationEnabled)
    {
        RequestGeneration();
    }
}

void AMedievalVillageActor::BeginPlay()
{
    Super::BeginPlay();
    ConfigurePCG();
    if (bAutoGenerate && bGenerationEnabled)
    {
        RunGeneration();
    }
}

void AMedievalVillageActor::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
#if WITH_EDITOR
    UnbindSplineDelegates();
    if (bTickerScheduled)
    {
        FTSTicker::RemoveTicker(GenerationTicker);
        bTickerScheduled = false;
    }
#endif
    Super::EndPlay(EndPlayReason);
}

void AMedievalVillageActor::BeginDestroy()
{
#if WITH_EDITOR
    UnbindSplineDelegates();
    if (bTickerScheduled)
    {
        FTSTicker::RemoveTicker(GenerationTicker);
        bTickerScheduled = false;
    }
#endif
    Super::BeginDestroy();
}

#if WITH_EDITOR
void AMedievalVillageActor::PostEditChangeProperty(FPropertyChangedEvent& PropertyChangedEvent)
{
    Super::PostEditChangeProperty(PropertyChangedEvent);
    if (PropertyChangedEvent.ChangeType == EPropertyChangeType::Interactive)
    {
        return;
    }

    UpdateBounds();
    ConfigurePCG();
    if (bAutoGenerate && bGenerationEnabled)
    {
        RequestGeneration();
    }
}

void AMedievalVillageActor::PostEditMove(bool bFinished)
{
    Super::PostEditMove(bFinished);
    if (bFinished && bAutoGenerate && bGenerationEnabled)
    {
        RequestGeneration();
    }
}
#endif

#if WITH_EDITOR
void AMedievalVillageActor::PostEditChangeChainProperty(FPropertyChangedChainEvent& PropertyChangedEvent)
{
    Super::PostEditChangeChainProperty(PropertyChangedEvent);
    if (PropertyChangedEvent.ChangeType != EPropertyChangeType::Interactive) OnSplineChanged();
}

void AMedievalVillageActor::BindSplineDelegates()
{
    if (!IsEditorWorld(GetWorld())) return;
    const TArray<USplineComponent*> Splines = {StreetSpline.Get(), StreetSpline2.Get(), StreetSpline3.Get(), StreamSpline.Get()};
    if (BoundSplines.Num() == Splines.Num() && BoundSplines[0].Get() == Splines[0] && BoundSplines[1].Get() == Splines[1] && BoundSplines[2].Get() == Splines[2] && BoundSplines[3].Get() == Splines[3]) return;
    UnbindSplineDelegates();
    for (USplineComponent* Spline : Splines)
    {
        if (!Spline) continue;
        BoundSplines.Add(Spline);
        PRAGMA_DISABLE_EXPERIMENTAL_WARNINGS
        SplineDelegateHandles.Add(Spline->GetOnSplineChanged().AddUObject(this, &AMedievalVillageActor::OnSplineChanged));
        PRAGMA_ENABLE_EXPERIMENTAL_WARNINGS
    }
}

void AMedievalVillageActor::UnbindSplineDelegates()
{
    for (int32 Index = 0; Index < BoundSplines.Num() && Index < SplineDelegateHandles.Num(); ++Index)
    {
        if (USplineComponent* Spline = BoundSplines[Index].Get())
        {
            PRAGMA_DISABLE_EXPERIMENTAL_WARNINGS
            Spline->GetOnSplineChanged().Remove(SplineDelegateHandles[Index]);
            PRAGMA_ENABLE_EXPERIMENTAL_WARNINGS
        }
    }
    BoundSplines.Reset();
    SplineDelegateHandles.Reset();
}

void AMedievalVillageActor::OnSplineChanged()
{
    if (!IsEditorWorld(GetWorld()) || HasAnyFlags(RF_ClassDefaultObject)) return;
    UpdateBounds();
    if (bAutoGenerate && bGenerationEnabled) RequestGeneration();
}
#else
void AMedievalVillageActor::BindSplineDelegates() {}
void AMedievalVillageActor::UnbindSplineDelegates() {}
void AMedievalVillageActor::OnSplineChanged() {}
#endif

bool AMedievalVillageActor::ConfigurePCG()
{
    if (!PCG || GraphAsset.IsNull())
    {
        return false;
    }

    UPCGGraphInterface* Graph = GraphAsset.LoadSynchronous();
    if (!Graph)
    {
        return false;
    }

    if (UPCGGraphInstance* Instance = PCG->GetGraphInstance())
    {
        if (Instance->Graph != Graph)
        {
            PCG->SetGraphLocal(Graph);
        }
    }
    else
    {
        return false;
    }

    UPCGGraphInstance* Instance = PCG->GetGraphInstance();
    if (!Instance)
    {
        return false;
    }

    if (PCG->Seed != Seed)
    {
        PCG->Seed = Seed;
    }

    const MedievalVillage::Layout::FSettings Safe = ActorSettings(*this);

    SetFormatParameter(Instance, MedievalVillage::Parameters::SettlementFormat, static_cast<EVillageSettlementFormat>(static_cast<uint8>(Safe.Format)));
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseCount, Safe.HouseCount);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TreeCount, Safe.TreeCount);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::VillageRadius, Safe.Radius);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseScale, Safe.HouseScale);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TreeScale, Safe.TreeScale);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TowerScale, Safe.TowerScale);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::WellScale, Safe.WellScale);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::FenceScale, Safe.FenceScale);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictCount, Safe.DistrictCount);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CityFloors, Safe.CityFloors);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::StreetWidth, Safe.StreetWidth);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::LayoutJitter, Safe.LayoutJitter);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeCityWalls, bIncludeCityWalls);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeCityLandmarks, bIncludeCityLandmarks);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeWater, bIncludeWater);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeRail, bIncludeRail);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeVeins, bIncludeVeins);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeGround, bIncludeGround);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeRoads, bIncludeRoads);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeTower, bIncludeTower);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeWell, bIncludeWell);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeTrees, bIncludeTrees);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeFences, bIncludeFences);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeProps, bIncludeProps);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeDetails, bIncludeDetails);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeInteriors, bIncludeInteriors);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeStreetDetails, bIncludeStreetDetails);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::ArchitectureStyle, ArchitectureStyle);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::SettlementDensity, Safe.SettlementDensity);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DetailDensity, Safe.DetailDensity);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeCourtyards, bIncludeCourtyards);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeStreetFurniture, bIncludeStreetFurniture);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeInteriorClutter, bIncludeInteriorClutter);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IncludeRoofDetails, bIncludeRoofDetails);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::UseDefaultMaterials, bUseDefaultMaterials);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseMesh, HouseMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::WallMesh, WallMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::RoofMesh, RoofMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TowerMesh, TowerMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TowerRoofMesh, TowerRoofMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::WellMesh, WellMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TreeMesh, TreeMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TrunkMesh, TrunkMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CanopyMesh, CanopyMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::FenceMesh, FenceMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::PropMesh, PropMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::GroundMesh, GroundMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::RoadMesh, RoadMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::PlazaMesh, PlazaMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CityWallMesh, CityWallMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CityGateMesh, CityGateMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CityTowerMesh, CityTowerMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictPlazaMesh, DistrictPlazaMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::LandmarkMesh, LandmarkMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::ChapelMesh, ChapelMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::IndustrialMesh, IndustrialMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CivicMesh, CivicMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::WaterMesh, WaterMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::BridgeMesh, BridgeMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DockMesh, DockMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::RailMesh, RailMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::MarketStallMesh, MarketStallMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::VeinMesh, VeinMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CanalBankMesh, CanalBankMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::TerraceMesh, TerraceMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::StationMesh, StationMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::CraneMesh, CraneMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::KilnMesh, KilnMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::MastMesh, MastMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::FireRedoubtMesh, FireRedoubtMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::SpireMesh, SpireMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::MillMesh, MillMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::MineMesh, MineMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HospitalMesh, HospitalMesh.ToSoftObjectPath());

    SetParameterIfPresent(Instance, MedievalVillage::Parameters::UseStreetSplines, bUseStreetSplines);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::UseStreetSpline2, bUseStreetSpline2);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::UseStreetSpline3, bUseStreetSpline3);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::UseStreamSpline, bUseStreamSpline);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::ReplaceProceduralRoads, bReplaceProceduralRoads);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::ReplaceProceduralWater, bReplaceProceduralWater);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::StreamBridges, bStreamBridges);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HistoricalLayout, bHistoricalLayout);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::AlignHousesToStreets, bAlignHousesToStreets);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::RealisticHouseScale, bRealisticHouseScale);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HideGroundOnLandscape, bHideGroundOnLandscape);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::LandscapeMode, LandscapeMode);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::LandscapeOffset, LandscapeOffset);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::LandscapeSampleStep, LandscapeSampleStep);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::MaxSlopeDegrees, MaxSlopeDegrees);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::SplineSampleStep, SplineSampleStep);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::StreamWidth, StreamWidth);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::StreamDepth, StreamDepth);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::StreamBankWidth, StreamBankWidth);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HousePathClearance, HousePathClearance);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DeformationMode, DeformationMode);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DeformationBlendWidth, DeformationBlendWidth);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::BuildingPadRadius, BuildingPadRadius);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::FlattenHeightOffset, FlattenHeightOffset);
    if (bCreateOwnLandscape)
    {
        // Spawns the city-sized base Landscape when the village has none; the pointer is forwarded below.
        ResolveActorLandscape(*this);
    }
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::LandscapeActor, LandscapeActor.ToSoftObjectPath());
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType1, DistrictType1);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType2, DistrictType2);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType3, DistrictType3);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType4, DistrictType4);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType5, DistrictType5);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType6, DistrictType6);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType7, DistrictType7);
    SetEnvironmentEnum(Instance, MedievalVillage::Parameters::DistrictType8, DistrictType8);
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh1, DistrictHouseMesh1.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh2, DistrictHouseMesh2.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh3, DistrictHouseMesh3.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh4, DistrictHouseMesh4.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh5, DistrictHouseMesh5.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh6, DistrictHouseMesh6.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh7, DistrictHouseMesh7.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::DistrictHouseMesh8, DistrictHouseMesh8.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseVariantMesh1, HouseVariantMesh1.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseVariantMesh2, HouseVariantMesh2.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseVariantMesh3, HouseVariantMesh3.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseVariantMesh4, HouseVariantMesh4.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseFloorMesh, HouseFloorMesh.ToSoftObjectPath());
    SetParameterIfPresent(Instance, MedievalVillage::Parameters::HouseRoofMesh, HouseRoofMesh.ToSoftObjectPath());
    return true;
}

void AMedievalVillageActor::UpdateBounds()
{
    if (!VillageBounds)
    {
        return;
    }

    const MedievalVillage::Layout::FSettings Safe = ActorSettings(*this);
    const float Radius = Safe.Radius * 1.30f;
    float Height = FMath::Max(450.0f, 850.0f * Safe.TowerScale);
    Height = FMath::Max(Height, (400.0f + static_cast<float>(MedievalVillage::Layout::FloorsFor(Safe) - 1) * 265.0f) * Safe.HouseScale + 150.0f);
    if (Safe.Format == MedievalVillage::Layout::EFormat::CityTerraces) Height += 180.0f * static_cast<float>(FMath::Max(0, Safe.DistrictCount - 1));
    if (Safe.Format == MedievalVillage::Layout::EFormat::CityCapitalVertical) Height += 180.0f * static_cast<float>(MedievalVillage::Layout::CapitalTiers(Safe.DistrictCount) - 1);
    if (Safe.Format == MedievalVillage::Layout::EFormat::CityHarbor) Height += 240.0f;
    if (Safe.Format == MedievalVillage::Layout::EFormat::VillageMarsh) Height += 140.0f;
    if (Safe.bCityLandmarks)
    {
        if (Safe.Format == MedievalVillage::Layout::EFormat::TownKapishcheRing || Safe.Format == MedievalVillage::Layout::EFormat::TownKapishcheCamps) Height = FMath::Max(Height, 15000.0f);
        if (Safe.Format == MedievalVillage::Layout::EFormat::CityOkoCathedral) Height = FMath::Max(Height, 6000.0f);
        if (Safe.Format == MedievalVillage::Layout::EFormat::CityCapital || MedievalVillage::Layout::IsWaltLarge(Safe.Format)) Height = FMath::Max(Height, 12000.0f);
        if (Safe.Format == MedievalVillage::Layout::EFormat::CityCapitalVertical) Height = FMath::Max(Height, 9000.0f + 180.0f * static_cast<float>(MedievalVillage::Layout::CapitalTiers(Safe.DistrictCount) - 1));
        if (Safe.Format == MedievalVillage::Layout::EFormat::TownSteppeRing || Safe.Format == MedievalVillage::Layout::EFormat::VillageSteppeMill) Height = FMath::Max(Height, 6000.0f);
        if (MedievalVillage::Layout::IsPristan(Safe.Format)) Height = FMath::Max(Height, 3500.0f);
    }
    float MaxX = Radius, MaxY = Radius;
    MedievalVillage::Layout::FSettings WithSplines = Safe;
    ReadActorSplines(*this, WithSplines);
    for (const MedievalVillage::Layout::FPath& Path : WithSplines.Streets)
    {
        for (const MedievalVillage::Layout::FVector3& P : Path.Points) { MaxX = FMath::Max(MaxX, FMath::Abs(P.X) + Safe.StreetWidth); MaxY = FMath::Max(MaxY, FMath::Abs(P.Y) + Safe.StreetWidth); Height = FMath::Max(Height, FMath::Abs(P.Z) + 450.0f); }
    }
    for (const MedievalVillage::Layout::FVector3& P : WithSplines.Stream.Points) { MaxX = FMath::Max(MaxX, FMath::Abs(P.X) + Safe.StreamWidth); MaxY = FMath::Max(MaxY, FMath::Abs(P.Y) + Safe.StreamWidth); Height = FMath::Max(Height, FMath::Abs(P.Z) + 450.0f); }
    if (Safe.LandscapeMode != MedievalVillage::Layout::ELandscapeMode::None) Height = FMath::Max(Height, FMath::Abs(Safe.LandscapeOffset) + 450.0f);
    VillageBounds->SetBoxExtent(FVector(MaxX, MaxY, Height), false);
}

void AMedievalVillageActor::RequestGeneration(bool bManual)
{
#if WITH_EDITOR
    if (IsEditorWorld(GetWorld()) && !bIsEditorPreviewActor && !HasAnyFlags(RF_ClassDefaultObject))
    {
        if (bTickerScheduled)
        {
            if (bManual)
            {
                bManualGenerationPending = true;
            }
            return;
        }

        bManualGenerationPending = bManual;
        bTickerScheduled = true;
        GenerationAttempts = 0;
        const TWeakObjectPtr<AMedievalVillageActor> WeakThis(this);
        GenerationTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([WeakThis](float)
        {
            AMedievalVillageActor* Actor = WeakThis.Get();
            if (!Actor || !IsValid(Actor))
            {
                return false;
            }

            if (!Actor->bGenerationEnabled || (!Actor->bAutoGenerate && !Actor->bManualGenerationPending))
            {
                Actor->bTickerScheduled = false;
                Actor->bManualGenerationPending = false;
                return false;
            }

            if (!Actor->ConfigurePCG())
            {
                if (++Actor->GenerationAttempts < 20)
                {
                    return true;
                }
                UE_LOG(LogMedievalVillage, Warning, TEXT("PCG graph is missing. Run Village.CreateAssets in the editor console, then click Generate Village."));
                Actor->bTickerScheduled = false;
                Actor->bManualGenerationPending = false;
                return false;
            }

            if (Actor->PCG->IsGenerating() || Actor->PCG->IsCleaningUp())
            {
                return true;
            }

            Actor->bTickerScheduled = false;
            Actor->bManualGenerationPending = false;
            Actor->RunGeneration();
            return false;
        }), 0.10f);
        return;
    }
#endif

    RunGeneration();
}

void AMedievalVillageActor::RunGeneration()
{
    if (!PCG || !ConfigurePCG())
    {
        UE_LOG(LogMedievalVillage, Warning, TEXT("Cannot generate village: PCG graph is not assigned or not found (%s). Run Village.CreateAssets in the editor."), *GraphAsset.ToString());
        return;
    }

    if (PCG->IsGenerating())
    {
        return;
    }

#if WITH_EDITOR
    if (bAutoDeformLandscape && IsEditorWorld(GetWorld()))
    {
        bDeformationInGeneration = true;
        ApplyLandscapeDeformation();
        bDeformationInGeneration = false;
    }
#endif
    PCG->bActivated = true;
    PCG->GenerateLocal(true);
}

void AMedievalVillageActor::ApplyLandscapeDeformation()
{
#if WITH_EDITOR
    if (!IsEditorWorld(GetWorld())) { UE_LOG(LogMedievalVillage, Warning, TEXT("Landscape deformation is editor-only.")); return; }
    ALandscape* Landscape = ResolveActorLandscape(*this);
    if (!Landscape) { UE_LOG(LogMedievalVillage, Warning, TEXT("No Landscape found. Assign LandscapeActor or place the village over a Landscape.")); return; }
    MedievalVillage::Layout::FSettings Settings = ActorSettings(*this);
    ReadActorSplines(*this, Settings);
    std::vector<MedievalVillage::Layout::FItem> Items;
    MedievalVillage::Layout::Build(Settings, [&Items](const MedievalVillage::Layout::FItem& Item) { Items.push_back(Item); });
    FString Error;
    const FName LayerName(*FString::Printf(TEXT("MedievalVillage_%s"), *GetName()));
    if (!MedievalVillage::Terrain::ApplyDeformation(Landscape, LandscapeLayerGuid, LayerName, Settings, Items, GetActorTransform(), this, Error))
    {
        UE_LOG(LogMedievalVillage, Warning, TEXT("Landscape deformation failed: %s"), *Error);
    }
    else if (!bDeformationInGeneration && Settings.DeformationMode != MedievalVillage::Layout::EDeformationMode::None && bAutoGenerate && bGenerationEnabled)
    {
        // Refresh collision/height data before the next PCG projection.
        RequestGeneration();
    }
#else
    UE_LOG(LogMedievalVillage, Warning, TEXT("Landscape deformation is editor-only."));
#endif
}

void AMedievalVillageActor::GenerateVillage()
{
    Modify();
    bGenerationEnabled = true;
    if (IsEditorWorld(GetWorld()))
    {
        RequestGeneration(true);
    }
    else
    {
        RunGeneration();
    }
}

void AMedievalVillageActor::ClearVillage()
{
    Modify();
    bGenerationEnabled = false;
    if (PCG)
    {
        if (PCG->IsGenerating())
        {
            PCG->CancelGeneration();
        }
        PCG->CleanupLocal(true);
    }
    DestroyGeneratedLandscape();
}

void AMedievalVillageActor::DestroyGeneratedLandscape()
{
#if WITH_EDITOR
    ALandscape* Generated = GeneratedLandscape.LoadSynchronous();
    GeneratedLandscape.Reset();
    if (LandscapeActor.LoadSynchronous() == Generated) LandscapeActor.Reset();
    if (!IsValid(Generated) || !IsEditorWorld(GetWorld())) return;
    FScopedTransaction Transaction(NSLOCTEXT("MedievalVillage", "DestroyBaseLandscape", "Remove Medieval Village base Landscape"));
    Generated->Modify();
    Generated->Destroy();
#endif
}

void AMedievalVillageActor::Destroyed()
{
    DestroyGeneratedLandscape();
    Super::Destroyed();
}

void AMedievalVillageActor::RegenerateVillage(int32 NewSeed)
{
    Modify();
    Seed = NewSeed;
    GenerateVillage();
}

bool AMedievalVillageActor::IsVillageGenerating() const
{
    return PCG && PCG->IsGenerating();
}
