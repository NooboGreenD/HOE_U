#include "Modules/ModuleManager.h"
#include "HOEWorldSplineActor.h"
#include "HOERiverSplineActor.h"
#include "HOERiverSectionActor.h"
#include "HOEForgeboxRiverSectionAuthoring.h"
#include "HOERoadProfileActor.h"
#include "HOERoadSectionActor.h"
#include "HOEForgeboxRoadSectionAuthoring.h"
#include "HOEForgeboxFortressTowerGateAuthoring.h"
#include "HOEForgeboxNaturalPanelAuthoring.h"
#include "HOEForgeboxRoadJunctionAuthoring.h"
#include "HOERoadJunctionActor.h"
#include "HOEForgeboxRiverAquaticAuthoring.h"
#include "HOERiverAquaticSectionActor.h"
#include "Misc/MessageDialog.h"
#include "Engine/Blueprint.h"
#include "HOERailRouteNetwork.h"
#include "HOERailVehiclePrototype.h"
#include "HOERailWagonPrototype.h"
#include "HOEForgeboxRailAuthoring.h"
#include "HOEForgeboxStandardRailAuthoring.h"
#include "HOEForgeboxStandardTurnoutAuthoring.h"
#include "HOEForgeboxBridgeAuthoring.h"
#include "HOEForgeboxInfrastructureAuthoring.h"
#include "HOERopeBridgeActor.h"
#include "HOERigidBridgeActor.h"
#include "Components/SplineComponent.h"
#include "Editor.h"
#include "EditorViewportClient.h"
#include "LevelEditorViewport.h"
#include "Selection.h"
#include "ScopedTransaction.h"
#include "Subsystems/EditorActorSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
#include "PropertyEditorModule.h"
#include "PropertyCustomizationHelpers.h"
#include "AssetRegistry/AssetData.h"
#include "IDetailsView.h"
#include "ToolMenus.h"
#include "Framework/Docking/TabManager.h"
#include "Widgets/Docking/SDockTab.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSpinBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSeparator.h"
#include "Widgets/Text/STextBlock.h"
#include "UObject/UnrealType.h"

#define LOCTEXT_NAMESPACE "HOEWorldBuilder"

namespace
{
const FName TabId(TEXT("HOEWorldBuilder"));
// Do not expose mutating optional tools until their independent persisted fixture proofs pass.
constexpr bool bRiverSectionUiVerified=true;
constexpr bool bTowerGateUiVerified=true;
constexpr bool bStandardTurnoutUiVerified=true;
constexpr bool bRoadProfileUiVerified=true;
const TCHAR* RoadClass = TEXT("/Game/HOE/Editor/Tools/BP_HOE_StreetSpline.BP_HOE_StreetSpline_C");
const TCHAR* WallClass = TEXT("/Game/HOE/Editor/Tools/BP_HOE_FortressWallSpline.BP_HOE_FortressWallSpline_C");
const TCHAR* RoadSurface = TEXT("/Game/HOE/Editor/Tools/SM_HOE_RoadSurfaceSpline.SM_HOE_RoadSurfaceSpline");
const TCHAR* Ashwood = TEXT("/Game/HOE/Art/Environment/Ashwood/Meshes/");

enum class ESpanKind { Stair, Bridge, Gate };

const FName SpanProperty(ESpanKind Kind)
{
    switch (Kind)
    {
        case ESpanKind::Stair: return TEXT("ManualStairStartPointIndices");
        case ESpanKind::Bridge: return TEXT("BridgeStartPointIndices");
        default: return TEXT("AdditionalGatePointIndices");
    }
}
const FName EnableProperty(ESpanKind Kind)
{
    switch (Kind)
    {
        case ESpanKind::Stair: return TEXT("ManualStairMode");
        case ESpanKind::Bridge: return TEXT("BridgeEnabled");
        default: return NAME_None;
    }
}

AActor* SelectedActor()
{
    if (!GEditor || !GEditor->GetSelectedActors() || GEditor->GetSelectedActors()->Num() != 1) return nullptr;
    AActor* Actor = GEditor->GetSelectedActors()->GetTop<AActor>();
    return IsValid(Actor) && Actor->GetWorld() == GEditor->GetEditorWorldContext().World() ? Actor : nullptr;
}
USplineComponent* Spline(AActor* Actor)
{
    return Actor ? Actor->FindComponentByClass<USplineComponent>() : nullptr;
}
bool EditableWorld()
{
    return GEditor && !GEditor->PlayWorld && GEditor->GetEditorWorldContext().World();
}
TArray<int32> ReadIndices(AActor* Actor, FName Name)
{
    TArray<int32> Result;
    if (!Actor) return Result;
    FArrayProperty* Prop = FindFProperty<FArrayProperty>(Actor->GetClass(), Name);
    FIntProperty* Inner = Prop ? CastField<FIntProperty>(Prop->Inner) : nullptr;
    if (!Inner) return Result;
    FScriptArrayHelper Helper(Prop, Prop->ContainerPtrToValuePtr<void>(Actor));
    for (int32 I=0; I<Helper.Num(); ++I) Result.Add(Inner->GetPropertyValue(Helper.GetRawPtr(I)));
    return Result;
}
bool WriteIndices(AActor* Actor, FName Name, const TArray<int32>& Values)
{
    FArrayProperty* Prop = FindFProperty<FArrayProperty>(Actor->GetClass(), Name);
    FIntProperty* Inner = Prop ? CastField<FIntProperty>(Prop->Inner) : nullptr;
    if (!Inner) return false;
    FScriptArrayHelper Helper(Prop, Prop->ContainerPtrToValuePtr<void>(Actor));
    Helper.EmptyValues();
    for (int32 Value : Values) Inner->SetPropertyValue(Helper.GetRawPtr(Helper.AddValue()), Value);
    return true;
}
bool Supports(AActor* Actor, ESpanKind Kind)
{
    return Actor && FindFProperty<FArrayProperty>(Actor->GetClass(), SpanProperty(Kind)) != nullptr;
}
FString FormatIndices(const TArray<int32>& Values)
{
    TArray<FString> Strings;
    for (int32 X : Values) Strings.Add(FString::FromInt(X));
    return FString::Join(Strings, TEXT(", "));
}
UStaticMesh* MeshByName(const TCHAR* Name)
{
    return LoadObject<UStaticMesh>(nullptr, *(FString(Ashwood) + Name + TEXT(".") + Name));
}
void AddLayer(AHOEWorldSplineActor* Actor, UStaticMesh* Mesh, float Spacing, FVector Scale,
              FVector Offset = FVector::ZeroVector, EHOESplinePlacement Mode = EHOESplinePlacement::DeformMesh)
{
    FHOESplineLayer& Layer = Actor->SplineLayers.AddDefaulted_GetRef();
    Layer.Mesh = Mesh;
    Layer.SpacingCm = Spacing;
    Layer.Scale = Scale;
    Layer.Offset = Offset;
    Layer.Placement = Mode;
}
void ApplyPreset(AHOEWorldSplineActor* Actor, EHOEWorldSplineFamily Family)
{
    Actor->Family = Family;
    Actor->bEnforceRailGeometry=Family==EHOEWorldSplineFamily::NarrowGauge;
    Actor->SplineLayers.Reset();
    UStaticMesh* Surface = LoadObject<UStaticMesh>(nullptr, RoadSurface);
    switch (Family)
    {
        case EHOEWorldSplineFamily::RuralRoad: AddLayer(Actor, Surface, 400.f, FVector(1,1.5,1)); break;
        case EHOEWorldSplineFamily::IndustrialRoad: AddLayer(Actor, Surface, 400.f, FVector(1,2.0,1)); break;
        case EHOEWorldSplineFamily::Footpath: AddLayer(Actor, Surface, 400.f, FVector(1,.5,1)); break;
        case EHOEWorldSplineFamily::NarrowGauge:
        {
            // Authored measurement preview: exact R479 gauge/railhead, rigid sleepers.
            // Keep the old fallback available for checkouts without the local preview assets.
            UStaticMesh* Rails = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/TrackPreview/SM_Forgebox_TrackPreview_RailPair4m.SM_Forgebox_TrackPreview_RailPair4m"));
            UStaticMesh* Sleepers = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/TrackPreview/SM_Forgebox_TrackPreview_SleeperFasteners.SM_Forgebox_TrackPreview_SleeperFasteners"));
            Actor->RailHeadOffsetCm = 15.5f;
            if (Rails && Sleepers)
            {
                AddLayer(Actor, Rails, 400.f, FVector::OneVector);
                AddLayer(Actor, Sleepers, 50.f, FVector::OneVector, FVector::ZeroVector, EHOESplinePlacement::RepeatedMesh);
                Actor->SplineLayers.Last().bCenterRepeatedMeshes = true;
                Actor->SplineLayers.Last().bIncludeEnd = false;
                Actor->SplineLayers.Last().CollisionProfile = TEXT("NoCollision");
            }
            else
            {
                AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_NarrowGauge")), 400.f, FVector(1,85.0/72.0,1));
            }
            break;
        }
        case EHOEWorldSplineFamily::StandardRail: Actor->ConfigureStandardRailPreset(); break;
        case EHOEWorldSplineFamily::EternalRail: AddLayer(Actor, MeshByName(TEXT("SM_West_MountainRail")), 1200.f, FVector::OneVector); break;
        case EHOEWorldSplineFamily::SteamPipe:
        {
            AddLayer(Actor, LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")), 300.f, FVector(.6,.6,1));
            Actor->SplineLayers.Last().ForwardAxis = ESplineMeshAxis::Z;
            // Rigid connection flange at every interval boundary, perpendicular to the pipe axis.
            AddLayer(Actor, LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")), 300.f,
                FVector(.76,.76,.10), FVector::ZeroVector, EHOESplinePlacement::RepeatedMesh);
            Actor->SplineLayers.Last().RotationOffset = FRotator(90.,0.,0.);
            Actor->SplineLayers.Last().MaterialOverride = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark.dark"));
            Actor->SplineLayers.Last().CollisionProfile = TEXT("NoCollision");
            break;
        }
        case EHOEWorldSplineFamily::RiverBank:
            AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_Rock_A")), 200.f, FVector::OneVector, FVector(0,-200,0), EHOESplinePlacement::RepeatedMesh);
            AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_Rock_A")), 200.f, FVector::OneVector, FVector(0,200,0), EHOESplinePlacement::RepeatedMesh);
            break;
        case EHOEWorldSplineFamily::Fence: AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_WattleFence")), 300.f, FVector::OneVector); break;
        case EHOEWorldSplineFamily::RetainingWall:
        case EHOEWorldSplineFamily::Quay:
            AddLayer(Actor, LoadObject<UStaticMesh>(nullptr, TEXT("/Game/HOE/Editor/Tools/TowerPrototype/SM_HOE_Wall_Core610_Proto.SM_HOE_Wall_Core610_Proto")), 610.f, FVector(1,1,.25));
            break;
        case EHOEWorldSplineFamily::Decoration:
            AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_LampPost")), 1000.f, FVector::OneVector, FVector::ZeroVector, EHOESplinePlacement::RepeatedMesh);
            break;
        case EHOEWorldSplineFamily::RopeBridge:
            // No fake rigid bridge preset. The specialized cable/sag design is a separate implementation.
            break;
    }
    // Deformation is optional for fixed-grade engineering routes; terrain-conforming decorative layers use it by default.
    const bool bConform = Family == EHOEWorldSplineFamily::RuralRoad || Family == EHOEWorldSplineFamily::Footpath ||
        Family == EHOEWorldSplineFamily::RiverBank || Family == EHOEWorldSplineFamily::Fence ||
        Family == EHOEWorldSplineFamily::Decoration;
    for (FHOESplineLayer& Layer : Actor->SplineLayers)
    {
        Layer.bSnapLayerToTerrain = bConform;
        Layer.bLandscapeOnly = Family == EHOEWorldSplineFamily::RuralRoad || Family == EHOEWorldSplineFamily::Footpath || Family == EHOEWorldSplineFamily::RiverBank;
        Layer.GroundOffsetCm = Family == EHOEWorldSplineFamily::Footpath ? 15.f : 0.f;
        if(Family == EHOEWorldSplineFamily::Footpath)
            Layer.MaterialOverride=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/M_HOE_SidewalkPaving_World.M_HOE_SidewalkPaving_World"));
        if(Family == EHOEWorldSplineFamily::IndustrialRoad)
            Layer.MaterialOverride=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/M_HOE_RoadCobble_World.M_HOE_RoadCobble_World"));
    }
}

class SHOEBuilderPanel final : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SHOEBuilderPanel) {}
    SLATE_END_ARGS()

