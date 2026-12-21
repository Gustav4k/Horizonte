// Cada aeronave: ficha coerente e, com o copiloto, voo completo de A a B sem bater.
import test from 'node:test'; import assert from 'node:assert';
import { FLEET } from '../src/fleet.js'; import { Model } from '../src/model.js'; import { Craft, HZ } from '../src/physics.js'; import { Autopilot } from '../src/autopilot.js';
import { RAD, destination, distance, air } from '../src/geo.js';
const only = process.env.ONLY && process.env.ONLY.split(','), log = !!process.env.LOG; export const KT = .514444;
export const geomOf = m => ({ gears: m.gears, bmin: m.bmin, bmax: m.bmax, tips: m.tips });
const env = { wind: [2, 0, 1], gust: 0, ground: () => 100, grad: [0, 0] };
for (const s of FLEET) { if (only && !only.includes(s.id)) continue;
  test(s.id, () => {
    const m = new Model(s, null, { bare: true, low: true }), k = new Craft(s, geomOf(m)), ap = new Autopilot(k); assert.ok(Math.abs(m.size.z - s.len) < s.len * .16 || s.id === 'cub', `comprimento ${m.size.z.toFixed(1)} x ${s.len}`);
    k.infinite = true; const dt = 1 / 30, la = -22 * RAD, lo = -43 * RAD, hdg = .7; const run = (T, f) => { for (let t = 0; t < T; t += dt) { ap.update(dt, env); k.step(dt, env); if (f?.(t)) return t; assert.ok(!k.crashed, `${k.crashed} fase ${ap.phase} t=${t.toFixed(0)} agl=${k.agl.toFixed(1)} V=${(k.tas / KT).toFixed(0)}kt gam=${k.gam.toFixed(2)} rol=${k.rol.toFixed(2)} vs=${k.v.y.toFixed(1)}`); } return T; };
    k.placeGround(la, lo, hdg, 100); k.c.brake = 1; run(4); k.c.brake = 0; assert.ok(k.agl < .4 && k.v.length() < .6 && Math.abs(k.rol) < .03 && Math.abs(k.pit - k.sit) < .06, `parado: agl ${k.agl} v ${k.v.length()} pit ${k.pit} sit ${k.sit}`);
    if (s.glide) { // guincho e planeio
      const e = destination(la, lo, hdg, 1300), k0 = Math.cos(la) * 6371000; k.winch = { x: 0, z: 0, alt: 100 }; k.px = () => (k.lon - e[1]) * k0; k.pz = () => -(k.lat - e[0]) * 6371000; ap.on = true; ap.m.hdg = hdg; k.cmd = {}; let top = 0; for (let t = 0; t < 60 && k.winch; t += dt) { k.cmd = { gam: k.tas > k.vs * 1.25 ? Math.min(.75, (k.tas - k.vs * 1.25) * .12) : 0, phi: 0, rud: 0, elev: k.tas > k.vs ? .3 : 0 }; k.step(dt, env); top = Math.max(top, k.agl); assert.ok(!k.crashed, k.crashed); } assert.ok(top > 250, 'guincho só até ' + top);
      ap.m.spd = s.cruise[0] * KT; k.c.gear = 0; run(40); const h0 = k.alt, d0 = k.dist; run(60); const g = (k.dist - d0) / (h0 - k.alt); if (log) console.log(s.id, 'guincho', top.toFixed(0), 'planeio', g.toFixed(0)); assert.ok(g > s.glide * .7 && g < s.glide * 1.4, 'planeio ' + g); return; }
    const far = k.rotary ? 14000 : s.id === 'bis14' ? 2500 : s.cruise[1] > 60000 ? 1200000 : s.cruise[0] > 200 ? 260000 : 45000, D = destination(la, lo, .9, far), cr = k.rotary ? 400 : s.id === 'bis14' ? 170 : Math.min(s.cruise[1] * .3048, s.cruise[1] > 60000 ? 1e9 : far * .032);
    let vmax = 0, hmax = 0, lo_ = null; k.alt; ap.fly({ lat: D[0], lon: D[1], elev: 100, hdg: 1.6, len: s.id === 'bis14' ? 600 : 3000 }, cr, { lat: la, lon: lo, hdg }); let last = ''; const td = [];
    const T = run(far / (s.id === 'bis14' ? 5 : 22) + 2400, t => { vmax = Math.max(vmax, k.mach); hmax = Math.max(hmax, k.agl); if (ap.phase === 'subida' && lo_ === null) lo_ = distance(la, lo, k.lat, k.lon); for (const e of k.events.splice(0)) if (e.touch !== undefined) td.push(e.touch.toFixed(1)); if (log && ap.phase !== last) { console.log(`  ${s.id} t=${t.toFixed(0)} ${ap.phase} V=${(k.tas / KT).toFixed(0)} M=${k.mach.toFixed(2)} agl=${k.agl.toFixed(0)} resta=${(ap.remain / 1000).toFixed(1)}km`); last = ap.phase; } return ap.done; });
    const off = distance(k.lat, k.lon, D[0], D[1]); if (log) console.log(s.id, 'ok', T.toFixed(0) + 's', 'M', vmax.toFixed(2), 'h', hmax.toFixed(0), 'toque', td.slice(-3).join(), 'parou a', off.toFixed(0), 'arremetidas', ap.goa || 0, 'CD0', k.CD0?.toFixed(4), 'kT', k.kT?.toFixed(2)); assert.ok(ap.done, `não pousou: ${ap.phase} resta ${ap.remain.toFixed(0)} agl ${k.agl.toFixed(0)}`); assert.ok(off < 3200, 'fora da pista ' + off);
  });
}
