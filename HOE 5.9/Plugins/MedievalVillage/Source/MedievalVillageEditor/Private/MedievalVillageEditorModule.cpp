#include "MedievalVillageAssetBuilder.h"

#include "Containers/Ticker.h"
#include "Editor.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Modules/ModuleManager.h"

namespace
{
    void CreateVillageAssets()
    {
        FMedievalVillageAssetBuilder::CreateAssets(true);
    }
}

class FMedievalVillageEditorModule : public IModuleInterface
{
public:
    virtual void StartupModule() override
    {
        Command = IConsoleManager::Get().RegisterConsoleCommand(
            TEXT("Village.CreateAssets"),
            TEXT("Create missing Medieval Village project assets (materials, PCG graph and Blueprint Actor). Existing assets are preserved; missing parameters are added to the standard graph."),
            FConsoleCommandDelegate::CreateStatic(&CreateVillageAssets), ECVF_Default);

        EditorInitializedHandle = FEditorDelegates::OnEditorInitialized.AddRaw(this, &FMedievalVillageEditorModule::OnEditorInitialized);
        ScheduleStartup();
    }

    virtual void ShutdownModule() override
    {
        if (EditorInitializedHandle.IsValid())
        {
            FEditorDelegates::OnEditorInitialized.Remove(EditorInitializedHandle);
        }
        if (StartupTicker.IsValid())
        {
            FTSTicker::RemoveTicker(StartupTicker);
        }
        if (Command)
        {
            IConsoleManager::Get().UnregisterConsoleObject(Command);
        }
    }

private:
    void OnEditorInitialized(double)
    {
        bEditorInitialized = true;
        ScheduleStartup();
    }

    void ScheduleStartup()
    {
        if (StartupTicker.IsValid() || bStartupComplete)
        {
            return;
        }

        StartupTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([this](float)
        {
            if ((!bEditorInitialized && !GEditor) || !GEngine || !GWorld || GWorld->WorldType != EWorldType::Editor)
            {
                return true;
            }

            if (!FMedievalVillageAssetBuilder::HasProjectAssets())
            {
                FMedievalVillageAssetBuilder::CreateAssets(false);
            }
            bStartupComplete = true;
            StartupTicker.Reset();
            return false;
        }), 1.0f);
    }

    IConsoleObject* Command = nullptr;
    FDelegateHandle EditorInitializedHandle;
    FTSTicker::FDelegateHandle StartupTicker;
    bool bEditorInitialized = false;
    bool bStartupComplete = false;
};

IMPLEMENT_MODULE(FMedievalVillageEditorModule, MedievalVillageEditor)
