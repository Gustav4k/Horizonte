#!/bin/bash
tasklist | grep -qi "UnrealEditor" && { echo "ERRO: já há uma Unreal aberta; duas disputam os mesmos arquivos e estragam o FPS"; exit 1; }
U=~/Downloads/.unreal-em-uso.txt; [ -e "$U" ] && { echo "ERRO: Unreal reservada por: $(cat "$U")"; exit 1; } # combinado com a sessão do Maresia
echo "HorizonteUE $$ MEDINDO" > "$U"; trap 'rm -f "$U"' EXIT
# uso: teste.sh [-HzTeste|-HzVarrer] [aeronave] -> fotos em Saved/Teste e FPS, no mudo e sem janela
export MSYS_NO_PATHCONV=1; P="$(cd "$(dirname "$0")/.." && pwd -W)"
timeout ${SEG:-240} "/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$P/Horizonte.uproject" /Game/Rio -game ${1:--HzTeste} -HzAviao=${2:-darkstar} $EXTRA -RenderOffscreen -ResX=${LX:-1920} -ResY=${LY:-1080} -ForceRes -unattended -nosplash -nosound -NoVSync -abslog="$P/Saved/Logs/teste.log" >/dev/null 2>&1; echo "saida $?"
grep -E "HZ |Fatal|Failed to compile|missing usage|Ensure" "$P/Saved/Logs/teste.log" | cut -c1-240 | sort -u | tail -40
