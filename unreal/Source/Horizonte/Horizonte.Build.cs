using UnrealBuildTool;
public class Horizonte : ModuleRules
{
	public Horizonte(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs; bUseUnity = false; PublicSystemLibraries.AddRange(new string[] { "ole32.lib", "sapi.lib", "bcrypt.lib" });
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "Json", "Slate", "SlateCore", "RenderCore", "HTTP", "ImageWrapper", "ImageCore", "ProceduralMeshComponent", "AudioMixer" });
	}
}
