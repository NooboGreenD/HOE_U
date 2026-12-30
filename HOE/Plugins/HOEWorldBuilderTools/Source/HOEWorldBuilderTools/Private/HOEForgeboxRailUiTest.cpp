#include "HOEForgeboxRailAuthoring.h"
#include "Editor.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "Widgets/SWidget.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Character.h"
#include "Engine/LocalPlayer.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "HOERailVehiclePrototype.h"
#include "UObject/UnrealType.h"

bool UHOEForgeboxRailAuthoring::TestFocusedRailConsoleKey(FName KeyName)
{
    if(!GEditor||!GEditor->PlayWorld||!FSlateApplication::IsInitialized())return false;
    if(KeyName!=EKeys::Left.GetFName()&&KeyName!=EKeys::Right.GetFName()&&KeyName!=EKeys::Enter.GetFName()&&KeyName!=EKeys::Escape.GetFName())return false;
    FSlateApplication& App=FSlateApplication::Get();
    const TSharedPtr<SWidget> Focus=App.GetKeyboardFocusedWidget();
    if(!Focus.IsValid()||Focus->GetTypeAsString()!=TEXT("SHoeNarrowRailConsole")){UE_LOG(LogTemp,Warning,TEXT("Forgebox console focus: %s"),Focus.IsValid()?*Focus->GetTypeAsString():TEXT("none"));return false;}
    const FKeyEvent Event(FKey(KeyName),FModifierKeysState(),0,false,0,0);
    const bool bHandled=App.ProcessKeyDownEvent(Event);App.ProcessKeyUpEvent(Event);
    return bHandled;
}

bool UHOEForgeboxRailAuthoring::TestInjectRailAction(APlayerController* Controller,FName ActionName,float Axis)
{
    if(!GEditor||!GEditor->PlayWorld||!IsValid(Controller)||!Controller->IsLocalController()||
       !Controller->GetWorld()||Controller->GetWorld()->WorldType!=EWorldType::PIE||!FMath::IsFinite(Axis)||FMath::Abs(Axis)>1.f)return false;
    auto* Character=Cast<ACharacter>(Controller->GetPawn());if(!Character)return false;
    const bool bInteract=ActionName==TEXT("IA_Interact");
    const bool bDriver=AHOERailVehiclePrototype::FindDriverVehicle(Character)!=nullptr;
    // Real PullHook QA: only the existing exact action, on a local detached
    // non-driver character in the already-validated PIE world. No arbitrary input.
    const bool bHook=ActionName==TEXT("IA_UseResonanceTool")&&!bDriver&&!Character->GetAttachParentActor();
    if(!bInteract&&!bHook&&(!bDriver||(ActionName!=TEXT("IA_MoveForward")&&ActionName!=TEXT("IA_DebugSpawnBotSwarm")&&
        ActionName!=TEXT("IA_DebugSpawnZones")&&ActionName!=TEXT("IA_DebugSpawnSurveyBeacon")&&ActionName!=TEXT("IA_Jump"))))return false;
    const auto* Property=FindFProperty<FObjectPropertyBase>(Character->GetClass(),ActionName);
    const auto* Action=Property?Cast<UInputAction>(Property->GetObjectPropertyValue_InContainer(Character)):nullptr;
    auto* Input=ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Controller->GetLocalPlayer());
    if(!Input||!Action)return false;
    Input->InjectInputVectorForAction(Action,FVector(Axis,0,0),{},{});return true;
}