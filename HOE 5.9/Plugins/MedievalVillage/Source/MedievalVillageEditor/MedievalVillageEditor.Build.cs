using UnrealBuildTool;

public class MedievalVillageEditor : ModuleRules
{
    public MedievalVillageEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new[]
        {
            "Core", "CoreUObject", "Engine", "MedievalVillage", "PCG", "Landscape"
        });

        PrivateDependencyModuleNames.AddRange(new[]
        {
            "UnrealEd", "AssetRegistry", "AssetTools", "BlueprintGraph", "KismetCompiler",
            "MeshDescription", "StaticMeshDescription", "Projects", "RenderCore", "RHI"
        });
    }
}
