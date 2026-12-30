#include "HOEWorldSplineActor.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

void AHOEWorldSplineActor::ConfigureStandardRailPreset()
{
    Family=EHOEWorldSplineFamily::StandardRail;
    bEnforceRailGeometry=true;
    StandardGaugeCm=143.5f;StandardRailHeadWidthCm=7.f;StandardAxleLoadTonnes=18.f;
    MinimumRailBendRadiusCm=15000.f;MaximumRailGradePercent=2.5f;MaximumRailJoinAngleDegrees=2.f;
    RailHeadOffsetCm=28.f;
    SplineLayers.Reset();
    UStaticMesh* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    UMaterialInterface* Dark=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark.dark"));
    const TCHAR* Root=TEXT("/Game/HOE/Art/Transportation/Forgebox/StandardRail/Meshes/StandardTrack/");
    auto LoadPart=[Root](const TCHAR* Name){const FString Path=FString(Root)+Name+TEXT(".")+Name;return LoadObject<UStaticMesh>(nullptr,*Path);};
    UStaticMesh* Rail=LoadPart(TEXT("SM_StdTrack_Rail4m"));
    UStaticMesh* Sleeper=LoadPart(TEXT("SM_StdTrack_Sleeper65"));
    UStaticMesh* Clip=LoadPart(TEXT("SM_StdTrack_FastenerSingle"));
    const bool bMeasuredKit=Rail&&Sleeper&&Clip;
    for(int32 Sign:{-1,1})
    {
        auto& L=SplineLayers.AddDefaulted_GetRef();L.Mesh=bMeasuredKit?Rail:Cube;
        L.LayerRole=bMeasuredKit?(Sign<0?TEXT("StandardArtLeftRail"):TEXT("StandardArtRightRail")):(Sign<0?TEXT("StandardLeftRail"):TEXT("StandardRightRail"));
        L.SpacingCm=400.f;L.Scale=bMeasuredKit?FVector::OneVector:FVector(1,.07,.18);L.Offset=FVector(0,Sign*75.25,bMeasuredKit?0:19);
        if(!bMeasuredKit)L.MaterialOverride=Dark;
    }
    auto Repeated=[this](UStaticMesh* M,FName LayerKind,FVector Scale,FVector Offset)
    {
        auto& L=SplineLayers.AddDefaulted_GetRef();L.Mesh=M;L.LayerRole=LayerKind;L.Placement=EHOESplinePlacement::RepeatedMesh;
        L.SpacingCm=65.f;L.Scale=Scale;L.Offset=Offset;L.bCenterRepeatedMeshes=true;L.bIncludeEnd=false;L.CollisionProfile=TEXT("NoCollision");
    };
    Repeated(bMeasuredKit?Sleeper:Cube,bMeasuredKit?TEXT("StandardArtSleeper"):TEXT("StandardSleepers"),
        bMeasuredKit?FVector::OneVector:FVector(.25,2.60,.10),bMeasuredKit?FVector::ZeroVector:FVector(0,0,5));
    if(bMeasuredKit)for(int32 Sign:{-1,1})Repeated(Clip,Sign<0?TEXT("StandardArtLeftClip"):TEXT("StandardArtRightClip"),FVector::OneVector,FVector(0,Sign*75.25,0));
    RebuildSpline();
}
