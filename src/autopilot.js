// Piloto automático (HDG/ALT/VEL/NAV/APP) e copiloto completo: decola, sobe, cruza, desce e pousa.
import { R, clamp, lerp, smooth, air, wrapPi, distance, bearing, destination } from './geo.js';
const KT = .514444, G0 = 9.80665;
export class Autopilot {
  constructor(craft) { this.k = craft; this.on = false; this.reset(); }
  reset() { this.m = { hdg: null, alt: null, spd: null, nav: false, app: false, full: false }; this.phase = 'manual'; this.dest = null; this.way = []; this.done = false; this.it = 0; }
  stop() { this.on = false; this.k.cmd = null; this.phase = 'manual'; this.m.full = this.m.nav = this.m.app = false; this.k.hold.gam = null; this.k.hold.phi = this.k.rol; this.k.hold.pit = this.k.pit; this.k.hold.alt = null; }
  // dest: {lat,lon,elev,hdg,len} cabeceira de pouso; cruise em m
  fly(dest, cruise, dep) { this.dest = dest; this.cruise = cruise; this.dep = dep; this.on = true; this.m.full = true; this.done = false; this.it = 0; this.noApp = 0; this.phase = this.k.onGround ? 'decolagem' : 'cruzeiro'; this.loc = false; }
  loc_(la, lo) { const d = this.dest, c = Math.cos(d.lat), x = wrapPi(lo - d.lon) * c * R, y = (la - d.lat) * R, s = Math.sin(d.hdg), q = Math.cos(d.hdg); return [-(x * s + y * q), x * q - y * s]; } // [distância antes da cabeceira, desvio à direita]
  get remain() { return this.dest ? distance(this.k.lat, this.k.lon, this.dest.lat, this.dest.lon) : 0; }
  update(dt, env) {
    const k = this.k; if (!this.on || k.crashed) return; if (k.spec.kind === 'plane') k.c.hover = false; if (k.rotary) return this.heli(dt);
    const m = this.m, V = k.tas || 1, A = air(k.alt), s = k.spec, W = env?.wind || [0, 0, 0]; let gam = 0, phi = 0, vt = null; const c = k.c; k.cmd ||= {}; k.cmd.steer = undefined;
    const sq = Math.sqrt(1.225 / A.rho), slope = (this.dest?.slope || 3) * Math.PI / 180, mr = Math.sqrt(k.mass / k.refMass), vapp = k.vsf * mr * 1.32, vs = k.vs * mr, iasMax = k.ias * .93, tasOf = ias => ias * sq;
    this.ci = s.mach > 5 ? .52 : k.Mc > 1.5 ? .92 : k.Vc > 130 ? .72 : .62; const vcr = Math.min(k.Mc * A.a, tasOf(iasMax)), rate = clamp(22 / Math.max(V, 20), .01, .35), turn = e => Math.atan(clamp(e * Math.min(.35, 12 / Math.max(V, 30)) * V / G0, -1.2, 1.2)), bm = V > 900 ? .5 : k.b > 25 ? .46 : .6;
    const hdgTo = h => clamp(turn(wrapPi(h - k.trk)), -bm, bm), altTo = (h, up, dn) => clamp((h - k.alt) * .09 / Math.max(V, 15) - 0, -dn, up);
    if (m.full) {
      const d = this.dest, gsE = Math.max(0, k.agl);
      if (this.phase === 'decolagem') {
        const V2 = vs * 1.22; c.flap = s.role === 'heavy' || k.vsf < k.vs * .93 ? .35 : 0; c.brake = 0; c.spl = 0; c.rev = 0; c.thr = k.s.rpm < .4 && k.gs < 1 ? .55 : s.ab && s.abto === false ? .88 : 1; this.toh ??= k.hdg; const t = this.dep || { lat: k.lat, lon: k.lon, hdg: k.hdg }; this.dep = t;
        const cl = Math.cos(t.lat), x = wrapPi(k.lon - t.lon) * cl * R, y = (k.lat - t.lat) * R, off = x * Math.cos(t.hdg) - y * Math.sin(t.hdg), e = wrapPi(t.hdg - k.hdg) - clamp(off * .03, -.15, .15); const st = clamp(e * 3.2 - (-k.w.y) * 1.2, -1, 1); k.cmd.steer = st; k.cmd.rud = st;
        if (k.onGround) { k.cmd.gam = undefined; const tail = k.tailDrag; k.cmd.elev = V > V2 * .93 ? clamp((.16 - k.pit) * 3.2 + .28 - k.w.x * 1.5, 0, 1) : tail ? (V > vs * .5 ? clamp((.03 - k.pit) * 3, -.5, .5) : .3) : 0; return; }
        gam = clamp((V - V2 * .98) * .02 + .09, .03, s.glide ? .1 : .2); phi = hdgTo(t.hdg); vt = V2 * 1.12; if (k.agl > 15) c.gear = 0; if (k.agl > Math.min(140, vs * 4) || (s.hard > 6 && k.agl > 60)) { this.phase = 'subida'; }
        k.cmd.gam = gam; k.cmd.phi = clamp(phi, -.25, .25); k.cmd.rud = 0; c.thr = s.ab && k.agl > 60 ? .88 : 1; return;
      }
      const [along, off] = this.loc_(k.lat, k.lon), Rt = Math.max(250, vapp * vapp * 1.5 / (G0 * .36)), hi = Math.min(clamp(vapp * 13, 50, 1100), Math.max(50, this.cruise - d.elev)), Df = hi / Math.tan(slope), D = this.remain;
      if (this.phase === 'subida' || this.phase === 'cruzeiro' || this.phase === 'descida') {
        c.flap = V > V * 0 + vs * 1.45 ? 0 : c.flap; if (k.iasv > vs * 1.35) c.flap = 0; c.gear = 0; c.spl = 0;
        const iaf = destination(d.lat, d.lon, d.hdg + Math.PI, Df), dI = distance(k.lat, k.lon, iaf[0], iaf[1]), side = off >= 0 ? 1 : -1, far = dI > Math.max(Rt * 6, V * 90);
        // tangente a um arco que termina alinhado com a pista
        const ctr = destination(iaf[0], iaf[1], d.hdg + side * Math.PI / 2, Rt * 1.25), dc = distance(k.lat, k.lon, ctr[0], ctr[1]), bc = bearing(k.lat, k.lon, ctr[0], ctr[1]); let h = bc - side * (Math.asin(clamp(Rt * 1.25 / dc, 0, 1)) + (dc < Rt * 1.25 ? (1 - dc / (Rt * 1.25)) * .9 : 0)); if (far) h = bearing(k.lat, k.lon, iaf[0], iaf[1]);
        phi = hdgTo(h); const a0 = s.mach > 5 ? 1.6 : .045 * (s.mach && s.mach > 1.5 ? 12 : 8), path = Math.max(0, dI - Rt - D + (this.eff ? this.eff(D) : D)), vI = Math.max(vapp * 1.25, Math.min(tasOf(vapp * 1.45), V)), tgtV = Math.min(vcr, Math.sqrt((vapp * 1.35) ** 2 + 2 * a0 * Math.max(0, path - Rt * 2)));
        const top = Math.max(dI > Rt * 2.5 ? this.floor || 0 : 0, d.elev + hi, Math.min(this.cruise, d.elev + hi + Math.max(0, path - Rt * 1.5 - V * 6) * (s.glide ? .03 : V > 600 ? .07 : .052)));
        const climb = this.phase !== 'descida' && k.alt < top - (this.phase === 'subida' ? 40 : 220), low = k.alt < 3050 && k.Vc > 130 ? tasOf(128.6) : 1e9; vt = Math.min(tgtV, Math.max(low, vs * 1.4)); if (climb) vt = Math.min(vt, Math.max(tasOf(Math.min(iasMax, Math.max(vs * 1.45, k.ias * this.ci))), vs * sq * 1.35)); vt = Math.max(vt, vs * sq * 1.28, vapp * 1.3);
        this.phase = climb ? 'subida' : k.alt > top + 60 && top < this.cruise - 50 ? 'descida' : top < this.cruise - 50 && this.phase === 'descida' ? 'descida' : 'cruzeiro';
        const exc = (k.thrustMax(k.alt, k.mach, V, s.ab && k.Mc > 1.4 && k.alt > 6000 ? 1 : 0) - k.dragAt(V, k.alt)) / (k.mass * G0); gam = altTo(top, .3, k.b > 25 ? .075 : .12); if (gam > 0) gam = Math.min(gam, Math.max(-.02, exc * .82 + (V - vt) / Math.max(V, 1) * .35));
        const de = Math.max(d.elev, env?.ground ? k.gh || 0 : 0); if (k.agl < 120 && gam < 0 && !s.glide) gam = Math.max(gam, .03); // folga do terreno
        if (k.time > (this.noApp || 0) && Math.abs(wrapPi(k.trk - d.hdg)) < .5 && Math.abs(off) < Rt * .55 && along > Df * .35 && along < Df * 1.6 + Rt) { this.phase = 'aproximação'; this.ig = 0; }
        if (k.iasv < vapp * 1.5 && dI < Rt * 3) c.flap = .35; if (V > vt * 1.06 && !climb) c.spl = clamp((V / vt - 1.06) * 5, 0, 1);
      } else if (this.phase === 'aproximação') {
        const hg = d.elev + Math.max(0, along + 300 * (d.len > 1200 ? 1 : .35)) * Math.tan(slope), gs = k.gs || 1; this.ig = clamp(this.ig + off * dt * .00002 * Math.min(1, 600 / Math.abs(off + 1)), -.1, .1);
        const ic = clamp(Math.atan(off / Math.max(280, V * 7)) + this.ig, -.6, .6); phi = clamp(turn(wrapPi(d.hdg - ic - k.trk) * 2.2), -.42, .42); const de = k.alt - hg; gam = clamp(-slope - de * .22 / gs * 1.4, -.12, .05); if (along > Df * .9 && de < 0) gam = Math.max(gam, 0);
        const fin = along < hi / Math.tan(slope) * .75; vt = fin ? vapp + Math.min(5, Math.hypot(W[0], W[2]) * .3) : vapp * 1.3; c.flap = fin || k.iasv < vapp * 1.22 ? 1 : .4; c.gear = along < Df * .8 ? 1 : c.gear; if (V > vt * 1.1) c.spl = clamp((V / vt - 1.1) * 4, 0, .8); else c.spl = 0;
        const sink = Math.max(.8, -k.v.y), hf = clamp(sink * (k.b > 45 ? 3.6 : k.b > 20 ? 3.4 : 2.6), 2.5, 22); if (k.alt - d.elev < hi * .4 && (Math.abs(off) > 45 || de > 60 || de < -45) && along > 250 && !s.glide) { this.phase = 'subida'; this.noApp = k.time + 45; c.gear = 0; c.flap = .35; this.goa = (this.goa || 0) + 1; }
        if (k.agl < hf && along < 400) { this.phase = 'arredondamento'; this.hf = hf; this.s0 = sink; }
        if (along < -d.len * .6) { this.phase = 'subida'; this.noApp = k.time + 45; }
      } else if (this.phase === 'arredondamento') {
        const sinkT = Math.max(s.hard > 6 ? 1.6 : .55, this.s0 * Math.max(0, k.agl) / this.hf * 1.05); gam = -sinkT / Math.max(k.gs, 10); gam += (-sinkT - k.v.y) / Math.max(k.gs, 10) * .9; phi = clamp(turn(wrapPi(d.hdg - clamp(off * .012, -.12, .12) - k.trk) * 1.5), -.08, .08); vt = vapp * .9; c.thr = k.agl < this.hf * .55 ? 0 : c.thr; if (k.contact) { this.phase = 'freando'; this.pd = k.pit; c.thr = 0; c.spl = 1; c.rev = s.T && !s.ab ? 1 : 0; c.brake = 0; } else { k.cmd.gam = gam; k.cmd.phi = phi; return; }
      }
      if (this.phase === 'freando') {
        const e = wrapPi(d.hdg - k.hdg) - clamp(off * .02, -.12, .12), st = clamp(e * 3 + k.w.y * 1.5, -1, 1); k.cmd.steer = st; k.cmd.rud = st; k.cmd.gam = k.contact ? undefined : -.02; k.cmd.phi = 0; k.cmd.elev = k.tailDrag && V < vs * .7 ? .6 : k.tailDrag ? clamp(-k.pit * 2, -.4, .2) : (this.pd = Math.max(k.sit - .01, this.pd - dt * .04), clamp(this.pd / k.as + (this.pd - k.pit) * 4 - k.w.x * 1.5, -.5, .95)); c.thr = 0; c.spl = 1; c.brake = V < vapp * .92 ? (k.tailDrag ? .45 : .8) : 0; if (k.gs < 25) c.rev = 0;
        if (k.gs < .6) { c.brake = 1; c.spl = 0; c.flap = 0; this.phase = 'estacionado'; this.done = true; this.stop(); this.phase = 'estacionado'; } return;
      }
    } else { // modos avulsos do painel
      if (m.nav && this.dest) phi = hdgTo(bearing(k.lat, k.lon, this.dest.lat, this.dest.lon)); else if (m.hdg !== null) phi = hdgTo(m.hdg); if (m.alt !== null) gam = altTo(m.alt, .2, .12); vt = m.spd !== null ? tasOf(m.spd) : null;
      const exc = (k.thrustMax(k.alt, k.mach, V, 1) - k.dragAt(V, k.alt)) / (k.mass * G0); if (gam > 0 && s.T + (s.P || 0)) { const vc = Math.min(vt ?? 1e9, vcr, tasOf(Math.max(vs * 1.45, k.ias * this.ci))); gam = Math.min(gam, Math.max(-.02, exc * .8 + (V - vc) / Math.max(V, 1) * .35)); } if (V < vs * sq * 1.15) gam = Math.min(gam, -.03);
      if (m.app && this.dest) { const [al, of] = this.loc_(k.lat, k.lon); if (Math.abs(wrapPi(k.trk - this.dest.hdg)) < .9 && al > 800 && al < 30000 && Math.abs(of) < Math.max(900, al * .25)) { m.full = true; this.ig = 0; this.phase = 'aproximação'; } }
    }
    k.cmd.gam = gam; k.cmd.phi = phi; k.cmd.rud = 0; k.cmd.elev = 0;
    if (vt !== null && (s.T || s.P)) { const e = vt - V; this.it = clamp(this.it + e * dt * .004, -.12, .12); let t = k.thrFor(V, k.alt, clamp(e * .12, -1.6, 2.2) + G0 * Math.sin(k.gam)) + this.it; if (s.ab && k.Mc < 1.2 && t > .88) t = .88; c.thr = clamp(t, 0, 1); }
    else if (vt !== null && s.glide) k.cmd.gam = clamp(-.03 + (V - Math.max(vt, vs * 1.35)) * .012, -.2, .12) * (this.phase === 'aproximação' ? 0 : 1) + (this.phase === 'aproximação' ? gam : 0);
  }
  heli(dt) {
    const k = this.k, m = this.m, d = this.dest; k.cmd ||= {}; const C = k.cmd, vc = k.spec.cruise[0] * KT * .95; C.vr = 0; C.hdg = k.hdg; C.vs = 0; C.vf = 0; const gv = h => clamp((h - k.alt) * .25, k.agl < 40 ? -2.2 : -7, 8);
    if (!m.full) { C.hdg = m.nav && d ? bearing(k.lat, k.lon, d.lat, d.lon) : m.hdg ?? k.hdg; C.vf = m.spd ?? k.gs; C.vs = m.alt !== null ? gv(m.alt) : 0; return; }
    const D = this.remain, b = bearing(k.lat, k.lon, d.lat, d.lon), hg = k.agl; c_(k).brake = 0; k.c.gear = hg > 20 && D > 400 ? 0 : 1;
    if (this.phase === 'decolagem') { this.h0 ??= k.hdg; C.hdg = this.h0; C.vs = k.s.rpm > .85 ? 3 : 0; if (hg > 25) this.phase = 'cruzeiro'; return; }
    if (this.phase === 'estacionado') return; const stop = 1.1; let v = Math.min(vc, Math.sqrt(2 * stop * Math.max(0, D - 2)) * .9, D * .35); if (D > 150) C.hdg = b; else if (D > 25) C.hdg = b; else C.hdg = this.hh ??= k.hdg; const e = b - k.hdg; C.vf = v * Math.cos(e); C.vr = v * Math.sin(e) * (D < 400 ? 1 : 0); if (Math.abs(wrapPi(e)) > .7 && D > 400) C.vf = Math.min(C.vf, 12);
    const top = Math.min(Math.max(this.cruise, d.elev + 150), d.elev + 22 + Math.max(0, D - 120) * .16); C.vs = gv(Math.max(top, (k.gh || 0) + (D > 900 ? 80 : 12))); this.phase = D > 2500 ? 'cruzeiro' : 'aproximação';
    if (D < 6 && k.gs < 2.2) { C.vs = -clamp(hg * .35, .7, 3); if (k.contact) { k.c.thr = 0; C.vs = -1; this.done = true; this.phase = 'estacionado'; this.stop(); this.phase = 'estacionado'; } }
  }
}
const c_ = k => k.c;
