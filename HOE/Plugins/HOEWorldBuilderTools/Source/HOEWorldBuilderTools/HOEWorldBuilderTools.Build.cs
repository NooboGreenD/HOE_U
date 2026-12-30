using UnrealBuildTool;
public class HOEWorldBuilderTools : ModuleRules
{
    public HOEWorldBuilderTools(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "HOEWorldBuilderRuntime", "ProceduralMeshComponent",
            "Slate", "SlateCore", "InputCore", "EnhancedInput", "UnrealEd", "PropertyEditor", "ToolMenus", "LevelEditor", "AssetRegistry"
        });
    }
}

