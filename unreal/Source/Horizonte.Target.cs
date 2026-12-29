using UnrealBuildTool;
public class HorizonteTarget : TargetRules
{
	public HorizonteTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Horizonte");
	}
}
