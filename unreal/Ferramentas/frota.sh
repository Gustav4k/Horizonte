#!/bin/bash
# frota.sh: refaz as 36 aeronaves do jogo e abre a Unreal na tela importando uma por vez
cd "$(dirname "$0")/.."; (cd ../Horizonte && npm run build 2>&1 | grep -iE "error|Done")
node Ferramentas/aeronaves/exporta.mjs | grep -v " ok "; python Ferramentas/aeronaves/normais.py
B=$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1); I=($(ls Dados/aeronaves/*.json | xargs -n1 basename | sed 's/.json//'))
for k in 0 1 2; do (L=(); for ((i=k;i<${#I[@]};i+=3)); do L+=(${I[i]}); done; "$B" -b --factory-startup -P Ferramentas/aeronaves/detalha.py -- "${L[@]}" 2>&1 | grep -E "^HZ|Error|Trace|line") & done; wait; date
python Ferramentas/aeronaves/confere.py | head -5 | cut -c1-120
powershell -NoProfile -ExecutionPolicy Bypass -File Ferramentas/ao_vivo.ps1 # importa e fotografa na tela, um por vez
