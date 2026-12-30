#if WITH_DEV_AUTOMATION_TESTS
#include "World/HoeQuarryHoist.h"
#include "Camera/CameraActor.h"
#include "GameFramework/HUD.h"
#include "AssetCompilingManager.h"
#include "ShaderCompiler.h"
#include "GameFramework/Pawn.h"
#include "Engine/Engine.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Settings/HoeCombatSettings.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Two reproducible inspection angles in an empty standalone level. No map edits.
static FAutoConsoleCommandWithWorld QuarryView(TEXT("HOE.W04.View"), TEXT("Inspect post I on Entry"),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* W)
{
    if (!W || GIsEditor || W->GetNetMode()!=NM_Standalone || W->GetMapName()!=TEXT("Entry") ||
        !FParse::Param(FCommandLine::Get(),TEXT("W04View")) || UHoeCombatSettings::Get().bEnableAutoPersistence) return;
    auto* PC=W->GetFirstPlayerController();
    if (!PC) return;
    // Transform incline(0) into the local frame of the upper landing.
    const FRotator Yaw(0,-13.624749,0);
    auto* Frame=W->SpawnActor<AStaticMeshActor>(Yaw.RotateVector(FVector(-101188.7802,22633.4624,9794.7)),Yaw);
    Frame->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
    auto Mesh=[](const TCHAR* Name)
    {
        return LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/HOE/World/West/Zasevye/SM_W04_Incline_"))+Name));
    };
    Frame->GetStaticMeshComponent()->SetStaticMesh(Mesh(TEXT("Landing_machinery")));
    auto* Lift=W->SpawnActor<AHoeQuarryHoist>(FVector(0,0,-2000),FRotator::ZeroRotator);
    Lift->Deck->SetStaticMesh(Mesh(TEXT("cage")));
    Lift->Truck->SetStaticMesh(Mesh(TEXT("truck")));
    Lift->FrontAxle->SetStaticMesh(Mesh(TEXT("axle")));
    Lift->RearAxle->SetStaticMesh(Mesh(TEXT("axle")));
    Lift->Drum->SetStaticMesh(Mesh(TEXT("drum")));
    for (int32 I=0; I<2; ++I)
    {
        auto* Sun=NewObject<UDirectionalLightComponent>(Frame);
        Sun->SetWorldRotation(I ? FRotator(-23,56,0) : FRotator(-38,-116,0));
        Sun->SetIntensity(I ? 1.6f : 5.f);
        Sun->SetCastShadows(!I);
        Sun->RegisterComponent();
    }
    auto* Camera=W->SpawnActor<ACameraActor>();
    Camera->GetCameraComponent()->SetFieldOfView(85);
    PC->SetViewTarget(Camera);
    if (PC->GetHUD()) PC->GetHUD()->bShowHUD=false;
    if (PC->GetPawn()) PC->GetPawn()->SetActorHiddenInGame(true);
    FTimerHandle Timer;
    W->GetTimerManager().SetTimer(Timer,[Camera,Step=0]() mutable
    {
        if (Step==0 || Step==2)
        {
            const FVector Eye=Step ? FVector(886,115,158) : FVector(526,52,162);
            const FVector Aim=Step ? FVector(705,-145,118) : FVector(210,95,115);
            Camera->SetActorLocationAndRotation(Eye,(Aim-Eye).Rotation());
        }
        else if (Step==1 || Step==3)
        {
            if (FAssetCompilingManager::Get().GetNumRemainingAssets() ||
                (GShaderCompilingManager && GShaderCompilingManager->IsCompiling())) return;
            FString Folder;
            FParse::Value(FCommandLine::Get(),TEXT("W04Shots="),Folder);
            FScreenshotRequest::RequestScreenshot(Folder / (Step==1 ? TEXT("Post.png") : TEXT("Sort.png")),false,false);
        }
        else FPlatformMisc::RequestExit(false);
        ++Step;
    },6.f,true);
}));
#endif
