#!/bin/bash
# Copia o código do projeto Unreal (pasta ao lado, HorizonteUE) para unreal/, sem modelos, texturas nem dados baixados. uso: tools/unreal.sh
cd "$(dirname "$0")/.." || exit 1; O=../HorizonteUE; T=$(mktemp -d)
tar -C $O --exclude=__pycache__ -cf - Horizonte.uproject Config Source Ferramentas Build/Windows/Application.ico | tar -C "$T" -xf - || exit 1
sed -i '/^SecurityToken=/d' "$T/Config/DefaultEngine.ini" # chave local do editor, não usada pelo jogo
if grep -rnIiE "[A-Z]:[/\\\\]+Users[/\\\\]+[a-z0-9]|@gmail|AIza[0-9A-Za-z_-]{20}" "$T"; then echo "PARADO: há caminho pessoal, e-mail ou chave acima"; rm -r "$T"; exit 1; fi
cp unreal/README.md "$T/"; rm -r unreal; mv "$T" unreal; du -sh unreal
