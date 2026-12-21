import test from 'node:test'; import assert from 'node:assert';
import { read, curve, kindOf, nearest } from '../src/pad.js';
const B = n => Array.from({ length: 17 }, (_, i) => ({ value: i === n ? 1 : 0, pressed: i === n }));
test('zona morta e curva', () => { assert.equal(curve(.1), 0); assert.equal(curve(1), 1); assert.equal(curve(-1), -1); assert.ok(curve(.5) > .2 && curve(.5) < .4); });
test('marca do controle', () => { assert.equal(kindOf('DualSense Wireless Controller (Vendor: 054c Product: 0ce6)'), 'ps'); assert.equal(kindOf('Xbox 360 Controller (XInput STANDARD GAMEPAD)'), 'xbox'); assert.equal(kindOf('Pro Controller (Vendor: 057e)'), 'nin'); });
test('genérico: direcional no eixo 9', () => { const d = (v) => read({ mapping: '', buttons: B(-1), axes: [0, 0, 0, 0, 0, .5, 0, 0, 0, v] }).b.slice(12, 16).join(''); assert.equal(d(-1), '1000'); assert.equal(d(1 / 7), '0100'); assert.equal(d(5 / 7), '0010'); assert.equal(d(-3 / 7), '0001'); assert.equal(d(3.28), '0000'); });
test('foco anda para o vizinho da linha', () => { const q = (l, t) => ({ l, t, r: l + 50, b: t + 20 }), a = q(0, 0), b = q(60, 0), c = q(0, 40), d = q(120, 0); assert.equal(nearest(a, [a, b, c, d], 1, 0), b); assert.equal(nearest(a, [a, b, c, d], 0, 1), c); assert.equal(nearest(b, [a, b, c, d], -1, 0), a); assert.equal(nearest(d, [a, b, c, d], 1, 0), null); });
