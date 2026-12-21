#!/bin/bash
cd "$(dirname "$0")/.."; S="${HZ_SCRATCH:-$(pwd)/.teste}"; mkdir -p fotos
npx esbuild tools/album.js --bundle --minify --format=iife --target=chrome140 --outfile=app/bundle.js --log-level=error && HZ_TEST="${HZ_TEST:-$S/prof}" HZ_DRIVE="$(pwd -W)/tools/album.cjs" timeout 500 npx electron . 2>&1 | grep -vE "^\s*$|DevTools|GetVSync|cache"
