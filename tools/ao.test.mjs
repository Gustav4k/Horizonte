// cada aeronave tem a oclusão assada no Blender (tools/ao_blender.py); sem ela o jogo cai no cálculo lento ao carregar
import { test } from 'node:test'; import assert from 'node:assert'; import fs from 'node:fs';
test('oclusão assada para toda a frota', () => {
  const ids = [...fs.readFileSync('src/fleet.js', 'utf8').matchAll(/^\s*P\('([a-z0-9_]+)'/gm)].map(m => m[1]);
  assert.ok(ids.length >= 36); for (const id of ids) assert.ok(fs.statSync(`app/data/ao/${id}.bin`).size > 1000, id);
});
