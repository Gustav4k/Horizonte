#!/bin/bash
# Gera app/data/texturas.webp com o TextureCraft (sem janela). Só é preciso rodar de novo para trocar materiais.
# Cada camada: esquerda = relevo x, relevo y, rugosidade; direita = tom. A ordem é a de TC em src/tex.js.
set -e; cd "$(dirname "$0")/.."; T="${TEXTURECRAFT:-/c/Program Files/TextureCraft/texturecraft-cli.exe}"; W=$(mktemp -d); L="aluminium_scratched chrome_smudged plastic_textured leather_black fabric asphalt concrete sand gravel cobblestone clay"
trap 'rm -rf "$W" app/_tc' EXIT; rm -rf app/_tc; mkdir app/_tc
for m in $L; do echo "{\"open\":\"builtin:plane\",\"steps\":[{\"id\":\"material.apply\",\"params\":{\"material\":\"$m\",\"top\":true}},{\"id\":\"file.exportTextures\",\"params\":{\"dir\":\"app/_tc/$m\",\"format\":\"png\",\"size\":1024}}]}" > "$W/$m.json"; "$T" --no-prefs --threads 4 batch "$(cygpath -m "$W/$m.json")" > "$W/log" 2>&1 || { cat "$W/log"; exit 1; }; done
node -e 'const fs=require("fs");fs.writeFileSync(process.argv[1],JSON.stringify([{js:"const L="+JSON.stringify(process.argv[2].split(" "))+";"+fs.readFileSync("tools/empacotar.js","utf8")}]))' "$(cygpath -m "$W/p.json")" "$L"
bash tools/run.sh "$(cygpath -m "$W/p.json")" > "$W/out"
node -e 'const fs=require("fs"),m=/base64,([A-Za-z0-9+\/=]+)/.exec(fs.readFileSync(process.argv[1],"utf8"));if(!m){console.log(fs.readFileSync(process.argv[1],"utf8").slice(0,500));process.exit(1)}const b=Buffer.from(m[1],"base64");fs.writeFileSync("app/data/texturas.webp",b);console.log("texturas.webp",b.length)' "$(cygpath -m "$W/out")"
