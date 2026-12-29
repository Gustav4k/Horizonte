using UnrealBuildTool;
public class HorizonteEditorTarget : TargetRules
{
	public HorizonteEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Horizonte");
	}
}
