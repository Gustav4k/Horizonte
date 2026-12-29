#!/bin/bash
tasklist | grep -qi "UnrealEditor" && { echo "ERRO: já há uma Unreal aberta; duas disputam os mesmos arquivos e estragam o FPS"; exit 1; }
U=~/Downloads/.unreal-em-uso.txt; [ -e "$U" ] && { echo "ERRO: Unreal reservada por: $(cat "$U")"; exit 1; } # combinado com a sessão do Maresia
echo "HorizonteUE $$" > "$U"; trap 'rm -f "$U"' EXIT
# uso: ue.sh fases [aeronaves...]  -> roda montar.py no editor sem janela e mostra só as linhas HZ e os erros
export HZ_FASE="$1"; shift; export HZ_SO="$*"; export MSYS_NO_PATHCONV=1; P="$(cd "$(dirname "$0")/.." && pwd -W)"
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$P/Horizonte.uproject" -ExecutePythonScript="$P/Ferramentas/montar.py" -RenderOffscreen -unattended -nosplash -nosound -stdout -FullStdOutLogOutput 2>&1 | grep --line-buffered -E "HZ |Error:|error X|Traceback|File \"|Exception|Fatal" | grep --line-buffered -vE "LogAudio|LogInit: Display|LogAutomationTest" | stdbuf -oL cut -c1-300
