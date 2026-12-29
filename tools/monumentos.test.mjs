import test from 'node:test'; import assert from 'node:assert'; import fs from 'fs';
import { abre, Monumentos } from '../src/monumentos.js'; import { MeshoptDecoder } from '../node_modules/meshoptimizer/meshopt_decoder_reference.js'; import { RAD, R } from '../src/geo.js';
const D = 'app/data/monumentos/', lista = JSON.parse(fs.readFileSync(D + 'lista.json', 'utf8'));
test('todo monumento abre, com índices válidos e a versão distante leve', async () => {
  await MeshoptDecoder.ready; assert(lista.length > 100);
  for (const [id, , la, lo] of lista) { assert(Math.abs(la) < 90 && Math.abs(lo) < 180); const b = fs.readFileSync(D + id + '.bin'), [p, l] = abre(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), n = p.attributes.position.count; for (const g of [p, l]) { assert(g.index.count > 0, id); assert(g.index.array.every(i => i < n), id); } assert(l.index.count <= 24000 * 3, id); }
});
test('a frente aponta para o rumo e a colisão só pega na parede', async () => {
  globalThis.fetch = async () => ({ ok: true, json: async () => [['x', 'X', 10, 20, 0, -5, 5, -5, 5, 10]] }); const m = new Monumentos({ add() { } }, { terrain: () => 0 }); await m.init(); const q = m.L[0];
  const n = 100 / R, [x, z] = m.local(q, q.lat + n, q.lon); assert(Math.abs(x - 100) < .1 && Math.abs(z) < .1, 'norte = +X quando o rumo é 0'); assert(m.ocupa(q.lat, q.lon) && !m.ocupa(q.lat + n, q.lon));
  const T = await import('three'), g = new T.BoxGeometry(10, 20, 10); Object.assign(q, { st: 2, y: 0, g: [g, g] }); const voa = d => m.bate(q.lat + d / R, q.lon, 5); assert(!voa(20)); assert(!voa(12)); assert(voa(2)); m.L[0].p = null; assert(!voa(-60)); assert(!voa(-30));
});
