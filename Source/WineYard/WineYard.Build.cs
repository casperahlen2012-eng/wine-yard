using UnrealBuildTool;

public class WineYard : ModuleRules
{
	public WineYard(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;                              // many parts have small static helpers with the same names
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Slate", "SlateCore", "RenderCore", "RHI", "AudioMixer" });
	}
}
