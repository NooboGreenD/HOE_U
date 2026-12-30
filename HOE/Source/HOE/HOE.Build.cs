// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class HOE : ModuleRules
{
	public HOE(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
	
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput" });

		// UHoeCombatSettings (UDeveloperSettings): модуль DeveloperSettings обязателен для линковки базового класса.
		// Спринт 6: HTTP — опрос метасервера погоды; Json — разбор ответа {"state": N}.
		PrivateDependencyModuleNames.AddRange(new string[] { "DeveloperSettings", "HTTP", "Json", "CoreOnline" });

		// Интерфейс (docs/40): окно «Дорожная книга» и шрифты HUD.
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

		// Лес и трава вокруг игрока (docs/41 §5.3): свой узел PCG.
		PrivateDependencyModuleNames.Add("PCG");
		PrivateDependencyModuleNames.Add("HOEWorldBuilderRuntime");

		// Погоня врагов по навмешу (AAIController, проекция точек появления).
		PrivateDependencyModuleNames.AddRange(new string[] { "AIModule", "NavigationSystem" });

		// Спринт 28 / F4.3: UHoeSeasonSubsystem активирует/деактивирует Game Feature-плагины сезонов
		// (UGameFeaturesSubsystem). Ядро не зависит от самих плагинов — только от движкового GameFeatures.
		PrivateDependencyModuleNames.AddRange(new string[] { "GameFeatures" });

		// Uncomment if you are using Slate UI
		// PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });
		
		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
