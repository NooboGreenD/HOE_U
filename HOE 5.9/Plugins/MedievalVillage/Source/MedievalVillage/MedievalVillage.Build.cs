using UnrealBuildTool;

public class MedievalVillage : ModuleRules
{
    public MedievalVillage(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new[]
        {
            // UE 5.8 PropertyBag lives in CoreUObject; the standalone StructUtils plugin is deprecated.
            "Core", "CoreUObject", "Engine", "PCG", "Landscape"
        });

        if (Target.bBuildEditor)
        {
            PrivateDependencyModuleNames.Add("UnrealEd");
        }
    }
}
