from pathlib import Path
root=Path(r"E:\HOE_5\HOE_U\HOE\Plugins\HOEWorldBuilderTools\Source")
rt=root/'HOEWorldBuilderRuntime'
def edit(p,old,new):
    raw=p.read_bytes()
    s=raw.decode('utf-8-sig')
    s=s.replace('\r\n','\n')
    assert s.count(old)==1,(p,old,s.count(old))
    s=s.replace(old,new)
    p.write_bytes(s.encode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8'))
h=rt/'Public/HOEWorldSplineActor.h'
edit(h,'    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Streaming")\n    FName RouteId;', '''    // Running head height for baked rail paths; final rail assets may override the prototype value.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Rail", meta=(Units="cm"))
    float RailHeadOffsetCm = 15.5f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="HOE|Streaming")
    FName RouteId;''')
p=rt/'Private/HOERailRouteNetwork.cpp'
edit(p,'#include "Components/SplineComponent.h"','#include "Components/SplineComponent.h"\n#include "Components/SceneComponent.h"')
edit(p,'    PrimaryActorTick.bCanEverTick=false;bReplicates=true;bAlwaysRelevant=true;','    PrimaryActorTick.bCanEverTick=false;bReplicates=true;bAlwaysRelevant=true;\n    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("RailNetworkRoot")));')
edit(p,'P.Position=T.TransformPosition(FVector(0,0,15.5f));','P.Position=T.TransformPosition(FVector(0,0,Source->RailHeadOffsetCm));')
p=rt/'Private/HOERailRouteNetworkTests.cpp'
edit(p,'Y.Rotation=X.Rotation;','Y.Rotation=(Q-P).Rotation();')
p=root/'HOEWorldBuilderTools/Private/HOEWorldBuilderToolsModule.cpp'
edit(p,'#include "HOEWorldSplineActor.h"','#include "HOEWorldSplineActor.h"\n#include "HOERailRouteNetwork.h"')
edit(p,'case EHOEWorldSplineFamily::NarrowGauge: AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_NarrowGauge")), 400.f, FVector::OneVector); break;','case EHOEWorldSplineFamily::NarrowGauge: AddLayer(Actor, MeshByName(TEXT("SM_Ashwood_NarrowGauge")), 400.f, FVector(1,85.0/72.0,1)); break;')
edit(p,'        Button(LOCTEXT("Eternal",','        Button(LOCTEXT("BakeRailGraph","Собрать граф выбранных узкоколейных путей"), [this](){return BakeRailGraph();});\n        Button(LOCTEXT("Eternal",')
edit(p,'        AActor* Actor = SelectedActor();\n        USplineComponent* Path = Spline(Actor);','        AActor* Actor = SelectedActor();\n        if(const AHOERailRouteNetwork* Network=Cast<AHOERailRouteNetwork>(Actor))\n            return FText::FromString(FString::Printf(TEXT("Контур транспорта: %d путей / %d стрелок"),Network->Graph.Segments.Num(),Network->Graph.Junctions.Num()));\n        USplineComponent* Path = Spline(Actor);')
edit(p,'            Part->Family=Master->Family;','            Part->Family=Master->Family;\n            Part->RailHeadOffsetCm=Master->RailHeadOffsetCm;')
edit(p,'    FReply SplitSections()\n    {','''    FReply BakeRailGraph()
    {
        if(!EditableWorld()||!GEditor->GetSelectedActors())return Fail(LOCTEXT("RailGraphWorld","Остановите плейтест перед сборкой графа."));
        TArray<AHOEWorldSplineActor*> Tracks;
        for(FSelectionIterator It(*GEditor->GetSelectedActors());It;++It)
        {
            AHOEWorldSplineActor* A=Cast<AHOEWorldSplineActor>(*It);
            if(!A||A->Family!=EHOEWorldSplineFamily::NarrowGauge)return Fail(LOCTEXT("RailGraphSelection","Выберите только нативные узкоколейные пути; для секционного пути выбирайте мастер."));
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
    FReply SplitSections()
    {''')
print('Patched rail graph editor and preset')

