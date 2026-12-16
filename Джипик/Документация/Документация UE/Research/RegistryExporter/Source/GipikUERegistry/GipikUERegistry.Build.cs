using UnrealBuildTool;
public class GipikUERegistry : ModuleRules
{
    public GipikUERegistry(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "UnrealEd", "BlueprintGraph", "Projects", "Json"
        });
    }
}
