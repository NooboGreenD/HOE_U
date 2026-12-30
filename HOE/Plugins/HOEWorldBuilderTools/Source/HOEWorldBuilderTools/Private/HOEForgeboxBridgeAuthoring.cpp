#include "HOEForgeboxBridgeAuthoring.h"
#include "HOERopeBridgeActor.h"
#include "HOERigidBridgeActor.h"
#include "Engine/TargetPoint.h"
#include "HOEWorldSplineActor.h"
#include "Components/SplineComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "Editor.h"
#include "ScopedTransaction.h"
#define LOCTEXT_NAMESPACE "HOEForgeboxBridgeAuthoring"

namespace
{
AHOERopeBridgeActor* CreateRopeBridgeImpl(AActor* StartMarker,AActor* EndMarker,float SagCm,float WidthCm,bool bDetailed,FString& Error)
{
    Error.Reset();
    UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(StartMarker)||!IsValid(EndMarker)||StartMarker==EndMarker||
       !StartMarker->IsA<ATargetPoint>()||!EndMarker->IsA<ATargetPoint>()||
       StartMarker->GetWorld()!=W||EndMarker->GetWorld()!=W||StartMarker->GetLevel()!=EndMarker->GetLevel())
    {Error=TEXT("Выберите две разные точки TargetPoint в одном редактируемом уровне.");return nullptr;}
    const FVector A=StartMarker->GetActorLocation(),B=EndMarker->GetActorLocation(),Delta=B-A;
    const FRotator Rotation(0,FVector(Delta.X,Delta.Y,0).Rotation().Yaw,0);
    const FTransform T(Rotation,A);
    const FVector Local=T.InverseTransformPosition(B);
    FHOERopeBridgePlan Plan;
    if(!FMath::IsFinite(WidthCm)||WidthCm<80.f||WidthCm>300.f)
    {Error=TEXT("Ширина моста от 80 до 300 см.");return nullptr;}
    if(!FHOERopeBridgeMath::Plan(Local,SagCm,40.f,2.f,Plan,Error))return nullptr;
    for(TActorIterator<AHOERopeBridgeActor> It(W);It;++It)
    {
        const FVector C=It->SampleDeck(0.f),D=It->SampleDeck(1.f);
        if((C.Equals(A,.5)&&D.Equals(B,.5))||(C.Equals(B,.5)&&D.Equals(A,.5)))
        {Error=TEXT("Мост между этими точками уже существует.");return nullptr;}
    }
    auto* Box=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    auto* Rope=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    if(!Box||!Rope){Error=TEXT("Не найдены базовые предварительные меши.");return nullptr;}
    auto* Wood=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/wood.wood"));
    auto* Dark=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/dark.dark"));
    auto ArtMesh=[](const TCHAR* Key)
    {
        const FString Name=FString(TEXT("SM_RopeBridge_"))+Key;
        return LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/RopeBridge/Meshes/"))+Name+TEXT(".")+Name));
    };
    UStaticMesh* Plank=nullptr;UStaticMesh* Post=nullptr;UStaticMesh* Cable=nullptr;UStaticMesh* Lash=nullptr;UStaticMesh* Tie=nullptr;UStaticMesh* Anchor=nullptr;
    if(bDetailed)
    {
        Plank=ArtMesh(TEXT("Plank"));Post=ArtMesh(TEXT("Post"));Cable=ArtMesh(TEXT("Rope"));Lash=ArtMesh(TEXT("Lashing"));Tie=ArtMesh(TEXT("CrossTie"));Anchor=ArtMesh(TEXT("Anchor"));
        if(!Plank||!Post||!Cable||!Lash||!Tie||!Anchor)
        {Error=TEXT("Detailed rope bridge kit is not fully imported; use the preview bridge until then.");return nullptr;}
    }
    FScopedTransaction Tx(LOCTEXT("CreateRopeBridge","HOE: Create adjustable rope bridge"));
    FActorSpawnParameters P;P.OverrideLevel=StartMarker->GetLevel();P.ObjectFlags|=RF_Transactional;
    P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Bridge=W->SpawnActor<AHOERopeBridgeActor>(AHOERopeBridgeActor::StaticClass(),T,P);
    if(!Bridge){Tx.Cancel();Error=TEXT("Не удалось создать мост.");return nullptr;}
    Bridge->Modify();Bridge->BridgeId=FName(*(FString(TEXT("HOE_RopeBridge_"))+FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    Bridge->SetActorLabel(Bridge->BridgeId.ToString().Left(24));Bridge->SetFolderPath(StartMarker->GetFolderPath());
    Bridge->EndLocal=Local;Bridge->SagCm=SagCm;Bridge->DeckWidthCm=WidthCm;
    Bridge->PlankMesh=Box;Bridge->PostMesh=Box;Bridge->CollisionBoxMesh=Box;Bridge->RopeMesh=Rope;
    Bridge->WoodMaterial=Wood;Bridge->RopeMaterial=Dark;
    if(bDetailed)
    {
        Bridge->bDetailedVisualKit=true;Bridge->PlankMesh=Plank;Bridge->PostMesh=Post;Bridge->RopeMesh=Cable;
        Bridge->LashingMesh=Lash;Bridge->CrossTieMesh=Tie;Bridge->AnchorMesh=Anchor;
        Bridge->WoodMaterial=nullptr;Bridge->RopeMaterial=nullptr;Bridge->PlankGapCm=.5f;
    }
    Bridge->RebuildBridge();
    if(Bridge->PlankCount<=0||Bridge->RopeSegments<=0)
    {
        Error=Bridge->GenerationStatus;W->DestroyActor(Bridge);Tx.Cancel();return nullptr;
    }
    Bridge->MarkPackageDirty();return Bridge;
}
}
AHOERopeBridgeActor* UHOEForgeboxBridgeAuthoring::CreateRopeBridge(AActor* A,AActor* B,float Sag,float Width,FString& Error)
{
    return CreateRopeBridgeImpl(A,B,Sag,Width,false,Error);
}
AHOERopeBridgeActor* UHOEForgeboxBridgeAuthoring::CreateDetailedRopeBridge(AActor* A,AActor* B,float Sag,float Width,FString& Error)
{
    return CreateRopeBridgeImpl(A,B,Sag,Width,true,Error);
}

AHOERigidBridgeActor* UHOEForgeboxBridgeAuthoring::CreateRigidBridge(AActor* StartMarker,AActor* EndMarker,EHOERigidBridgeStyle Style,float MaxSpanCm,float WidthCm,float FoundationDepthCm,FString& Error)
{
    Error.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(StartMarker)||!IsValid(EndMarker)||StartMarker==EndMarker||
       !StartMarker->IsA<ATargetPoint>()||!EndMarker->IsA<ATargetPoint>()||StartMarker->GetWorld()!=W||EndMarker->GetWorld()!=W||
       StartMarker->GetLevel()!=EndMarker->GetLevel())
    {Error=TEXT("Select two distinct TargetPoints in the same editor level.");return nullptr;}
    if(Style!=EHOERigidBridgeStyle::StoneArch&&Style!=EHOERigidBridgeStyle::Timber&&Style!=EHOERigidBridgeStyle::Industrial)
    {Error=TEXT("Unknown bridge style.");return nullptr;}
    const FVector A=StartMarker->GetActorLocation(),B=EndMarker->GetActorLocation(),D=B-A;
    const FTransform T(FRotator(0,FVector(D.X,D.Y,0).Rotation().Yaw,0),A);
    const FVector Local=T.InverseTransformPosition(B);FHOERigidBridgePlan Plan;
    if(!FHOERigidBridgeMath::Plan(Local,MaxSpanCm,WidthCm,FoundationDepthCm,Plan,Error))return nullptr;
    for(TActorIterator<AHOERigidBridgeActor> It(W);It;++It)
    {
        const FVector C=It->SampleDeck(0.f),E=It->SampleDeck(1.f);
        if((C.Equals(A,.5)&&E.Equals(B,.5))||(C.Equals(B,.5)&&E.Equals(A,.5)))
        {Error=TEXT("A rigid bridge already uses these two endpoints.");return nullptr;}
    }
    auto* Box=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    if(!Box){Error=TEXT("Missing preview cube.");return nullptr;}
    auto Mesh=[](const TCHAR* Name)
    {
        return LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/HOE/Editor/Tools/TowerPrototype/"))+Name+TEXT(".")+Name));
    };
    UStaticMesh* Arch=nullptr;UStaticMesh* Pier=Box;UStaticMesh* Abutment=Box;UStaticMesh* Parapet=Box;
    UMaterialInterface* DeckMat=nullptr;UMaterialInterface* StructureMat=nullptr;
    if(Style==EHOERigidBridgeStyle::StoneArch)
    {
        Arch=Mesh(TEXT("SM_HOE_RoadBridgeStoneArch_Proto"));Pier=Mesh(TEXT("SM_HOE_RoadBridgeStoneFooting_Proto"));
        Abutment=Mesh(TEXT("SM_HOE_RoadBridgeStoneAbutment_Proto"));Parapet=Mesh(TEXT("SM_HOE_RoadBridgeStoneParapet_Proto"));
        DeckMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/M_HOE_RoadCobble_World.M_HOE_RoadCobble_World"));
        if(!Arch||!Pier||!Abutment||!Parapet){Error=TEXT("Missing existing stone bridge preview module.");return nullptr;}
    }
    else
    {
        StructureMat=LoadObject<UMaterialInterface>(nullptr,Style==EHOERigidBridgeStyle::Timber?
            TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/wood.wood"):TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/iron.iron"));
        DeckMat=StructureMat;
    }
    FScopedTransaction Tx(LOCTEXT("CreateRigidBridge","HOE: Create adjustable rigid bridge preview"));
    FActorSpawnParameters P;P.OverrideLevel=StartMarker->GetLevel();P.ObjectFlags|=RF_Transactional;
    P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Bridge=W->SpawnActor<AHOERigidBridgeActor>(AHOERigidBridgeActor::StaticClass(),T,P);
    if(!Bridge){Tx.Cancel();Error=TEXT("Could not create bridge actor.");return nullptr;}
    Bridge->Modify();Bridge->BridgeId=FName(*(FString(TEXT("HOE_RigidBridge_"))+FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    Bridge->SetActorLabel(Bridge->BridgeId.ToString().Left(25));Bridge->SetFolderPath(StartMarker->GetFolderPath());
    Bridge->Style=Style;Bridge->EndLocal=Local;Bridge->MaxSpanCm=MaxSpanCm;Bridge->DeckWidthCm=WidthCm;Bridge->FoundationDepthCm=FoundationDepthCm;
    Bridge->DeckMesh=Box;Bridge->CollisionBoxMesh=Box;Bridge->PierMesh=Pier;Bridge->AbutmentMesh=Abutment;Bridge->ParapetMesh=Parapet;
    Bridge->SpanMesh=Arch;Bridge->BraceMesh=Box;Bridge->DeckMaterial=DeckMat;Bridge->StructureMaterial=StructureMat;
    Bridge->RebuildBridge();
    if(Bridge->SpanCount!=Plan.SpanCount){Error=Bridge->GenerationStatus;W->DestroyActor(Bridge);Tx.Cancel();return nullptr;}
    Bridge->MarkPackageDirty();return Bridge;
}

namespace
{
AHOEStairActor* CreateStairImpl(AActor* MarkerA,AActor* MarkerB,float MaxRiserCm,float LandingLengthCm,int32 MaxStepsPerFlight,float WidthCm,bool bDetailed,FString& Error)
{
    Error.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(MarkerA)||!IsValid(MarkerB)||MarkerA==MarkerB||
       !MarkerA->IsA<ATargetPoint>()||!MarkerB->IsA<ATargetPoint>()||MarkerA->GetWorld()!=W||MarkerB->GetWorld()!=W||
       MarkerA->GetLevel()!=MarkerB->GetLevel())
    {Error=TEXT("Select two distinct TargetPoints in the same editor level.");return nullptr;}
    if(MarkerA->GetActorLocation().Z>MarkerB->GetActorLocation().Z)Swap(MarkerA,MarkerB);
    const FVector A=MarkerA->GetActorLocation(),B=MarkerB->GetActorLocation(),D=B-A;
    const FTransform T(FRotator(0,FVector(D.X,D.Y,0).Rotation().Yaw,0),A);
    const FVector Local=T.InverseTransformPosition(B);FHOEStairPlan Plan;
    if(!FHOEStairMath::Plan(Local,MaxRiserCm,LandingLengthCm,MaxStepsPerFlight,WidthCm,Plan,Error))return nullptr;
    for(TActorIterator<AHOEStairActor> It(W);It;++It)
    {
        if(It->SampleSurface(0.f).Equals(A,.5)&&It->SampleSurface(It->EndLocal.X).Equals(B,.5))
        {Error=TEXT("A stair already uses these two endpoints.");return nullptr;}
    }
    auto* Box=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    if(!Box){Error=TEXT("Missing preview cube.");return nullptr;}
    auto* Tread=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/M_HOE_SidewalkPaving_World.M_HOE_SidewalkPaving_World"));
    auto* Body=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/M_HOE_RoadCobble_World.M_HOE_RoadCobble_World"));
    auto* Iron=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/HOE/Editor/Tools/ForgeboxMeasurements/iron.iron"));
    auto ArtMesh=[](const TCHAR* Key)
    {
        const FString Name=FString(TEXT("SM_StoneStairs_"))+Key;
        return LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/HOE/Art/Infrastructure/Forgebox/StoneStairs/Meshes/"))+Name+TEXT(".")+Name));
    };
    UStaticMesh* Step=nullptr;UStaticMesh* Landing=nullptr;UStaticMesh* Foundation=nullptr;UStaticMesh* Riser=nullptr;
    UStaticMesh* Cap=nullptr;UStaticMesh* LandingCap=nullptr;UStaticMesh* Post=nullptr;UStaticMesh* Terminal=nullptr;UStaticMesh* Rail=nullptr;
    if(bDetailed)
    {
        Step=ArtMesh(TEXT("Step"));Landing=ArtMesh(TEXT("Landing"));Foundation=ArtMesh(TEXT("Foundation"));Riser=ArtMesh(TEXT("Riser"));
        Cap=ArtMesh(TEXT("StepCurb"));LandingCap=ArtMesh(TEXT("LandingCurb"));Post=ArtMesh(TEXT("Post"));Terminal=ArtMesh(TEXT("Terminal"));Rail=ArtMesh(TEXT("StraightRail"));
        if(!Step||!Landing||!Foundation||!Riser||!Cap||!LandingCap||!Post||!Terminal||!Rail)
        {Error=TEXT("Detailed stone stair kit is not fully imported; use the preview stair until then.");return nullptr;}
    }
    FScopedTransaction Tx(LOCTEXT("CreateStair","HOE: Create stair flights"));
    FActorSpawnParameters P;P.OverrideLevel=MarkerA->GetLevel();P.ObjectFlags|=RF_Transactional;
    P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Stair=W->SpawnActor<AHOEStairActor>(AHOEStairActor::StaticClass(),T,P);
    if(!Stair){Tx.Cancel();Error=TEXT("Could not create stair actor.");return nullptr;}
    Stair->Modify();Stair->StairId=FName(*(FString(TEXT("HOE_Stair_"))+FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    Stair->SetActorLabel(Stair->StairId.ToString().Left(22));Stair->SetFolderPath(MarkerA->GetFolderPath());
    Stair->EndLocal=Local;Stair->MaxRiserCm=MaxRiserCm;Stair->LandingLengthCm=LandingLengthCm;
    Stair->MaxStepsPerFlight=MaxStepsPerFlight;Stair->ClearWidthCm=WidthCm;
    Stair->TreadMesh=Box;Stair->BodyMesh=Box;Stair->CapMesh=Box;Stair->PostMesh=Box;Stair->RailMesh=Box;Stair->CollisionBoxMesh=Box;
    Stair->TreadMaterial=Tread;Stair->BodyMaterial=Body;Stair->RailMaterial=Iron;
    if(bDetailed)
    {
        Stair->bDetailedVisualKit=true;Stair->TreadMesh=Step;Stair->LandingMesh=Landing;Stair->BodyMesh=Foundation;Stair->RiserMesh=Riser;
        Stair->CapMesh=Cap;Stair->LandingCapMesh=LandingCap;Stair->PostMesh=Post;Stair->TerminalMesh=Terminal;Stair->RailMesh=Rail;
        Stair->TreadMaterial=nullptr;Stair->BodyMaterial=nullptr;Stair->RailMaterial=nullptr;
    }
    Stair->RebuildStair();
    if(Stair->StepCount!=Plan.Steps||Stair->FlightCount!=Plan.Flights){Error=Stair->GenerationStatus;W->DestroyActor(Stair);Tx.Cancel();return nullptr;}
    Stair->MarkPackageDirty();return Stair;
}
}
AHOEStairActor* UHOEForgeboxBridgeAuthoring::CreateStair(AActor* A,AActor* B,float Riser,float Landing,int32 Flights,float Width,FString& Error)
{
    return CreateStairImpl(A,B,Riser,Landing,Flights,Width,false,Error);
}
AHOEStairActor* UHOEForgeboxBridgeAuthoring::CreateDetailedStair(AActor* A,AActor* B,float Riser,float Landing,int32 Flights,float Width,FString& Error)
{
    return CreateStairImpl(A,B,Riser,Landing,Flights,Width,true,Error);
}

namespace
{
AHOEBridgeKitActor* SpawnExactKit(UWorld* W,ULevel* Level,FName Folder,const FVector& A,const FVector& B,UHOEBridgeModuleKit* Kit,FString& Error)
{
    const FVector D=B-A;const FTransform T(FRotator(0,FVector(D.X,D.Y,0).Rotation().Yaw,0),A);
    const FVector Local=T.InverseTransformPosition(B);int32 N=0;
    if(!Kit->ValidateKit(Error)||!FHOEBridgeKitMath::Plan(Local,Kit->SpanLengthCm,N,Error))return nullptr;
    for(TActorIterator<AHOEBridgeKitActor> It(W);It;++It)
    {
        const FVector C=It->SampleDeck(0.f),E=It->SampleDeck(1.f);
        if((C.Equals(A,.5)&&E.Equals(B,.5))||(C.Equals(B,.5)&&E.Equals(A,.5)))
        {Error=TEXT("An exact kit bridge already uses these endpoints.");return nullptr;}
    }
    FScopedTransaction Tx(LOCTEXT("CreateExactKitBridge","HOE: Create exact modular bridge"));
    FActorSpawnParameters P;P.OverrideLevel=Level;P.ObjectFlags|=RF_Transactional;
    P.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* Bridge=W->SpawnActor<AHOEBridgeKitActor>(AHOEBridgeKitActor::StaticClass(),T,P);
    if(!Bridge){Tx.Cancel();Error=TEXT("Could not create exact bridge.");return nullptr;}
    Bridge->Modify();Bridge->BridgeId=FName(*(FString(TEXT("HOE_ExactBridge_"))+FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    Bridge->SetActorLabel(Bridge->BridgeId.ToString().Left(27));Bridge->SetFolderPath(Folder);
    Bridge->Kit=Kit;Bridge->EndLocal=FVector(N*double(Kit->SpanLengthCm),0,0);Bridge->RebuildBridge();
    if(Bridge->SpanCount!=N){Error=Bridge->GenerationStatus;W->DestroyActor(Bridge);Tx.Cancel();return nullptr;}
    Bridge->MarkPackageDirty();return Bridge;
}
}

AHOEBridgeKitActor* UHOEForgeboxBridgeAuthoring::CreateExactKitBridge(AActor* StartMarker,AActor* EndMarker,UHOEBridgeModuleKit* Kit,FString& Error)
{
    Error.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(StartMarker)||!IsValid(EndMarker)||StartMarker==EndMarker||
       !StartMarker->IsA<ATargetPoint>()||!EndMarker->IsA<ATargetPoint>()||StartMarker->GetWorld()!=W||EndMarker->GetWorld()!=W||
       StartMarker->GetLevel()!=EndMarker->GetLevel()||!IsValid(Kit))
    {Error=TEXT("Select two distinct TargetPoints in one editor level and a valid exact module kit.");return nullptr;}
    return SpawnExactKit(W,StartMarker->GetLevel(),StartMarker->GetFolderPath(),StartMarker->GetActorLocation(),EndMarker->GetActorLocation(),Kit,Error);
}
AHOEBridgeKitActor* UHOEForgeboxBridgeAuthoring::CreateExactKitBridgeFromSpline(AHOEWorldSplineActor* Spline,UHOEBridgeModuleKit* Kit,FString& Error)
{
    Error.Reset();UWorld* W=GEditor&&!GEditor->PlayWorld?GEditor->GetEditorWorldContext().World():nullptr;
    if(!W||!IsValid(Spline)||Spline->GetWorld()!=W||!IsValid(Kit)||!IsValid(Spline->PathSpline))
    {Error=TEXT("Select one Forgebox reference spline and a valid exact module kit.");return nullptr;}
    if(Spline->bGenerateGeometry||Spline->GeneratedPieces!=0)
    {Error=TEXT("Reference spline must have Generate Geometry disabled and be rebuilt; existing road/rail geometry is not changed.");return nullptr;}
    const USplineComponent* S=Spline->PathSpline;
    if(S->IsClosedLoop()||S->GetNumberOfSplinePoints()<2||S->GetNumberOfSplinePoints()>2048)
    {Error=TEXT("Use an open, short reference spline.");return nullptr;}
    if(!Kit->ValidateKit(Error))return nullptr;
    const FVector A=S->GetLocationAtSplinePoint(0,ESplineCoordinateSpace::World),B=S->GetLocationAtSplinePoint(S->GetNumberOfSplinePoints()-1,ESplineCoordinateSpace::World);
    const FVector D=B-A;const FTransform T(FRotator(0,FVector(D.X,D.Y,0).Rotation().Yaw,0),A);
    const double L=S->GetSplineLength();int32 N=0;
    if(!FHOEBridgeKitMath::Plan(T.InverseTransformPosition(B),Kit->SpanLengthCm,N,Error))return nullptr;
    if(!FMath::IsFinite(L)||L>24000.5){Error=TEXT("Reference spline is too long.");return nullptr;}
    // Sample all control points and at most 25cm between distance stations; no authoring mutation.
    for(int32 I=0;I<S->GetNumberOfSplinePoints();++I)
    {
        const FVector P=T.InverseTransformPosition(S->GetLocationAtSplinePoint(I,ESplineCoordinateSpace::World));
        if(P.ContainsNaN()||FMath::Abs(P.Y)>.5||FMath::Abs(P.Z)>.5)
        {Error=TEXT("Exact kit reference has a non-level or non-straight control point.");return nullptr;}
    }
    const int32 Count=FMath::Max(1,FMath::CeilToInt(L/25.));
    TArray<FVector> Samples;Samples.Reserve(Count+1);
    for(int32 I=0;I<=Count;++I)Samples.Add(T.InverseTransformPosition(S->GetLocationAtDistanceAlongSpline(float(L*I/Count),ESplineCoordinateSpace::World)));
    if(!FHOEBridgeKitMath::ValidateStraightSamples(Samples,L,Kit->SpanLengthCm,N,Error))return nullptr;
    return SpawnExactKit(W,Spline->GetLevel(),Spline->GetFolderPath(),A,B,Kit,Error);
}

#undef LOCTEXT_NAMESPACE
