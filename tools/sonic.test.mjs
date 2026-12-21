import test from 'node:test'; import assert from 'node:assert';
import { skinTemp, insideCone } from '../src/sonic.js'; import { air } from '../src/geo.js';
const T = (h, M) => skinTemp(air(h), M * air(h).a, M) - 273;
test('casco: Concorde morno, SR-71 sem brilho, Darkstar em brasa', () => { assert.ok(T(16500, 2.02) > 70 && T(16500, 2.02) < 140, T(16500, 2.02)); assert.ok(T(24000, 3.2) > 250 && T(24000, 3.2) < 480, T(24000, 3.2)); assert.ok(T(33000, 10) > 1400 && T(33000, 10) < 2600, T(33000, 10)); assert.ok(T(1000, .5) < 30); });
test('cone de Mach: o estrondo chega depois do avião', () => { const v = { x: 0, y: 0, z: -680 }; /* voa para -z, observador 1 km abaixo */ const p = z => ({ x: 0, y: -1000, z }); assert.ok(!insideCone(p(0), v, 2)); assert.ok(!insideCone(p(1700), v, 2)); assert.ok(insideCone(p(1760), v, 2)); assert.ok(insideCone(p(0), v, .9)); });
