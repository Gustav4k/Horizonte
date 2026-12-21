// Dinâmica de voo 6 graus de liberdade a 120 Hz sobre a Terra esférica. Corpo: x direita, y cima, -z nariz. Local: x leste, y cima, z sul.
import { Quaternion, Vector3 } from 'three';
import { R, clamp, lerp, smooth, air, basis, wrapPi } from './geo.js';
const G0 = 9.80665, KT = .514444, V3 = (x = 0, y = 0, z = 0) => new Vector3(x, y, z);
const t1 = V3(), t2 = V3(), t3 = V3(), qt = new Quaternion(), qi = new Quaternion();
export const HZ = 120;

// ficha -> parâmetros. Unidades da ficha: kt, ft, kg, m
export class Craft {
  constructor(spec, geom, opt = {}) { // geom: {gears:[{p,r,len,steer,main,fix}], bmin, bmax, tips}
    this.spec = spec; this.type = spec.kind; this.rotary = spec.kind === 'heli' || spec.kind === 'hover';
    this.b = spec.b || 10; this.S = spec.S || 10; this.L = spec.len || 10; this.AR = this.b * this.b / this.S; this.empty = spec.empty; this.fuelMax = spec.fuel || 0; this.payMax = spec.pay || 0;
    this.fuel = this.fuelMax * (opt.fuel ?? .6); this.pay = this.payMax * (opt.pay ?? .5); this.mass = this.empty + this.fuel + this.pay;
    this.boost = 1; this.refMass = this.empty + this.fuelMax * .5 + this.payMax * .5; this.geom = geom;
    this.lat = this.lon = 0; this.alt = 1000; this.v = V3(); this.q = new Quaternion(); this.w = V3(); this.M = basis(0, 0); this.M2 = new Array(9);
    this.c = { ail: 0, elev: 0, rud: 0, thr: 0, flap: 0, gear: 1, brake: 0, spl: 0, rev: 0, trim: 0, hover: !!spec.hover && !this.rotary };
    this.s = { ail: 0, elev: 0, rud: 0, flap: 0, gear: 1, spl: 0, rpm: 0, ab: 0, steer: 0, roll: 0, sweep: 0 }; // estado animado
    this.assist = true; this.engine = true; this.crashed = null; this.events = []; this.nz = 1; this.contact = 0; this.hold = { gam: null, phi: 0, pit: 0, rol: 0, hdg: null, alt: null }; this.cmd = null; this.seed = opt.seed || 1; this.time = 0; this.turb = V3(); this.ice = 0; this.warp = 1;
    this.calibrate(); this.boost = opt.boost || 1; this.setupGear();
  }
  thrustMax(h, M, V, ab = 1) { // N
    const s = this.spec, A = air(h), sig = A.rho / 1.225; let T;
    if (s.P) { const fl = s.flat || 0, lap = fl ? Math.min(1, (A.rho / air(fl * .3048).rho) ** .9) : clamp(sig * 1.132 - .132, .03, 1), P = s.P * 745.7 * lap * .82; T = Math.min(this.Tst * (.4 + .6 * sig), P / Math.max(V, 8)) * this.kT; }
    else if (s.T) { const n = this.n; if (s.ram) T = s.T * sig ** n * (1 + .55 * M) * (s.mach > 5 ? 1 + 1.3 * smooth(1.5, 3.6, M) * (1 - smooth(9.8, 11, M)) : 1); /* scramjet */ else if (s.ab) T = s.T * lerp(1 / s.ab, 1, ab) * sig ** n * (1 + .22 * Math.min(M, 2.4)); else T = s.T * sig ** n * Math.max(.45, 1 - .42 * M + .2 * M * M); T *= this.kT; }
    else T = 0;
    return T * this.boost;
  }
  wave(M) { const s = this.spec; if (s.mach) return 1 + (s.wd || 1.1) * Math.exp(-(((M - 1.08) / .16) ** 2)) + .55 * smooth(.9, 1.15, M); const d = Math.max(0, M - this.mcr); return 1 + d * d * d * 900 + d * 1.5; }
  calibrate() {
    const s = this.spec, W = this.refMass * G0; this.kT = 1; this.n = s.n || (s.ram ? .5 : s.ab ? .72 : .78); this.K = 1 / (Math.PI * (s.e || .78) * this.AR); if (s.P) this.Tst = s.Tst || .75 * (s.P * 745.7 * .8) ** (2 / 3) * (2 * 1.225 * Math.PI * (s.dia || 2) ** 2 / 4 * (s.eng || 1)) ** (1 / 3);
    if (this.rotary) { this.vmax = s.vmax * KT; this.kD = W * Math.tan(.34) / (this.vmax * this.vmax * air(1000).rho); this.vs = 0; this.Tmax = W * 1.38; return; }
    const vs = s.vs * KT; this.vs = vs; this.vsf = (s.vsf || s.vs * .85) * KT; this.CLmax = W / (.6125 * vs * vs * this.S); this.dCL = W / (.6125 * this.vsf ** 2 * this.S) - this.CLmax;
    this.CLa = 2 * Math.PI * this.AR / (2 + Math.sqrt(4 + this.AR * this.AR * 1.1)); const [vk, hf] = s.vmax, h = hf * .3048, A = air(h), V = vk * KT, M = V / A.a; this.vne = V; this.mcr = Math.max(.3, M - .035); this.Mmax = M;
    const qS = .5 * A.rho * V * V * this.S, CL = W / qS; const [ck, ch] = s.cruise, Ac = air(ch * .3048), Vc = ck * KT; this.Vc = Vc; this.hc = ch * .3048; this.Mc = Vc / Ac.a;
    const CLc = W / (.5 * Ac.rho * Vc * Vc * this.S); this.CL0 = s.mach ? 0 : clamp(CLc - this.CLa * .022, .02, .55); this.as = (this.CLmax - this.CL0) / this.CLa + (s.mach ? .03 : .02); this.ias = s.ram && s.vmo ? s.vmo * KT : Math.min(V * Math.sqrt(A.rho / 1.225), s.vmo ? s.vmo * KT : 1e9);
    if (s.glide) { this.CD0 = 1 / (4 * this.K * s.glide ** 2); }
    else { const lo = s.cd || .012; for (let i = 0; i < 60; i++) { const T = this.thrustMax(h, M, V); this.CD0 = (T / qS - this.K * CL * CL) / this.wave(M); if (this.CD0 < lo) this.kT *= 1.04; else if (this.CD0 > .075) this.kT *= .96; else break; } }
    const D = .5 * Ac.rho * Vc * Vc * this.S * (this.CD0 * this.wave(this.Mc) + this.K * CLc * CLc); this.Tcr = D; this.burn = s.range ? this.fuelMax * .9 / (s.range * 1000 / Vc) : 0; // kg/s em cruzeiro
    const g = s.role || ''; this.wa = s.wa || (s.ab ? 4.5 : this.b > 45 ? 1.7 : this.b > 25 ? 2.1 : 3.2); this.qref = .6125 * (1.4 * vs) ** 2; this.pmax = (s.roll || 60) * Math.PI / 180; this.gmax = s.g?.[0] || 3.8; this.gmin = s.g?.[1] || -1.5;
  }
  setupGear() {
    const g = this.geom, P = g.gears.map(q => ({ p: V3(...q.p), steer: q.steer, main: q.main, r: q.r, fix: q.fix, len: q.len, comp: 0, ref: q })); this.pts = P;
    if (!P.length) { const y = g.bmin.y, l = this.L * .22, x = Math.max(.5, Math.min(this.b, this.L) * .12); for (const [a, b] of [[-x, -l], [x, -l], [-x, l], [x, l]]) P.push({ p: V3(a, y, b), main: true, fix: true, len: .6, r: .2, skid: true, comp: 0 }); }
    const mean = f => { const q = P.filter(f); return q.length ? q.reduce((a, b) => a + b.p.z, 0) / q.length : 0; }, zm = mean(p => p.main), zn = mean(p => !p.main), nm = P.filter(p => p.main).length, nn = P.length - nm; let sh = 1; if (nn) sh = clamp(zn / (zn - zm), .6, .97); else { /* patins: simétrico */ }
    for (const p of P) { p.d0 = clamp(p.len * .12, .05, .28); p.share = p.main ? sh / nm : (1 - sh) / nn; p.k = G0 * p.share / p.d0; p.cd = 2 * .55 * Math.sqrt(G0 / p.d0) * p.share; }
    const L = this.L, b = this.b; this.kx2 = (.14 * (this.rotary ? L : b) + .3) ** 2; this.ky2 = (.2 * L + .2) ** 2; this.kz2 = (.17 * (L + (this.rotary ? 0 : b)) + .3) ** 2;
    const low = P.reduce((a, b) => a.p.y < b.p.y ? a : b), y = Math.max(g.bmin.y, low.p.y + low.len * .35); this.body = [[0, y, -L * .12], [0, nn > 0 && zn > zm ? y * .35 : y, L * .12], [0, y * .35, g.bmin.z], [0, Math.max(y * .2, -1), g.bmax.z * .97], ...(g.tips || []).slice(0, 2)].map(p => V3(...p)); this.tailDrag = nn > 0 && zn > zm;
    const A = P.find(p => p.main), B = P.find(p => !p.main); this.sit = B ? Math.atan2(A.p.y - B.p.y, A.p.z - B.p.z) : 0; if (this.sit > 1.57) this.sit -= Math.PI; if (this.sit < -1.57) this.sit += Math.PI; this.hgt = -Math.min(...P.map(p => p.p.y * Math.cos(this.sit) - p.p.z * Math.sin(this.sit)));
  }
  setAtt(hdg, pit = 0, rol = 0) { this.q.setFromAxisAngle(t1.set(0, 1, 0), -hdg).multiply(qt.setFromAxisAngle(t1.set(1, 0, 0), pit)).multiply(qt.setFromAxisAngle(t1.set(0, 0, 1), -rol)); }
  placeGround(lat, lon, hdg, elev) { this.lat = lat; this.lon = lon; this.alt = elev + this.hgt - .03; this.v.set(0, 0, 0); this.w.set(0, 0, 0); this.setAtt(hdg, this.sit); this.c.gear = this.s.gear = 1; this.c.thr = this.rotary ? 0 : 0; this.hold.gam = null; this.hold.phi = 0; basis(lat, lon, this.M); this.onGround = true; this.crashed = null; this.euler(); }
  placeAir(lat, lon, hdg, alt, V) { { const A = air(alt); this.tas = V; this.mach = V / A.a; this.iasv = V * Math.sqrt(A.rho / 1.225); } this.lat = lat; this.lon = lon; this.alt = alt; const a = this.rotary ? 0 : clamp(this.alphaFor(1, V, alt), -.05, .2); this.setAtt(hdg, a); this.v.set(Math.sin(hdg) * V, 0, -Math.cos(hdg) * V); this.w.set(0, 0, 0); this.c.gear = this.s.gear = 0; this.s.rpm = .8; this.c.thr = this.rotary ? .5 : .6; if (this.spec.kind === 'plane') this.c.thr = clamp(this.thrFor(V, alt, 0), 0, 1); this.hold.gam = 0; basis(lat, lon, this.M); this.crashed = null; this.onGround = false; this.c.trim = a; this.euler(); }
  alphaFor(nz, V, h) { const q = .5 * air(h).rho * V * V; return (nz * this.mass * G0 / Math.max(50, q * this.S) - this.CL0 - this.dCL * .75 * this.s.flap) / this.CLa; }
  dragAt(V, h) { const A = air(h), q = .5 * A.rho * V * V * this.S, CL = this.mass * G0 / q; return q * (this.CD0 * this.wave(V / A.a) + this.K * CL * CL + this.s.flap * .055 + this.s.gear * (this.gearFix ? 0 : .018)); }
  thrFor(V, h, acc) { const A = air(h), D = this.dragAt(V, h) + this.mass * acc, Td = this.thrustMax(h, V / A.a, V, 0), T = this.thrustMax(h, V / A.a, V, 1); if (!T) return 0; if (!this.spec.ab) return D / T; return D <= Td ? D / Td * .88 : .88 + .12 * (D - Td) / Math.max(1, T - Td); }
  euler() {
    const f = t1.set(0, 0, -1).applyQuaternion(this.q), hdg = Math.atan2(f.x, -f.z), pit = Math.asin(clamp(f.y, -1, 1)), rx = t2.set(1, 0, 0).applyQuaternion(this.q).y, uy = t2.set(0, 1, 0).applyQuaternion(this.q).y;
    this.hdg = hdg; this.pit = pit; this.rol = Math.atan2(-rx, uy); const V = this.v; this.gs = Math.hypot(V.x, V.z); this.trk = this.gs > 1 ? Math.atan2(V.x, -V.z) : hdg; this.vs_ = V.y; this.gam = Math.atan2(V.y, Math.max(1, this.gs));
  }
  // dt quadro; env: {wind:[x,y,z], gust, ground(lat,lon), grad:[dx,dz], water(lat,lon)}
  step(dt, env) {
    const n = clamp(Math.ceil(dt * HZ - .01), 1, 40), h = dt / n; if (this.crashed) return;
    for (let i = 0; i < n && !this.crashed; i++) this.sub(h, env);
    this.mass = this.empty + this.fuel + this.pay; this.euler();
  }
  fcs(dt, qS, V, al) { // piloto virtual: transforma manche/piloto automático em superfícies
    const c = this.c, s = this.s, ap = this.cmd, H = this.hold; let e = clamp(c.elev, -1, 1), a = clamp(c.ail, -1, 1), r = clamp(c.rud, -1, 1); const fly = !this.contact && V > this.vsf * .85;
    if (!this.assist && !ap) { this.aCmd = clamp(c.trim + e * (this.as + .12), -this.as * .9, this.as + .14); this.pCmd = null; return [a, r]; }
    if (!fly) { H.gam = null; H.phi = 0; this.aCmd = (ap ? ap.elev || 0 : e) * this.as * .95 + (this.contact && V > this.vsf ? 0 : 0); this.pCmd = (ap || Math.abs(a) < .04 ? clamp(-this.rol * 2, -1, 1) : a) * this.pmax * .5; return [null, ap ? ap.rud || 0 : r]; }
    let gc, ph, dn = 0; const cph = Math.cos(this.rol);
    if (ap && ap.gam !== undefined) { gc = ap.gam; ph = ap.phi; H.gam = null; }
    else { if (Math.abs(e) > .04) { dn = e > 0 ? e * (this.gmax - 1) : e * (1 - this.gmin) * .8; H.gam = null; gc = this.gam; } else { if (H.gam === null) H.gam = this.gam + clamp(this.w.x * .25, -.06, .06); gc = Math.min(H.gam, this.engine && this.spec.hover ? 9 : Math.max((this.iasv - this.vs * 1.22) * 1.2 / Math.max(8, this.vs), -.3)); } if (Math.abs(a) > .04) { H.phi = this.rol; ph = null; } else ph = Math.abs(H.phi) < .14 ? 0 : clamp(H.phi, -this.bankMax, this.bankMax); }
    const lim = Math.abs(this.rol) < 1.15 ? 1 / Math.max(.4, cph) : 0, inv = cph < 0 ? -1 : 1; let nz = (dn ? Math.cos(this.gam) * Math.max(0, cph) + dn * smooth(0, 1, clamp(V / (this.vs * 1.2), .4, 1)) : Math.cos(this.gam) * (lim || cph) + clamp((gc - this.gam) * V * .55 / G0, -.6, ap ? .6 : 1) * inv);
    nz = clamp(nz, this.gmin, this.gmax); let al0 = (nz * this.mass * G0 / Math.max(50, qS) - this.CL0 - this.dCL * .75 * s.flap * 1) / this.CLa; this.aCmd = clamp(al0, -this.as * .6, this.as * .93); this.alphaLim = al0 > this.as * .95;
    if (ph === null) this.pCmd = a * this.pmax; else this.pCmd = clamp(wrapPi(ph - this.rol) * 1.7, -this.pmax * .6, this.pmax * .6); return [null, ap ? ap.rud || 0 : r];
  }
  get bankMax() { return this.spec.g?.[0] > 5 ? 1.35 : this.b > 25 ? .62 : 1.05; }
  sub(dt, env) {
    const s = this.s, c = this.c, sp = this.spec, A = air(this.alt), F = t3.set(0, 0, 0); this.time += dt; this.A = A;
    const mv = (k, t, r) => s[k] += clamp(t - s[k], -r * dt, r * dt); mv('flap', c.flap, .22); mv('gear', c.gear, .2); mv('spl', c.spl, 1.4); mv('ail', clamp(this.ds || 0, -1, 1), 6); mv('elev', clamp(this.es || 0, -1, 1), 6); mv('rud', clamp(this.rs || 0, -1, 1), 5); if (sp.sweep) mv('sweep', smooth(170, 320, this.tas || 0), .2);
    // vento e turbulência (ruído filtrado)
    const g = env.gust || 0; if (g) { const k = Math.min(1, dt * 1.4); const rn = () => (Math.random() - .5) * 2; this.turb.x += (rn() * g * 9 - this.turb.x) * k; this.turb.y += (rn() * g * 7 - this.turb.y) * k; this.turb.z += (rn() * g * 9 - this.turb.z) * k; } else this.turb.multiplyScalar(.99);
    const W = env.wind || [0, 0, 0]; qi.copy(this.q).conjugate(); const va = t1.set(this.v.x - W[0] - this.turb.x, this.v.y - W[1] - this.turb.y, this.v.z - W[2] - this.turb.z).applyQuaternion(qi), V = va.length(), vx = va.x, vy = va.y, vz = va.z;
    this.tas = V; this.mach = V / A.a; const qd = .5 * A.rho * V * V; this.iasv = Math.sqrt(qd / .6125); const al = V > 1.5 ? Math.atan2(-vy, -vz) : 0, be = V > 1.5 ? Math.asin(clamp(vx / V, -1, 1)) : 0; this.al = al; this.be = be;
    const ga = G0 * (R / (R + this.alt)) ** 2, m = this.mass, w = this.w; let ax = 0, ay = 0, az = 0; // acelerações angulares
    // motor
    const run = this.engine && (this.fuel > 0 || !this.fuelMax || this.infinite); let thr = run ? clamp(c.thr, 0, 1) : 0; const spool = sp.P ? 2.2 : sp.T ? .75 : 3; if (this.rotary) { s.rpm += ((run ? 1 : 0) - s.rpm) * Math.min(1, dt * .35); } else { const tg = run ? .18 + .82 * Math.min(1, sp.ab ? thr / .88 : thr) : 0; s.rpm += (tg - s.rpm) * Math.min(1, dt * spool); s.ab += ((sp.ab && thr > .885 ? (thr - .88) / .12 : 0) - s.ab) * Math.min(1, dt * 3); }
    if (this.rotary || (c.hover && sp.hover)) this.hoverForces(dt, env, F, A, ga, va, V, qd, al, be);
    else {
      const eff = clamp((s.rpm - .18) / .82, 0, 1); let T = sp.ab ? this.thrustMax(this.alt, this.mach, V, 0) * eff + (this.thrustMax(this.alt, this.mach, V, 1) - this.thrustMax(this.alt, this.mach, V, 0)) * s.ab : this.thrustMax(this.alt, this.mach, V) * (run ? .015 + .985 * eff : 0); if (c.rev && this.contact) T = -T * .42; this.T = T;
      const qS = qd * this.S; const [ra, rr] = this.fcs(dt, qS, V, al); const qr = clamp(qd / this.qref, 0, 9), sq = Math.sqrt(qr);
      // sustentação com estol suave e placa plana além dele
      const asf = this.as - .02 * s.flap, CLl = this.CL0 * (1) + this.CLa * al + this.dCL * .75 * s.flap, up = smooth(asf - .015, asf + .075, al), dn = smooth(asf * .95, asf * .95 + .09, -al), st = Math.max(up, dn); this.stall = V > 4 ? up : 0;
      let CL = lerp(CLl, 1.05 * Math.sin(2 * al) * (sp.ab ? 1.15 : 1), st); if (this.contact > 1) CL *= 1 - .6 * s.spl; else CL *= 1 - .18 * s.spl; const hb = clamp((this.agl || 1e3) / this.b, .05, 2), ge = (16 * hb * hb) / (1 + 16 * hb * hb);
      const swp = sp.sweep ? lerp(1, 1.5, s.sweep) : 1; const CD = this.CD0 * this.wave(this.mach) * (1 + .8 * this.ice) + this.K * swp * ge * CLl * CLl * (1 - st) + st * 1.9 * Math.sin(al) ** 2 + s.flap * .055 + (this.pts[0].fix ? 0 : s.gear * .018) + s.spl * (sp.glide ? .05 : .06) + be * be * .35 + (c.rev && !sp.T ? .05 : 0), CY = -.75 * be;
      const L = CL * qS, D = CD * qS, ca = Math.cos(al), sa = Math.sin(al); this.D = D; F.set(CY * qS, L * ca + D * sa, -L * sa + D * ca).addScaledVector(t2.set(0, 0, -1), T); if (V < 1.5) F.set(0, 0, -T); this.Lf = L;
      // apoio de flutuação (naves com modo pairar) enquanto a asa ainda não sustenta
      if (sp.hover && run && !this.contact && V < this.vs * 1.6) { const need = clamp(1 - L / (m * ga), 0, 1) * smooth(this.vs * 1.6, this.vs * 1.15, V); F.y += need * m * ga * Math.max(.2, Math.cos(this.pit)); this.support = need; } else this.support = 0;
      // momentos: estável em alfa/beta, amortecido; autoridade cresce com a pressão dinâmica
      const wa2 = this.wa * this.wa, qpath = clamp((L * Math.cos(0) / m - ga * Math.cos(this.rol) * Math.cos(this.gam || 0)) / Math.max(V, 6), -2, 2); this.es = clamp(this.aCmd / this.as, -1, 1) + clamp(-(w.x - qpath) * .5, -.3, .3) * 0; const supp = this.support ? this.support * 2.2 : 0;
      ax += qr * wa2 * (this.aCmd - al) * (1 - .35 * st) - (2 * .8 * this.wa * sq + .15 + supp) * (w.x - (V > this.vs * .6 ? qpath : 0)); if (supp && !this.contact) ax += supp * 3 * ((this.cmd ? this.cmd.gam || 0 : c.elev * .5) + .02 - this.pit);
      const pm = this.pmax * Math.min(1.25, sq * .95 + (supp ? .6 : 0)), pd = ra !== null ? ra * pm : clamp(this.pCmd, -pm, pm); this.ds = pm > .01 ? pd / Math.max(.2, this.pmax) : 0; const tr = lerp(.18, .75, clamp(this.b / 60, 0, 1)); az += -(pd - (-w.z)) / tr * Math.min(1, sq + .05) * (1 - .6 * st); if (!this.assist) az += be * 1.2 * qr * .6; // diedro
      const rt = V > this.vs * .8 ? ga * Math.sin(this.rol) * Math.cos(this.pit) / Math.max(V, 6) : 0, wb = this.wa * .62; this.rs = rr; ay += qr * wb * wb * (-be) * 1.3 - qr * wb * wb * rr * .16 - (1.5 * wb * sq + .12 + supp) * (w.y + (this.contact ? 0 : rt));
      if (!this.assist && sp.P && !this.contact) ay += eff * clamp(1 - V / (this.vs * 3), 0, 1) * .05 * qr; // torque e fator P
      if (st > .25 && !this.contact) { const k = st * Math.min(1.5, qr * 2 + .2); az += k * (Math.sin(this.time * 2.1 + this.seed) * .9 + w.y * 2.2) * (this.assist ? .3 : 1); ay += k * w.y * .5 * (this.assist ? 0 : 1); ax -= k * .5; } // queda de asa e parafuso
      if (this.burn) { const ff = this.burn * clamp(Math.abs(T) / Math.max(1, this.Tcr), run ? .12 : 0, 12) * (s.ab > .05 ? 1 + s.ab * 1.3 : 1); this.ff = ff; if (!this.infinite) this.fuel = Math.max(0, this.fuel - ff * dt * this.warp); }
    }
    if (this.winch) { const u = this.winch, dx = u.x - this.px(u), dz = u.z - this.pz(u), dy = u.alt - this.alt, d = Math.hypot(dx, dz, dy), T = m * G0 * clamp((34 - V) * .12 + .25, 0, 1.05); qt.copy(qi); t2.set(dx / d, dy / d, dz / d).applyQuaternion(qt); F.addScaledVector(t2, T); ax += .0; if (dy < 0 && Math.atan2(-dy, Math.hypot(dx, dz)) > 1.2 || u.off) { this.winch = null; this.events.push('winch'); } }
    this.Fb = this.Fb || V3(); this.Fb.copy(F); this.nz += (F.y / m / G0 - this.nz) * Math.min(1, dt * 12); this.nx = -F.z / m / G0; this.ny = F.x / m / G0;
    // chão
    const gh = env.ground(this.lat, this.lon), gr = env.grad || [0, 0]; this.gh = gh; this.agl = this.alt - gh - this.hgt; let cn = 0; const acc = F.applyQuaternion(this.q).multiplyScalar(1 / m); acc.y -= ga;
    if (this.agl < this.L + this.b * .5 + 6) {
      const V0 = this.v.length(), wet = env.water?.(this.lat, this.lon);
      const touch = (p, k, cd, mode, P) => { const r = t1.copy(p).applyQuaternion(this.q), y = this.alt + r.y - (gh + gr[0] * r.x + gr[1] * r.z); if (y >= 0) return 0; const rx = r.x, ry = r.y, rz = r.z; // v = v0 + w x r (mundo)
        const ww = t2.copy(w).applyQuaternion(this.q), ux = this.v.x + ww.y * rz - ww.z * ry, uy = this.v.y + ww.z * rx - ww.x * rz, uz = this.v.z + ww.x * ry - ww.y * rx, un = uy - gr[0] * ux - gr[1] * uz; const N = Math.max(0, -y * k - un * cd); if (!N) return 0;
        const fwd = t2.set(0, 0, -1).applyQuaternion(this.q); let fx = fwd.x, fz = fwd.z, l = Math.hypot(fx, fz) || 1; fx /= l; fz /= l; if (P && P.steer) { const a = -s.steer * (P.main ? 0 : .95) * (this.tailDrag ? -1 : 1), c0 = Math.cos(a), s0 = Math.sin(a), nx = fx * c0 + fz * s0; fz = -fx * s0 + fz * c0; fx = nx; }
        const vf = ux * fx + uz * fz, vl = -ux * fz + uz * fx; let mf, ml; if (mode === 'wheel') { const br = P.main ? c.brake * .5 : 0; mf = (.018 + br) * clamp(vf / .35, -1, 1); ml = .85 * clamp(vl / (.45 + V0 * .02), -1, 1); if (wet) { mf += .4 * clamp(vf / 3, -1, 1); } } else { const mu = mode === 'skid' ? .45 : .38; mf = mu * clamp(vf / .5, -1, 1); ml = mu * clamp(vl / .5, -1, 1); }
        const Fx = -N * (mf * fx - ml * fz) - 0, Fz = -N * (mf * fz + ml * fx), Fy = N; acc.x += Fx - gr[0] * N; acc.y += Fy; acc.z += Fz - gr[1] * N; // por massa
        t2.set(ry * Fz - rz * Fy, rz * Fx - rx * Fz, rx * Fy - ry * Fx).applyQuaternion(qi); ax += t2.x / this.ky2; ay += t2.y / this.kz2; az += t2.z / this.kx2; return un; };
      for (const P of this.pts) { P.comp = 0; if (!P.fix && s.gear < .9) continue; const un = touch(P.p, P.k, P.cd, P.skid ? 'skid' : 'wheel', P); if (un !== 0) { cn++; const r = t1.copy(P.p).applyQuaternion(this.q); P.comp = clamp(-(this.alt + r.y - gh - gr[0] * r.x - gr[1] * r.z), 0, P.len * .4); if (!P.on) { this.touch(P.main ? -un : -un * .5, V0); } P.on = 1; } else P.on = 0; }
      for (let i = 0; i < this.body.length; i++) { const P = this.body[i], un = touch(P, 90, 9, 'body'); if (un !== 0) { cn++; const lim = i < 2 ? 5 : 3; if (-un > lim || (i > 1 && V0 > 45 && i !== 3) || Math.abs(this.rol) > 1 || (Math.abs(gr[0]) + Math.abs(gr[1]) > .35 && V0 > 25)) this.crash(wet ? 'Queda na água' : i === 2 ? 'O nariz bateu no chão' : i > 3 ? 'A ponta da asa bateu no chão' : 'Impacto com o terreno'); else if (!this.scrape || this.time - this.scrape > 2) { this.events.push('scrape'); } this.scrape = this.time; } }
      if (wet && cn && V0 > this.vsf * 1.45 && V0 > 25) this.crash('Queda na água'); if (this.agl < -6) this.crash('Colisão com o terreno');
    }
    if (cn && (sp.glide || sp.vs < 20)) az += (this.rol * 9 - w.z * 5) * (sp.vs < 20 ? .7 : 1 - smooth(8, 18, V)); // ajudante segurando a ponta da asa
    this.contact = cn; this.onGround = cn > 0; const str = this.gs < 3 ? 1 : clamp(1.1 - this.gs / 70, .06, 1); s.steer += ((this.cmd?.steer ?? c.rud) * str - s.steer) * Math.min(1, dt * 5); if (cn) s.roll = (s.roll + this.gs * dt * Math.sign(Math.cos(this.trk - this.hdg) || 1)) % 6283;
    if (cn && c.brake > .5 && this.v.length() < .12 && this.s.rpm < .5) { this.v.multiplyScalar(.6); w.multiplyScalar(.6); }
    // integra
    w.x = clamp(w.x + ax * dt, -4, 4); w.y = clamp(w.y + ay * dt, -4, 4); w.z = clamp(w.z + az * dt, -7, 7); this.v.addScaledVector(acc, dt);
    const ang = w.length() * dt; if (ang > 1e-9) this.q.multiply(qt.setFromAxisAngle(t1.copy(w).normalize(), ang)).normalize();
    this.move(dt); if (!isFinite(this.alt + this.v.x + this.q.w)) this.crash('Falha numérica');
    if (((this.tk = (this.tk || 0) + 1) & 3) === 0) this.euler();
  }
  move(dt) { // avança na esfera e gira o referencial local
    const k = dt * this.warp / (R + this.alt), v = this.v; this.lat += -v.z * k; this.lon = wrapPi(this.lon + v.x * k / Math.max(.02, Math.cos(this.lat))); this.alt += v.y * dt; this.dist = (this.dist || 0) + Math.hypot(v.x, v.z) * dt * this.warp;
    const a = this.M, b = basis(this.lat, this.lon, this.M2), r = [0, 0, 0, 0, 0, 0, 0, 0, 0]; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[i * 3 + j] = b[i * 3] * a[j * 3] + b[i * 3 + 1] * a[j * 3 + 1] + b[i * 3 + 2] * a[j * 3 + 2];
    const x = r[0] * v.x + r[1] * v.y + r[2] * v.z, y = r[3] * v.x + r[4] * v.y + r[5] * v.z, z = r[6] * v.x + r[7] * v.y + r[8] * v.z; v.set(x, y, z); qt.set((r[7] - r[5]) / 2, (r[2] - r[6]) / 2, (r[3] - r[1]) / 2, 1).normalize(); this.q.premultiply(qt).normalize(); this.M = b; this.M2 = a;
  }
  px() { return 0; } pz() { return 0; }
  // helicópteros e naves pairando: empuxo no eixo do corpo + inclinação
  hoverForces(dt, env, F, A, ga, va, V, qd, al, be) {
    const c = this.c, s = this.s, m = this.mass, H = this.hold, w = this.w, hv = !this.rotary, ap = this.cmd; let a = clamp(c.ail, -1, 1), e = clamp(c.elev, -1, 1), r = clamp(c.rud, -1, 1); const sig = Math.sqrt(A.rho / 1.225), power = (hv ? 1 : smooth(.6, .95, s.rpm)), mx = m * ga * (this.type === 'hover' || hv ? 2 : 1.45) * sig * power;
    const vf = this.v.x * Math.sin(this.hdg) - this.v.z * Math.cos(this.hdg), vr = this.v.x * Math.cos(this.hdg) + this.v.z * Math.sin(this.hdg), up = Math.max(.35, Math.cos(this.rol) * Math.cos(this.pit)); let T, tp, trl, yr;
    if (this.assist || ap) {
      const vsC = ap ? ap.vs : c.thr > .56 ? (c.thr - .56) / .44 * (hv ? 15 : 9) : c.thr < .44 ? (c.thr - .44) / .44 * (this.agl < 25 ? 2.2 : 8) : 0; if (!ap && vsC === 0 && !this.contact) { H.alt ??= this.alt; } else H.alt = null; const vt = H.alt !== null ? clamp((H.alt - this.alt) * .6, -2, 2) : vsC; T = m * (ga + clamp((vt - this.v.y) * 1.6, -6, 6)) / up; if (this.contact && vsC <= 0) { T *= .15; H.alt = null; }
      const tl = hv ? .5 : .38; if (ap) { tp = clamp(-(ap.vf - vf) * .07 + (this.pTrim || 0), -tl, tl); trl = clamp((ap.vr - vr) * .07, -tl, tl); this.pTrim = clamp((this.pTrim || 0) - (ap.vf - vf) * dt * .012, -tl, tl); yr = clamp(wrapPi(ap.hdg - this.hdg) * 1.1, -.5, .5); }
      else { const slow = Math.hypot(vf, vr) < 7, idle = Math.abs(e) < .05; H.pit = clamp(H.pit + e * dt * .55, -tl, tl); if (idle && slow && Math.abs(H.pit) < .16) H.pit += (clamp(vf * .035, -.15, .15) - H.pit) * dt * 3; tp = H.pit; trl = a * tl * 1.25; if (Math.abs(a) < .05 && slow) trl = clamp(-vr * .05, -.2, .2); yr = r * 1.1 + (V > 15 ? ga * Math.tan(clamp(this.rol, -1, 1)) / Math.max(V, 18) * smooth(12, 25, V) : 0); if (this.contact) { H.pit = this.sit; tp = this.sit; trl = 0; yr = 0; } }
      w.x += (clamp((tp - this.pit) * 3.2, -1.4, 1.4) - w.x) * Math.min(1, dt * 6); w.z += (-clamp((trl - this.rol) * 3.4, -2, 2) - w.z) * Math.min(1, dt * 6); w.y += (-yr - w.y) * Math.min(1, dt * 4); s.elev = lerp(s.elev, clamp(tp * 2.4, -1, 1), dt * 5); s.ail = lerp(s.ail, clamp(trl * 2.4, -1, 1), dt * 5); this.ds = s.ail; this.es = s.elev;
    } else { T = c.thr * mx; w.x += (e * 1.1 - w.x * .9 - vf * .004) * dt * 2.2; w.z += (-a * 1.5 - w.z) * dt * 2.6; w.y += ((-r * 1.3 + (c.thr - .6) * .25 * (V < 20 ? 1 : .2) - w.y) * 1.6 - be * Math.min(V, 40) * .06) * dt; }
    const etl = 1 + .12 * smooth(8, 22, V), gnd = 1 + .16 * (1 - smooth(0, this.L * .8, this.agl || 99)); T = clamp(T, 0, mx * etl * gnd); this.coll = T / Math.max(1, mx); this.T = T;
    const k = (hv ? m * ga * .5 / Math.max(900, (this.vs * 1.5) ** 2) : this.kD * A.rho) * V; F.set(-va.x * k * 1.6, T - va.y * k * 1.8, -va.z * k); if (hv) F.z -= c.thrust ? m * 5 : 0; this.stall = 0; this.D = k * V;
    s.ab += ((hv ? .25 : 0) - s.ab) * dt * 2; if (hv) s.rpm += (.7 - s.rpm) * dt; this.support = 1; if (this.spec.range) { const b = this.burnH ||= this.fuelMax * .9 / (this.spec.range * 1000 / (this.spec.cruise[0] * KT)); this.ff = b * (.35 + .65 * T / (m * ga)); if (!this.infinite) this.fuel = Math.max(0, this.fuel - this.ff * dt * this.warp); }
  }
  touch(vs, V) { if (this.time - (this.lastT || -9) < .35) return; this.lastT = this.time; if (this.airT && this.time - this.airT < .7) { } const lim = this.spec.hard || 4.2; if (vs > .05 && V > 3 || vs > .4) { this.events.push({ touch: vs, V }); if (vs > lim * 1.6) this.crash('Trem de pouso quebrado no impacto'); } }
  crash(why) { if (this.noCrash) { if (this.crashOff !== why) { this.crashOff = why; } if (this.agl < 0) { this.alt = this.gh + this.hgt; this.v.y = Math.max(0, this.v.y); } return; } if (!this.crashed) { this.crashed = why; this.events.push('crash'); } }
}
