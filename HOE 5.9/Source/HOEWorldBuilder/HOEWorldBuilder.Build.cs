using UnrealBuildTool;

/** Только для редактора: то, чего не хватает Python-сборщикам карт (tools/ue-editor). */
public class HOEWorldBuilder : ModuleRules
{
	public HOEWorldBuilder(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PrivateDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "Landscape", "Foliage", "HOE" });
	}
}
