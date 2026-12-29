#!/bin/bash
# uso: tools/run.sh passos.json [LARGxALT]
cd "$(dirname "$0")/.."; S="${HZ_SCRATCH:-$(pwd)/.teste}"; mkdir -p $S/out $S/prof
HZ_TEST="$S/prof" HZ_DRIVE="$(pwd -W)/tools/drive.cjs" HZ_STEPS="$1" HZ_OUT="$S/out" HZ_SIZE="${2:-1600x960}" timeout ${3:-200} npx electron . $HZ_ARGS 2>&1 | grep -vE "^\s*$|DevTools|GetVSync|cache_util|disk_cache"
