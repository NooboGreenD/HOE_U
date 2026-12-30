using UnrealBuildTool;
public class HOEWorldBuilderRuntime : ModuleRules
{
    public HOEWorldBuilderRuntime(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.Add("Landscape");
        PublicDependencyModuleNames.Add("ProceduralMeshComponent");
    }
}
