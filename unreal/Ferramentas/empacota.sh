#!/bin/bash
# gera Distribuicao/Windows (o jogo solto) e Distribuicao/Horizonte-Unreal-Instalador.exe
tasklist | grep -qi "UnrealEditor" && { echo "ERRO: feche a Unreal antes"; exit 1; }
U=~/Downloads/.unreal-em-uso.txt; [ -e "$U" ] && { echo "ERRO: Unreal reservada por: $(cat "$U")"; exit 1; }
echo "HorizonteUE $$ EMPACOTANDO" > "$U"; trap 'rm -f "$U"' EXIT
export MSYS_NO_PATHCONV=1; P="$(cd "$(dirname "$0")/.." && pwd -W)"; cd "$P" || exit 1; mkdir -p Distribuicao
cmd /c "C:\\Program Files\\Epic Games\\UE_5.8\\Engine\\Build\\BatchFiles\\RunUAT.bat" BuildCookRun -project="$P/Horizonte.uproject" -noP4 -utf8output -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -iostore -compressed -prereqs -nodebuginfo -archive -archivedirectory="$P/Distribuicao" > Saved/Logs/empacota.log 2>&1
R=$?; grep -E "BUILD SUCC|BUILD FAIL|ERROR:|Error:|AutomationTool exiting" Saved/Logs/empacota.log | cut -c1-260 | sort -u | head -30; [ $R = 0 ] || exit $R
N=$(find "$LOCALAPPDATA/electron-builder/Cache" -path "*Bin/makensis.exe" | head -1); cd Ferramentas/instalador && "$N" -V2 -INPUTCHARSET UTF8 -DVER="$(sed -n 's/^ProjectVersion=//p' "$P/Config/DefaultGame.ini" | tr -d '\r')" -DORIG="$(cygpath -w "$P/Distribuicao/Windows")" -DSAI="$(cygpath -w "$P/Distribuicao/Horizonte-Unreal-Instalador.exe")" instala.nsi
