if (Get-Process UnrealEditor* -EA 0) { "Ja ha uma Unreal aberta: feche-a antes, so cabe uma na memoria."; exit 1 }
$R = Split-Path $PSScriptRoot
Start-Process "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$R\Horizonte.uproject`" /Engine/Maps/Entry -nosound -nosplash -ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False -ExecCmds=`"py $($R -replace '\\','/')/Ferramentas/ao_vivo.py`" -abslog=`"$R\Saved\Logs\vivo.log`"" -PassThru | Select-Object -Expand Id
