#!/bin/bash
# Recorta os sons de raio e trovão -> Content/Dados/sons/*.pcm (mono, 16 bits, 44,1 kHz). uso: sons.sh pasta
# Gravações em domínio público, do Wikimedia Commons: bolts.ogg = "Storm thunderbolts.ogg" (stephan), toni.ogg = "Tonitrus.ogg"
D="$(cd "$(dirname "$0")/.." && pwd)/Content/Dados/sons"; mkdir -p "$D"
corta() { ffmpeg -v error -y -ss $3 -t $4 -i "$1/$2.ogg" -map 0:a -ac 1 -ar 44100 -af "$6,afade=t=in:d=$7,afade=t=out:st=$(python -c "print($4*.45)"):d=$(python -c "print($4*.55)"),loudnorm=I=$8:TP=-1.5:LRA=20" -ar 44100 -f s16le "$D/$5.pcm"; }
R="highpass=f=45,treble=g=5:f=2500" # raio: estalo seco, com o agudo que só se ouve de perto
T="highpass=f=38,highpass=f=38,lowpass=f=420,lowpass=f=700,bass=g=4:f=90" # trovão: ronco; o ar come o agudo pelo caminho
corta "$1" bolts 67.9 6 raio0 "$R" 0.01 -15; corta "$1" bolts 88.4 6 raio1 "$R" 0.01 -15; corta "$1" bolts 6.1 6 raio2 "$R" 0.01 -15
corta "$1" bolts 34.9 11 trovao0 "$T" 0.5 -19; corta "$1" bolts 157.5 11 trovao1 "$T" 0.6 -19; corta "$1" bolts 271.8 11 trovao2 "$T" 0.6 -19; corta "$1" toni ${TONI:-12} 13 trovao3 "$T" 0.8 -19
