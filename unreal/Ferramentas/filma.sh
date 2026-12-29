#!/bin/bash
# uso: EXTRA="-HzPista=SDU -HzCopiloto" filma.sh NOME AERONAVE DE SEGUNDOS -> Saved/Filme/NOME.mp4 (30 quadros por segundo de jogo, no mudo e sem janela)
cd "$(dirname "$0")/.." || exit 1; Q=Saved/Screenshots; rm -f $(find $Q -name "MovieFrame*" 2>/dev/null); mkdir -p Saved/Filme
EXTRA="$EXTRA -HzFim=$(($3 + $4 + 1)) -dumpmovie -benchmark -fps=30" LX=1280 LY=720 SEG=${SEG:-400} bash Ferramentas/teste.sh -HzTeste "$2" | tail -4
D=$(dirname "$(find $Q -name "MovieFrame*" | head -1)"); X=$(ls "$D" | grep -m1 MovieFrame | sed 's/.*\.//'); N=$(ls "$D" | grep -cE "MovieFrame[0-9]"); echo "$N quadros $X"
P=$(ls "$D" | grep -E "MovieFrame[0-9]" | sort | head -1 | sed -E 's/MovieFrame([0-9]+).*/\1/'); I=$((10#$P + N - $4 * 30)) # os últimos segundos: o começo é carregamento
ffmpeg -v error -y -framerate 30 -start_number $I -i "$D/MovieFrame%0${#P}d.$X" -frames:v $(($4 * 30)) -c:v libx264 -crf 14 -pix_fmt yuv420p "Saved/Filme/$1.mp4" && rm -f "$D"/MovieFrame*; ls -la "Saved/Filme/$1.mp4"
