import test from 'node:test'; import assert from 'node:assert/strict'; import { despike } from '../src/geo.js';
const N = 64, at = (x, y) => y * N + x, map = f => Float32Array.from({ length: N * N }, (_, i) => f(i % N, i / N | 0));
test('tira agulha de dados corrompidos', () => { const h = map(x => x * 2); for (let y = 30; y < 33; y++) for (let x = 30; x < 33; x++) h[at(x, y)] = 949; despike(h, N, 18); assert.ok(h[at(31, 31)] < 150, 'sobrou ' + h[at(31, 31)]); });
test('preserva montanha íngreme como o Pão de Açúcar', () => { const f = (x, y) => Math.max(0, 396 - Math.hypot(x - 32, y - 32) * 18 * 1.6), h = map(f); despike(h, N, 18); assert.equal(h[at(32, 32)], 396); });
