// Rio (GIG) -> Paris (CDG): real ~12 h; encurtado precisa cumprir o alvo pilotado pelo copiloto.
import test from 'node:test'; import assert from 'node:assert';
import { byId } from '../src/fleet.js'; import { Model } from '../src/model.js'; import { Craft } from '../src/physics.js'; import { Autopilot } from '../src/autopilot.js'; import { plan, realTime } from '../src/route.js'; import { RAD, distance, bearing } from '../src/geo.js';
const A = [-22.81 * RAD, -43.25 * RAD], B = [49.0 * RAD, 2.55 * RAD], D = distance(...A, ...B);
test('tempo real', () => { const h = realTime(byId('b777'), D) / 3600; assert.ok(h > 9.5 && h < 12.5, h + ' h'); const p = plan(byId('b777'), D, 0); assert.equal(p.warp(D / 2), 1); });
for (const [id, min] of [['b777', 30], ['b777', 60], ['c172', 30], ['concorde', 30], ['h125', 30], ['darkstar', 30], ['a320', 120]]) test(`${id} em ${min} min`, () => {
  const s = byId(id), m = new Model(s, null, { bare: true, low: true }), k = new Craft(s, { gears: m.gears, bmin: m.bmin, bmax: m.bmax, tips: m.tips }), ap = new Autopilot(k), env = { wind: [4, 0, 2], ground: () => 10 }; k.infinite = true; ap.floor = 0;
  const p = plan(s, D, min * 60); k.placeGround(...A, .5, 10); ap.eff = p.eff; ap.fly({ lat: B[0], lon: B[1], elev: 10, hdg: 1.5, len: 3800 }, p.cruise, { lat: A[0], lon: A[1], hdg: .5 });
  let t = 0, clock = 0, wm = 0; const dt = 1 / 30; for (; t < min * 60 * 2 && !ap.done; t += dt) { const x = ap.remain; k.warp = p.warp(x); wm = Math.max(wm, k.warp); ap.update(dt, env); k.step(dt, env); clock += dt * k.warp; assert.ok(!k.crashed, `${k.crashed} ${ap.phase} t=${t | 0}`); }
  console.log(id, 'alvo', min, 'feito', (t / 60).toFixed(1), 'min; relógio do jogo', (clock / 3600).toFixed(1), 'h; real', (p.real / 3600).toFixed(1), 'h; W', wm.toFixed(0), 'cruzeiro', p.cruise | 0, ap.phase, (ap.remain / 1000).toFixed(1)); assert.ok(ap.done, 'não chegou: ' + ap.phase); assert.ok(Math.abs(t / 60 - min) < min * .22 + 2, 'levou ' + t / 60);
});
test('motor a 150% muda a velocidade, não só o arrasto', () => { const s = byId('f16'), m = new Model(s, null, { bare: true, low: true }), G = { gears: m.gears, bmin: m.bmin, bmax: m.bmax, tips: m.tips }, a = new Craft(s, G), b = new Craft(s, G, { boost: 1.5 }); assert.equal(a.CD0, b.CD0); assert.ok(b.thrustMax(3000, .8, 260) > a.thrustMax(3000, .8, 260) * 1.49); });