    void Construct(const FArguments&)
    {
        FDetailsViewArgs Args;
        Args.bAllowSearch = true;
        Args.bUpdatesFromSelection = false;
        Args.bHideSelectionTip = true;
        Args.NameAreaSettings = FDetailsViewArgs::HideNameArea;
        Details = FModuleManager::LoadModuleChecked<FPropertyEditorModule>("PropertyEditor").CreateDetailView(Args);
        SelectionHandle = USelection::SelectionChangedEvent.AddRaw(this, &SHOEBuilderPanel::OnSelectionChanged);
        TSharedRef<SVerticalBox> Tools = SNew(SVerticalBox);
        auto Heading = [&Tools](const FText& Label)
        {
            Tools->AddSlot().AutoHeight().Padding(2,8,2,2)[SNew(STextBlock).Text(Label)];
        };
        auto Button = [&Tools](const FText& Label, TFunction<FReply()> Callback)
        {
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(Label).OnClicked_Lambda([Callback=MoveTemp(Callback)](){return Callback();})];
        };
        Heading(LOCTEXT("City", "Город / крепость"));
        Button(LOCTEXT("NewRoad", "Создать городскую дорогу"), [this](){ return SpawnBlueprint(RoadClass, TEXT("HOE City Road")); });
        Button(LOCTEXT("NewWall", "Создать крепостную стену"), [this](){ return SpawnBlueprint(WallClass, TEXT("HOE Fortress Wall")); });
        Button(LOCTEXT("NewDetailedWall", "Крепостная стена - детализированная"), [this](){ return SpawnBlueprint(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed.BP_HOE_FortressWallSpline_Detailed_C"), TEXT("HOE Detailed Fortress Wall")); });
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton)
            .Text(LOCTEXT("TowerGateApply","Башни/ворота: детализировать отдельный BP"))
            .IsEnabled_Lambda([](){return bTowerGateUiVerified&&EditableWorld()&&SelectedActor()&&SelectedActor()->GetClass()->GetPathName()==TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed.BP_HOE_FortressWallSpline_Detailed_C");})
            .OnClicked_Lambda([this](){return TowerGateVariant(false);})];
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton)
            .Text(LOCTEXT("TowerGateRestore","Башни/ворота: вернуть прототип в отдельном BP"))
            .IsEnabled_Lambda([](){return bTowerGateUiVerified&&EditableWorld()&&SelectedActor()&&SelectedActor()->GetClass()->GetPathName()==TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed.BP_HOE_FortressWallSpline_Detailed_C");})
            .OnClicked_Lambda([this](){return TowerGateVariant(true);})];
        Button(LOCTEXT("NewStairStoneWall","Fortress wall - separate stone stair candidate"),[this](){return SpawnBlueprint(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneCandidate.BP_HOE_FortressWallSpline_Detailed_StairStoneCandidate_C"),TEXT("HOE Fortress Stone Stair Candidate"));});
        Button(LOCTEXT("NewGateSeamWall","Fortress wall - separate gate seam candidate"),[this](){return SpawnBlueprint(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate.BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate_C"),TEXT("HOE Fortress Gate Seam Candidate"));});
        Heading(LOCTEXT("Rural", "Дороги и тропы — прототипы"));
        Button(LOCTEXT("RuralRoad", "Сельская дорога"), [this](){return SpawnFamily(EHOEWorldSplineFamily::RuralRoad, TEXT("HOE Rural Road"));});
        Button(LOCTEXT("IndustrialRoad", "Промышленная дорога"), [this](){return SpawnFamily(EHOEWorldSplineFamily::IndustrialRoad, TEXT("HOE Industrial Road"));});
        Button(LOCTEXT("Footpath", "Пешеходная дорожка"), [this](){return SpawnFamily(EHOEWorldSplineFamily::Footpath, TEXT("HOE Footpath"));});
        Heading(LOCTEXT("RoadProfilesHeading","Roads - independent profile generator (0.30)"));
        if(bRoadProfileUiVerified)
        {
            Button(LOCTEXT("RoadProfileCobble","Cobbled intercity road"),[this](){return SpawnRoadProfile(EHOERoadProfileKind::CobbledIntercity);});
            Button(LOCTEXT("RoadProfileGravel","Rural gravel road"),[this](){return SpawnRoadProfile(EHOERoadProfileKind::RuralGravel);});
            Button(LOCTEXT("RoadProfileDirt","Dirt cart road"),[this](){return SpawnRoadProfile(EHOERoadProfileKind::DirtCartRoad);});
            Button(LOCTEXT("RoadProfileFootpath","Narrow footpath"),[this](){return SpawnRoadProfile(EHOERoadProfileKind::Footpath);});
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RoadProfileHelp","Edit PathSpline/Profile in Details. Fences and Landscape fit are opt-in. Survey only; no terrain sculpt.")).AutoWrapText(true)];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadProfileSurvey","Survey selected road (read-only Landscape)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadProfileActor>(SelectedActor())!=nullptr;}).OnClicked_Lambda([this](){return RoadSurvey();})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("NaturalRoad","Selected road: natural surface + material (keep existing roadside)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadProfileActor>(SelectedActor());}).OnClicked_Lambda([this](){return NaturalRoad(false);})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("NaturalRoadside","Selected road: natural surface + preset fences / lamps"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadProfileActor>(SelectedActor());}).OnClicked_Lambda([this](){return NaturalRoad(true);})];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("NaturalRoadsideHelp","Optional roadside lights, intervals, fence runs, exclusions and Landscape fit: Details. Restore sections before changing source.")).AutoWrapText(true)];
            Heading(LOCTEXT("RoadJunctionHeading","Road junction (explicit endpoints)"));
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RoadJunctionHelp","Ctrl-select 2-4 original roads meeting at their endpoints. Preview checks one unambiguous cluster, no automatic crossings. Pick a junction material.")).AutoWrapText(true)];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(SObjectPropertyEntryBox).AllowedClass(UMaterialInterface::StaticClass())
                .ObjectPath_Lambda([this](){return JunctionMaterialPath;}).OnObjectChanged_Lambda([this](const FAssetData& Data){JunctionMaterialPath=Data.IsValid()?Data.GetSoftObjectPath().ToString():FString();})];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RoadJunctionTrimLength","Trim length from each endpoint, m"))];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(2).MaxValue(50).Value_Lambda([this](){return JunctionTrimMeters;}).OnValueChanged_Lambda([this](int32 V){JunctionTrimMeters=V;})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadJunctionPreview","Preview selected endpoint cluster (read-only)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&GEditor->GetSelectedActors()&&GEditor->GetSelectedActors()->Num()>=2&&GEditor->GetSelectedActors()->Num()<=4;}).OnClicked_Lambda([this](){return RoadJunction(0);})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadJunctionBuild","Build selected junction (confirm suppression)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&GEditor->GetSelectedActors()&&GEditor->GetSelectedActors()->Num()>=2&&GEditor->GetSelectedActors()->Num()<=4;}).OnClicked_Lambda([this](){return RoadJunction(1);})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadJunctionValidate","Validate selected junction node"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadJunctionActor>(SelectedActor());}).OnClicked_Lambda([this](){return RoadJunction(2);})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadJunctionRestore","Restore junction sources (remove its outputs only)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadJunctionActor>(SelectedActor());}).OnClicked_Lambda([this](){return RoadJunction(3);})];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RoadSectionLength","Road section length, m (10-1000; recommended 100-250)")).AutoWrapText(true)];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(10).MaxValue(1000)
                .Value_Lambda([this](){return RoadSectionLengthMeters;}).OnValueChanged_Lambda([this](int32 V){RoadSectionLengthMeters=V;})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadSectionBuild","Build sections (hide source meshes / disable source collision)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadProfileActor>(SelectedActor())!=nullptr;}).OnClicked_Lambda([this](){return RoadSectionOp(0);})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadSectionValidate","Validate selected road sections"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadProfileActor>(SelectedActor())!=nullptr;}).OnClicked_Lambda([this](){return RoadSectionOp(1);})];
            Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("RoadSectionRestore","Restore original road (remove its sections only)"))
                .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERoadProfileActor>(SelectedActor())!=nullptr;}).OnClicked_Lambda([this](){return RoadSectionOp(2);})];
        }
        Heading(LOCTEXT("Rail", "Железные дороги — геометрия"));
        Button(LOCTEXT("StandardRail", "Обычная железная дорога (1435 мм)"), [this](){return SpawnFamily(EHOEWorldSplineFamily::StandardRail, TEXT("HOE Standard Rail"));});
        Button(LOCTEXT("Narrow", "Узкоколейка"), [this](){return SpawnFamily(EHOEWorldSplineFamily::NarrowGauge, TEXT("HOE Narrow Gauge"));});
        Button(LOCTEXT("BakeRailGraph","Собрать граф путей одной колеи"), [this](){return BakeRailGraph();});
        Button(LOCTEXT("RailAppend","Присоединить путь к выбранному графу"),[this](){return AppendRailPath();});
        Heading(LOCTEXT("R479Authoring","Размещение подвижного состава"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RailSegmentIndex","Индекс участка графа (с 0)"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(0).MaxValue(100000).Value_Lambda([this](){return RailSegmentIndex;}).OnValueChanged_Lambda([this](int32 V){RailSegmentIndex=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RailStartM","Начальная дистанция участка, м"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(0.f).MaxValue(100000.f).Value_Lambda([this](){return RailStartM;}).OnValueChanged_Lambda([this](float V){RailStartM=V;})];
        Heading(LOCTEXT("StandardAuthoring","Полноразмерный состав (1435 мм)"));
        if(bStandardTurnoutUiVerified)
        {
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StdTurnoutHint","Стрелка 1435 мм: выбрать граф и номер конечного участка. Ровный свободный конец; правая ветвь в тупик. Проверить место на рельефе.")).AutoWrapText(true)];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StdTurnoutLength","Продолжение путей, м (60–250)"))];
            Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(60.f).MaxValue(250.f).Value_Lambda([this](){return StandardTurnoutLengthM;}).OnValueChanged_Lambda([this](float V){StandardTurnoutLengthM=V;})];
            Button(LOCTEXT("StdTurnoutAtEnd","Правая стрелка 1435 мм на конце участка"),[this](){return CreateStandardTurnout(true);});
            Button(LOCTEXT("StdTurnoutAtStart","Правая стрелка 1435 мм в начале участка"),[this](){return CreateStandardTurnout(false);});
        }
        Button(LOCTEXT("StdCreateForward","Создать паровоз 2-3-2 (+)"),[this](){return CreateStandard(true);});
        Button(LOCTEXT("StdCreateReverse","Создать паровоз 2-3-2 (-)"),[this](){return CreateStandard(false);});
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StdCarHint","Выберите паровоз для добавления, или граф для отдельного вагона.")).AutoWrapText(true)];
        Button(LOCTEXT("StdTender","Тендер"),[this](){return CreateStandardCar(TEXT("Tender"));});
        Button(LOCTEXT("StdDay","Пассажирский"),[this](){return CreateStandardCar(TEXT("DayCoach"));});
        Button(LOCTEXT("StdComp","Купе"),[this](){return CreateStandardCar(TEXT("CompartmentCoach"));});
        Button(LOCTEXT("StdMail","Почтовый"),[this](){return CreateStandardCar(TEXT("MailCoach"));});
        Button(LOCTEXT("StdBox","Крытый грузовой"),[this](){return CreateStandardCar(TEXT("Boxcar"));});
        Button(LOCTEXT("StdFlat","Платформа"),[this](){return CreateStandardCar(TEXT("Flatcar"));});
        Button(LOCTEXT("StdGondola","Полувагон"),[this](){return CreateStandardCar(TEXT("Gondola"));});
        Heading(LOCTEXT("R479AfterStandard","R479"));
        Button(LOCTEXT("R479CreateForward","Создать паровоз на выбранном графе (+)"),[this](){return CreateR479(true);});
        Button(LOCTEXT("R479CreateReverse","Создать паровоз на выбранном графе (-)"),[this](){return CreateR479(false);});
        Button(LOCTEXT("R479ApplyArt","Паровоз: применить детализированные PBR-материалы"),[this](){return SwapR479Art(true);});
        Button(LOCTEXT("R479RestorePreview","Паровоз: вернуть измерительные материалы"),[this](){return SwapR479Art(false);});
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("R479AppendHint","Выберите паровоз; вагоны добавляются в конец состава.")).AutoWrapText(true)];
        Button(LOCTEXT("R479Ore","Добавить вагонетку: руда"),[this](){return AppendR479(EHOEForgeboxWagonKind::Ore);});
        Button(LOCTEXT("R479Water","Добавить вагонетку: вода"),[this](){return AppendR479(EHOEForgeboxWagonKind::Water);});
        Button(LOCTEXT("R479Timber","Добавить вагонетку: древесина"),[this](){return AppendR479(EHOEForgeboxWagonKind::Timber);});
        Button(LOCTEXT("R479Freight","Добавить вагонетку: груз"),[this](){return AppendR479(EHOEForgeboxWagonKind::Freight);});
        Button(LOCTEXT("R479Passenger","Добавить вагонетку: пассажиры"),[this](){return AppendR479(EHOEForgeboxWagonKind::Passenger);});
        Button(LOCTEXT("R479Refit","Поставить состав на начальный курсор"),[this](){return RefitR479();});
        Heading(LOCTEXT("R479Assembly","Шаблоны узлов R479 (прототипы)"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("R479AnchorHint","Выберите TargetPoint. Масштаб 1, без наклона: +X — направление. Шаблон создаёт отдельный граф и пути, без правки ландшафта.")).AutoWrapText(true)];
        Button(LOCTEXT("R479Turnout","Создать правую стрелку по TargetPoint"),[this](){return CreateR479Assembly(false);});
        Button(LOCTEXT("R479Turntable","Создать поворотный круг по TargetPoint"),[this](){return CreateR479Assembly(true);});
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("R479AttachHint","Граф + TargetPoint: стык к свободному концу в пределах 2 см. Вход стрелки -40 м от якоря по X, внешние порты круга ±25 м.")).AutoWrapText(true)];
        Button(LOCTEXT("R479AttachTurnout","Присоединить новую стрелку к графу"),[this](){return AttachR479Assembly(false);});
        Button(LOCTEXT("R479AttachTable","Присоединить новый круг к графу"),[this](){return AttachR479Assembly(true);});
        Button(LOCTEXT("Eternal", "Путь Вечного состава"), [this](){return SpawnFamily(EHOEWorldSplineFamily::EternalRail, TEXT("HOE Eternal Rail"));});
        Heading(LOCTEXT("Infrastructure", "Инженерные системы / ландшафт"));
        Button(LOCTEXT("Pipe", "Паропровод (грейбокс)"), [this](){return SpawnFamily(EHOEWorldSplineFamily::SteamPipe, TEXT("HOE Steam Pipe"));});
        Button(LOCTEXT("ApplyArtPipe","Паропровод: детальные модули для выбранного"),[this](){return ApplyArtPipe();});
        Button(LOCTEXT("RiverStream", "Река - ручей"),[this](){return SpawnRiver(EHOERiverPreset::Stream,TEXT("HOE River Stream"));});
        Button(LOCTEXT("RiverMountain", "Река - горная"),[this](){return SpawnRiver(EHOERiverPreset::MountainTorrent,TEXT("HOE Mountain Torrent"));});
        Button(LOCTEXT("RiverWide", "Река - широкая"),[this](){return SpawnRiver(EHOERiverPreset::WideRiver,TEXT("HOE Wide River"));});
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("NaturalRiver","Selected river: natural bed + verified materials"))
            .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERiverSplineActor>(SelectedActor());}).OnClicked_Lambda([this](){return NaturalRiver();})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("NaturalRiverHelp","Optional crest fit and flow in Details. Build plants before river sections; remove them before editing bed. No terrain sculpt.")).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("AquaticSeed","Aquatic plant seed"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(0).MaxValue(1000000).Value_Lambda([this](){return AquaticSeed;}).OnValueChanged_Lambda([this](int32 V){AquaticSeed=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("AquaticDensity","Aquatic plant density (0.05-1.0)"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(.05f).MaxValue(1.f).Value_Lambda([this](){return AquaticDensity;}).OnValueChanged_Lambda([this](float V){AquaticDensity=V;})];
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("AquaticBuild","Build aquatic plants on selected natural source"))
            .IsEnabled_Lambda([](){auto* A=Cast<AHOERiverSplineActor>(SelectedActor());return EditableWorld()&&A&&A->Profile.bNaturalBed&&!A->bIsEditorOnlyActor;}).OnClicked_Lambda([this](){return Aquatic(false);})];
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton).Text(LOCTEXT("AquaticRemove","Remove only selected river's plants"))
            .IsEnabled_Lambda([](){return EditableWorld()&&Cast<AHOERiverSplineActor>(SelectedActor());}).OnClicked_Lambda([this](){return Aquatic(true);})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RiverSectionLength","Длина секции реки, м (10-1000)"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(10).MaxValue(1000)
            .Value_Lambda([this](){return RiverSectionLengthMeters;}).OnValueChanged_Lambda([this](int32 V){RiverSectionLengthMeters=V;})];
        if(!bRiverSectionUiVerified)Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock)
            .Text(LOCTEXT("RiverSectionPending","Секции реки: проверка World Partition; пока отключены.")).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton)
            .Text(LOCTEXT("RiverSectionBuild","Создать секции (скрыть меши/коллизии исходной реки)"))
            .IsEnabled_Lambda([](){return bRiverSectionUiVerified&&EditableWorld()&&Cast<AHOERiverSplineActor>(SelectedActor())!=nullptr;})
            .OnClicked_Lambda([this](){return RiverSectionOp(0);})];
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton)
            .Text(LOCTEXT("RiverSectionValidate","Проверить секции выбранной реки"))
            .IsEnabled_Lambda([](){return bRiverSectionUiVerified&&EditableWorld()&&Cast<AHOERiverSplineActor>(SelectedActor())!=nullptr;})
            .OnClicked_Lambda([this](){return RiverSectionOp(1);})];
        Tools->AddSlot().AutoHeight().Padding(2,1)[SNew(SButton)
            .Text(LOCTEXT("RiverSectionRestore","Восстановить исходную реку (удалить её секции)"))
            .IsEnabled_Lambda([](){return bRiverSectionUiVerified&&EditableWorld()&&Cast<AHOERiverSplineActor>(SelectedActor())!=nullptr;})
            .OnClicked_Lambda([this](){return RiverSectionOp(2);})];
        Button(LOCTEXT("River", "Берега ручья (без вырезания рельефа)"), [this](){return SpawnFamily(EHOEWorldSplineFamily::RiverBank, TEXT("HOE River Bank"));});
        Button(LOCTEXT("Fence", "Ограда"), [this](){return SpawnFamily(EHOEWorldSplineFamily::Fence, TEXT("HOE Fence"));});
        Button(LOCTEXT("Retain", "Подпорная стена"), [this](){return SpawnFamily(EHOEWorldSplineFamily::RetainingWall, TEXT("HOE Retaining Wall"));});
        Button(LOCTEXT("Quay", "Набережная"), [this](){return SpawnFamily(EHOEWorldSplineFamily::Quay, TEXT("HOE Quay"));});
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("ArtWallHeight","Высота тела подпорной стенки, см (верх = ось + высота + 40 см)"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(150.f).MaxValue(300.f).Value_Lambda([this](){return ArtWallHeight;}).OnValueChanged_Lambda([this](float V){ArtWallHeight=V;})];
        Button(LOCTEXT("ApplyArtWall","Детальная подпорная стенка / набережная (выбранный сплайн)"),[this](){return ApplyArtWall();});
        Heading(LOCTEXT("StairHeading","Лестницы с площадками (прототип)"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StairHint","Две точки TargetPoint; отметки чистого пола. Прямые марши, площадки, ограждения; без изменения ландшафта.")).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StairWidth","Ширина прохода, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(90.f).MaxValue(600.f).Value_Lambda([this](){return StairWidth;}).OnValueChanged_Lambda([this](float V){StairWidth=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StairRiser","Макс. высота ступени, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(12.f).MaxValue(20.f).Value_Lambda([this](){return StairRiser;}).OnValueChanged_Lambda([this](float V){StairRiser=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StairLanding","Длина площадки, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(90.f).MaxValue(200.f).Value_Lambda([this](){return StairLanding;}).OnValueChanged_Lambda([this](float V){StairLanding=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("StairFlight","Макс. ступеней в марше"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(4).MaxValue(16).Value_Lambda([this](){return StairFlight;}).OnValueChanged_Lambda([this](int32 V){StairFlight=V;})];
        Button(LOCTEXT("CreateStair","Создать лестницу между точками"),[this](){return CreateStair(false);});
        Button(LOCTEXT("CreateArtStair","Каменная лестница из детальных модулей"),[this](){return CreateStair(true);});

        Heading(LOCTEXT("RigidBridge","Жёсткие мосты — модульный прототип"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RigidBridgeHint","Две точки TargetPoint; уклон до 8%. Основание опор задаётся вручную, ландшафт не меняется.")).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RigidBridgeSpan","Макс. пролёт, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(300.f).MaxValue(1200.f).Value_Lambda([this](){return RigidBridgeSpan;}).OnValueChanged_Lambda([this](float V){RigidBridgeSpan=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RigidBridgeWidth","Ширина прохода, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(180.f).MaxValue(800.f).Value_Lambda([this](){return RigidBridgeWidth;}).OnValueChanged_Lambda([this](float V){RigidBridgeWidth=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("RigidBridgeDepth","Глубина опор от нижнего конца, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(150.f).MaxValue(3000.f).Value_Lambda([this](){return RigidBridgeDepth;}).OnValueChanged_Lambda([this](float V){RigidBridgeDepth=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("ExactKitHint","Точный модульный каменный мост: ровная отметка, кратность 6 м, ширина прохода 6 м. Модули без растяжения; основание по datum набора.")).AutoWrapText(true)];
        Button(LOCTEXT("ExactStone","Каменный мост из детальных модулей (6 м)"),[this](){return CreateExactStoneBridge();});
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("ExactKitPick","Выбрать точный модульный набор"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SObjectPropertyEntryBox).AllowedClass(UHOEBridgeModuleKit::StaticClass())
            .ObjectPath_Lambda([this](){return ExactKitPath;}).OnObjectChanged_Lambda([this](const FAssetData& Data){ExactKitPath=Data.IsValid()?Data.GetSoftObjectPath().ToString():FString();})];
        Button(LOCTEXT("ExactKitMarkers","Создать выбранный набор между двумя точками"),[this](){return CreateExactKitFromMarkers();});
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("ExactSplineHint","Для сплайна: отключите Generate Geometry, пересоберите пустую ось. Только прямой горизонтальный сплайн, кратность длине модуля; оригинал не меняется.")).AutoWrapText(true)];
        Button(LOCTEXT("ExactKitSpline","Создать выбранный набор по оси сплайна"),[this](){return CreateExactKitFromSpline();});
        Button(LOCTEXT("RigidStone","Каменный арочный мост (прототип)"),[this](){return CreateRigidBridge(EHOERigidBridgeStyle::StoneArch);});
        Button(LOCTEXT("RigidTimber","Деревянный мост (грейбокс)"),[this](){return CreateRigidBridge(EHOERigidBridgeStyle::Timber);});
        Button(LOCTEXT("RigidIndustrial","Промышленный мост (грейбокс)"),[this](){return CreateRigidBridge(EHOERigidBridgeStyle::Industrial);});

        Heading(LOCTEXT("RopeBridge","Верёвочный мост (прототип)"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("BridgeMarkerHint","Выберите две точки TargetPoint на готовых опорах. Пролёт 3–60 м; коллизия неподвижна, канаты колышутся визуально.")).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("BridgeSag","Провисание, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(0.f).MaxValue(600.f).Value_Lambda([this](){return RopeSag;}).OnValueChanged_Lambda([this](float V){RopeSag=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("BridgeWidth","Ширина настила, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(80.f).MaxValue(300.f).Value_Lambda([this](){return RopeWidth;}).OnValueChanged_Lambda([this](float V){RopeWidth=V;})];
        Button(LOCTEXT("CreateRopeBridge","Создать верёвочный мост между двумя точками"),[this](){return CreateRopeBridge(false);});
        Button(LOCTEXT("CreateArtRopeBridge","Верёвочный мост из детальных модулей"),[this](){return CreateRopeBridge(true);});
        Button(LOCTEXT("Decor", "Ряд фонарей / пропсов"), [this](){return SpawnFamily(EHOEWorldSplineFamily::Decoration, TEXT("HOE Decoration"));});
        Heading(LOCTEXT("Selection", "Выбранный сплайн"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text_Lambda([this](){ return SelectionText(); }).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("Index", "Номер начальной точки участка / ворот"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(0).MaxValue(100000).Value_Lambda([this](){return PointIndex;}).OnValueChanged_Lambda([this](int32 Value){PointIndex=Value;})];
        for (const auto& Entry : TArray<TPair<ESpanKind,FText>>{
            {ESpanKind::Stair,LOCTEXT("Stair", "Лестница")},
            {ESpanKind::Bridge,LOCTEXT("Bridge", "Каменный мост")},
            {ESpanKind::Gate,LOCTEXT("Gate", "Ворота")}})
        {
            const ESpanKind Kind = Entry.Key;
            Tools->AddSlot().AutoHeight().Padding(2,1)
            [
                SNew(SHorizontalBox)
                + SHorizontalBox::Slot().FillWidth(1)
                [SNew(SButton).Text(Entry.Value).IsEnabled_Lambda([Kind](){return EditableWorld() && Supports(SelectedActor(),Kind);})
                    .OnClicked_Lambda([this,Kind](){return EditSpan(Kind,true);})]
                + SHorizontalBox::Slot().AutoWidth()
                [SNew(SButton).Text(LOCTEXT("Remove","Убрать")).IsEnabled_Lambda([Kind](){return EditableWorld() && Supports(SelectedActor(),Kind);})
                    .OnClicked_Lambda([this,Kind](){return EditSpan(Kind,false);})]
            ];
        }
        Button(LOCTEXT("Rebuild","Перестроить выбранное"),[this](){return Rebuild();});
        Heading(LOCTEXT("SurveyHeading","Анализ трассы (без изменений ландшафта)"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("SurveyHint","Выберите сплайн Forgebox. Только ось и загруженный Landscape; пропуски не считаются ровной землёй.")).AutoWrapText(true)];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("SurveyStep","Шаг замеров, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(25.f).MaxValue(5000.f).Value_Lambda([this](){return SurveyStep;}).OnValueChanged_Lambda([this](float V){SurveyStep=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("SurveyGrade","Допустимый уклон, %"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(1.f).MaxValue(100.f).Value_Lambda([this](){return SurveyGrade;}).OnValueChanged_Lambda([this](float V){SurveyGrade=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("SurveyCut","Порог выемки/насыпи, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(0.f).MaxValue(5000.f).Value_Lambda([this](){return SurveyCut;}).OnValueChanged_Lambda([this](float V){SurveyCut=V;})];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("SurveyOffset","Смещение отметки трассы, см"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<float>).MinValue(-1000.f).MaxValue(1000.f).Value_Lambda([this](){return SurveyOffset;}).OnValueChanged_Lambda([this](float V){SurveyOffset=V;})];
        Button(LOCTEXT("SurveyRoute","Проверить трассу и рельеф"),[this](){return SurveyRoute();});

        Heading(LOCTEXT("Sections","Секционная загрузка"));
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(STextBlock).Text(LOCTEXT("SectionLength","Макс. длина секции, м"))];
        Tools->AddSlot().AutoHeight().Padding(2)[SNew(SSpinBox<int32>).MinValue(25).MaxValue(2000).Value_Lambda([this](){return SectionLengthMeters;}).OnValueChanged_Lambda([this](int32 Value){SectionLengthMeters=Value;})];
        Button(LOCTEXT("SplitSections","Разделить нативный маршрут на секции"),[this](){return SplitSections();});

        ChildSlot
        [
            SNew(SHorizontalBox)
            + SHorizontalBox::Slot().FillWidth(.40f).Padding(6)
            [
                SNew(SVerticalBox)
                +SVerticalBox::Slot().AutoHeight().Padding(2,2,2,8)
                [SNew(STextBlock).Text_Lambda([this](){return Status;}).AutoWrapText(true)]
                +SVerticalBox::Slot().FillHeight(1.f)
                [SNew(SScrollBox)+SScrollBox::Slot()[Tools]]
            ]
            + SHorizontalBox::Slot().FillWidth(.60f).Padding(6)
            [Details.ToSharedRef()]
        ];
        Refresh();
    }

    ~SHOEBuilderPanel() override
    {
        USelection::SelectionChangedEvent.Remove(SelectionHandle);
    }

private:
    TSharedPtr<IDetailsView> Details;
    FDelegateHandle SelectionHandle;
    int32 PointIndex = 0;
    float ArtWallHeight=200.f;
    FString ExactKitPath=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/StoneBridge6m/DA_HOE_StoneBridge6m.DA_HOE_StoneBridge6m");
    float SurveyStep=200.f,SurveyGrade=8.f,SurveyCut=100.f,SurveyOffset=0.f;
    int32 SectionLengthMeters = 200;
    int32 RiverSectionLengthMeters = 200;
    int32 RoadSectionLengthMeters = 200;
    int32 JunctionTrimMeters=10;
    FString JunctionMaterialPath;
    int32 AquaticSeed=1947;
    float AquaticDensity=.85f;
    int32 RailSegmentIndex = 0;
    float RailStartM = 5.f;
    float StairWidth=250.f,StairRiser=17.f,StairLanding=100.f;
    int32 StairFlight=12;
    float RopeSag = 55.f;
    float RopeWidth = 160.f;
    float RigidBridgeSpan=600.f;
    float RigidBridgeWidth=400.f;
    float RigidBridgeDepth=400.f;
    FText Status = LOCTEXT("Start","Выберите генератор или создайте новый.");

    void OnSelectionChanged(UObject*) {Refresh();}
    void Refresh()
    {
        if (Details) Details->SetObject(SelectedActor());
    }
    FText SelectionText() const
    {
        AActor* Actor = SelectedActor();
        if(const auto* Road=Cast<AHOERoadProfileActor>(Actor))
            return FText::FromString(FString::Printf(TEXT("%s: %.1f m / %d stations; %s"),*Road->GetActorLabel(),Road->LastValidLengthCm*.01f,Road->LastValidSampleCount,*Road->GenerationStatus));
        if(const auto* Section=Cast<AHOERoadSectionActor>(Actor))
            return FText::FromString(FString::Printf(TEXT("Road section %d: %.1f - %.1f m / %d stations"),Section->SectionIndex,Section->SourceStartCm*.01,Section->SourceEndCm*.01,Section->StationCount));
        if(const auto* Lead=Cast<AHOERailVehiclePrototype>(Actor))
            return FText::FromString(FString::Printf(TEXT("R479: %d вагонов, %s, %.2f м"),Lead->ConsistWagons.Num(),*Lead->InitialCursor.SegmentId.ToString(),Lead->InitialCursor.DistanceCm*.01f));
        if(const AHOERailRouteNetwork* Network=Cast<AHOERailRouteNetwork>(Actor))
            return FText::FromString(FString::Printf(TEXT("Контур транспорта: %d путей / %d стрелок"),Network->Graph.Segments.Num(),Network->Graph.Junctions.Num()));
        USplineComponent* Path = Spline(Actor);
        if (!Path) return LOCTEXT("None","Выберите один актор со сплайном.");
        return FText::FromString(FString::Printf(TEXT("%s\n%d точек · %.1f м\nЛестницы: %s\nМосты: %s\nВорота: %s"),
            *Actor->GetActorLabel(), Path->GetNumberOfSplinePoints(), Path->GetSplineLength()*.01f,
            *FormatIndices(ReadIndices(Actor,SpanProperty(ESpanKind::Stair))),
            *FormatIndices(ReadIndices(Actor,SpanProperty(ESpanKind::Bridge))),
            *FormatIndices(ReadIndices(Actor,SpanProperty(ESpanKind::Gate)))));
    }
    FReply Fail(const FText& Message) {Status=Message; return FReply::Handled();}
    AActor* Spawn(UClass* Class, const TCHAR* Label)
    {
        if (!EditableWorld() || !Class) return nullptr;
        UEditorActorSubsystem* Actors = GEditor->GetEditorSubsystem<UEditorActorSubsystem>();
        if (!Actors) return nullptr;
        FVector Location = FVector::ZeroVector;
        if (AActor* Selected = SelectedActor()) Location = Selected->GetActorLocation()+FVector(1000,0,0);
        else if (GCurrentLevelEditingViewportClient)
        {
            Location = GCurrentLevelEditingViewportClient->GetViewLocation()+GCurrentLevelEditingViewportClient->GetViewRotation().Vector()*2000;
            FHitResult Hit;
            if (GEditor->GetEditorWorldContext().World()->LineTraceSingleByChannel(Hit,Location+FVector(0,0,5000),Location-FVector(0,0,10000),ECC_Visibility))
                Location.Z=Hit.ImpactPoint.Z;
        }
        AActor* Actor = Actors->SpawnActorFromClass(Class, Location);
        if (Actor)
        {
            Actor->SetActorLabel(Label);
            Actors->SetSelectedLevelActors({Actor});
        }
        return Actor;
    }
    FReply SpawnBlueprint(const TCHAR* ClassPath, const TCHAR* Label)
    {
        if (!EditableWorld()) return Fail(LOCTEXT("Play","Остановите плейтест перед редактированием."));
        UClass* Class = LoadClass<AActor>(nullptr,ClassPath);
        const FScopedTransaction Transaction(LOCTEXT("CreateBP","HOE: создать генератор"));
        if (!Spawn(Class,Label)) return Fail(LOCTEXT("Missing","Не удалось загрузить Blueprint или создать актор."));
        Status=LOCTEXT("Created","Генератор создан. Редактируйте PathSpline в сцене.");
        Refresh();
        return FReply::Handled();
    }
    FReply SpawnRoadProfile(EHOERoadProfileKind Kind)
    {
        if(!bRoadProfileUiVerified||!EditableWorld())return Fail(LOCTEXT("RoadProfilePlay","Create a road outside Play."));
        FVector Location=FVector::ZeroVector;
        if(AActor* Selected=SelectedActor())Location=Selected->GetActorLocation()+FVector(1000,0,0);
        else if(GCurrentLevelEditingViewportClient)Location=GCurrentLevelEditingViewportClient->GetViewLocation()+GCurrentLevelEditingViewportClient->GetViewRotation().Vector()*2000;
        FString Report;
        auto* A=UHOEForgeboxRoadSectionAuthoring::CreateRoadProfile(Kind,Location,Report);
        if(!A)return Fail(FText::FromString(Report));
        if(auto* Actors=GEditor->GetEditorSubsystem<UEditorActorSubsystem>())Actors->SetSelectedLevelActors({A});
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply NaturalRoad(bool bRoadside)
    {
        auto* R=Cast<AHOERoadProfileActor>(SelectedActor());
        if(!EditableWorld()||!R)return Fail(LOCTEXT("NaturalRoadSelect","Select one original road outside Play."));
        FString Report;
        if(!UHOEForgeboxNaturalPanelAuthoring::ApplyNaturalRoad(R,bRoadside,Report))return Fail(FText::FromString(Report));
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply NaturalRiver()
    {
        auto* R=Cast<AHOERiverSplineActor>(SelectedActor());
        if(!EditableWorld()||!R)return Fail(LOCTEXT("NaturalRiverSelect","Select one original river outside Play."));
        FString Report;
        if(!UHOEForgeboxNaturalPanelAuthoring::ApplyNaturalRiver(R,Report))return Fail(FText::FromString(Report));
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply Aquatic(bool bRemove)
    {
        auto* R=Cast<AHOERiverSplineActor>(SelectedActor());
        if(!EditableWorld()||!R)return Fail(LOCTEXT("AquaticSelect","Select one original river outside Play."));
        FString Report;bool bOK=false;
        if(bRemove)bOK=UHOEForgeboxRiverAquaticAuthoring::RemoveAquaticPlants(R,Report);
        else
        {
            const TCHAR* Keys[]={TEXT("SM_RiverAquatic_Ribbon"),TEXT("SM_RiverAquatic_LeafClump"),TEXT("SM_RiverAquatic_CoarseReeds")};
            TArray<UStaticMesh*> Plants;
            for(const auto* Key:Keys)
            {
                const FString Path=FString(TEXT("/Game/HOE/Art/Environment/Forgebox/RiverNaturalLookdev/AquaticPlants/Meshes/"))+Key+TEXT(".")+Key;
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
                if(!Mesh)return Fail(LOCTEXT("AquaticMissing","Verified aquatic species missing; nothing changed."));
                Plants.Add(Mesh);
            }
            bOK=!UHOEForgeboxRiverAquaticAuthoring::BuildAquaticPlants(R,Plants,100.f*RiverSectionLengthMeters,AquaticSeed,AquaticDensity,Report).IsEmpty();
        }
        if(!bOK)return Fail(FText::FromString(Report));
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply RoadJunction(int32 Op)
    {
        if(!EditableWorld())return Fail(LOCTEXT("JunctionNoPlay","Stop Play before editing a junction."));
        FString Report;
        if(Op>=2)
        {
            auto* Node=Cast<AHOERoadJunctionActor>(SelectedActor());
            if(!Node)return Fail(LOCTEXT("JunctionNodeSelect","Select one generated junction node."));
            const bool bOK=Op==2?UHOEForgeboxRoadJunctionAuthoring::ValidateRoadJunction(Node,Report):
                                  UHOEForgeboxRoadJunctionAuthoring::RestoreRoadJunction(Node,Report);
            if(!bOK)return Fail(FText::FromString(Report));Status=FText::FromString(Report);Refresh();return FReply::Handled();
        }
        TArray<AHOERoadProfileActor*> Roads;
        for(FSelectionIterator I(*GEditor->GetSelectedActors());I;++I)
        {
            auto* R=Cast<AHOERoadProfileActor>(*I);
            if(!R)return Fail(LOCTEXT("JunctionSources","Select only 2-4 original road actors, no other actors."));
            Roads.Add(R);
        }
        TArray<bool> TrimStarts;FVector Center;
        if(!UHOEForgeboxNaturalPanelAuthoring::PreviewRoadJunction(Roads,TrimStarts,Center,Report))return Fail(FText::FromString(Report));
        if(Op==0){Status=FText::FromString(Report);return FReply::Handled();}
        auto* Material=JunctionMaterialPath.IsEmpty()?nullptr:LoadObject<UMaterialInterface>(nullptr,*JunctionMaterialPath);
        if(!Material)return Fail(LOCTEXT("JunctionMat","Choose a valid junction material in the panel."));
        const FString Confirm=Report+FString::Printf(TEXT("\nTrim %dm; sections max %dm; material %s.\nCreate independent junction + output sections, make these originals editor-only and disable their collision? Restore is available. Landscape is read-only."),JunctionTrimMeters,RoadSectionLengthMeters,*Material->GetName());
        if(FMessageDialog::Open(EAppMsgType::YesNo,FText::FromString(Confirm))!=EAppReturnType::Yes)
            return Fail(LOCTEXT("JunctionCancelled","Cancelled; no changes."));
        auto* Node=UHOEForgeboxRoadJunctionAuthoring::BuildRoadJunction(Roads,TrimStarts,Center,100.f*JunctionTrimMeters,100.f*RoadSectionLengthMeters,Material,true,true,Report);
        if(!Node)return Fail(FText::FromString(Report));
        if(auto* Actors=GEditor->GetEditorSubsystem<UEditorActorSubsystem>())Actors->SetSelectedLevelActors({Node});
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply RoadSurvey()
    {
        auto* A=Cast<AHOERoadProfileActor>(SelectedActor());
        if(!bRoadProfileUiVerified||!EditableWorld()||!A)return Fail(LOCTEXT("RoadSurveySelected","Select exactly one original road outside Play."));
        const auto Survey=A->SurveyRoad(true);Status=FText::FromString(Survey.Status);Refresh();return FReply::Handled();
    }
    FReply RoadSectionOp(int32 Op)
    {
        auto* Source=Cast<AHOERoadProfileActor>(SelectedActor());
        if(!bRoadProfileUiVerified||!EditableWorld()||!Source)return Fail(LOCTEXT("RoadSectionSelect","Select exactly one original road outside Play."));
        FString Report;bool bOK=false;
        if(Op==0)bOK=!UHOEForgeboxRoadSectionAuthoring::BuildRoadSections(Source,100.f*RoadSectionLengthMeters,true,Report).IsEmpty();
        else if(Op==1)bOK=UHOEForgeboxRoadSectionAuthoring::ValidateRoadSections(Source,Report);
        else if(Op==2)bOK=UHOEForgeboxRoadSectionAuthoring::RestoreRoadSource(Source,Report);
        if(!bOK)return Fail(FText::FromString(Report));
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply RiverSectionOp(int32 Op)
    {
        if(!bRiverSectionUiVerified)return Fail(LOCTEXT("RiverSectionUnverified","River Section validation is pending; no river changed."));
        auto* Source=Cast<AHOERiverSplineActor>(SelectedActor());
        if(!EditableWorld()||!Source)return Fail(LOCTEXT("RiverSectionSelect","Select exactly one original river source outside Play."));
        FString Report;bool bOK=false;
        if(Op==0)bOK=!UHOEForgeboxRiverSectionAuthoring::BuildRiverSections(Source,100.f*RiverSectionLengthMeters,true,Report).IsEmpty();
        else if(Op==1)bOK=UHOEForgeboxRiverSectionAuthoring::ValidateRiverSections(Source,Report);
        else if(Op==2)bOK=UHOEForgeboxRiverSectionAuthoring::RestoreRiverSource(Source,Report);
        if(!bOK)return Fail(FText::FromString(Report));
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply TowerGateVariant(bool bRestore)
    {
        if(!bTowerGateUiVerified)return Fail(LOCTEXT("TowerGateUnverified","Detailed tower/gate fixture validation is pending."));
        const auto* Selected=SelectedActor();
        if(!EditableWorld()||!Selected||Selected->GetClass()->GetPathName()!=TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed.BP_HOE_FortressWallSpline_Detailed_C"))
            return Fail(LOCTEXT("TowerGateSelect","Select exactly the separately duplicated detailed fortress Blueprint actor."));
        auto* Variant=LoadObject<UBlueprint>(nullptr,TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed.BP_HOE_FortressWallSpline_Detailed"));
        const TCHAR* Keys[]={TEXT("SM_Fortress_Tower_ShellSector30_Detailed"),TEXT("SM_Fortress_Tower_DoorSector30_Detailed"),TEXT("SM_Fortress_Tower_ObservationRoof_Detailed"),TEXT("SM_Fortress_GatehouseFinalLanding_Detailed_Compat")};
        UStaticMesh* Parts[4]={};
        for(int32 I=0;I<4;++I)
        {
            const FString Path=FString(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/Meshes/"))+Keys[I]+TEXT(".")+Keys[I];
            Parts[I]=LoadObject<UStaticMesh>(nullptr,*Path);
            if(!Parts[I])return Fail(LOCTEXT("TowerGateMissing","Verified separate tower or gate model is missing; no edit."));
        }
        FString Report;
        if(!UHOEForgeboxFortressTowerGateAuthoring::ConfigureTowerGateVariant(Variant,Parts[0],Parts[1],Parts[2],Parts[3],bRestore,Report))
            return Fail(FText::FromString(Report));
        Status=FText::FromString(Report+TEXT(" Existing detailed instances may require recreation/regeneration; original fortress BP untouched."));
        Refresh();return FReply::Handled();
    }
    FReply SpawnRiver(EHOERiverPreset Preset,const TCHAR* Label)
    {
        if(!EditableWorld())return Fail(LOCTEXT("RiverStopPlay","Stop Play before editing rivers."));
        const FScopedTransaction Tx(LOCTEXT("CreateRiver","HOE: Create spline river"));
        auto* Actor=Cast<AHOERiverSplineActor>(Spawn(AHOERiverSplineActor::StaticClass(),Label));
        if(!Actor)return Fail(LOCTEXT("RiverSpawnFailure","Cannot spawn river."));
        Actor->Modify();
        if(!Actor->ApplyPreset(Preset)){Actor->Destroy();return Fail(LOCTEXT("RiverPresetFailure","Cannot apply river preset."));}
        Actor->MarkPackageDirty();Status=LOCTEXT("RiverReady","River created. Edit PathSpline and profile, then Rebuild River.");
        Refresh();return FReply::Handled();
    }
    FReply SpawnFamily(EHOEWorldSplineFamily Family, const TCHAR* Label)
    {
        if (!EditableWorld()) return Fail(LOCTEXT("Play","Остановите плейтест перед редактированием."));
        const FScopedTransaction Transaction(LOCTEXT("CreateNative","HOE: создать секцию маршрута"));
        AHOEWorldSplineActor* Actor=Cast<AHOEWorldSplineActor>(Spawn(AHOEWorldSplineActor::StaticClass(),Label));
        if (!Actor) return Fail(LOCTEXT("SpawnFailed","Не удалось создать секцию."));
        Actor->Modify();
        ApplyPreset(Actor,Family);
        Actor->PathSpline->Modify();
        Actor->PathSpline->ClearSplinePoints(false);
        Actor->PathSpline->AddSplinePoint(FVector::ZeroVector,ESplineCoordinateSpace::Local,false);
        Actor->PathSpline->AddSplinePoint(FVector(1200,0,0),ESplineCoordinateSpace::Local,false);
        Actor->PathSpline->UpdateSpline();
        Actor->RerunConstructionScripts();
        Actor->MarkPackageDirty();
        Status = FText::FromString(Actor->GenerationStatus);
        Refresh();
        return FReply::Handled();
    }
    FReply EditSpan(ESpanKind Kind, bool bAdd)
    {
        AActor* Actor=SelectedActor();
        USplineComponent* Path=Spline(Actor);
        if (!EditableWorld() || !Path || !Supports(Actor,Kind)) return Fail(LOCTEXT("Invalid","Выберите подходящий генератор."));
        const int32 Count=Path->GetNumberOfSplinePoints();
        if (PointIndex < 0 || PointIndex >= Count || (Kind!=ESpanKind::Gate && PointIndex+1>=Count))
            return Fail(LOCTEXT("Bounds","Номер точки вне диапазона выбранного сплайна."));
        if (bAdd && Kind != ESpanKind::Gate)
        {
            const ESpanKind Other=Kind==ESpanKind::Stair?ESpanKind::Bridge:ESpanKind::Stair;
            if (ReadIndices(Actor,SpanProperty(Other)).Contains(PointIndex))
                return Fail(LOCTEXT("Conflict","На этом участке уже назначен мост или лестница. Сначала уберите старый тип."));
        }
        TArray<int32> Values=ReadIndices(Actor,SpanProperty(Kind));
        if (bAdd) Values.AddUnique(PointIndex); else Values.Remove(PointIndex);
        Values.Sort();
        const FScopedTransaction Transaction(LOCTEXT("EditSpan","HOE: изменить тип участка"));
        Actor->Modify();
        Actor->PreEditChange(nullptr);
        if (!WriteIndices(Actor,SpanProperty(Kind),Values)) return Fail(LOCTEXT("Property","Параметр Blueprint несовместим."));
        if (bAdd && !EnableProperty(Kind).IsNone())
            if (FBoolProperty* Flag=FindFProperty<FBoolProperty>(Actor->GetClass(),EnableProperty(Kind)))
                Flag->SetPropertyValue_InContainer(Actor,true);
        Actor->PostEditChange();
        Actor->RerunConstructionScripts();
        Actor->MarkPackageDirty();
        Status=LOCTEXT("Updated","Участок обновлён; изменения можно отменить.");
        Refresh();
        return FReply::Handled();
    }
    FReply BakeRailGraph()
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors())return Fail(LOCTEXT("RailGraphWorld","Остановите плейтест перед сборкой графа."));
        TArray<AHOEWorldSplineActor*> Tracks;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
        {
            AHOEWorldSplineActor* A=Cast<AHOEWorldSplineActor>(*It);
            if(!A||!A->IsValidatedRailFamily())return Fail(LOCTEXT("RailGraphSelection","Выберите сплайны одного семейства и колеи."));
            Tracks.Add(A);
        }
        if(Tracks.IsEmpty())return Fail(LOCTEXT("RailGraphEmpty","Выберите один или несколько путей."));
        UWorld* World=GEditor->GetEditorWorldContext().World();
        FScopedTransaction Transaction(LOCTEXT("BakeRailGraphTx","HOE: собрать независимый граф путей"));
        FActorSpawnParameters Params;Params.OverrideLevel=Tracks[0]->GetLevel();Params.ObjectFlags|=RF_Transactional;
        Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        AHOERailRouteNetwork* Network=World->SpawnActor<AHOERailRouteNetwork>(AHOERailRouteNetwork::StaticClass(),Tracks[0]->GetActorLocation(),FRotator::ZeroRotator,Params);
        if(!Network)return Fail(LOCTEXT("RailGraphSpawnFail","Не удалось создать граф."));
        FString Error;
        if(!Network->BakeSelectedSplines(Tracks,200.f,Error))
        {
            World->DestroyActor(Network);return Fail(FText::FromString(Error));
        }
        Network->SetActorLabel(TEXT("HOE Rail Network"));
        Network->SetFolderPath(Tracks[0]->GetFolderPath());
        Network->MarkPackageDirty();
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Network});
        Status=FText::Format(LOCTEXT("RailGraphOK","Граф создан: {0} путей, {1} стрелок. Геометрия не изменена."),FText::AsNumber(Network->Graph.Segments.Num()),FText::AsNumber(Network->Graph.Junctions.Num()));
        Refresh();return FReply::Handled();
    }

    FReply AppendRailPath()
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("RailAppendSelect","Выберите один граф и один узкоколейный сплайн."));
        AHOERailRouteNetwork* Network=nullptr;
        AHOEWorldSplineActor* Track=nullptr;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
        {
            if(auto* N=Cast<AHOERailRouteNetwork>(*It))Network=N;
            if(auto* S=Cast<AHOEWorldSplineActor>(*It))Track=S;
        }
        if(!Network||!Track)return Fail(LOCTEXT("RailAppendInvalid","Нужны один граф и один сплайн узкоколейки."));
        FScopedTransaction Transaction(LOCTEXT("RailAppendTx","HOE: присоединить продолжение пути"));
        FString Error;
        if(!Network->AppendOpenSpline(Track,100.f,Error)){Transaction.Cancel();return Fail(FText::FromString(Error));}
        Status=FText::Format(LOCTEXT("RailAppendOK","Путь присоединён. Всего участков: {0}. Старые узлы и стрелки сохранены."),
            FText::AsNumber(Network->Graph.Segments.Num()));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Network});
        Refresh();return FReply::Handled();
    }

    FReply CreateR479(bool bForward)
    {
        auto* Net=Cast<AHOERailRouteNetwork>(SelectedActor());
        if(!EditableWorld()||!Net||!Net->Graph.Segments.IsValidIndex(RailSegmentIndex))
            return Fail(LOCTEXT("R479NoGraph","Выберите граф узкоколейки и допустимый индекс участка."));
        FHOERailCursor Cursor;Cursor.SegmentId=Net->Graph.Segments[RailSegmentIndex].Id;
        Cursor.DistanceCm=RailStartM*100.f;Cursor.bForward=bForward;
        FString Error;
        auto* Lead=UHOEForgeboxRailAuthoring::CreateLocomotive(Net,Cursor,Error);
        if(!Lead)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Lead});
        Status=LOCTEXT("R479Created","Паровоз создан; выберите тип вагонетки. Начальный газ = 0.");
        Refresh();return FReply::Handled();
    }
    float StandardTurnoutLengthM=120.f;
    FReply CreateStandardTurnout(bool bAtEnd)
    {
        if(!bStandardTurnoutUiVerified)return Fail(LOCTEXT("StdTurnoutPending","Measured turnout fixture proof pending."));
        auto* Net=Cast<AHOERailRouteNetwork>(SelectedActor());
        if(!EditableWorld()||!Net||!Net->bStandardGauge)return Fail(LOCTEXT("StdTurnoutSelect","Select one measured 1435 mm route network outside Play."));
        FString Report;auto* Turnout=UHOEForgeboxStandardTurnoutAuthoring::AppendRightTurnout(Net,RailSegmentIndex,bAtEnd,100.f*StandardTurnoutLengthM,Report);
        if(!Turnout)return Fail(FText::FromString(Report));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Turnout});
        Status=FText::FromString(Report);Refresh();return FReply::Handled();
    }
    FReply CreateStandard(bool bForward)
    {
        auto* Net=Cast<AHOERailRouteNetwork>(SelectedActor());
        if(!EditableWorld()||!Net||!Net->Graph.Segments.IsValidIndex(RailSegmentIndex))return Fail(LOCTEXT("StdSelect","Select a standard route network and valid segment index."));
        FHOERailCursor C;C.SegmentId=Net->Graph.Segments[RailSegmentIndex].Id;C.DistanceCm=RailStartM*100.f;C.bForward=bForward;
        FString Error;auto* Lead=UHOEForgeboxStandardRailAuthoring::CreateLocomotive(Net,C,Error);
        if(!Lead)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Lead});
        Status=LOCTEXT("StdCreated","Standard steam locomotive created, stopped.");Refresh();return FReply::Handled();
    }
    FReply CreateStandardCar(FName Kind)
    {
        if(!EditableWorld())return Fail(LOCTEXT("StdStopPlay","Stop Play before editing rolling stock."));
        FString Error;
        if(auto* Lead=Cast<AHOEStandardRailVehicle>(SelectedActor()))
        {
            if(!UHOEForgeboxStandardRailAuthoring::AppendWagon(Lead,Kind,Error))return Fail(FText::FromString(Error));
            Status=FText::Format(LOCTEXT("StdAppendOK","Standard consist: {0} wagons"),FText::AsNumber(Lead->ConsistWagons.Num()));
        }
        else if(auto* Net=Cast<AHOERailRouteNetwork>(SelectedActor()))
        {
            if(!Net->Graph.Segments.IsValidIndex(RailSegmentIndex))return Fail(LOCTEXT("StdBadIndex","Choose a valid route segment."));
            FHOERailCursor C;C.SegmentId=Net->Graph.Segments[RailSegmentIndex].Id;C.DistanceCm=RailStartM*100.f;C.bForward=true;
            if(!UHOEForgeboxStandardRailAuthoring::CreateParkedWagon(Net,C,Kind,Error))return Fail(FText::FromString(Error));
            Status=LOCTEXT("StdParked","Independent standard wagon created and parked.");
        }
        else return Fail(LOCTEXT("StdChooseLead","Select a standard locomotive or standard route network."));
        Refresh();return FReply::Handled();
    }
    FReply AppendR479(EHOEForgeboxWagonKind Kind)
    {
        auto* Lead=Cast<AHOERailVehiclePrototype>(SelectedActor());
        if(!EditableWorld()||!Lead)return Fail(LOCTEXT("R479SelectLead","Выберите один паровоз R479."));
        FString Error;
        if(!UHOEForgeboxRailAuthoring::AppendWagon(Lead,Kind,Error))return Fail(FText::FromString(Error));
        Status=FText::Format(LOCTEXT("R479Appended","Вагон добавлен. В составе {0} вагонов."),FText::AsNumber(Lead->ConsistWagons.Num()));
        Refresh();return FReply::Handled();
    }
    FReply SwapR479Art(bool bDetailed)
    {
        auto* Lead=Cast<AHOERailVehiclePrototype>(SelectedActor());
        if(!EditableWorld()||!Lead)return Fail(LOCTEXT("R479SelectLead","Выберите один паровоз R479."));
        FString Error;
        if(!UHOEForgeboxRailAuthoring::SetLocomotiveArt(Lead,bDetailed,Error))return Fail(FText::FromString(Error));
        Status=bDetailed?LOCTEXT("R479ArtOK","Материалы PBR применены; колёса, Жила и маршрут сохранены."):LOCTEXT("R479PreviewOK","Измерительная модель восстановлена; маршрут сохранён.");
        Refresh();return FReply::Handled();
    }
    FReply RefitR479()
    {
        auto* Lead=Cast<AHOERailVehiclePrototype>(SelectedActor());
        if(!EditableWorld()||!Lead)return Fail(LOCTEXT("R479SelectLead","Выберите один паровоз R479."));
        FString Error;
        if(!UHOEForgeboxRailAuthoring::RefitConsist(Lead,Error))return Fail(FText::FromString(Error));
        Status=LOCTEXT("R479RefitOK","Состав выставлен на начальный курсор.");Refresh();return FReply::Handled();
    }
    FReply CreateR479Assembly(bool bTurntable)
    {
        if(!EditableWorld()||!SelectedActor())return Fail(LOCTEXT("R479Anchor","Выберите один TargetPoint."));
        FString Error;
        auto* Net=bTurntable?UHOEForgeboxRailAuthoring::CreateTurntableAssembly(SelectedActor(),Error):
            UHOEForgeboxRailAuthoring::CreateTurnoutAssembly(SelectedActor(),Error);
        if(!Net)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Net});
        Status=FText::Format(LOCTEXT("R479AssemblyOK","Шаблон создан: {0} путей, {1} стрелок, {2} блокировок. Выбран граф."),
            FText::AsNumber(Net->Graph.Segments.Num()),FText::AsNumber(Net->Graph.Junctions.Num()),FText::AsNumber(Net->Graph.Gates.Num()));
        Refresh();return FReply::Handled();
    }

    FReply AttachR479Assembly(bool bTurntable)
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("R479JoinTwo","Выберите существующий граф и TargetPoint новой сборки."));
        AHOERailRouteNetwork* Network=nullptr;
        AActor* Anchor=nullptr;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
        {
            if(auto* N=Cast<AHOERailRouteNetwork>(*It))Network=N;
            else Anchor=Cast<AActor>(*It);
        }
        FString Error;
        auto* Net=UHOEForgeboxRailAuthoring::AttachNewRailAssembly(Network,Anchor,bTurntable,Error);
        if(!Net)return Fail(FText::FromString(Error));
        Status=FText::Format(LOCTEXT("R479JoinOK","Узел присоединён: {0} участков, {1} стрелок, {2} блокировок. Старые ID сохранены."),
            FText::AsNumber(Net->Graph.Segments.Num()),FText::AsNumber(Net->Graph.Junctions.Num()),FText::AsNumber(Net->Graph.Gates.Num()));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Net});Refresh();return FReply::Handled();
    }


    FReply CreateStair(bool bDetailed)
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("StairTargets","Выберите две точки TargetPoint."));
        TArray<AActor*> Markers;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
            if(auto* Actor=Cast<AActor>(*It))Markers.Add(Actor);
        if(Markers.Num()!=2)return Fail(LOCTEXT("StairTargets","Выберите две точки TargetPoint."));
        FString Error;
        auto* Stair=bDetailed?UHOEForgeboxBridgeAuthoring::CreateDetailedStair(Markers[0],Markers[1],StairRiser,StairLanding,StairFlight,StairWidth,Error):
            UHOEForgeboxBridgeAuthoring::CreateStair(Markers[0],Markers[1],StairRiser,StairLanding,StairFlight,StairWidth,Error);
        if(!Stair)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Stair});
        Status=FText::FromString(Stair->GenerationStatus);Refresh();return FReply::Handled();
    }

    FReply CreateExactKitFromMarkers()
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("ExactKitSelectMarkers","Выберите две точки TargetPoint."));
        TArray<AActor*> Markers;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)if(auto* A=Cast<AActor>(*It))Markers.Add(A);
        if(Markers.Num()!=2)return Fail(LOCTEXT("ExactKitSelectMarkers","Выберите две точки TargetPoint."));
        if(Markers[0]->GetActorLabel()>Markers[1]->GetActorLabel())Swap(Markers[0],Markers[1]);
        auto* Kit=ExactKitPath.IsEmpty()?nullptr:LoadObject<UHOEBridgeModuleKit>(nullptr,*ExactKitPath);
        if(!Kit)return Fail(LOCTEXT("ExactKitSelectAsset","Выберите доступный модульный набор."));
        FString Error;auto* B=UHOEForgeboxBridgeAuthoring::CreateExactKitBridge(Markers[0],Markers[1],Kit,Error);
        if(!B)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({B});
        Status=FText::FromString(B->GenerationStatus);Refresh();return FReply::Handled();
    }
    FReply CreateExactKitFromSpline()
    {
        auto* Path=Cast<AHOEWorldSplineActor>(SelectedActor());
        if(!EditableWorld()||!IsValid(Path)||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=1)
            return Fail(LOCTEXT("ExactKitSelectSpline","Выберите один пустой сплайн Forgebox."));
        auto* Kit=ExactKitPath.IsEmpty()?nullptr:LoadObject<UHOEBridgeModuleKit>(nullptr,*ExactKitPath);
        if(!Kit)return Fail(LOCTEXT("ExactKitSelectAsset","Выберите доступный модульный набор."));
        FString Error;auto* B=UHOEForgeboxBridgeAuthoring::CreateExactKitBridgeFromSpline(Path,Kit,Error);
        if(!B)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({B});
        Status=FText::FromString(B->GenerationStatus);Refresh();return FReply::Handled();
    }

    FReply CreateExactStoneBridge()
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("ExactBridgeTargets","Выберите две точки TargetPoint."));
        TArray<AActor*> Markers;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
            if(auto* Actor=Cast<AActor>(*It))Markers.Add(Actor);
        if(Markers.Num()!=2)return Fail(LOCTEXT("ExactBridgeTargets","Выберите две точки TargetPoint."));
        if(Markers[0]->GetActorLabel()>Markers[1]->GetActorLabel())Swap(Markers[0],Markers[1]);
        auto* Kit=LoadObject<UHOEBridgeModuleKit>(nullptr,TEXT("/Game/HOE/Art/Infrastructure/Forgebox/StoneBridge6m/DA_HOE_StoneBridge6m.DA_HOE_StoneBridge6m"));
        if(!Kit)return Fail(LOCTEXT("ExactBridgeMissingKit","Художественный набор ещё не импортирован. Используйте черновой мост."));
        FString Error;auto* Bridge=UHOEForgeboxBridgeAuthoring::CreateExactKitBridge(Markers[0],Markers[1],Kit,Error);
        if(!Bridge)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Bridge});
        Status=FText::FromString(Bridge->GenerationStatus);Refresh();return FReply::Handled();
    }

    FReply CreateRigidBridge(EHOERigidBridgeStyle Style)
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("RigidBridgeTargets","Выберите две точки TargetPoint."));
        TArray<AActor*> Markers;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
            if(auto* Actor=Cast<AActor>(*It))Markers.Add(Actor);
        if(Markers.Num()!=2)return Fail(LOCTEXT("RigidBridgeTargets","Выберите две точки TargetPoint."));
        if(Markers[0]->GetActorLabel()>Markers[1]->GetActorLabel())Swap(Markers[0],Markers[1]);
        FString Error;
        auto* Bridge=UHOEForgeboxBridgeAuthoring::CreateRigidBridge(Markers[0],Markers[1],Style,RigidBridgeSpan,RigidBridgeWidth,RigidBridgeDepth,Error);
        if(!Bridge)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Bridge});
        Status=FText::FromString(Bridge->GenerationStatus);Refresh();return FReply::Handled();
    }

    FReply CreateRopeBridge(bool bDetailed)
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=2)
            return Fail(LOCTEXT("BridgeTwoTargets","Выберите две точки TargetPoint."));
        TArray<AActor*> Markers;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
            if(auto* Actor=Cast<AActor>(*It))Markers.Add(Actor);
        if(Markers.Num()!=2)return Fail(LOCTEXT("BridgeTwoTargets","Выберите две точки TargetPoint."));
        // Stable arbitrary direction by label; sag and physical span are symmetric under reversal.
        if(Markers[0]->GetActorLabel()>Markers[1]->GetActorLabel())Swap(Markers[0],Markers[1]);
        FString Error;
        auto* Bridge=bDetailed?UHOEForgeboxBridgeAuthoring::CreateDetailedRopeBridge(Markers[0],Markers[1],RopeSag,RopeWidth,Error):
            UHOEForgeboxBridgeAuthoring::CreateRopeBridge(Markers[0],Markers[1],RopeSag,RopeWidth,Error);
        if(!Bridge)return Fail(FText::FromString(Error));
        GEditor->GetEditorSubsystem<UEditorActorSubsystem>()->SetSelectedLevelActors({Bridge});
        Status=FText::FromString(Bridge->GenerationStatus);Refresh();return FReply::Handled();
    }
    FReply ApplyArtWall()
    {
        auto* A=Cast<AHOEWorldSplineActor>(SelectedActor());
        if(!EditableWorld()||!IsValid(A)||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=1)
            return Fail(LOCTEXT("ArtWallSelect","Выберите одну подпорную стенку или набережную Forgebox."));
        FString Error;
        if(!UHOEForgeboxInfrastructureAuthoring::ApplyDetailedRetainingQuay(A,ArtWallHeight,Error))return Fail(FText::FromString(Error));
        Status=FText::FromString(A->GenerationStatus);Refresh();return FReply::Handled();
    }

    FReply ApplyArtPipe()
    {
        auto* A=Cast<AHOEWorldSplineActor>(SelectedActor());
        if(!EditableWorld()||!IsValid(A)||!GEditor->GetSelectedActors()||GEditor->GetSelectedActors()->Num()!=1)
            return Fail(LOCTEXT("ArtPipeSelect","Выберите один сплайн паропровода Forgebox."));
        FString Error;
        if(!UHOEForgeboxInfrastructureAuthoring::ApplyDetailedSteamPipe(A,Error))return Fail(FText::FromString(Error));
        Status=FText::FromString(A->GenerationStatus);Refresh();return FReply::Handled();
    }

    FReply SurveyRoute()
    {
        auto* A=Cast<AHOEWorldSplineActor>(SelectedActor());
        if(!EditableWorld()||!IsValid(A))return Fail(LOCTEXT("SurveySelect","Выберите один сплайн Forgebox."));
        const auto S=A->SurveyTerrain(SurveyStep,10000.f,SurveyGrade,SurveyCut,SurveyOffset);
        if(!S.bValid)return Fail(FText::FromString(S.Status));
        FString Msg=S.Status;
        for(int32 I=0;I<S.Issues.Num();++I)
        {
            const auto& R=S.Issues[I];const FString Row=FString::Printf(TEXT("\n%.1f–%.1f м: %s%s%s%s"),R.StartCm*.01f,R.EndCm*.01f,
                R.IssueMask&1?TEXT("выемка "):TEXT(""),R.IssueMask&2?TEXT("насыпь "):TEXT(""),
                R.IssueMask&4?TEXT("уклон "):TEXT(""),R.IssueMask&8?TEXT("нет Landscape"):TEXT(""));
            if(I<8)Msg+=Row;
            UE_LOG(LogTemp,Display,TEXT("Forgebox survey %s: %s"),*A->GetActorLabel(),*Row);
        }
        if(S.Issues.Num()>8)Msg+=TEXT("\nДругие интервалы: Output Log.");
        Status=FText::FromString(Msg);return FReply::Handled();
    }

    FReply SplitSections()
    {
        AHOEWorldSplineActor* Master=Cast<AHOEWorldSplineActor>(SelectedActor());
        if (!EditableWorld() || !Master || !Master->bGenerateGeometry || Master->SplineLayers.IsEmpty())
            return Fail(LOCTEXT("SplitInvalid","Выберите активный нативный сплайн со слоями."));
        if(Master->IsRailValidationEnabled())
        {FString Error;float R,G;if(!Master->ValidateRailGeometry(Error,R,G))return Fail(FText::FromString(Error));}
        USplineComponent* Source=Master->PathSpline;
        const double Length=Source->GetSplineLength();
        const double Target=FMath::Clamp(double(SectionLengthMeters)*100.,2500.,200000.);
        if (Length<=Target) return Fail(LOCTEXT("SplitShort","Маршрут уже помещается в одну секцию."));
        const int32 Count=FMath::CeilToInt(Length/Target);
        if(Count<2 || Count>200) return Fail(LOCTEXT("SplitLimit","За одну операцию можно создать 2–200 секций. Увеличьте длину секции."));
        if(Source->IsClosedLoop()) return Fail(LOCTEXT("SplitLoop","Замкнутый маршрут пока не разделяется автоматически."));
        UWorld* World=GEditor->GetEditorWorldContext().World();
        const FScopedTransaction Transaction(LOCTEXT("SplitTx","HOE: разделить маршрут на пространственные секции"));
        const FName Route = Master->RouteId.IsNone() ?
            FName(*FString::Printf(TEXT("HOE_%s"),*FGuid::NewGuid().ToString(EGuidFormats::Digits))) : Master->RouteId;
        const FName OriginalRoute=Master->RouteId;
        Master->Modify();
        Master->RouteId=Route;
        TArray<AHOEWorldSplineActor*> Created;
        for(int32 I=0;I<Count;++I)
        {
            const double D0=Length*double(I)/Count;
            const double D1=Length*double(I+1)/Count;
            const FVector Origin=Source->GetLocationAtDistanceAlongSpline(D0,ESplineCoordinateSpace::World);
            FActorSpawnParameters Params;
            Params.OverrideLevel=Master->GetLevel();
            Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            Params.ObjectFlags|=RF_Transactional;
            AHOEWorldSplineActor* Part=World->SpawnActor<AHOEWorldSplineActor>(AHOEWorldSplineActor::StaticClass(),Origin,FRotator::ZeroRotator,Params);
            if(!Part)
            {
                for(AHOEWorldSplineActor* FailedPart:Created) World->DestroyActor(FailedPart);
                Master->RouteId=OriginalRoute;
                return Fail(LOCTEXT("SplitFailure","Создание секций не завершено. Исходный маршрут не изменён."));
            }
            Created.Add(Part);
            Part->Modify();
            Part->PathSpline->Modify();
            Part->Family=Master->Family;
            Part->bEnforceRailGeometry=Master->bEnforceRailGeometry;
            Part->MinimumRailBendRadiusCm=Master->MinimumRailBendRadiusCm;
            Part->MaximumRailGradePercent=Master->MaximumRailGradePercent;
            Part->MaximumRailJoinAngleDegrees=Master->MaximumRailJoinAngleDegrees;
            Part->RailHeadOffsetCm=Master->RailHeadOffsetCm;
            Part->StandardGaugeCm=Master->StandardGaugeCm;
            Part->StandardRailHeadWidthCm=Master->StandardRailHeadWidthCm;
            Part->StandardAxleLoadTonnes=Master->StandardAxleLoadTonnes;
            Part->SplineLayers=Master->SplineLayers;
            if (I+1<Count) for(FHOESplineLayer& Layer:Part->SplineLayers) if(Layer.Placement==EHOESplinePlacement::RepeatedMesh) Layer.bIncludeEnd=false;
            Part->RouteId=Route;
            Part->SectionIndex=I;
            Part->MaxGeneratedPieces=Master->MaxGeneratedPieces;
            if (Part->CanChangeIsSpatiallyLoadedFlag()) Part->SetIsSpatiallyLoaded(true);
            Part->SetActorLabel(FString::Printf(TEXT("%s_Section_%03d"),*Master->GetActorLabel(),I));
            Part->SetFolderPath(Master->GetFolderPath());
            USplineComponent* Path=Part->PathSpline;
            Path->ClearSplinePoints(false);
            const int32 Samples=FMath::Clamp(FMath::CeilToInt((D1-D0)/200.),1,1000);
            const double Step=(D1-D0)/Samples;
            for(int32 J=0;J<=Samples;++J)
            {
                const double D=D0+double(J)*Step;
                const FVector P=Source->GetLocationAtDistanceAlongSpline(D,ESplineCoordinateSpace::World);
                Path->AddSplinePoint(P,ESplineCoordinateSpace::World,false);
                Path->SetSplinePointType(J,ESplinePointType::CurveCustomTangent,false);
                const FVector Tangent=Source->GetDirectionAtDistanceAlongSpline(D,ESplineCoordinateSpace::World)*Step;
                Path->SetTangentAtSplinePoint(J,Tangent,ESplineCoordinateSpace::World,false);
            }
            Path->UpdateSpline();
            Part->RerunConstructionScripts();
            if(Part->GeneratedPieces<=0)
            {
                for(AHOEWorldSplineActor* FailedPart:Created) World->DestroyActor(FailedPart);
                Master->RouteId=OriginalRoute;
                return Fail(LOCTEXT("SplitBudget","Секция не сгенерировалась. Исходный маршрут сохранён; проверьте лимит элементов."));
            }
            Part->MarkPackageDirty();
        }
        Master->Modify();
        Master->RouteId=Route;
        Master->bGenerateGeometry=false;
        if (Master->CanChangeIsSpatiallyLoadedFlag()) Master->SetIsSpatiallyLoaded(false);
        Master->SetActorLabel(Master->GetActorLabel()+TEXT("_Master"));
        Master->RerunConstructionScripts();
        Master->MarkPackageDirty();
        Status=FText::Format(LOCTEXT("SplitOK","Сформировано {0} секций. Исходный сплайн оставлен для редактирования без геометрии."),FText::AsNumber(Count));
        Refresh();
        return FReply::Handled();
    }
    FReply Rebuild()
    {
        AActor* Actor=SelectedActor();
        if(EditableWorld())
            if(auto* Bridge=Cast<AHOERopeBridgeActor>(Actor))
            {
                const FScopedTransaction Tx(LOCTEXT("RebuildRope","HOE: Rebuild rope bridge"));
                Bridge->RebuildBridge();Bridge->MarkPackageDirty();Status=FText::FromString(Bridge->GenerationStatus);Refresh();return FReply::Handled();
            }
        if (!EditableWorld() || !Spline(Actor)) return Fail(LOCTEXT("NoSpline","Выберите сплайн вне плейтеста."));
        const FScopedTransaction Transaction(LOCTEXT("RebuildTx","HOE: перестроить сплайн"));
        Actor->Modify();
        Actor->RerunConstructionScripts();
        Actor->MarkPackageDirty();
        Status=LOCTEXT("Rebuilt","Генератор перестроен.");
        Refresh();
        return FReply::Handled();
    }
};

