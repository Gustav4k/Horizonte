import test from 'node:test'; import assert from 'node:assert';
import espera from '../recupera.cjs';
import { local } from '../src/geo.js';
test('reabre com espera crescente e para na quarta queda seguida', () => { const q = []; assert.deepEqual([0, 1, 2, 3].map(s => espera(q, s * 1000)), [1000, 2000, 4000, null]); });
test('quedas espaçadas não contam juntas', () => { const q = []; for (let m = 0; m < 10; m++) assert.equal(espera(q, m * 180000), 1000); });
test('arquivo do jogo que falta é dito pelo nome', async () => { globalThis.fetch = async () => ({ ok: false }); await assert.rejects(local('data/casas.json'), /data\/casas\.json/); });