class FHOEWorldBuilderToolsModule final : public IModuleInterface
{
public:
    void StartupModule() override
    {
        FGlobalTabmanager::Get()->RegisterNomadTabSpawner(TabId,FOnSpawnTab::CreateRaw(this,&FHOEWorldBuilderToolsModule::SpawnTab))
            .SetDisplayName(LOCTEXT("Tab","HOE-Forgebox"))
            .SetMenuType(ETabSpawnerMenuType::Hidden);
        UToolMenus::RegisterStartupCallback(FSimpleMulticastDelegate::FDelegate::CreateRaw(this,&FHOEWorldBuilderToolsModule::RegisterMenus));
    }
    void ShutdownModule() override
    {
        UToolMenus::UnRegisterStartupCallback(this);
        UToolMenus::UnregisterOwner(this);
        FGlobalTabmanager::Get()->UnregisterNomadTabSpawner(TabId);
    }
private:
    void RegisterMenus()
    {
        FToolMenuOwnerScoped Owner(this);
        UToolMenu* Menu = UToolMenus::Get()->ExtendMenu("LevelEditor.MainMenu.Window");
        FToolMenuSection& Section = Menu->FindOrAddSection("HOEWorldBuilder");
        Section.AddMenuEntry("HOEWorldBuilderOpen",LOCTEXT("Open","HOE-Forgebox"),LOCTEXT("Tooltip","Открыть инструменты сборки мира HOE."),
            FSlateIcon(),FUIAction(FExecuteAction::CreateLambda([](){FGlobalTabmanager::Get()->TryInvokeTab(TabId);})));
    }
    TSharedRef<SDockTab> SpawnTab(const FSpawnTabArgs&)
    {
        return SNew(SDockTab).TabRole(ETabRole::NomadTab)[SNew(SHOEBuilderPanel)];
    }
};
}
#undef LOCTEXT_NAMESPACE
IMPLEMENT_MODULE(FHOEWorldBuilderToolsModule, HOEWorldBuilderTools)





